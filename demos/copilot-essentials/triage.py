#!/usr/bin/env python3
"""
Quick log triage utility
────────────────────────
  • Accepts   *.log  or  *.log.gz
  • Filters   last N minutes (sliding window)
  • Tallies   (status‑code, endpoint) pairs
  • Optional  --status 499,321 for focused searching

  A noisy incident page reveals a spike in 321 or 499 errors, but the observability stack is lagging. You need a quick, local log sweep to spot patterns and counts.
"""

from pathlib import Path
from datetime import datetime, timedelta, timezone
import argparse
import csv
import gzip
import re
import sys
from collections import Counter
from typing import Iterable, Tuple

# ---------------------------------------------------------------------------
# ✨ Function placeholders – let Copilot write the bodies ✨
# ---------------------------------------------------------------------------

def read_lines(file_path: Path) -> Iterable[str]:
    """Open plain or gzipped log file and yield each line (stripped)."""
    try:
        if str(file_path).endswith('.gz'):
            with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                for line in f:
                    yield line.strip()
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    yield line.strip()
    except FileNotFoundError:
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print(f"Error: Permission denied reading: {file_path}", file=sys.stderr)
        sys.exit(1)
    except UnicodeDecodeError as e:
        print(f"Error: Failed to decode file (ensure UTF-8 encoding): {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Failed to read file: {e}", file=sys.stderr)
        sys.exit(1)


def parse_line(line: str) -> Tuple[datetime, int, str] | None:
    """Return (timestamp_utc, status_code_int, url_path) or None if malformed."""
    log_pattern = re.compile(
        r'^\S+ \S+ \S+ \[(?P<timestamp>[^\]]+)\] "\S+ (?P<path>\S+) \S+" (?P<status>\d{3}) \d+'
    )
    match = log_pattern.match(line)
    if not match:
        return None

    timestamp_str = match.group('timestamp')
    path = match.group('path')
    status_str = match.group('status')

    try:
        timestamp = datetime.strptime(timestamp_str, '%d/%b/%Y:%H:%M:%S %z')
        timestamp_utc = timestamp.astimezone(timezone.utc)
        status_code = int(status_str)
        return (timestamp_utc, status_code, path)
    except (ValueError, OverflowError):
        return None

def triage(
    lines: Iterable[str],
    minutes: int,
    wanted_status: set[int] | None
) -> Counter[Tuple[int, str]]:
    """Aggregate counts for lines within the window and matching status filter."""
    cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    counter: Counter[Tuple[int, str]] = Counter()

    for line in lines:
        parsed = parse_line(line)
        if parsed is None:
            continue

        timestamp_utc, status_code, path = parsed

        if timestamp_utc >= cutoff_time:
            if wanted_status is None or status_code in wanted_status:
                counter[(status_code, path)] += 1

    return counter


def render(counter: Counter[Tuple[int, str]], top: int) -> None:
    """Pretty‑print a Markdown‑style table of the top offenders."""
    print("| Rank | Status | Path | Hits |")
    print("|------|--------|------|------|")
    for rank, ((status_code, path), hits) in enumerate(counter.most_common(top), start=1):
        print(f"| {rank} | {status_code} | {path} | {hits} |")


def render_csv(counter: Counter[Tuple[int, str]], top: int) -> None:
    """Export the top offenders as CSV to stdout."""
    writer = csv.writer(sys.stdout)
    writer.writerow(["Rank", "Status", "Path", "Hits"])
    for rank, ((status_code, path), hits) in enumerate(counter.most_common(top), start=1):
        writer.writerow([rank, status_code, path, hits])


def main() -> None:
    """Wire everything together with argparse CLI options."""
    parser = argparse.ArgumentParser(description="Quick log triage utility")
    parser.add_argument("file", type=Path, help="Path to the log file (.log or .log.gz)")
    parser.add_argument(
        "--minutes",
        type=int,
        default=15,
        help="Time window in minutes to look back from now (default: 15)"
    )
    parser.add_argument(
        "--status",
        type=str,
        help="Comma-separated list of status codes to filter (e.g., 499,321)"
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of top (status, path) pairs to display (default: 10)"
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["table", "csv"],
        default="table",
        help="Output format: table (Markdown) or csv (default: table)"
    )

    args = parser.parse_args()

    wanted_status = None
    if args.status:
        try:
            wanted_status = {int(code.strip()) for code in args.status.split(",")}
        except ValueError:
            print("Error: Status codes must be integers.", file=sys.stderr)
            sys.exit(1)

    lines = read_lines(args.file)
    counter = triage(lines, args.minutes, wanted_status)

    if not counter:
        print("No matching log entries found.", file=sys.stderr)
        sys.exit(1)

    if args.format == "csv":
        render_csv(counter, args.top)
    else:
        render(counter, args.top)


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------------
# 📝 Copilot prompts – copy these into each empty function or keep them here
# ---------------------------------------------------------------------------
# read_lines prompt:
#   "Implement read_lines(file_path) so it transparently handles .log or .log.gz,
#    opens in text mode (UTF‑8), and yields one stripped line at a time."

# parse_line prompt:
#   "Use a compiled regex for common/combined log format; pull timestamp,
#    status, and path. Convert the timestamp '[15/Jul/2025:14:23:41 +0000]'
#    to a timezone‑aware UTC datetime. Return None if the line doesn't match."

# triage prompt:
#   "Stream through lines, parse each; skip malformed. Keep only entries whose
#    timestamp is within <minutes> of datetime.utcnow() and, if wanted_status
#    is provided, whose status is in that set. Use a Counter keyed by
#    (status_code, path)."

# render prompt:
#   "Print the top <top> (status, path) pairs from the Counter in descending
#    order of hits, formatted as a Markdown table: Rank | Status | Path | Hits."

# main prompt:
#   "Add argparse arguments:
#       --file (positional, required)
#       --minutes (int, default 15)
#       --status  (comma‑separated list of ints, optional)
#       --top     (int, default 10)
#    Parse args, build wanted_status set, call triage(), then render().
#    Exit with status‑code 1 if no matches were found."
