#!/usr/bin/env python3
"""SpaceX Launches CLI

A small CLI that fetches SpaceX launches, caches them, filters for 2022,
and prints reports: report, payloads, launchpads.

Usage examples:
  python spacex.py --action report
  python spacex.py --action payloads -v
  python spacex.py --action launchpads --refresh --cache .cache/launches.json
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections import Counter
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

import requests

API_URL = "https://api.spacexdata.com/v4/launches"
DEFAULT_CACHE = "launches.json"
HTTP_TIMEOUT = 15  # seconds
RETRY_ON_TIMEOUT = 1  # retry once on timeout


def setup_logging(verbose: bool) -> None:
    """Configure the logging level.

    If verbose is True, set DEBUG; otherwise INFO.
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")


def fetch_from_api(timeout: int = HTTP_TIMEOUT) -> List[Dict[str, Any]]:
    """Fetch launches from the SpaceX API with one retry on timeout.

    Raises SystemExit with non-zero code on unrecoverable errors.
    Returns a list of launch dictionaries on success.
    """
    attempts = 0
    while True:
        attempts += 1
        try:
            logging.debug("Requesting SpaceX launches (attempt %s)", attempts)
            resp = requests.get(API_URL, timeout=timeout)
        except requests.Timeout:
            logging.warning("Request timed out (attempt %s/%s)", attempts, RETRY_ON_TIMEOUT + 1)
            if attempts <= RETRY_ON_TIMEOUT:
                # retry
                continue
            else:
                logging.error("Request timed out after %s attempts", attempts)
                raise SystemExit(2)
        except requests.RequestException as e:
            logging.error("Request error: %s", e)
            raise SystemExit(2)

        logging.debug("Received HTTP %s", resp.status_code)
        if resp.status_code != 200:
            logging.error("API returned non-200 status: %s\nResponse body: %s", resp.status_code, resp.text)
            raise SystemExit(2)

        try:
            data = resp.json()
        except ValueError as e:
            logging.error("Failed to decode JSON: %s", e)
            raise SystemExit(2)

        if not isinstance(data, list):
            logging.error("Unexpected JSON shape: expected a list of launches")
            raise SystemExit(2)

        return data


def load_cache(path: str) -> Optional[List[Dict[str, Any]]]:
    """Load cached JSON from `path`.

    Returns None if the cache doesn't exist or can't be parsed.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            logging.debug("Loading cache from %s", path)
            return json.load(f)
    except FileNotFoundError:
        logging.debug("Cache file not found: %s", path)
        return None
    except (OSError, ValueError) as e:
        logging.warning("Failed to read/parse cache %s: %s", path, e)
        return None


def save_cache(path: str, data: Iterable[Dict[str, Any]]) -> None:
    """Save raw JSON to `path` atomically (write tmp + replace).

    Non-fatal: if writing fails, we log a warning but continue.
    """
    try:
        tmp = f"{path}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(list(data), f)
        os.replace(tmp, path)
        logging.debug("Saved cache to %s", path)
    except OSError as e:
        logging.warning("Failed to save cache %s: %s", path, e)


def get_launches(cache: str, refresh: bool) -> List[Dict[str, Any]]:
    """Get launches from cache or API depending on `refresh`.

    Returns the raw list of launch dicts.
    """
    if not refresh:
        cached = load_cache(cache)
        if cached is not None:
            logging.info("Using cached launches from %s", cache)
            return cached

    logging.info("Fetching launches from API...")
    data = fetch_from_api()
    save_cache(cache, data)
    return data


def parse_date_utc(s: Optional[str]) -> Optional[datetime]:
    """Parse a SpaceX `date_utc` string into a datetime, or return None.

    The API uses ISO 8601 dates often ending with 'Z' (UTC). We normalize
    the 'Z' to '+00:00' for fromisoformat to handle timezones.
    """
    if not s or not isinstance(s, str):
        return None
    try:
        s2 = s.replace("Z", "+00:00")
        return datetime.fromisoformat(s2)
    except Exception:
        try:
            # Fallback: try parsing without fractional seconds
            return datetime.fromisoformat(s.split(".")[0])
        except Exception:
            logging.debug("Failed to parse date: %s", s)
            return None


def filter_year(launches: Iterable[Dict[str, Any]], year: int = 2022) -> List[Dict[str, Any]]:
    """Return only launches whose date_utc falls within `year`.

    Skips entries with missing or invalid dates.
    """
    out: List[Dict[str, Any]] = []
    for l in launches:
        date_s = l.get("date_utc")
        dt = parse_date_utc(date_s)
        if dt is None:
            continue
        if dt.year == year:
            out.append(l)
    logging.info("Filtered launches for year %s: %s results", year, len(out))
    return out


def action_report(launches: List[Dict[str, Any]]) -> None:
    """Print report: total, successful, failed, success ratio.

    Success ratio denominator excludes launches where success is None.
    """
    # New semantics per user: show Total = all filtered launches (includes None),
    # counts for Successful (True), Failed (False), Unknown (None), and
    # Success ratio computed over Successful + Failed only.
    total_all = len(launches)
    successful = 0
    failed = 0
    unknown = 0
    for l in launches:
        s = l.get("success")
        if s is True:
            successful += 1
        elif s is False:
            failed += 1
        else:
            unknown += 1

    denom = successful + failed  # exclude None
    if denom > 0:
        ratio = int(round(successful / denom * 100))
    else:
        ratio = 0

    print(f"Total: {total_all} | Successful: {successful} | Failed: {failed} | Unknown: {unknown} | Success ratio: {ratio}%")


def action_payloads(launches: List[Dict[str, Any]]) -> None:
    """Print average payload count per launch (missing treated as 0)."""
    counts: List[int] = []
    for l in launches:
        p = l.get("payloads")
        if isinstance(p, list):
            counts.append(len(p))
        else:
            counts.append(0)

    avg = (sum(counts) / len(counts)) if counts else 0.0
    print(f"Average payloads per launch:{avg:.2f}")


def action_launchpads(launches: List[Dict[str, Any]]) -> None:
    """Count launches per launchpad ID; use 'unknown' if missing."""
    ctr: Counter = Counter()
    for l in launches:
        lp = l.get("launchpad") or "unknown"
        if not lp:
            lp = "unknown"
        ctr[lp] += 1

    for lp, cnt in sorted(ctr.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"{lp} — {cnt}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SpaceX Launches CLI")
    p.add_argument("--action", required=True, choices=["report", "payloads", "launchpads"], help="Action to perform")
    p.add_argument("--verbose", "-v", action="store_true", help="Increase logging verbosity")
    p.add_argument("--refresh", action="store_true", help="Ignore cache and refetch from API")
    p.add_argument("--cache", default=DEFAULT_CACHE, help="Path to cache file (default: launches.json)")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(bool(args.verbose))

    raw = get_launches(cache=args.cache, refresh=bool(args.refresh))
    launches_2022 = filter_year(raw, 2022)

    action = args.action
    if action == "report":
        action_report(launches_2022)
    elif action == "payloads":
        action_payloads(launches_2022)
    elif action == "launchpads":
        action_launchpads(launches_2022)
    else:
        logging.error("Unknown action: %s", action)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
