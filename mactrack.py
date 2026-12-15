#!/usr/bin/env python3
"""MacTrack: see where your Mac's memory and disk space are going."""

import argparse
import os
import re
import subprocess
import sys

GB = 1024 ** 3


# ---------------------------------------------------------------------------
# Helper: run a Mac command and give back its text output
# ---------------------------------------------------------------------------

def run(command):
    """Run a command like ["vm_stat"] and return what it printed."""
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    return result.stdout


# ---------------------------------------------------------------------------
# Parsing: turn raw command output into numbers.
# These functions take TEXT in and return numbers out, so they're easy to test.
# ---------------------------------------------------------------------------

def parse_vm_stat(text):
    """Turn `vm_stat` output into a dict of {name: bytes}.

    The first line looks like:
        Mach Virtual Memory Statistics: (page size of 16384 bytes)
    The rest look like:
        Pages free:                               12345.
    Memory is counted in "pages", so we multiply by the page size.
    """
    page_size = int(re.search(r"page size of (\d+) bytes", text).group(1))
    stats = {}
    for line in text.splitlines()[1:]:
        name, _, value = line.partition(":")
        try:
            stats[name.strip()] = int(value.strip().rstrip(".")) * page_size
        except ValueError:
            continue  # skip any line that isn't "name: number."
    return stats


def parse_swap(text):
    """Turn `sysctl vm.swapusage` output into GB of swap in use.

    Example: "total = 2048.00M  used = 1024.50M  free = 1023.50M  (encrypted)"
    """
    match = re.search(r"used = ([\d.]+)([MG])", text)
    amount = float(match.group(1))
    return amount / 1024 if match.group(2) == "M" else amount


PRESSURE_LEVELS = {1: "normal", 2: "warning", 4: "critical"}
PRESSURE_ICONS = {"normal": "🟢", "warning": "🟡", "critical": "🔴"}


# ---------------------------------------------------------------------------
# Plain-English verdict
# ---------------------------------------------------------------------------

def verdict(pressure, swap_gb):
    """Explain the numbers in one sentence."""
    if pressure == "critical":
        return "Your Mac is out of memory. Close heavy apps now (try `hogs`)."
    if pressure == "warning":
        return "Memory is getting tight. Closing a few heavy apps would help."
    if swap_gb >= 2:
        return ("Pressure is normal, but you're using a lot of swap. "
                "Your Mac has been short on RAM recently.")
    return "Your Mac has plenty of breathing room right now."


# ---------------------------------------------------------------------------
# The `status` command
# ---------------------------------------------------------------------------

def get_memory_usage():
    """Return (total, used, compressed) in bytes.

    "used" approximates Activity Monitor's "Memory Used":
    apps (active) + system (wired) + compressed.
    """
    total = int(run(["sysctl", "-n", "hw.memsize"]))
    stats = parse_vm_stat(run(["vm_stat"]))
    compressed = stats.get("Pages occupied by compressor", 0)
    used = stats.get("Pages active", 0) + stats.get("Pages wired down", 0) + compressed
    return total, used, compressed


def cmd_status(args):
    total, used, compressed = get_memory_usage()
    swap_gb = parse_swap(run(["sysctl", "-n", "vm.swapusage"]))
    level = int(run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"]))
    pressure = PRESSURE_LEVELS.get(level, "unknown")

    icon = PRESSURE_ICONS.get(pressure, "")
    print(f"Memory pressure : {icon} {pressure}")
    print(f"Total memory    : {total / GB:.1f} GB")
    print(f"In use (approx) : {used / GB:.1f} GB")
    print(f"  compressed    : {compressed / GB:.1f} GB")
    print(f"Swap used       : {swap_gb:.1f} GB")
    print()
    print(verdict(pressure, swap_gb))


# ---------------------------------------------------------------------------
# The `hogs` command: which apps use the most memory?
# ---------------------------------------------------------------------------

def parse_ps(text):
    """Turn `ps -axo rss=,comm=` output into a list of (bytes, program_path).

    Each line looks like:  "  204800 /Applications/Google Chrome.app/.../Google Chrome Helper"
    `rss` is the memory a process holds in RAM, reported in kilobytes.
    """
    rows = []
    for line in text.splitlines():
        parts = line.strip().split(None, 1)  # split once: number, then the rest
        if len(parts) == 2 and parts[0].isdigit():
            rows.append((int(parts[0]) * 1024, parts[1]))
    return rows


def app_name(program_path):
    """Pick a friendly name so Chrome's many helpers all count as "Google Chrome".

    Apps live inside a folder ending in ".app", so we look for the first one.
    Programs that aren't apps (like launchd) just use their file name.
    """
    match = re.search(r"/([^/]+)\.app/", program_path)
    if match:
        return match.group(1)
    return program_path.rsplit("/", 1)[-1]


def group_by_app(rows):
    """Add up memory per app. Returns {name: [total_bytes, process_count]}."""
    groups = {}
    for size, path in rows:
        entry = groups.setdefault(app_name(path), [0, 0])
        entry[0] += size
        entry[1] += 1
    return groups


def format_size(num_bytes):
    """Show big numbers as GB and smaller ones as MB."""
    if num_bytes >= GB:
        return f"{num_bytes / GB:.1f} GB"
    return f"{num_bytes / (1024 ** 2):.0f} MB"


def cmd_hogs(args):
    rows = parse_ps(run(["ps", "-axo", "rss=,comm="]))
    groups = group_by_app(rows)
    ranked = sorted(groups.items(), key=lambda item: item[1][0], reverse=True)

    print(f"{'App':<32}{'Memory':>10}{'Processes':>11}")
    for name, (size, count) in ranked[: args.top]:
        print(f"{name[:30]:<32}{format_size(size):>10}{count:>11}")
    print()
    print("Note: sizes are approximate. Apps share some memory, so totals can overlap.")


# ---------------------------------------------------------------------------
# The `report` command: everything in one go (this is the default)
# ---------------------------------------------------------------------------

def cmd_report(args):
    cmd_status(args)
    print()
    cmd_hogs(args)


# ---------------------------------------------------------------------------
# The banner: a logo whose bar is a live memory gauge
# ---------------------------------------------------------------------------

# ANSI escape codes: invisible characters that tell the terminal to change color.
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"


def paint(text, code, enabled):
    """Wrap text in a color code, or leave it plain if colors are off."""
    return f"{code}{text}{RESET}" if enabled else text


def gauge_color(fraction):
    """Green = low use, yellow = medium, red = high."""
    if fraction >= 0.85:
        return RED
    if fraction >= 0.60:
        return YELLOW
    return GREEN


def banner_text(fraction, color):
    """Build the banner as a string. `fraction` is memory used (0.0 to 1.0),
    or None if we couldn't read it. Returning text (not printing) keeps this testable."""
    width = 10
    if fraction is None:
        filled, bar_code = 0, DIM
    else:
        filled = min(width, int(fraction * width + 0.5))  # round to nearest
        bar_code = gauge_color(fraction)
    bar = "\u25ae" * filled + "\u25af" * (width - filled)  # filled and empty blocks
    percent = "" if fraction is None else paint(f"  {fraction:.0%} in use", DIM, color)
    line1 = f"  {paint(bar, bar_code, color)}  {paint('MacTrack', BOLD, color)}{percent}"
    line2 = paint("  see where your Mac's memory goes", DIM, color)
    return line1 + "\n" + line2 + "\n"


def print_banner():
    color = not os.environ.get("NO_COLOR")  # NO_COLOR is a common opt-out convention
    try:
        total, used, _ = get_memory_usage()
        fraction = used / total
    except (subprocess.CalledProcessError, FileNotFoundError, ValueError, AttributeError):
        fraction = None  # never let a logo crash the tool
    print(banner_text(fraction, color))


# ---------------------------------------------------------------------------
# Command-line wiring
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="mactrack",
        description="See where your Mac's memory and disk space are going.",
    )
    parser.add_argument("--no-banner", action="store_true", help="hide the logo")
    subcommands = parser.add_subparsers(dest="command")
    parser.set_defaults(func=cmd_report, top=10)  # used when no command is typed

    status = subcommands.add_parser("status", help="memory pressure and swap")
    status.set_defaults(func=cmd_status)

    report = subcommands.add_parser("report", help="status and hogs together (default)")
    report.add_argument("--top", type=int, default=10, help="how many apps to show")
    report.set_defaults(func=cmd_report)

    hogs = subcommands.add_parser("hogs", help="top memory users, grouped by app")
    hogs.add_argument("--top", type=int, default=10, help="how many apps to show")
    hogs.set_defaults(func=cmd_hogs)

    return parser


def main():
    if sys.platform != "darwin":
        sys.exit("MacTrack only runs on macOS.")
    args = build_parser().parse_args()
    if sys.stdout.isatty() and not args.no_banner:  # skip when piped to a file
        print_banner()
    try:
        args.func(args)
    except (subprocess.CalledProcessError, FileNotFoundError, AttributeError) as error:
        sys.exit(f"MacTrack couldn't read your system info: {error}")


if __name__ == "__main__":
    main()
