"""Silver Layer: Pandas data cleansing, enrichment, and schema normalization."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import numpy as np
import pandas as pd


def _extract_domain(url: Any) -> str:
    if not isinstance(url, str) or not url.strip():
        return "news.ycombinator.com"
    try:
        host = urlparse(url.strip()).netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        return host or "news.ycombinator.com"
    except Exception:
        return "unknown"


def _classify_story_type(title: str, url: str) -> str:
    lower = title.lower()
    if lower.startswith("show hn"):
        return "Show HN"
    if lower.startswith("ask hn"):
        return "Ask HN"
    if lower.startswith("tell hn"):
        return "Tell HN"
    if "hiring" in lower and "who is" in lower:
        return "Jobs / Hiring"
    if not url:
        return "Discussion"
    return "External Link"


def transform_stories(raw_records: list[dict[str, Any]], run_id: str) -> pd.DataFrame:
    """Clean, deduplicate, normalize timestamps, and engineer analytical features."""
    if not raw_records:
        return pd.DataFrame(
            columns=[
                "id",
                "title",
                "by",
                "score",
                "comments",
                "published_at",
                "published_hour",
                "url",
                "domain",
                "story_category",
                "engagement_ratio",
                "ingested_at",
                "run_id",
            ]
        )

    df = pd.DataFrame(raw_records)

    # Ensure required columns exist before cleansing
    for col, default in [
        ("id", np.nan),
        ("title", ""),
        ("by", "anonymous"),
        ("score", 0),
        ("descendants", 0),
        ("time", np.nan),
        ("url", ""),
        ("type", "story"),
    ]:
        if col not in df.columns:
            df[col] = default

    # Keep only valid stories with non-null ID and non-empty title
    df = df.dropna(subset=["id"]).copy()
    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"]).copy()
    df["id"] = df["id"].astype(int)

    df["title"] = df["title"].fillna("").astype(str).str.strip()
    df = df[df["title"] != ""].copy()

    # Deduplicate by story id (keep latest/highest score)
    df["score"] = pd.to_numeric(df["score"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    df["comments"] = (
        pd.to_numeric(df["descendants"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    )
    df = df.sort_values(["id", "score"], ascending=[True, False]).drop_duplicates(
        subset=["id"], keep="first"
    )

    df["by"] = df["by"].fillna("anonymous").astype(str).str.strip().replace("", "anonymous")
    df["url"] = df["url"].fillna("").astype(str).str.strip()
    df["domain"] = df["url"].apply(_extract_domain)
    df["story_category"] = [
        _classify_story_type(t, u) for t, u in zip(df["title"], df["url"])
    ]

    # Normalize Unix timestamp to ISO-8601 UTC
    dt_series = pd.to_datetime(
        pd.to_numeric(df["time"], errors="coerce"),
        unit="s",
        utc=True,
        errors="coerce",
    )
    fallback_dt = pd.Timestamp.now(tz="UTC")
    dt_series = dt_series.fillna(fallback_dt)
    df["published_at"] = dt_series.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    df["published_hour"] = dt_series.dt.hour.astype(int)

    # Engagement ratio: comments per 100 upvotes
    df["engagement_ratio"] = np.where(
        df["score"] > 0,
        np.round((df["comments"] / df["score"]) * 100, 2),
        0.0,
    )

    ingested_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    df["ingested_at"] = ingested_iso
    df["run_id"] = run_id

    output_cols = [
        "id",
        "title",
        "by",
        "score",
        "comments",
        "published_at",
        "published_hour",
        "url",
        "domain",
        "story_category",
        "engagement_ratio",
        "ingested_at",
        "run_id",
    ]
    return df[output_cols].sort_values("score", ascending=False).reset_index(drop=True)
