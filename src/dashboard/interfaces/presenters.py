"""Pure transformations for presenting analysis results in interfaces."""

import pandas as pd

from dashboard.application.export import cleaned_csv_bytes as _cleaned_csv_bytes
from dashboard.domain.contracts import AnalysisResult, ColumnProfile, DatasetSummary


def quality_metrics(result: AnalysisResult) -> dict[str, int]:
    """Return the dataset quality values shown in dashboard metric cards."""
    cleaning = result.cleaning
    return {
        "rows": cleaning.rows_after,
        "columns": cleaning.columns_after,
        "missing": cleaning.total_missing,
        "duplicates_found": cleaning.duplicate_rows_found,
        "duplicates_removed": cleaning.duplicate_rows_removed,
    }


def _format_number(value: object) -> str:
    return "-" if value is None else f"{value:.2f}"


def _profile_details(profile: ColumnProfile) -> str:
    stats = profile.stats
    if profile.kind == "numeric":
        return (
            f"mean {_format_number(stats.get('mean'))}, "
            f"min {_format_number(stats.get('min'))}, "
            f"max {_format_number(stats.get('max'))}"
        )
    if profile.kind in {"categorical", "text"}:
        top_values = stats.get("top_values", {})
        if not top_values:
            return "no values"
        value, count = next(iter(top_values.items()))
        return f"top: {value} ({count})"
    if profile.kind == "datetime":
        earliest, latest = stats.get("earliest"), stats.get("latest")
        if earliest is None or latest is None:
            return "no valid dates"
        return f"{earliest} to {latest}"
    if profile.kind == "boolean":
        return f"true {stats['true']}, false {stats['false']}"
    return ""


def profiles_to_frame(summary: DatasetSummary) -> pd.DataFrame:
    """Convert column profiles into a display-ready DataFrame."""
    return pd.DataFrame(
        [
            {
                "column": profile.name,
                "kind": profile.kind,
                "values": profile.count,
                "missing": profile.missing,
                "unique": profile.unique,
                "details": _profile_details(profile),
            }
            for profile in summary.profiles
        ],
        columns=["column", "kind", "values", "missing", "unique", "details"],
    )


def cleaned_csv_bytes(result: AnalysisResult, sanitize: bool = True) -> bytes:
    """Serialize cleaned data as UTF-8 CSV without an index."""
    return _cleaned_csv_bytes(result, sanitize=sanitize)
