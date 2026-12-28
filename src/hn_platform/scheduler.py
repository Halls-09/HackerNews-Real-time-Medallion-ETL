"""Automated interval scheduler for recurring ETL executions."""

from __future__ import annotations

import logging
import signal
import time
from typing import Literal

from hn_platform.config import Settings, settings as default_settings
from hn_platform.pipeline import ETLPipeline

logger = logging.getLogger("hn_platform.scheduler")


def run_scheduled_loop(
    interval_minutes: int = 60,
    mode: Literal["live", "replay"] = "live",
    limit: int = 40,
    max_runs: int | None = None,
    settings: Settings | None = None,
) -> int:
    """Run the ETL pipeline on a fixed interval until interrupted or max_runs is reached."""
    cfg = settings or default_settings
    pipeline = ETLPipeline(cfg)
    interval_sec = max(interval_minutes * 60, 1)
    stop_requested = False

    def _handle_stop(_signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True
        logger.info("Shutdown signal received; stopping scheduler gracefully.")

    try:
        signal.signal(signal.SIGINT, _handle_stop)
        signal.signal(signal.SIGTERM, _handle_stop)
    except ValueError:
        # Signal handlers can only be registered on the main thread
        pass

    runs_completed = 0
    logger.info(
        "Automated ETL scheduler started (interval=%d min, mode=%s, limit=%d)",
        interval_minutes,
        mode,
        limit,
    )

    while not stop_requested:
        summary = pipeline.run(mode=mode, limit=limit)
        runs_completed += 1
        logger.info(
            "Scheduled run #%d finished: run_id=%s status=%s loaded=%d",
            runs_completed,
            summary.run_id,
            summary.status,
            summary.loaded_count,
        )

        if max_runs is not None and runs_completed >= max_runs:
            break

        slept = 0
        while slept < interval_sec and not stop_requested:
            step = min(5, interval_sec - slept)
            time.sleep(step)
            slept += step

    return runs_completed
