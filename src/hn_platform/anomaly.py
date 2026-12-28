"""Anomaly Detection Engine: Hybrid Statistical (Z-Score) + ML (Isolation Forest)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from hn_platform.config import Settings
from hn_platform.models import AnomalyRecord


def detect_anomalies(df: pd.DataFrame, settings: Settings) -> list[AnomalyRecord]:
    """Identify statistically unusual stories (viral spikes or extreme comment-to-score ratios)."""
    if len(df) < 5:
        return []

    work = df.copy()
    score_mean = float(work["score"].mean())
    score_std = float(work["score"].std(ddof=0)) or 1.0
    work["z_score"] = (work["score"] - score_mean) / score_std

    comments_mean = float(work["comments"].mean())
    comments_std = float(work["comments"].std(ddof=0)) or 1.0
    work["comment_z"] = (work["comments"] - comments_mean) / comments_std

    features = work[["score", "comments", "engagement_ratio"]].to_numpy(dtype=float)

    # IsolationForest flags multivariate outliers across score, comments, and engagement ratio
    iso = IsolationForest(
        contamination=min(max(settings.contamination, 0.05), 0.25),
        random_state=42,
        n_estimators=100,
    )
    preds = iso.fit_predict(features)
    raw_scores = -iso.decision_function(features)  # Higher = more anomalous

    anomalies: list[AnomalyRecord] = []
    for idx, row in work.iterrows():
        z_val = float(row["z_score"])
        cz_val = float(row["comment_z"])
        ml_flag = int(preds[idx]) == -1
        stat_flag = abs(z_val) >= settings.zscore_threshold or abs(cz_val) >= settings.zscore_threshold

        if not (ml_flag or stat_flag):
            continue

        reasons: list[str] = []
        if z_val >= settings.zscore_threshold:
            reasons.append(f"Viral score spike (z={z_val:.2f})")
        if cz_val >= settings.zscore_threshold:
            reasons.append(f"Unusual discussion volume (z={cz_val:.2f})")
        if float(row["engagement_ratio"]) >= 85.0:
            reasons.append(f"High controversy/engagement ratio ({row['engagement_ratio']:.1f}%)")
        if ml_flag and not reasons:
            reasons.append("Multivariate Isolation Forest outlier")

        severity = "HIGH" if (ml_flag and stat_flag) or z_val >= 2.5 else "MEDIUM"
        anomalies.append(
            AnomalyRecord(
                story_id=int(row["id"]),
                title=str(row["title"]),
                by=str(row["by"]),
                domain=str(row["domain"]),
                score=int(row["score"]),
                comments=int(row["comments"]),
                anomaly_score=round(float(raw_scores[idx]), 4),
                z_score=round(z_val, 2),
                reason="; ".join(reasons),
                severity=severity,
            )
        )

    anomalies.sort(key=lambda a: (a.severity != "HIGH", -abs(a.z_score), -a.anomaly_score))
    return anomalies
