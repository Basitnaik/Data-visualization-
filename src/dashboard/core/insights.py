"""Turn statistics into plain-language, rule-based insights."""

import pandas as pd

from dashboard.domain.contracts import CleaningReport, DatasetSummary, Insight

MISSING_WARNING_RATIO = 0.20
DOMINANT_RATIO = 0.50
BOOLEAN_IMBALANCE = 0.80
CORRELATION_THRESHOLD = 0.70
MIN_ROWS_FOR_CORRELATION = 10

KIND_LABELS = {
    "numeric": "numeric",
    "categorical": "categorical",
    "text": "text",
    "datetime": "date",
    "boolean": "true/false",
}


def _pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.1f}%"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _identifier_columns(df: pd.DataFrame, summary: DatasetSummary) -> set[str]:
    """Columns where every value is unique: text, or whole-number columns."""
    ids = set()
    if summary.rows < 2:
        return ids
    for p in summary.profiles:
        if p.count != summary.rows or p.unique != summary.rows:
            continue
        if p.kind == "text" or (p.kind == "numeric" and (df[p.name] % 1 == 0).all()):
            ids.add(p.name)
    return ids


def _overview(summary: DatasetSummary) -> list[Insight]:
    counts: dict[str, int] = {}
    for p in summary.profiles:
        counts[p.kind] = counts.get(p.kind, 0) + 1
    parts = ", ".join(f"{n} {KIND_LABELS[k]}" for k, n in counts.items())
    text = f"The dataset has {summary.rows} rows and {summary.columns} columns ({parts})."
    return [Insight("info", text)]


def _cleaning(report: CleaningReport) -> list[Insight]:
    out = []
    if report.duplicate_rows_removed:
        n = report.duplicate_rows_removed
        out.append(Insight("info", f"Removed {_plural(n, 'duplicate row')}."))
    elif report.duplicate_rows_found:
        n = report.duplicate_rows_found
        out.append(Insight(
            "warning",
            f"Found {_plural(n, 'duplicate row')} but kept them; "
            "duplicates can inflate totals and counts.",
        ))
    if report.empty_rows_removed:
        n = report.empty_rows_removed
        out.append(Insight("info", f"Removed {_plural(n, 'empty row')}."))
    if report.empty_columns_removed:
        names = ", ".join(report.empty_columns_removed)
        out.append(Insight("info", f"Removed empty columns: {names}."))
    if report.converted_columns:
        items = ", ".join(f"{c} ({k})" for c, k in report.converted_columns.items())
        out.append(Insight("info", f"Converted text columns to proper types: {items}."))
    if report.renamed_columns:
        n = len(report.renamed_columns)
        out.append(Insight("info", f"Renamed {_plural(n, 'column')} to clean names."))
    return out


def _missing(summary: DatasetSummary) -> list[Insight]:
    out = []
    for p in summary.profiles:
        if p.missing:
            ratio = p.missing / summary.rows
            level = "warning" if ratio >= MISSING_WARNING_RATIO else "info"
            text = (
                f"{p.name} has {_plural(p.missing, 'missing value')} "
                f"({_pct(p.missing, summary.rows)} of rows)."
            )
            out.append(Insight(level, text))
    return out


def _columns(df: pd.DataFrame, summary: DatasetSummary, ids: set[str]) -> list[Insight]:
    out = []
    for p in summary.profiles:
        if p.count==0:# nothing to say about a column with no values
            continue
        if p.name in ids:
            out.append(Insight(
                "info",
                f"{p.name}: every value is unique, so it may be an identifier "
                "rather than data to analyse.",
            ))
            continue
        if p.count > 1 and p.unique == 1:
            out.append(Insight("info", f"{p.name} has the same value in every row."))
            continue

        if p.kind == "numeric":
            q1, q3 = p.stats["q1"], p.stats["q3"]
            iqr = q3 - q1
            if iqr > 0:
                low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                values = df[p.name].dropna()
                n = int(((values < low) | (values > high)).sum())
                if n:
                    out.append(Insight(
                        "warning",
                        f"{p.name} has {_plural(n, 'unusual value')} outside the "
                        f"typical range ({low:.2f} to {high:.2f}).",
                    ))
        elif p.kind == "categorical":
            top, count = next(iter(p.stats["top_values"].items()))
            if count / p.count >= DOMINANT_RATIO:
                out.append(Insight(
                    "info",
                    f"{p.name}: '{top}' is the most common value "
                    f"({_pct(count, p.count)} of entries).",
                ))
        elif p.kind == "datetime":
            s = p.stats
            out.append(Insight(
                "info",
                f"{p.name} ranges from {s['earliest']} to {s['latest']} "
                f"({_plural(s['span_days'], 'day')}).",
            ))
        elif p.kind == "boolean":
            share = p.stats["true"] / p.count
            if share >= BOOLEAN_IMBALANCE or share <= 1 - BOOLEAN_IMBALANCE:
                out.append(Insight(
                    "info", f"{p.name} is True for {_pct(p.stats['true'], p.count)} of rows."
                ))
    return out


def _correlations(summary: DatasetSummary, ids: set[str]) -> list[Insight]:
    corr = summary.correlation
    if corr is None or summary.rows < MIN_ROWS_FOR_CORRELATION:
        return []
    cols = [c for c in corr.columns if c not in ids]
    out = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            r = corr.loc[a, b]
            if pd.notna(r) and abs(r) >= CORRELATION_THRESHOLD:
                move = "rise together" if r > 0 else "move in opposite directions"
                out.append(Insight(
                    "info",
                    f"{a} and {b} are strongly related (correlation {r:.2f}): they "
                    f"{move}. This does not prove one causes the other.",
                ))
    return out


def generate_insights(
    df: pd.DataFrame, summary: DatasetSummary, report: CleaningReport
) -> list[Insight]:
    """Return every insight, in a sensible reading order."""
    ids = _identifier_columns(df, summary)
    return (
        _overview(summary)
        + _cleaning(report)
        + _missing(summary)
        + _columns(df, summary, ids)
        + _correlations(summary, ids)
    )