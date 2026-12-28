"""Centralized environment-driven configuration for the HN Data Platform."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables with safe defaults."""

    app_name: str = "HN DataPulse — Enterprise ETL & Observability Platform"
    app_version: str = "1.0.0"
    environment: str = field(default_factory=lambda: os.getenv("HN_ENV", "production"))

    # Data source
    hn_api_base: str = field(
        default_factory=lambda: os.getenv(
            "HN_API_BASE", "https://hacker-news.firebaseio.com/v0"
        )
    )
    default_story_limit: int = field(
        default_factory=lambda: int(os.getenv("HN_STORY_LIMIT", "50"))
    )
    request_timeout_sec: float = field(
        default_factory=lambda: float(os.getenv("HN_REQUEST_TIMEOUT", "10"))
    )
    max_retries: int = field(
        default_factory=lambda: int(os.getenv("HN_MAX_RETRIES", "3"))
    )
    max_workers: int = field(
        default_factory=lambda: int(os.getenv("HN_MAX_WORKERS", "8"))
    )
    auto_schedule_minutes: int = field(
        default_factory=lambda: int(os.getenv("HN_AUTO_SCHEDULE_MINUTES", "60"))
    )

    # Storage layers (Medallion Architecture)
    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("HN_DATA_DIR", str(PROJECT_ROOT / "data")))
    )

    # Data quality thresholds
    min_records_expected: int = field(
        default_factory=lambda: int(os.getenv("HN_MIN_RECORDS", "5"))
    )
    max_null_ratio_title: float = 0.0
    max_null_ratio_url: float = 0.45

    # Anomaly detection
    zscore_threshold: float = 2.0
    contamination: float = 0.12

    @property
    def lake_dir(self) -> Path:
        return self.data_dir / "lake"

    @property
    def warehouse_dir(self) -> Path:
        return self.data_dir / "warehouse"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def warehouse_db_path(self) -> Path:
        return self.warehouse_dir / "hn_warehouse.db"

    def ensure_directories(self) -> None:
        self.lake_dir.mkdir(parents=True, exist_ok=True)
        self.warehouse_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
