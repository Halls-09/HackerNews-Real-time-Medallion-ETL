"""Automated unit and integration tests for HN DataPulse."""

from __future__ import annotations

import logging
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hn_platform.anomaly import detect_anomalies
from hn_platform.config import Settings
from hn_platform.lake import DataLake
from hn_platform.pipeline import ETLPipeline
from hn_platform.quality import run_quality_checks
from hn_platform.transform import transform_stories

SAMPLE_RECORDS = [
    {"id": 1, "title": "PostgreSQL 19 native incremental views", "by": "alice", "score": 950, "descendants": 420, "time": 1788221000, "url": "https://www.postgresql.org/news"},
    {"id": 1, "title": "PostgreSQL 19 native incremental views", "by": "alice", "score": 900, "descendants": 400, "time": 1788221000, "url": "https://www.postgresql.org/news"},
    {"id": 2, "title": "Show HN: Local SQLite warehouse", "by": "bob", "score": 120, "descendants": 30, "time": 1788224600, "url": "https://github.com/example/repo"},
    {"id": 3, "title": "Ask HN: Best data lineage tools?", "by": "carol", "score": 85, "descendants": 95, "time": 1788228200},
    {"id": 4, "title": "FastAPI observability patterns", "by": "dave", "score": 110, "descendants": 24, "time": 1788231800, "url": "https://fastapi.tiangolo.com/"},
    {"id": 5, "title": "Pandas 3.0 deep dive", "by": "eve", "score": 95, "descendants": 18, "time": 1788235400, "url": "https://pandas.pydata.org/"},
    {"id": 6, "title": "SQLite WAL internals", "by": "frank", "score": 105, "descendants": 22, "time": 1788239000, "url": "https://sqlite.org/wal.html"},
    {"id": 7, "title": "   ", "by": "bad_row", "score": -10, "descendants": -5, "time": None},
]


class TestHNPlatform(unittest.TestCase):
    def test_transform_cleans_deduplicates_and_enriches(self) -> None:
        df = transform_stories(SAMPLE_RECORDS, run_id="testrun1")
        # Duplicate id=1 removed, blank-title id=7 removed -> 6 rows
        self.assertEqual(len(df), 6)
        self.assertEqual(df.loc[df["id"] == 1, "score"].iloc[0], 950)
        self.assertEqual(df.loc[df["id"] == 1, "domain"].iloc[0], "postgresql.org")
        self.assertEqual(df.loc[df["id"] == 2, "story_category"].iloc[0], "Show HN")
        self.assertEqual(df.loc[df["id"] == 3, "story_category"].iloc[0], "Ask HN")
        self.assertEqual(df.loc[df["id"] == 3, "domain"].iloc[0], "news.ycombinator.com")

    def test_quality_gate_and_anomaly_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Settings(data_dir=Path(tmp))
            df = transform_stories(SAMPLE_RECORDS, run_id="testrun2")
            report = run_quality_checks(df, run_id="testrun2", settings=cfg)
            self.assertTrue(report.overall_passed)
            self.assertEqual(report.quality_score, 100.0)

            anomalies = detect_anomalies(df, cfg)
            flagged_ids = {a.story_id for a in anomalies}
            # Viral story id=1 (score=950 vs ~100) must be flagged
            self.assertIn(1, flagged_ids)

    def test_end_to_end_replay_pipeline_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Settings(data_dir=Path(tmp))
            lake = DataLake(cfg.lake_dir)
            lake.write_snapshot(SAMPLE_RECORDS, run_id="seed01", source="unit-test")

            pipe = ETLPipeline(cfg)
            run1 = pipe.run(mode="replay")
            run2 = pipe.run(mode="replay")

            self.assertEqual(run1.status, "SUCCESS")
            self.assertEqual(run2.status, "SUCCESS")
            kpis = pipe.warehouse.get_kpis()
            # Idempotent UPSERT ensures 6 unique stories even after 2 runs
            self.assertEqual(kpis["total_stories"], 6)
            self.assertEqual(kpis["total_runs"], 2)

            logger = logging.getLogger("hn_platform")
            for h in list(logger.handlers):
                h.close()
                logger.removeHandler(h)


if __name__ == "__main__":
    unittest.main()
