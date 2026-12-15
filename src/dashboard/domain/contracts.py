"""Data structures shared between layers."""

from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from matplotlib.figure import Figure


@dataclass
class CleaningReport:
    """A record of everything the cleaning step changed."""

    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    duplicate_rows_found: int = 0
    duplicate_rows_removed: int = 0
    empty_rows_removed: int = 0
    empty_columns_removed: list[str] = field(default_factory=list)
    renamed_columns: list[tuple[str, str]] = field(default_factory=list)
    converted_columns: dict[str, str] = field(default_factory=dict)
    missing_by_column: dict[str, int] = field(default_factory=dict)

    @property
    def total_missing(self) -> int:
        return sum(self.missing_by_column.values())


@dataclass
class ColumnProfile:
    """What we learned about one column."""

    name: str
    kind: str  # numeric, categorical, text, datetime, boolean
    count: int  # non-missing values
    missing: int
    unique: int
    stats: dict[str, Any] = field(default_factory=dict)


@dataclass
class DatasetSummary:
    """The profile of the whole dataset."""

    rows: int
    columns: int
    profiles: list[ColumnProfile]
    correlation: pd.DataFrame | None = None  # numeric columns only
@dataclass
class Insight:
    """One plain-language finding."""

    level: str  # "info" or "warning"
    text: str


@dataclass
class AnalysisResult:
    """Everything the pipeline produces for one dataset."""

    cleaned: pd.DataFrame
    cleaning: CleaningReport
    summary: DatasetSummary
    insights: list[Insight]


@dataclass
class Chart:
    """A rendered chart and its display metadata."""

    title: str
    kind: str  # "histogram", "bar", "line", "area", "pie", "donut", "heatmap"
    figure: Figure