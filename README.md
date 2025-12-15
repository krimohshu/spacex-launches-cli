# SpaceX Launches CLI

Simple Python CLI to fetch and summarize SpaceX launches.

This repository contains `spacex.py`, a small command-line tool that
fetches SpaceX launch data from the public API, caches results locally,
filters launches for the year 2022, and prints useful summaries.

Features

- Fetches launches from https://api.spacexdata.com/v4/launches
- Caches raw JSON to a file (default `launches.json`)
- Filter launches to year 2022 (by `date_utc`)
- Actions: `report`, `payloads`, `launchpads`
- `--verbose` / `-v` for debug logging
- `--refresh` to ignore cache and refetch
- `--cache PATH` to change cache file path

Why this CLI is useful

It provides quick one-line summaries useful for automation or manual
inspection, and is resilient to transient network errors (15s timeout,
retry-on-timeout). The raw JSON is cached so repeated runs avoid
unnecessary network calls.

Installation

Requires Python 3.8+. Install the dependency:

```bash
python3 -m pip install -r requirements.txt
```

Usage

Run any of the three actions (report, payloads, launchpads). Examples:

Fetch and show the 2022 report (will use cache if present):

```bash
python3 spacex.py --action report
```

Force a fresh fetch from the API and display payload average:

```bash
python3 spacex.py --action payloads --refresh
```

Use a local sample cache for offline testing:

```bash
python3 spacex.py --action launchpads --cache sample_launches_2022.json
```

Verbose logging

Turn on debug messages for more details (network attempts, cache reads):

```bash
python3 spacex.py --action report -v
```

Outputs

- report: prints a single line with counts and success ratio.
	Example: `Total: 62 | Successful: 43 | Failed: 0 | Unknown: 19 | Success ratio: 100%`
- payloads: prints `Average payloads per launch:1.67` (two decimals)
- launchpads: prints counts per launchpad id, sorted descending.

Development & tests

The repository includes `sample_launches_2022.json` which can be used to
run deterministic offline checks. You can also add small unit tests
against the pure functions (`filter_year`, `action_*` helpers).

Contributing / pushing changes

If you want to push changes to a remote repository, make sure your git
remote is configured and you have push permissions. Example commands:

```bash
git add spacex.py README.md sample_launches_2022.json
git commit -m "Add SpaceX CLI implementation, sample data and README"
git push origin main
```

If `git push` fails due to authentication or missing remote, update the
remote settings or push from your local machine where credentials are
available.

Requirements

- Python 3.8+
- requests (already listed in `requirements.txt`)

Install

```bash
python3 -m pip install -r requirements.txt
```

Quick examples

Use the included sample cache (offline test):

```bash
python3 spacex.py --action report --cache sample_launches_2022.json
python3 spacex.py --action payloads --cache sample_launches_2022.json
python3 spacex.py --action launchpads --cache sample_launches_2022.json
```

Fetch live data from the SpaceX API (will save cache to `launches.json` unless `--cache` is provided):

```bash
python3 spacex.py --action report
python3 spacex.py --action payloads -v
python3 spacex.py --action launchpads --refresh --cache .cache/launches.json
```

Notes

- HTTP timeout is 15 seconds; the script will retry once on timeout.
- On non-200 responses the program will print an error and exit with a non-zero code.
- The script filters only launches whose `date_utc` falls in 2022; invalid or missing dates are skipped.
