"""Export analysis results into JSON-compatible Python values."""

import math
from dataclasses import asdict
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

from dashboard.domain.contracts import AnalysisResult


def _sanitize_cell(value: Any) -> Any:
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


def cleaned_csv_bytes(result: AnalysisResult, sanitize: bool = True) -> bytes:
    """Serialize cleaned data as UTF-8 CSV without an index."""
    frame = result.cleaned
    if sanitize:
        frame = frame.copy()
        for column in frame.columns:
            frame[column] = frame[column].map(_sanitize_cell)
    return frame.to_csv(index=False).encode("utf-8")


def _json_safe(value: Any) -> Any:
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, np.generic):
        return _json_safe(value.item())
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def result_to_dict(result: AnalysisResult) -> dict[str, Any]:
    """Convert an analysis result into JSON-safe built-in Python values."""
    correlation = result.summary.correlation
    return _json_safe(
        {
            "cleaned": result.cleaned.to_dict(orient="records"),
            "cleaning": asdict(result.cleaning),
            "summary": {
                "rows": result.summary.rows,
                "columns": result.summary.columns,
                "profiles": [asdict(profile) for profile in result.summary.profiles],
                "correlation": (
                    None if correlation is None else correlation.to_dict()
                ),
            },
            "insights": [asdict(insight) for insight in result.insights],
        }
    )
