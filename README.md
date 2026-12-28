# HN DataPulse — Automated Medallion ETL & Data Observability Platform

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Next.js-15%20App%20Router-000000?logo=nextdotjs&logoColor=white" alt="Next.js 15" />
  <img src="https://img.shields.io/badge/Tailwind%20CSS-v4-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind CSS v4" />
  <img src="https://img.shields.io/badge/Charts-shadcn%2Fui%20%2B%20Recharts-18181B" alt="shadcn/ui Charts" />
  <img src="https://img.shields.io/badge/ML-Isolation%20Forest-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn" />
  <img src="https://img.shields.io/badge/Warehouse-SQLite%20WAL-003B57?logo=sqlite&logoColor=white" alt="SQLite WAL" />
  <img src="https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white" alt="GitHub Actions" />
</p>

**HN DataPulse** is an end-to-end **Automated Data Engineering & Observability Platform** built on a **Medallion Architecture (Bronze → Silver → Gold)**. It continuously ingests top stories from the **Hacker News REST API**, stores immutable raw snapshots with **SHA-256 lineage**, enforces an automated **Data Quality Governance Gate**, detects statistical and machine-learning **anomalies** (`Z-Score + Isolation Forest`), loads idempotently into a **SQLite Data Warehouse**, and presents live telemetry through an **Apple-inspired Next.js + Tailwind CSS + shadcn/ui** web dashboard.

---

## Table of Contents

- [Architecture](#architecture)
- [End-to-End Execution Flow](#end-to-end-execution-flow)
- [Core Engineering Highlights](#core-engineering-highlights)
- [Automation & Scheduling](#automation--scheduling)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [REST API Reference](#rest-api-reference)
- [Data Quality & Anomaly Detection Rules](#data-quality--anomaly-detection-rules)
- [Testing & CI/CD](#testing--cicd)
- [Author](#author)

---

## Architecture

```mermaid
flowchart LR
    SCHED["Automation Layer\nBackground Scheduler / Cron\nGitHub Actions / On-Demand UI"] --> EXT
    API["Hacker News REST API"] --> EXT["Concurrent Extractor\nThreadPool + Retry + Backoff"]
    EXT --> BRONZE["Bronze Layer\nImmutable JSON Data Lake\n+ SHA-256 Checksum Lineage"]
    BRONZE --> SILVER["Silver Layer\nPandas Cleansing, Dedup,\nUTC & Domain Enrichment"]
    SILVER --> DQ["Data Quality Gate\n6 Governance Assertions"]
    DQ -->|Pass| ANOM["Anomaly Detection\nZ-Score + Isolation Forest"]
    DQ -->|Block| AUDIT["Audit Trail\npipeline_runs + JSONL Logs"]
    ANOM --> GOLD["Gold Layer\nSQLite Data Warehouse\nIdempotent UPSERT + WAL"]
    GOLD --> FASTAPI["FastAPI Backend\nREST API + OpenAPI /docs"]
    FASTAPI --> NEXT["Next.js 15 Frontend\nTailwind CSS v4 + shadcn Charts\nEN / TH + Light / Dark"]
```

---

## End-to-End Execution Flow

```mermaid
sequenceDiagram
    autonumber
    participant Trigger as Scheduler / UI / Cron
    participant Pipe as ETLPipeline Orchestrator
    participant HN as Hacker News API
    participant Lake as Bronze Data Lake (JSON)
    participant DQ as Silver Transform & Quality Gate
    participant ML as Anomaly Detector (Z-Score + IF)
    participant WH as Gold Warehouse (SQLite WAL)
    participant UI as Next.js Dashboard

    Trigger->>Pipe: Start run (mode=live | replay, limit=40)
    alt Live Mode
        Pipe->>HN: Fetch top story IDs + concurrent item details (retry + timeout)
        alt API Available
            HN-->>Pipe: Raw JSON story payloads
            Pipe->>Lake: Write immutable snapshot + SHA-256 lineage envelope
        else API Offline / Failure
            Pipe->>Lake: Fallback — read latest Bronze snapshot (mode=replay)
        end
    else Replay Mode
        Pipe->>Lake: Read latest Bronze snapshot deterministically
    end
    Pipe->>DQ: Cleanse, deduplicate, enrich UTC/domain & run 6 quality checks
    DQ->>WH: Persist quality_reports audit record
    alt Critical Quality Check Failed
        Pipe->>WH: Log FAILED run in pipeline_runs (Gold load blocked)
    else Quality Gate Passed
        Pipe->>ML: Run Z-Score (>= 2.0σ) + IsolationForest outlier scoring
        ML->>WH: Persist anomaly_alerts for current run_id
        Pipe->>WH: Idempotent UPSERT into stories + save SUCCESS/DEGRADED run
    end
    UI->>WH: Query /api/overview, /api/stories, /api/lake/snapshots via FastAPI
    WH-->>UI: Render KPIs, shadcn Charts, Quality Gauge & Anomaly Alerts
```

### Step-by-Step Pipeline Walkthrough

1. **Trigger & Run Initialization** — A run starts automatically (FastAPI background scheduler, `scripts/run_scheduler.py`, or GitHub Actions cron) or on-demand via `POST /api/pipeline/run`. The orchestrator generates a unique `run_id` and records start time.
2. **Fault-Tolerant Extraction (`extract.py`)** — In `live` mode, `HackerNewsExtractor` fetches top story IDs and downloads item payloads concurrently via `ThreadPoolExecutor` with exponential-backoff retries and per-request timeouts. If the network/API is unreachable, it degrades gracefully by falling back to the latest Bronze snapshot.
3. **Bronze Data Lake Persistence (`lake.py`)** — Raw payloads are stored unmodified under `data/lake/raw_<timestamp>_<run_id>.json` inside a lineage envelope containing `run_id`, `ingested_at`, `source`, `record_count`, and a **SHA-256 checksum**.
4. **Silver Transformation (`transform.py`)** — Pandas validates required fields, drops blank-title rows, deduplicates by `id` (keeping the highest score), extracts clean source domains, classifies story categories (`Show HN`, `Ask HN`, `External Link`, etc.), normalizes Unix timestamps to ISO-8601 UTC, and computes `engagement_ratio`.
5. **Data Quality Governance Gate (`quality.py`)** — Six automated assertions run before any warehouse write. The report is saved to `quality_reports`. If any `CRITICAL` assertion fails, the pipeline **halts and blocks** the Gold load to prevent corrupt data from reaching analytics.
6. **Hybrid Anomaly Detection (`anomaly.py`)** — Clean Silver records are scored by both explainable **Z-Score rules** ($|z| \ge 2.0$) and a multivariate `scikit-learn` **Isolation Forest**. Flagged stories are persisted in `anomaly_alerts` with severity (`HIGH` / `MEDIUM`) and human-readable explanations.
7. **Gold Warehouse Load & Observability (`warehouse.py` → `app.py` → `Next.js`)** — Stories are loaded idempotently via SQLite `ON CONFLICT(id) DO UPDATE` UPSERT, the run summary is written to `pipeline_runs` + `data/logs/pipeline.jsonl`, and the **Next.js + shadcn/ui** dashboard immediately reflects updated KPIs, charts, quality scores, and anomaly alerts.

---

## Core Engineering Highlights

- **Medallion Architecture (`Bronze → Silver → Gold`)**: Strict separation between immutable raw payloads, cleansed analytical tables, and curated serving views.
- **Fault-Tolerant Ingestion**: Concurrent API fetching via `ThreadPoolExecutor`, HTTP retry with exponential backoff, per-request timeout guards, and automatic fallback to the latest Bronze snapshot when offline.
- **Data Lineage & Reproducibility**: Every Bronze JSON file is wrapped in a metadata envelope (`run_id`, `ingested_at`, `source`, `record_count`, `sha256`), enabling deterministic `replay` runs without hitting external APIs.
- **Automated Data Quality Gate**: Blocks Gold warehouse writes if critical assertions fail (`schema_contract`, `minimum_record_volume`, `primary_key_uniqueness`, `title_completeness`, `metric_bounds_non_negative`).
- **Hybrid Explainable + ML Anomaly Detection**: Combines transparent statistical rules (`Z-Score >= 2.0σ`) with multivariate `scikit-learn` **Isolation Forest** scoring so analysts see both the ML score and human-readable audit reasons.
- **Idempotent Warehouse Loads**: SQLite in `WAL` mode with `ON CONFLICT(id) DO UPDATE` UPSERT semantics, indexed analytical queries, and full execution audit history (`pipeline_runs`, `quality_reports`, `anomaly_alerts`).
- **Apple-Minimalist Observability UI**: Built with **Next.js 15 App Router**, **Tailwind CSS v4**, and **shadcn/ui Charts (Recharts)** featuring frosted-glass navigation, responsive desktop/mobile layouts, **Skeleton Loading** states, **Light/Dark themes**, and **EN / TH bilingual switching**.

---

## Automation & Scheduling

This platform supports **three automated execution modes**:

| Mode | How It Runs | Use Case |
|---|---|---|
| **1. FastAPI Background Scheduler** | Automatically runs inside `scripts/start_server.py` every `HN_AUTO_SCHEDULE_MINUTES` (default: `60` min) | Always-on local or cloud server ingestion |
| **2. Standalone Scheduler Daemon** | `python scripts/run_scheduler.py --interval 60 --mode live` | Dedicated worker process / container / Task Scheduler |
| **3. GitHub Actions Cron & CI/CD** | `.github/workflows/etl_schedule.yml` runs tests on push/PR and scheduled ETL every 6 hours (`0 */6 * * *`) | Serverless cloud automation & continuous integration |
| **4. On-Demand API / UI Trigger** | `POST /api/pipeline/run` or **Run Live ETL / Replay Lake** buttons in the dashboard | Ad-hoc refresh & deterministic Bronze replay |

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Data Engineering** | Python 3.12, Pandas, NumPy, SQLite (WAL), Requests + urllib3 Retry, ThreadPoolExecutor |
| **Data Quality & ML** | Pydantic v2, scikit-learn (`IsolationForest`), Statistical Z-Score |
| **Backend API** | FastAPI, Uvicorn, OpenAPI / Swagger, Structured JSONL Logging |
| **Frontend UI** | Next.js 15 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS v4, shadcn/ui Charts (Recharts), Lucide Icons |
| **Testing & DevOps** | Python `unittest`, FastAPI `TestClient`, GitHub Actions CI/CD |

---

## Project Structure

```text
HackerNews-Real-time-Medallion-ETL/
├── .github/
│   └── workflows/
│       └── etl_schedule.yml    # CI tests, Next.js build & 6-hour scheduled ETL cron
├── src/
│   └── hn_platform/
│       ├── config.py           # Environment-driven Settings (.env)
│       ├── logging_config.py   # Structured JSONL + console logging
│       ├── models.py           # Pydantic data contracts & API schemas
│       ├── extract.py          # Concurrent fault-tolerant HN API extractor
│       ├── lake.py             # Bronze Data Lake with SHA-256 lineage
│       ├── transform.py        # Silver Pandas cleansing & feature engineering
│       ├── quality.py          # Data Quality & Governance Gate (6 assertions)
│       ├── anomaly.py          # Hybrid Z-Score + Isolation Forest detector
│       ├── warehouse.py        # Gold SQLite Warehouse (idempotent UPSERT + SQL analytics)
│       ├── pipeline.py         # End-to-end Medallion orchestrator
│       ├── scheduler.py        # Automated interval scheduler loop
│       └── api/
│           └── app.py          # FastAPI REST API + background scheduler lifespan
├── frontend/                   # Next.js 15 + TypeScript + Tailwind CSS v4 + shadcn/ui Charts
│   ├── src/
│   │   ├── app/                # App Router layout, page & Apple-minimalist Tailwind theme
│   │   ├── components/
│   │   │   ├── ui/             # shadcn/ui ChartContainer, ChartTooltip, Skeleton loaders
│   │   │   ├── Charts.tsx      # Recharts Bar, Area & Radial visualizations
│   │   │   └── Dashboard.tsx   # Minimalist responsive dashboard (EN/TH, Light/Dark)
│   │   ├── lib/                # Typed FastAPI client, i18n dictionary & cn() helper
│   │   └── types/              # TypeScript API contracts
│   ├── next.config.ts          # API proxy rewrites -> FastAPI (:8000)
│   └── package.json
├── scripts/
│   ├── run_pipeline.py         # Single-run CLI ETL (--mode live|replay)
│   ├── run_scheduler.py        # Automated recurring ETL daemon (--interval N)
│   └── start_server.py         # FastAPI + auto-scheduler server launcher
├── tests/
│   └── test_pipeline.py        # Unit & integration tests (transform, quality, ML, idempotency)
├── data/
│   ├── lake/                   # Bronze raw JSON snapshots (includes verified seed snapshot)
│   ├── warehouse/              # Gold SQLite database
│   └── logs/                   # Structured JSONL pipeline execution logs
├── .env.example
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Clone & Install Backend Dependencies
```bash
git clone https://github.com/Halls-09/HackerNews-Real-time-Medallion-ETL.git
cd HackerNews-Real-time-Medallion-ETL
pip install -r requirements.txt
```

### 2. Run the ETL Pipeline (Optional Manual / Scheduled Run)
```bash
# Single live run (automatically falls back to Bronze Lake if offline)
python scripts/run_pipeline.py --mode live --limit 40

# Replay deterministically from the latest Bronze Data Lake snapshot
python scripts/run_pipeline.py --mode replay

# Run automated recurring scheduler every 60 minutes
python scripts/run_scheduler.py --interval 60 --mode live
```

### 3. Start Full-Stack Platform (Backend + Next.js Frontend)
```bash
# Terminal 1 — FastAPI Backend + Background Scheduler (:8000)
python scripts/start_server.py --port 8000

# Terminal 2 — Next.js 15 + Tailwind CSS Frontend (:3000)
cd frontend
npm install
npm run dev
```

Open in your browser:
- **Dashboard UI**: `http://localhost:3000`
- **Swagger / OpenAPI Docs**: `http://localhost:3000/docs`

---

## Configuration

Copy `.env.example` to `.env` to customize runtime behavior:

| Variable | Default | Description |
|---|---|---|
| `HN_API_BASE` | `https://hacker-news.firebaseio.com/v0` | Hacker News API base URL |
| `HN_STORY_LIMIT` | `50` | Number of top stories extracted per run |
| `HN_REQUEST_TIMEOUT` | `10` | Per-request HTTP timeout (seconds) |
| `HN_MAX_RETRIES` | `3` | Retry attempts with exponential backoff |
| `HN_MAX_WORKERS` | `8` | Concurrent extraction threads |
| `HN_MIN_RECORDS` | `5` | Minimum batch volume SLA for Quality Gate |
| `HN_AUTO_SCHEDULE_MINUTES` | `60` | Automated background ETL interval (`0` disables) |

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health, warehouse readiness, total stories & snapshot count |
| `GET` | `/api/overview` | Executive KPIs, top domains, hourly activity, score buckets, quality report, anomalies |
| `GET` | `/api/stories` | Query Gold warehouse (`search`, `category`, `domain`, `sort_by`, `order`, `limit`) |
| `GET` | `/api/stories/export.csv` | Export curated Gold warehouse records as CSV |
| `GET` | `/api/lake/snapshots` | List immutable Bronze Data Lake snapshots |
| `POST` | `/api/pipeline/run` | Trigger `live` or `replay` ETL execution on demand |

---

## Data Quality & Anomaly Detection Rules

### Governance Gate Assertions
1. `schema_contract` (`CRITICAL`) — Verifies all required Silver columns exist.
2. `minimum_record_volume` (`CRITICAL`) — Enforces batch volume SLA (`>= HN_MIN_RECORDS`).
3. `primary_key_uniqueness` (`CRITICAL`) — Ensures zero duplicate story IDs.
4. `title_completeness` (`CRITICAL`) — Ensures 100% non-empty story titles.
5. `metric_bounds_non_negative` (`CRITICAL`) — Ensures `score >= 0` and `comments >= 0`.
6. `url_coverage` (`WARNING`) — Monitors external URL ratio against Ask/Show HN norms.

### Hybrid Anomaly Detection
- **Statistical Rule**: Flags viral score spikes or discussion surges where $|z| \ge 2.0$.
- **Machine Learning**: Trains an `IsolationForest` across `[score, comments, engagement_ratio]` to surface multivariate outliers.
- **Auditability**: Every flagged alert stores both numeric scores (`z_score`, `anomaly_score`) and a human-readable explanation (`reason`).

---

## Testing & CI/CD

```bash
# Run Python unit & integration tests
python -m unittest discover -s tests -v

# Verify Next.js production build & TypeScript strict checks
npm --prefix frontend run build
```

GitHub Actions (`.github/workflows/etl_schedule.yml`) automatically validates backend tests and frontend production builds on every push/PR, and executes the scheduled ETL pipeline every 6 hours.

---

## Author

**Thanakorn Karndee** — B.Sc. in Applied Computer Science, King Mongkut's University of Technology Thonburi (KMUTT)
- Portfolio: [https://portfolio-thanakorn.vercel.app](https://portfolio-thanakorn.vercel.app)
- Email: `thanakornkarndee@gmail.com`
