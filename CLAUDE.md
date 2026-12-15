# MacTrack: project notes for Claude Code

MacTrack is a command-line tool that shows low-memory Macs (e.g. an 8 GB MacBook Air M2)
where RAM and disk space are going. It will be the owner's FIRST PUBLIC GitHub repo.
Deadline for a first push: 2:45 PM ET on 2026-12-15.

## About the owner
Beginner who is learning to code. They want to UNDERSTAND the code, not just receive it.
Explain what each piece does, keep changes small, and have them run things as you go.
Let them run git commands themselves where practical.

## Rules (also in README.md, keep them true)
- Python standard library only, no dependencies. Support Python 3.9+.
- Read-only by default. MacTrack never deletes. At most it moves files to the Trash,
  after confirming each one with the user.
- Every finding must say why it was flagged. `scan` is heuristic; never claim certainty
  that a file is "corrupted", only "likely broken".
- Keep parsing functions separate from the functions that run commands (text in,
  numbers out) so they can be tested without a Mac.

## Layout
- `mactrack.py`: single file. `run()` helper, parsers, `cmd_*` command functions,
  `build_parser()` / `main()` at the bottom.
- Add a command = write `cmd_x(args)`, then register it in `build_parser()`.

## Status
- DONE and tested on the owner's Mac: `status`, `hogs`.
- TODO next:
  1. Terminal logo/banner shown when the tool runs (owner wants to design it).
     Ideas: ANSI colors, skip colors when output isn't a terminal or NO_COLOR is set.
  2. `scan <folder>` (read-only): broken symlinks, zero-byte files, unfinished downloads
     (.crdownload/.part/.download), zip files failing `zipfile` test, large old files,
     old caches, node_modules in old projects.
  3. LICENSE (MIT), update README status column, push to GitHub.
- Roadmap if time runs out: `trim` (ask before quitting heavy apps via osascript),
  `startup` (login items / launch agents), duplicate detection by hash.
