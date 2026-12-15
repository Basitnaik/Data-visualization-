"""Build backend-independent charts from analysis results."""

import re
from pathlib import Path
from textwrap import fill
from typing import Literal

import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.patches import Circle
from matplotlib.figure import Figure

from dashboard.core.insights import identifier_columns
from dashboard.domain.contracts import AnalysisResult, Chart

MAX_CHARTS = 12
TOP_N = 10
FIGSIZE = (7, 4)
PLOT_BACKGROUND = "#111720"
PLOT_TEXT = "#e7ebf3"
PLOT_GRID = "#303a4a"
PLOT_PRIMARY = "#7895ff"
PLOT_ACCENT = "#f0c84b"


def _new_chart(title: str, kind: str) -> tuple[Chart, Axes]:
    figure = Figure(figsize=FIGSIZE, facecolor=PLOT_BACKGROUND)
    axes = figure.subplots()
    axes.set_facecolor(PLOT_BACKGROUND)
    axes.tick_params(colors=PLOT_TEXT)
    axes.title.set_color(PLOT_TEXT)
    axes.xaxis.label.set_color(PLOT_TEXT)
    axes.yaxis.label.set_color(PLOT_TEXT)
    axes.grid(color=PLOT_GRID, alpha=0.35)
    for spine in axes.spines.values():
        spine.set_color(PLOT_GRID)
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
    axes.bar(list(missing), list(missing.values()), color=PLOT_PRIMARY)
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
        axes.plot(
            grouped[date_column], grouped[column], label=column, color=PLOT_PRIMARY
        )
        if rolling_window is not None and rolling_window >= 2:
            rolling = grouped[column].rolling(
                window=rolling_window, min_periods=1
            ).mean()
            axes.plot(
                grouped[date_column],
                rolling,
                label=f"Rolling mean ({rolling_window})",
                color=PLOT_ACCENT,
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
    axes.hist(values, bins="auto", color=PLOT_PRIMARY)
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
    axes.barh(
        [str(value) for value in counts.index], counts.values, color=PLOT_PRIMARY
    )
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
    axes.bar(
        [str(value) for value in ordered],
        [counts[value] for value in ordered],
        color=PLOT_PRIMARY,
    )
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


def _pie_chart(
    result: AnalysisResult, column: str, donut: bool
) -> Chart | None:
    all_counts = result.cleaned[column].dropna().value_counts()
    counts = all_counts.head(TOP_N)
    if len(counts) < 2:
        return None

    category_labels = [str(value) for value in counts.index]
    values = list(counts.values)
    if len(all_counts) > TOP_N:
        category_labels = [
            str(value) for value in all_counts.index[: TOP_N - 1]
        ]
        category_labels.append("Other")
        values = list(all_counts.iloc[: TOP_N - 1].values)
        values.append(int(all_counts.iloc[TOP_N - 1 :].sum()))

    chart_type = "donut" if donut else "pie"
    title = f"{chart_type.title()} chart of {column}"
    chart, axes = _new_chart(title, chart_type)
    chart.figure.set_size_inches(10, max(4, 0.38 * len(category_labels) + 0.5))
    axes.set_position([0.02, 0.08, 0.56, 0.84])
    axes.grid(False)
    wedges, _, percentages = axes.pie(
        values,
        autopct=lambda percentage: f"{percentage:.1f}%" if percentage >= 4 else "",
        startangle=90,
        pctdistance=0.72,
        textprops={"color": PLOT_TEXT},
    )
    for percentage in percentages:
        percentage.set_color(PLOT_TEXT)
    total = sum(values)
    legend_labels = [
        f"{fill(label, width=30)} - {value / total:.1%}"
        for label, value in zip(category_labels, values, strict=True)
    ]
    legend = axes.legend(
        wedges,
        legend_labels,
        title=column,
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        fontsize=8,
        title_fontsize=9,
        frameon=False,
    )
    legend.get_title().set_color(PLOT_TEXT)
    for label in legend.get_texts():
        label.set_color(PLOT_TEXT)
    if donut:
        axes.add_artist(
            Circle((0, 0), 0.58, facecolor=PLOT_BACKGROUND, edgecolor="none")
        )
    axes.axis("equal")
    axes.set_title(title)
    return chart


def _bar_chart(
    result: AnalysisResult, category_column: str, value_column: str | None
) -> Chart | None:
    if value_column is None:
        counts = result.cleaned[category_column].dropna().value_counts().head(TOP_N)
        if len(counts) < 2:
            return None
        title = f"Top values for {category_column}"
        chart, axes = _new_chart(title, "bar")
        axes.barh(
            [str(value) for value in counts.index],
            counts.values,
            color=PLOT_PRIMARY,
        )
        axes.invert_yaxis()
        axes.set_xlabel("Rows")
    else:
        values = result.cleaned[[category_column, value_column]].dropna()
        if values.empty:
            return None
        categories = values[category_column].value_counts().head(TOP_N).index
        totals = (
            values.loc[values[category_column].isin(categories)]
            .groupby(category_column)[value_column]
            .mean()
            .sort_values()
        )
        if len(totals) < 2:
            return None
        title = f"Average {value_column} by {category_column}"
        chart, axes = _new_chart(title, "bar")
        axes.barh(
            [str(value) for value in totals.index],
            totals.values,
            color=PLOT_PRIMARY,
        )
        axes.invert_yaxis()
        axes.set_xlabel(f"Average {value_column}")

    axes.set_title(title)
    axes.set_ylabel(category_column)
    chart.figure.tight_layout()
    return chart


def _time_series_chart(
    result: AnalysisResult,
    date_column: str,
    value_column: str,
    chart_type: Literal["line", "area"],
    rolling_window: int | None,
) -> Chart | None:
    values = result.cleaned[[date_column, value_column]].dropna()
    if values.empty or values[value_column].nunique() <= 1:
        return None
    grouped = (
        values.groupby(date_column, as_index=False)[value_column]
        .mean()
        .sort_values(date_column)
    )
    title = f"{value_column} over time"
    chart, axes = _new_chart(title, chart_type)
    if chart_type == "area":
        axes.fill_between(
            grouped[date_column],
            grouped[value_column],
            color=PLOT_PRIMARY,
            alpha=0.28,
        )
    axes.plot(
        grouped[date_column],
        grouped[value_column],
        label=value_column,
        color=PLOT_PRIMARY,
    )
    if rolling_window is not None and rolling_window >= 2:
        rolling = grouped[value_column].rolling(
            window=rolling_window, min_periods=1
        ).mean()
        axes.plot(
            grouped[date_column],
            rolling,
            label=f"Rolling mean ({rolling_window})",
            color=PLOT_ACCENT,
        )
        axes.legend()
    axes.set_title(title)
    axes.set_xlabel(date_column)
    axes.set_ylabel(value_column)
    chart.figure.tight_layout()
    return chart


def build_custom_chart(
    result: AnalysisResult,
    chart_type: Literal["bar", "histogram", "line", "area", "pie", "donut", "heatmap"],
    x_column: str | None = None,
    y_column: str | None = None,
    rolling_window: int | None = None,
) -> Chart | None:
    """Build one user-selected chart, or return None if its data is insufficient."""
    profiles = {profile.name: profile for profile in result.summary.profiles}
    if chart_type == "heatmap":
        identifiers = identifier_columns(result.cleaned, result.summary)
        return _correlation_chart(result, identifiers)
    if chart_type == "histogram":
        profile = profiles.get(x_column) if x_column is not None else None
        if profile is None or profile.kind != "numeric":
            return None
        return _histogram_chart(result, x_column)
    if chart_type in {"pie", "donut"}:
        if x_column is None or x_column not in result.cleaned.columns:
            return None
        return _pie_chart(result, x_column, donut=chart_type == "donut")
    if chart_type == "bar":
        if x_column is None or x_column not in result.cleaned.columns:
            return None
        if y_column is not None:
            profile = profiles.get(y_column)
            if profile is None or profile.kind != "numeric":
                return None
        return _bar_chart(result, x_column, y_column)
    if chart_type in {"line", "area"}:
        if (
            x_column is None
            or y_column is None
            or x_column not in result.cleaned.columns
            or y_column not in result.cleaned.columns
        ):
            return None
        x_profile = profiles.get(x_column)
        y_profile = profiles.get(y_column)
        if (
            x_profile is None
            or x_profile.kind != "datetime"
            or y_profile is None
            or y_profile.kind != "numeric"
        ):
            return None
        return _time_series_chart(
            result,
            x_column,
            y_column,
            chart_type=chart_type,
            rolling_window=rolling_window,
        )
    raise ValueError(f"Unsupported chart type: {chart_type}")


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
