"""FastAPI REST API & Responsive Enterprise Web UI Server."""

from __future__ import annotations

import asyncio
import csv
import io
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from hn_platform.config import settings
from hn_platform.models import (
    DashboardOverview,
    HealthResponse,
    PipelineRunSummary,
    PipelineTriggerRequest,
)
from hn_platform.pipeline import ETLPipeline

pipeline = ETLPipeline(settings)


async def _auto_scheduler_task() -> None:
    interval_sec = settings.auto_schedule_minutes * 60
    while True:
        await asyncio.sleep(interval_sec)
        await asyncio.to_thread(pipeline.run, "live", settings.default_story_limit)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure warehouse is populated on first boot using Bronze replay if empty
    kpis = pipeline.warehouse.get_kpis()
    if kpis["total_stories"] == 0 and pipeline.lake.list_snapshots():
        pipeline.run(mode="replay")

    scheduler_task: asyncio.Task[None] | None = None
    if settings.auto_schedule_minutes > 0:
        scheduler_task = asyncio.create_task(_auto_scheduler_task())

    try:
        yield
    finally:
        if scheduler_task is not None:
            scheduler_task.cancel()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Enterprise Medallion ETL Pipeline, Data Quality Governance Gate, "
        "and Hybrid Anomaly Detection Platform for Hacker News."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    kpis = pipeline.warehouse.get_kpis()
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        warehouse_ready=settings.warehouse_db_path.exists(),
        total_stories=kpis["total_stories"],
        total_runs=kpis["total_runs"],
        last_run_at=kpis["last_run_at"],
        lake_snapshots=len(pipeline.lake.list_snapshots()),
    )


@app.get("/api/overview", response_model=DashboardOverview, tags=["Analytics"])
def get_overview() -> DashboardOverview:
    return DashboardOverview(
        kpis=pipeline.warehouse.get_kpis(),
        top_domains=pipeline.warehouse.get_top_domains(limit=8),
        hourly_activity=pipeline.warehouse.get_hourly_activity(),
        score_distribution=pipeline.warehouse.get_score_distribution(),
        recent_runs=pipeline.warehouse.get_recent_runs(limit=10),
        latest_quality=pipeline.warehouse.get_latest_quality(),
        anomalies=pipeline.warehouse.get_latest_anomalies(),
    )


@app.get("/api/stories", tags=["Analytics"])
def list_stories(
    search: str = Query(default="", max_length=120),
    category: str = Query(default="ALL"),
    domain: str = Query(default=""),
    sort_by: str = Query(default="score"),
    order: str = Query(default="desc"),
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    items = pipeline.warehouse.get_stories(
        search=search,
        category=category,
        domain=domain,
        sort_by=sort_by,
        order=order,
        limit=limit,
    )
    return {"count": len(items), "items": items}


@app.get("/api/stories/export.csv", tags=["Analytics"])
def export_stories_csv() -> StreamingResponse:
    items = pipeline.warehouse.get_stories(limit=500)
    buf = io.StringIO()
    if items:
        writer = csv.DictWriter(buf, fieldnames=list(items[0].keys()))
        writer.writeheader()
        writer.writerows(items)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=hn_warehouse_export.csv"},
    )


@app.get("/api/lake/snapshots", tags=["Lineage"])
def list_lake_snapshots() -> dict[str, Any]:
    snaps = []
    for path in pipeline.lake.list_snapshots()[:20]:
        stat = path.stat()
        snaps.append(
            {
                "file_name": path.name,
                "size_kb": round(stat.st_size / 1024, 2),
                "modified_at": stat.st_mtime,
            }
        )
    return {"count": len(snaps), "snapshots": snaps}


@app.post("/api/pipeline/run", response_model=PipelineRunSummary, tags=["Orchestration"])
def trigger_pipeline(payload: PipelineTriggerRequest) -> PipelineRunSummary:
    return pipeline.run(mode=payload.mode, limit=payload.limit)


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/health",
    }
