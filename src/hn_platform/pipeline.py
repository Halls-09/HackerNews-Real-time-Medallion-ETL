"""End-to-End Medallion ETL Pipeline Orchestrator."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Literal

from hn_platform.anomaly import detect_anomalies
from hn_platform.config import Settings, settings as default_settings
from hn_platform.extract import HackerNewsExtractor
from hn_platform.lake import DataLake
from hn_platform.logging_config import configure_logging
from hn_platform.models import PipelineRunSummary
from hn_platform.quality import run_quality_checks
from hn_platform.transform import transform_stories
from hn_platform.warehouse import DataWarehouse


class ETLPipeline:
    """Orchestrates Bronze -> Silver -> Quality Gate -> Anomaly Detection -> Gold Warehouse."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or default_settings
        self.settings.ensure_directories()
        self.logger = configure_logging(self.settings.logs_dir)
        self.extractor = HackerNewsExtractor(self.settings)
        self.lake = DataLake(self.settings.lake_dir)
        self.warehouse = DataWarehouse(self.settings.warehouse_db_path)

    def run(
        self,
        mode: Literal["live", "replay"] = "live",
        limit: int | None = None,
    ) -> PipelineRunSummary:
        run_id = uuid.uuid4().hex[:12]
        started_dt = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        lake_file: str | None = None
        extracted_count = 0
        transformed_count = 0
        loaded_count = 0
        quality_score = 0.0
        anomalies_count = 0

        self.logger.info("Starting ETL run %s (mode=%s)", run_id, mode)

        try:
            # 1. EXTRACT + BRONZE LAKE
            if mode == "live":
                try:
                    raw_records = self.extractor.extract(limit=limit)
                    snap = self.lake.write_snapshot(
                        raw_records, run_id=run_id, source=self.settings.hn_api_base
                    )
                    lake_file = snap["file_name"]
                except Exception as live_err:
                    self.logger.warning(
                        "Live API unavailable (%s); falling back to latest Bronze snapshot",
                        live_err,
                    )
                    raw_records, lake_file = self.lake.read_latest_snapshot()
                    mode = "replay"
            else:
                raw_records, lake_file = self.lake.read_latest_snapshot()

            extracted_count = len(raw_records)

            # 2. TRANSFORM (SILVER)
            silver_df = transform_stories(raw_records, run_id=run_id)
            transformed_count = len(silver_df)

            # 3. DATA QUALITY GATE
            quality_report = run_quality_checks(silver_df, run_id=run_id, settings=self.settings)
            quality_score = quality_report.quality_score
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.warehouse.save_quality_report(quality_report, created_at=now_iso)

            if not quality_report.overall_passed:
                raise ValueError(
                    f"Data Quality Gate blocked Gold load (score={quality_score}%)"
                )

            # 4. ANOMALY DETECTION
            anomalies = detect_anomalies(silver_df, self.settings)
            anomalies_count = len(anomalies)
            self.warehouse.save_anomalies(run_id, anomalies, detected_at=now_iso)

            # 5. LOAD (GOLD WAREHOUSE - Idempotent UPSERT)
            loaded_count = self.warehouse.upsert_stories(silver_df)

            finished_dt = datetime.now(timezone.utc)
            duration_ms = int((time.perf_counter() - t0) * 1000)
            status: Literal["SUCCESS", "DEGRADED", "FAILED"] = (
                "SUCCESS" if quality_score == 100.0 else "DEGRADED"
            )

            summary = PipelineRunSummary(
                run_id=run_id,
                mode=mode,
                status=status,
                started_at=started_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                finished_at=finished_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                duration_ms=duration_ms,
                extracted_count=extracted_count,
                transformed_count=transformed_count,
                loaded_count=loaded_count,
                quality_score=quality_score,
                anomalies_detected=anomalies_count,
                lake_file=lake_file,
            )
            self.warehouse.save_run_summary(summary)
            self.logger.info(
                "Completed ETL run %s | status=%s | loaded=%d | quality=%.1f%% | anomalies=%d | %dms",
                run_id,
                status,
                loaded_count,
                quality_score,
                anomalies_count,
                duration_ms,
            )
            return summary

        except Exception as exc:
            finished_dt = datetime.now(timezone.utc)
            duration_ms = int((time.perf_counter() - t0) * 1000)
            summary = PipelineRunSummary(
                run_id=run_id,
                mode=mode,
                status="FAILED",
                started_at=started_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                finished_at=finished_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                duration_ms=duration_ms,
                extracted_count=extracted_count,
                transformed_count=transformed_count,
                loaded_count=loaded_count,
                quality_score=quality_score,
                anomalies_detected=anomalies_count,
                lake_file=lake_file,
                error_message=str(exc),
            )
            self.warehouse.save_run_summary(summary)
            self.logger.error("ETL run %s failed: %s", run_id, exc)
            return summary
