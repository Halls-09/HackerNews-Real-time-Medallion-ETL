"""Gold Layer: SQLite Data Warehouse with idempotent UPSERT, audit trail, and SQL analytics."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

from hn_platform.models import AnomalyRecord, PipelineRunSummary, QualityReport


class DataWarehouse:
    """Manages Gold tables, idempotent loads, run history, and analytical SQL queries."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS stories (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    by TEXT NOT NULL,
                    score INTEGER NOT NULL DEFAULT 0,
                    comments INTEGER NOT NULL DEFAULT 0,
                    published_at TEXT NOT NULL,
                    published_hour INTEGER NOT NULL DEFAULT 0,
                    url TEXT NOT NULL DEFAULT '',
                    domain TEXT NOT NULL,
                    story_category TEXT NOT NULL,
                    engagement_ratio REAL NOT NULL DEFAULT 0.0,
                    first_seen_at TEXT NOT NULL,
                    last_updated_at TEXT NOT NULL,
                    last_run_id TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_stories_score ON stories(score DESC);
                CREATE INDEX IF NOT EXISTS idx_stories_domain ON stories(domain);
                CREATE INDEX IF NOT EXISTS idx_stories_category ON stories(story_category);

                CREATE TABLE IF NOT EXISTS pipeline_runs (
                    run_id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    extracted_count INTEGER NOT NULL,
                    transformed_count INTEGER NOT NULL,
                    loaded_count INTEGER NOT NULL,
                    quality_score REAL NOT NULL,
                    anomalies_detected INTEGER NOT NULL,
                    lake_file TEXT,
                    error_message TEXT
                );

                CREATE TABLE IF NOT EXISTS quality_reports (
                    run_id TEXT PRIMARY KEY,
                    overall_passed INTEGER NOT NULL,
                    quality_score REAL NOT NULL,
                    total_checks INTEGER NOT NULL,
                    passed_checks INTEGER NOT NULL,
                    checks_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS anomaly_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    story_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    by TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    comments INTEGER NOT NULL,
                    anomaly_score REAL NOT NULL,
                    z_score REAL NOT NULL,
                    reason TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    detected_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_anomalies_run ON anomaly_alerts(run_id);
                """
            )

    def upsert_stories(self, df: pd.DataFrame) -> int:
        """Idempotently insert or update stories in the Gold warehouse."""
        if df.empty:
            return 0

        sql = """
        INSERT INTO stories (
            id, title, by, score, comments, published_at, published_hour,
            url, domain, story_category, engagement_ratio,
            first_seen_at, last_updated_at, last_run_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title = excluded.title,
            by = excluded.by,
            score = excluded.score,
            comments = excluded.comments,
            published_at = excluded.published_at,
            published_hour = excluded.published_hour,
            url = excluded.url,
            domain = excluded.domain,
            story_category = excluded.story_category,
            engagement_ratio = excluded.engagement_ratio,
            last_updated_at = excluded.last_updated_at,
            last_run_id = excluded.last_run_id
        """
        rows = [
            (
                int(r.id),
                str(r.title),
                str(r.by),
                int(r.score),
                int(r.comments),
                str(r.published_at),
                int(r.published_hour),
                str(r.url),
                str(r.domain),
                str(r.story_category),
                float(r.engagement_ratio),
                str(r.ingested_at),
                str(r.ingested_at),
                str(r.run_id),
            )
            for r in df.itertuples(index=False)
        ]

        with self._connect() as conn:
            conn.executemany(sql, rows)
        return len(rows)

    def save_run_summary(self, summary: PipelineRunSummary) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO pipeline_runs (
                    run_id, mode, status, started_at, finished_at, duration_ms,
                    extracted_count, transformed_count, loaded_count,
                    quality_score, anomalies_detected, lake_file, error_message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    summary.run_id,
                    summary.mode,
                    summary.status,
                    summary.started_at,
                    summary.finished_at,
                    summary.duration_ms,
                    summary.extracted_count,
                    summary.transformed_count,
                    summary.loaded_count,
                    summary.quality_score,
                    summary.anomalies_detected,
                    summary.lake_file,
                    summary.error_message,
                ),
            )

    def save_quality_report(self, report: QualityReport, created_at: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO quality_reports (
                    run_id, overall_passed, quality_score, total_checks,
                    passed_checks, checks_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.run_id,
                    1 if report.overall_passed else 0,
                    report.quality_score,
                    report.total_checks,
                    report.passed_checks,
                    json.dumps([c.model_dump() for c in report.checks], ensure_ascii=False),
                    created_at,
                ),
            )

    def save_anomalies(
        self, run_id: str, anomalies: list[AnomalyRecord], detected_at: str
    ) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM anomaly_alerts WHERE run_id = ?", (run_id,))
            conn.executemany(
                """
                INSERT INTO anomaly_alerts (
                    run_id, story_id, title, by, domain, score, comments,
                    anomaly_score, z_score, reason, severity, detected_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        run_id,
                        a.story_id,
                        a.title,
                        a.by,
                        a.domain,
                        a.score,
                        a.comments,
                        a.anomaly_score,
                        a.z_score,
                        a.reason,
                        a.severity,
                        detected_at,
                    )
                    for a in anomalies
                ],
            )

    def get_kpis(self) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_stories,
                    COALESCE(ROUND(AVG(score), 1), 0) AS avg_score,
                    COALESCE(MAX(score), 0) AS max_score,
                    COALESCE(SUM(comments), 0) AS total_comments,
                    COUNT(DISTINCT domain) AS unique_domains,
                    COUNT(DISTINCT by) AS unique_authors
                FROM stories
                """
            ).fetchone()
            last_run = conn.execute(
                "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
            total_runs = conn.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0]
            latest_anomalies = 0
            if last_run:
                latest_anomalies = conn.execute(
                    "SELECT COUNT(*) FROM anomaly_alerts WHERE run_id = ?",
                    (last_run["run_id"],),
                ).fetchone()[0]

        return {
            "total_stories": row["total_stories"],
            "avg_score": row["avg_score"],
            "max_score": row["max_score"],
            "total_comments": row["total_comments"],
            "unique_domains": row["unique_domains"],
            "unique_authors": row["unique_authors"],
            "total_runs": total_runs,
            "latest_quality_score": last_run["quality_score"] if last_run else 0.0,
            "latest_anomalies": latest_anomalies,
            "last_run_status": last_run["status"] if last_run else "IDLE",
            "last_run_at": last_run["finished_at"] if last_run else None,
        }

    def get_top_domains(self, limit: int = 8) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    domain,
                    COUNT(*) AS story_count,
                    ROUND(AVG(score), 1) AS avg_score,
                    SUM(comments) AS total_comments
                FROM stories
                GROUP BY domain
                ORDER BY story_count DESC, avg_score DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_hourly_activity(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    published_hour AS hour,
                    COUNT(*) AS story_count,
                    ROUND(AVG(score), 1) AS avg_score
                FROM stories
                GROUP BY published_hour
                ORDER BY published_hour ASC
                """
            ).fetchall()
        by_hour = {int(r["hour"]): dict(r) for r in rows}
        return [
            by_hour.get(h, {"hour": h, "story_count": 0, "avg_score": 0.0})
            for h in range(24)
        ]

    def get_score_distribution(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    CASE
                        WHEN score < 50 THEN '0–49'
                        WHEN score < 150 THEN '50–149'
                        WHEN score < 300 THEN '150–299'
                        WHEN score < 600 THEN '300–599'
                        ELSE '600+'
                    END AS bucket,
                    COUNT(*) AS count
                FROM stories
                GROUP BY bucket
                """
            ).fetchall()
        counts = {r["bucket"]: r["count"] for r in rows}
        buckets = ["0–49", "50–149", "150–299", "300–599", "600+"]
        return [{"bucket": b, "count": counts.get(b, 0)} for b in buckets]

    def get_stories(
        self,
        search: str = "",
        category: str = "",
        domain: str = "",
        sort_by: str = "score",
        order: str = "desc",
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        allowed_sorts = {
            "score": "score",
            "comments": "comments",
            "published_at": "published_at",
            "engagement_ratio": "engagement_ratio",
        }
        sort_col = allowed_sorts.get(sort_by, "score")
        sort_dir = "ASC" if order.lower() == "asc" else "DESC"

        clauses = []
        params: list[Any] = []
        if search.strip():
            clauses.append("(LOWER(title) LIKE ? OR LOWER(by) LIKE ? OR LOWER(domain) LIKE ?)")
            term = f"%{search.strip().lower()}%"
            params.extend([term, term, term])
        if category.strip() and category != "ALL":
            clauses.append("story_category = ?")
            params.append(category.strip())
        if domain.strip():
            clauses.append("domain = ?")
            params.append(domain.strip())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT * FROM stories
            {where_sql}
            ORDER BY {sort_col} {sort_dir}
            LIMIT ?
        """
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_recent_runs(self, limit: int = 15) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_latest_quality(self) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM quality_reports ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        return {
            "run_id": row["run_id"],
            "overall_passed": bool(row["overall_passed"]),
            "quality_score": row["quality_score"],
            "total_checks": row["total_checks"],
            "passed_checks": row["passed_checks"],
            "checks": json.loads(row["checks_json"]),
            "created_at": row["created_at"],
        }

    def get_latest_anomalies(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            last_run = conn.execute(
                "SELECT run_id FROM pipeline_runs WHERE status != 'FAILED' ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
            if not last_run:
                return []
            rows = conn.execute(
                """
                SELECT * FROM anomaly_alerts
                WHERE run_id = ?
                ORDER BY CASE severity WHEN 'HIGH' THEN 0 ELSE 1 END, ABS(z_score) DESC
                """,
                (last_run["run_id"],),
            ).fetchall()
        return [dict(r) for r in rows]
