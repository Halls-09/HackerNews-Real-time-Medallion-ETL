"""CLI entrypoint to run the HN DataPulse Automated ETL Scheduler."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hn_platform.scheduler import run_scheduled_loop


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run HN DataPulse ETL Pipeline on an automated recurring schedule"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Minutes between automated ETL runs (default: 60)",
    )
    parser.add_argument(
        "--mode",
        choices=["live", "replay"],
        default="live",
        help="ETL execution mode (default: live)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=40,
        help="Number of top stories per run (default: 40)",
    )
    parser.add_argument(
        "--max-runs",
        type=int,
        default=None,
        help="Optional maximum number of runs before exiting (useful for testing/cron)",
    )
    args = parser.parse_args()

    run_scheduled_loop(
        interval_minutes=args.interval,
        mode=args.mode,
        limit=args.limit,
        max_runs=args.max_runs,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
