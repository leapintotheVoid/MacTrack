# MacTrack

A small, honest command-line tool that helps low-memory Macs (think 8 GB MacBook Air)
see where their RAM and disk space are going.

No dependencies. Pure Python standard library. Read-only by default.

## Why

macOS already uses spare RAM as cache, so "RAM cleaner" apps that run `purge` mostly
slow things down. What actually helps on a small Mac is knowing which apps are using
memory and which files are wasting space. MacTrack shows you both and leaves the
decisions to you.

## Commands

| Command | What it does | Status |
|---|---|---|
| `mactrack status` | Memory pressure, swap, and compressed memory in plain English | planned |
| `mactrack hogs` | Top memory users, grouped by app (Chrome = one line, not 20) | planned |
| `mactrack scan` | Finds broken files and wasted disk space (read-only) | planned |
| `mactrack trim` | Asks whether to quit heavy apps, one at a time | roadmap |
| `mactrack startup` | Lists login items and launch agents | roadmap |

## What `scan` looks for

**Likely broken:** broken symlinks, zero-byte files, unfinished downloads
(`.crdownload`, `.part`, `.download`), zip files that fail an integrity check.

**Likely wasted space:** large old files, old caches, leftovers from uninstalled apps,
`node_modules` and build folders in old projects.

`scan` is heuristic: it flags files that are *probably* junk and tells you why.
It never deletes anything.

## Safety rules

- Scanning only reads.
- MacTrack never deletes. At most it moves files to the Trash, after you confirm each one.
- Every finding explains why it was flagged.

## Usage

```
python3 mactrack.py status
python3 mactrack.py hogs
python3 mactrack.py scan ~/Downloads
```

## Requirements

macOS and Python 3.9 or newer.

## License

MIT
