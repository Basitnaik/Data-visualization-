"""Generic cleaning for any tabular data."""

import re
import warnings
import pandas as pd
from pandas.api import types as pdt

from dashboard.domain.contracts import CleaningReport
from dashboard.domain.errors import EmptyDataError


def _normalize_names(columns) -> list[str]:
    """strip spaces, lowercase, spaces -> underscores, make names unique."""
    used: set[str] = set()
    result = []
    for i, col in enumerate(columns):
        base = re.sub(r"\s+", "_", str(col).strip()).lower()
        if not base or base.startswith("unnamed:"):
            base = f"column_{i + 1}"
        name, n = base, 1
        while name in used:  # keep going until the name is really unused
            n += 1
            name = f"{base}_{n}"
        used.add(name)
        result.append(name)
    return result


def _is_text(series: pd.Series) -> bool:
    return not (
        pdt.is_numeric_dtype(series)
        or pdt.is_bool_dtype(series)
        or pdt.is_datetime64_any_dtype(series)
    )

def _trim(value):
    """Strip spaces from text; blank text becomes missing; other values stay as they are."""
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return value

def clean_data(
    df: pd.DataFrame, remove_duplicates: bool = False
) -> tuple[pd.DataFrame, CleaningReport]:
    """Return (cleaned DataFrame, report). The input is not modified."""
    rows_before, columns_before = df.shape
    df = df.copy()

    # 1. Tidy column names
    old_names = list(df.columns)
    df.columns = _normalize_names(old_names)
    renamed = {o: n for o, n in zip(old_names, df.columns) if str(o) != n}

    # 2. Trim whitespace in text cells; blank strings become missing
    for col in df.columns:
        if _is_text(df[col]):
            df[col] = df[col].map(_trim)

    # 3. Drop columns and rows that are completely empty
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    df = df.drop(columns=empty_cols)
    count = len(df)
    df = df.dropna(how="all")
    empty_rows = count - len(df)

    if df.empty:
        raise EmptyDataError("No usable data remains after cleaning.")

    # 4. Convert text columns to numbers or dates, only if ALL values convert
    converted: dict[str, str] = {}
    for col in df.columns:
        if not _is_text(df[col]):
            continue
        series = df[col]
        has_value = series.notna()

        as_number = pd.to_numeric(series, errors="coerce")
        if as_number[has_value].notna().all():
            df[col] = as_number
            converted[col] = "numeric"
            continue

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            as_date = pd.to_datetime(series, errors="coerce")
        if as_date[has_value].notna().all():
            df[col] = as_date
            converted[col] = "date"

    # 5. Report exact duplicates; only remove them when explicitly requested.
    duplicates_found = int(df.duplicated().sum())
    duplicates_removed = 0
    if remove_duplicates:
        count = len(df)
        df = df.drop_duplicates()
        duplicates_removed = count - len(df)
    df = df.reset_index(drop=True)

    # 6. Report missing values (we do NOT fill them)
    missing = {c: int(n) for c, n in df.isna().sum().items() if n > 0}

    report = CleaningReport(
        rows_before=rows_before,
        rows_after=len(df),
        columns_before=columns_before,
        columns_after=df.shape[1],
        duplicate_rows_found=duplicates_found,
        duplicate_rows_removed=duplicates_removed,
        empty_rows_removed=empty_rows,
        empty_columns_removed=empty_cols,
        renamed_columns=renamed,
        converted_columns=converted,
        missing_by_column=missing,
    )
    return df, report