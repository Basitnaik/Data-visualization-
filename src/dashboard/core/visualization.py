"""Build backend-independent charts from analysis results."""

import re
from pathlib import Path

import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from dashboard.core.insights import identifier_columns
from dashboard.domain.contracts import AnalysisResult, Chart

MAX_CHARTS = 12
TOP_N = 10
FIGSIZE = (7, 4)


def _new_chart(title: str, kind: str) -> tuple[Chart, Axes]:
    figure = Figure(figsize=FIGSIZE)
    axes = figure.subplots()
    return Chart(title=title, kind=kind, figure=figure), axes


def _correlation_chart(
    result: AnalysisResult, identifiers: set[str]
) -> Chart | None:
    correlation = result.summary.correlation
    numeric = [
        profile.name
        for profile in result.summary.profiles
        if (
            profile.kind == "numeric"
            and profile.name not in identifiers
            and profile.unique > 1
        )
    ]
    if correlation is None or len(numeric) < 2:
        return None

    title = "Correlation heatmap"
    chart, axes = _new_chart(title, "heatmap")
    values = correlation.loc[numeric, numeric]
    sns.heatmap(
        values,
        ax=axes,
        vmin=-1,
        vmax=1,
        cmap="coolwarm",
        annot=len(numeric) <= 10,
        fmt=".2f",
    )
    axes.set_title(title)
    axes.set_xlabel("Column")
    axes.set_ylabel("Column")
    chart.figure.tight_layout()
    return chart


def _missing_chart(result: AnalysisResult) -> Chart | None:
    missing = {
        profile.name: profile.missing
        for profile in result.summary.profiles
        if profile.missing
    }
    if not missing:
        return None

    title = "Missing values by column"
    chart, axes = _new_chart(title, "bar")
    axes.bar(list(missing), list(missing.values()))
    axes.set_title(title)
    axes.set_xlabel("Column")
    axes.set_ylabel("Missing rows")
    axes.tick_params(axis="x", labelrotation=45)
    chart.figure.tight_layout()
    return chart


def _time_series_charts(
    result: AnalysisResult,
    identifiers: set[str],
    rolling_window: int | None,
) -> list[Chart]:
    dates = [
        profile.name
        for profile in result.summary.profiles
        if profile.kind == "datetime"
    ]
    numeric = [
        profile.name
        for profile in result.summary.profiles
        if (
            profile.kind == "numeric"
            and profile.name not in identifiers
            and profile.unique > 1
        )
    ]
    if not dates or not numeric:
        return []

    date_column = dates[0]
    charts = []
    for column in numeric[:3]:
        values = result.cleaned[[date_column, column]].dropna()
        if values.empty:
            continue

        has_repeated_dates = bool(values[date_column].duplicated().any())
        grouped = values.groupby(date_column, as_index=False)[column].mean()
        grouped = grouped.sort_values(date_column)
        suffix = " (mean per date)" if has_repeated_dates else ""
        title = f"{column} over time{suffix}"
        chart, axes = _new_chart(title, "line")
        axes.plot(grouped[date_column], grouped[column], label=column)
        if rolling_window is not None and rolling_window >= 2:
            rolling = grouped[column].rolling(
                window=rolling_window, min_periods=1
            ).mean()
            axes.plot(
                grouped[date_column],
                rolling,
                label=f"Rolling mean ({rolling_window})",
            )
            axes.legend()
        axes.set_title(title)
        axes.set_xlabel(date_column)
        axes.set_ylabel(column)
        chart.figure.tight_layout()
        charts.append(chart)
    return charts


def _histogram_chart(result: AnalysisResult, column: str) -> Chart | None:
    values = result.cleaned[column].dropna()
    if values.empty or values.nunique() <= 1:
        return None

    title = f"Distribution of {column}"
    chart, axes = _new_chart(title, "histogram")
    axes.hist(values, bins="auto")
    axes.set_title(title)
    axes.set_xlabel(column)
    axes.set_ylabel("Count")
    chart.figure.tight_layout()
    return chart


def _categorical_chart(result: AnalysisResult, column: str) -> Chart | None:
    counts = result.cleaned[column].dropna().value_counts().head(TOP_N)
    if counts.empty or len(counts) <= 1:
        return None

    title = f"Top values for {column}"
    chart, axes = _new_chart(title, "bar")
    axes.barh([str(value) for value in counts.index], counts.values)
    axes.invert_yaxis()
    axes.set_title(title)
    axes.set_xlabel("Count")
    axes.set_ylabel(column)
    chart.figure.tight_layout()
    return chart


def _boolean_chart(result: AnalysisResult, column: str) -> Chart | None:
    counts = result.cleaned[column].dropna().value_counts()
    if counts.empty or len(counts) <= 1:
        return None

    ordered = [value for value in (True, False) if value in counts.index]
    title = f"Values for {column}"
    chart, axes = _new_chart(title, "bar")
    axes.bar([str(value) for value in ordered], [counts[value] for value in ordered])
    axes.set_title(title)
    axes.set_xlabel(column)
    axes.set_ylabel("Count")
    chart.figure.tight_layout()
    return chart


def build_charts(
    result: AnalysisResult, rolling_window: int | None = None
) -> list[Chart]:
    """Create up to MAX_CHARTS charts appropriate for the dataset."""
    identifiers = identifier_columns(result.cleaned, result.summary)
    charts: list[Chart] = []

    correlation = _correlation_chart(result, identifiers)
    if correlation is not None:
        charts.append(correlation)

    missing = _missing_chart(result)
    if missing is not None:
        charts.append(missing)

    charts.extend(_time_series_charts(result, identifiers, rolling_window))

    for profile in result.summary.profiles:
        if len(charts) >= MAX_CHARTS:
            break
        if (
            profile.kind == "numeric"
            and profile.name not in identifiers
            and profile.unique > 1
        ):
            chart = _histogram_chart(result, profile.name)
            if chart is not None:
                charts.append(chart)

    for profile in result.summary.profiles:
        if len(charts) >= MAX_CHARTS:
            break
        if profile.kind == "categorical":
            chart = _categorical_chart(result, profile.name)
            if chart is not None:
                charts.append(chart)

    for profile in result.summary.profiles:
        if len(charts) >= MAX_CHARTS:
            break
        if profile.kind == "boolean":
            chart = _boolean_chart(result, profile.name)
            if chart is not None:
                charts.append(chart)

    return charts[:MAX_CHARTS]


def save_charts(
    charts: list[Chart], folder: Path, dpi: int = 120
) -> list[Path]:
    """Save charts as sequentially numbered PNG files and return their paths."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, chart in enumerate(charts, start=1):
        slug = re.sub(r"[^a-z0-9]+", "_", chart.title.lower()).strip("_")
        path = folder / f"{index:02d}_{slug}.png"
        chart.figure.savefig(path, format="png", dpi=dpi)
        paths.append(path)
    return paths
