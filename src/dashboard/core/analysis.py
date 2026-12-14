"""Column profiling and summary statistics for any dataset."""

import pandas as pd
from pandas.api import types as pdt

from dashboard.domain.contracts import ColumnProfile, DatasetSummary

MAX_CATEGORIES = 20  # more distinct values than this -> treat as free text
TOP_N = 5


def _number(value):
    """Convert to a plain float, or None if missing."""
    return None if pd.isna(value) else float(value)


def detect_kind(series: pd.Series) -> str:
    """Decide what kind of column this is."""
    if pdt.is_bool_dtype(series):  # must come before numeric (bool counts as numeric)
        return "boolean"
    if pdt.is_numeric_dtype(series):
        return "numeric"
    if pdt.is_datetime64_any_dtype(series):
        return "datetime"
    non_null = int(series.notna().sum())
    unique = int(series.nunique())
    # few distinct values that repeat -> categorical; otherwise free text
    if unique <= MAX_CATEGORIES and unique < non_null:
        return "categorical"
    return "text"


def _numeric_stats(s: pd.Series) -> dict:
    if s.empty:
        return {
            "sum": None,
            "mean": None,
            "median": None,
            "std": None,
            "min": None,
            "max": None,
            "q1": None,
            "q3": None,
        }
    return {
        "sum": _number(s.sum()),
        "mean": _number(s.mean()),
        "median": _number(s.median()),
        "std": _number(s.std()),
        "min": _number(s.min()),
        "max": _number(s.max()),
        "q1": _number(s.quantile(0.25)),
        "q3": _number(s.quantile(0.75)),
    }


def _top_values(s: pd.Series) -> dict:
    counts = s.value_counts().head(TOP_N)
    return {"top_values": {str(k): int(v) for k, v in counts.items()}}


def _datetime_stats(s: pd.Series) -> dict:
    if s.empty:
        return {"earliest": None, "latest": None, "span_days": None}
    first, last = s.min(), s.max()
    return {
        "earliest": str(first.date()),
        "latest": str(last.date()),
        "span_days": int((last - first).days),
    }


def _boolean_stats(s: pd.Series) -> dict:
    return {"true": int(s.sum()), "false": int((~s).sum())}


_STATS_BY_KIND = {
    "numeric": _numeric_stats,
    "categorical": _top_values,
    "text": _top_values,
    "datetime": _datetime_stats,
    "boolean": _boolean_stats,
}


def profile_column(series: pd.Series) -> ColumnProfile:
    kind = detect_kind(series)
    return ColumnProfile(
        name=str(series.name),
        kind=kind,
        count=int(series.notna().sum()),
        missing=int(series.isna().sum()),
        unique=int(series.nunique()),
        stats=_STATS_BY_KIND[kind](series.dropna()),
    )


def correlation_matrix(df: pd.DataFrame, profiles: list[ColumnProfile]):
    """Correlation between numeric columns, or None if fewer than two."""
    numeric = [p.name for p in profiles if p.kind == "numeric"]
    if len(numeric) < 2:
        return None
    return df[numeric].corr().round(3)


def summarize(df: pd.DataFrame) -> DatasetSummary:
    """Profile every column and return the whole-dataset summary."""
    profiles = [profile_column(df[col]) for col in df.columns]
    return DatasetSummary(
        rows=len(df),
        columns=df.shape[1],
        profiles=profiles,
        correlation=correlation_matrix(df, profiles),
    )