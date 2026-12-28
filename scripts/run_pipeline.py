"""CLI entrypoint to run the HN DataPulse ETL Pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hn_platform.pipeline import ETLPipeline


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the HN DataPulse Enterprise ETL Pipeline"
    )
    parser.add_argument(
        "--mode",
        choices=["live", "replay"],
        default="live",
        help="live: fetch from Hacker News API (falls back to Bronze lake if offline); replay: reprocess latest Bronze snapshot",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=40,
        help="Number of top stories to extract in live mode (default: 40)",
    )
    args = parser.parse_args()

    pipeline = ETLPipeline()
    summary = pipeline.run(mode=args.mode, limit=args.limit)
    print(json.dumps(summary.model_dump(), indent=2, ensure_ascii=False))
    return 0 if summary.status != "FAILED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
