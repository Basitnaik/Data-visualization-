import matplotlib.pyplot as plt
import pandas as pd
import pytest

from dashboard.application.service import analyze_dataframe
from dashboard.core.visualization import (
    MAX_CHARTS,
    build_charts,
    save_charts,
)


def _chart_kinds(frame, rolling_window=None):
    result = analyze_dataframe(frame)
    return build_charts(result, rolling_window=rolling_window)


def test_numeric_columns_create_histograms_and_heatmap():
    frame = pd.DataFrame(
        {
            "first": [1.0, 2.0, 1.0, 3.0],
            "second": [3.0, 4.0, 2.0, 3.0],
        }
    )

    charts = _chart_kinds(frame)

    assert [chart.kind for chart in charts].count("histogram") == 2
    assert any(chart.kind == "heatmap" for chart in charts)


def test_single_numeric_column_has_histogram_but_no_heatmap():
    charts = _chart_kinds(pd.DataFrame({"value": [1.0, 2.0, 1.0]}))

    assert [chart.kind for chart in charts] == ["histogram"]


def test_categorical_column_creates_bar_chart():
    charts = _chart_kinds(pd.DataFrame({"group": ["a", "b", "a", "c"]}))

    assert len(charts) == 1
    assert charts[0].kind == "bar"


def test_datetime_and_numeric_columns_create_line_chart():
    frame = pd.DataFrame(
        {
            "when": pd.date_range("2025-01-01", periods=4),
            "value": [1.0, 2.0, 1.0, 3.0],
        }
    )

    charts = _chart_kinds(frame)

    assert any(chart.kind == "line" for chart in charts)


def test_repeated_dates_are_averaged_and_named_in_title():
    frame = pd.DataFrame(
        {
            "when": pd.to_datetime(
                ["2025-01-02", "2025-01-01", "2025-01-01"]
            ),
            "reading": [8.1, 2.1, 4.1],
        }
    )

    charts = _chart_kinds(frame)
    line_chart = next(chart for chart in charts if chart.kind == "line")

    assert line_chart.title == "reading over time (mean per date)"
    assert line_chart.figure.axes[0].lines[0].get_ydata() == pytest.approx(
        [3.1, 8.1]
    )


def test_missing_values_create_a_missingness_chart():
    charts = _chart_kinds(
        pd.DataFrame(
            {"reading": [1.0, None, 2.0], "group": ["a", "b", "a"]}
        )
    )

    assert any(chart.title == "Missing values by column" for chart in charts)


def test_identifier_and_constant_columns_are_not_charted():
    frame = pd.DataFrame(
        {
            "record_id": [100, 101, 102, 103],
            "constant": [5, 5, 5, 5],
            "measurement": [1.0, 2.0, 1.5, 3.0],
            "label": ["x", "y", "z", "w"],
        }
    )

    charts = _chart_kinds(frame)

    assert all("record_id" not in chart.title for chart in charts)
    assert all("label" not in chart.title for chart in charts)
    assert all("constant" not in chart.title for chart in charts)
    assert any(chart.title == "Distribution of measurement" for chart in charts)


def test_all_missing_numeric_column_does_not_crash():
    charts = _chart_kinds(
        pd.DataFrame(
            {
                "missing": pd.Series([None, None], dtype="float64"),
                "value": [1.0, 2.0],
            }
        )
    )

    assert all("missing" not in chart.title for chart in charts)


def test_chart_count_is_capped():
    frame = pd.DataFrame(
        {
            f"value_{index}": [float(row % 5 + index) for row in range(20)]
            for index in range(30)
        }
    )

    charts = _chart_kinds(frame)

    assert len(charts) == MAX_CHARTS


def test_rolling_window_adds_a_second_line():
    frame = pd.DataFrame(
        {
            "when": pd.date_range("2025-01-01", periods=4),
            "value": [1.0, 2.0, 1.0, 3.0],
        }
    )

    charts = _chart_kinds(frame, rolling_window=3)
    line_chart = next(chart for chart in charts if chart.kind == "line")

    assert len(line_chart.figure.axes[0].lines) == 2


def test_save_charts_creates_png_files(tmp_path):
    charts = _chart_kinds(pd.DataFrame({"value": [1.0, 2.0, 1.0]}))

    paths = save_charts(charts, tmp_path / "charts")

    assert paths
    assert paths[0].name == "01_distribution_of_value.png"
    assert paths[0].read_bytes().startswith(b"\x89PNG")


def test_chart_building_does_not_create_pyplot_figures():
    charts = _chart_kinds(pd.DataFrame({"value": [1.0, 2.0, 1.0]}))

    assert charts
    assert plt.get_fignums() == []
