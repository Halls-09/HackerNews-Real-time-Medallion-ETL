"""Pydantic data contracts for ETL stages, data quality, anomalies, and API responses."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class QualityCheckResult(BaseModel):
    check_name: str
    passed: bool
    severity: Literal["CRITICAL", "WARNING", "INFO"] = "CRITICAL"
    metric_value: str
    threshold: str
    details: str


class QualityReport(BaseModel):
    run_id: str
    overall_passed: bool
    quality_score: float = Field(ge=0.0, le=100.0)
    total_checks: int
    passed_checks: int
    checks: list[QualityCheckResult]


class AnomalyRecord(BaseModel):
    story_id: int
    title: str
    by: str
    domain: str
    score: int
    comments: int
    anomaly_score: float
    z_score: float
    reason: str
    severity: Literal["HIGH", "MEDIUM"]


class PipelineRunSummary(BaseModel):
    run_id: str
    mode: Literal["live", "replay"]
    status: Literal["SUCCESS", "DEGRADED", "FAILED"]
    started_at: str
    finished_at: str
    duration_ms: int
    extracted_count: int
    transformed_count: int
    loaded_count: int
    quality_score: float
    anomalies_detected: int
    lake_file: str | None = None
    error_message: str | None = None


class PipelineTriggerRequest(BaseModel):
    mode: Literal["live", "replay"] = "live"
    limit: int = Field(default=30, ge=5, le=100)


class HealthResponse(BaseModel):
    status: str
    version: str
    warehouse_ready: bool
    total_stories: int
    total_runs: int
    last_run_at: str | None = None
    lake_snapshots: int


class DashboardOverview(BaseModel):
    kpis: dict[str, Any]
    top_domains: list[dict[str, Any]]
    hourly_activity: list[dict[str, Any]]
    score_distribution: list[dict[str, Any]]
    recent_runs: list[dict[str, Any]]
    latest_quality: dict[str, Any] | None
    anomalies: list[dict[str, Any]]
