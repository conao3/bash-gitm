<p align="center"><img src="docs/assets/banner.png" alt="bash-gitm: A small git wrapper that moves commit times into the hours you choose" width="880"></p>

<p align="center"><strong>A small git wrapper that moves commit times into the hours you choose</strong></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/bash-gitm" alt="License"></a> <a href="https://github.com/conao3/bash-gitm/stargazers"><img src="https://img.shields.io/github/stars/conao3/bash-gitm?style=flat" alt="GitHub stars"></a></p>

<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#license">License</a></p>

<h1>bash-gitm</h1>

A lightweight Git wrapper that sets the author and committer dates for new
commits. It does not rewrite existing commits.

## Installation

### Using Nix

```bash
nix profile install github:conao3/bash-gitm
```

### From Source

With Bash, Python 3.7 or newer, and Git on your PATH, run `./gitm` from the
checkout. To use `gitm` from anywhere, copy it to a directory on your PATH.

## Usage

```bash
gitm [options] -- <git command> [git options]
gitm [options] --dry-run
```

| Option | Description |
|--------|-------------|
| `-h, --help` | Show usage and exit. |
| `-s, --split HOUR` | Start the 24-hour window at this local hour (0–23). Required. |
| `-t, --to START-END` | Map into this inclusive range of hours (0–47, start ≤ end). Required. |
| `--at TIME` | Use this ISO 8601 timestamp instead of the current time. Include an offset, such as `Z` or `-05:00`. |
| `--dry-run` | Print the mapped ISO 8601 timestamp and do not invoke Git. You can omit the command. |

Everything after the first `--` goes to Git unchanged, including global options
such as `-C`. The wrapper exits with Git's exit status when it runs Git.

### Mapping rules

The split hour starts a 24-hour window of local wall-clock time. A time before
the split belongs to the window that started the previous day. `gitm` maps
the time's position in that window proportionally into the target range and
rounds down to a whole second. Target hours are relative to midnight on the
window's start date, so `24` is midnight the following day. The end hour is
included: `21-30` runs from 9:00 PM through 6:59:59 AM the next morning.

The local timezone (or the `TZ` environment variable) determines both the
window and the target. An explicit `--at` value is converted to that timezone
before mapping. If the mapped time falls in a daylight-saving gap, it moves
forward by the clock change. For a repeated hour, the earlier occurrence is
used. Git stores offsets to the minute, so offsets with seconds are represented
in UTC without changing the mapped instant.

### Examples

Use a window starting at 9:00 AM and compress commit times into the overnight
range:

```bash
gitm -s 9 -t 21-30 -- commit -m "Update documentation"
```

Preview a reproducible result without running Git. A 9:00 PM reference is
halfway through the window, so it maps to 2:00 AM the following day:

```bash
TZ=UTC0 gitm -s 9 -t 21-30 --at 2026-02-01T21:00:00Z --dry-run
# 2026-02-02T02:00:00+00:00
```

## Tests

Run `make test` for the offline suite. The tests use temporary Git repositories
and do not use your Git configuration.

## License

See [LICENSE](LICENSE).
