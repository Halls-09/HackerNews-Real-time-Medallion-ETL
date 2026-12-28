"""Data Quality & Governance Gate: automated assertions before Gold Warehouse load."""

from __future__ import annotations

import pandas as pd

from hn_platform.config import Settings
from hn_platform.models import QualityCheckResult, QualityReport

REQUIRED_COLUMNS = {
    "id",
    "title",
    "by",
    "score",
    "comments",
    "published_at",
    "domain",
    "story_category",
    "engagement_ratio",
}


def run_quality_checks(
    df: pd.DataFrame,
    run_id: str,
    settings: Settings,
) -> QualityReport:
    """Evaluate completeness, uniqueness, schema contract, and value bounds."""
    checks: list[QualityCheckResult] = []

    # 1. Schema contract check
    missing_cols = sorted(REQUIRED_COLUMNS - set(df.columns))
    checks.append(
        QualityCheckResult(
            check_name="schema_contract",
            passed=len(missing_cols) == 0,
            severity="CRITICAL",
            metric_value=f"{len(REQUIRED_COLUMNS) - len(missing_cols)}/{len(REQUIRED_COLUMNS)} cols",
            threshold="100% required columns",
            details="All required Silver schema columns present"
            if not missing_cols
            else f"Missing columns: {', '.join(missing_cols)}",
        )
    )

    # 2. Minimum volume check
    row_count = len(df)
    checks.append(
        QualityCheckResult(
            check_name="minimum_record_volume",
            passed=row_count >= settings.min_records_expected,
            severity="CRITICAL",
            metric_value=f"{row_count} rows",
            threshold=f">= {settings.min_records_expected} rows",
            details="Dataset meets minimum expected batch volume"
            if row_count >= settings.min_records_expected
            else "Batch volume fell below SLA minimum",
        )
    )

    # 3. Primary key uniqueness
    unique_ids = int(df["id"].nunique()) if "id" in df.columns else 0
    is_unique = unique_ids == row_count
    checks.append(
        QualityCheckResult(
            check_name="primary_key_uniqueness",
            passed=is_unique,
            severity="CRITICAL",
            metric_value=f"{unique_ids}/{row_count} unique",
            threshold="100% unique IDs",
            details="No duplicate story IDs detected"
            if is_unique
            else f"Found {row_count - unique_ids} duplicate IDs",
        )
    )

    # 4. Title completeness
    null_titles = int((df["title"].isna() | (df["title"].astype(str).str.strip() == "")).sum()) if row_count else 0
    null_title_ratio = (null_titles / row_count) if row_count else 1.0
    checks.append(
        QualityCheckResult(
            check_name="title_completeness",
            passed=null_title_ratio <= settings.max_null_ratio_title and row_count > 0,
            severity="CRITICAL",
            metric_value=f"{(1 - null_title_ratio) * 100:.1f}%",
            threshold="100% non-empty",
            details="All stories contain valid titles"
            if null_titles == 0
            else f"{null_titles} records have blank titles",
        )
    )

    # 5. Non-negative score & comments bounds
    invalid_scores = int(((df["score"] < 0) | (df["comments"] < 0)).sum()) if row_count else 0
    checks.append(
        QualityCheckResult(
            check_name="metric_bounds_non_negative",
            passed=invalid_scores == 0,
            severity="CRITICAL",
            metric_value=f"{invalid_scores} violations",
            threshold="0 negative values",
            details="All score and comment metrics are >= 0"
            if invalid_scores == 0
            else f"{invalid_scores} rows have negative score/comment metrics",
        )
    )

    # 6. External URL coverage (warning-level)
    empty_urls = int((df["url"].astype(str).str.strip() == "").sum()) if row_count else 0
    empty_url_ratio = (empty_urls / row_count) if row_count else 0.0
    checks.append(
        QualityCheckResult(
            check_name="url_coverage",
            passed=empty_url_ratio <= settings.max_null_ratio_url,
            severity="WARNING",
            metric_value=f"{(1 - empty_url_ratio) * 100:.1f}%",
            threshold=f">= {(1 - settings.max_null_ratio_url) * 100:.0f}%",
            details="External URL ratio within expected Ask/Show HN norm"
            if empty_url_ratio <= settings.max_null_ratio_url
            else "Unusually high proportion of self-posts without external URLs",
        )
    )

    passed_count = sum(1 for c in checks if c.passed)
    critical_passed = all(c.passed for c in checks if c.severity == "CRITICAL")
    quality_score = round((passed_count / len(checks)) * 100, 1)

    return QualityReport(
        run_id=run_id,
        overall_passed=critical_passed,
        quality_score=quality_score,
        total_checks=len(checks),
        passed_checks=passed_count,
        checks=checks,
    )
