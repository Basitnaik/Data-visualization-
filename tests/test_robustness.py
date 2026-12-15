import pandas as pd

from dashboard.application.service import analyze_dataframe, analyze_file
from dashboard.core.visualization import MAX_CHARTS, build_charts


def test_all_text_file_has_no_correlation_or_heatmap(tmp_path):
    path = tmp_path / "text.csv"
    path.write_text(
        "region,weather\nnorth,clear\nsouth,rain\nnorth,clear\n",
        encoding="utf-8",
    )

    result = analyze_file(path)

    assert result.summary.correlation is None
    assert all(chart.kind != "heatmap" for chart in build_charts(result))


def test_file_without_a_date_column_has_no_time_series_chart(tmp_path):
    path = tmp_path / "no-date.csv"
    path.write_text("reading,group\n1.5,a\n2.5,b\n1.5,a\n", encoding="utf-8")

    charts = build_charts(analyze_file(path))

    assert all(chart.kind != "line" for chart in charts)


def test_fully_missing_column_is_removed_without_failure():
    result = analyze_dataframe(
        pd.DataFrame(
            {
                "reading": [1.0, 2.0, 3.0],
                "empty": [None, None, None],
            }
        )
    )

    assert result.cleaned.columns.tolist() == ["reading"]
    assert result.cleaning.empty_columns_removed == ["empty"]


def test_duplicate_column_names_are_normalized_without_failure():
    result = analyze_dataframe(
        pd.DataFrame([[1, 2], [2, 3], [1, 2]], columns=["value", "value"])
    )

    assert result.cleaned.columns.tolist() == ["value", "value_2"]
    assert len(result.summary.profiles) == 2


def test_more_than_one_hundred_columns_respect_chart_cap():
    frame = pd.DataFrame(
        {
            f"measure_{column}": [
                float(row % 5 + column) for row in range(12)
            ]
            for column in range(101)
        }
    )

    charts = build_charts(analyze_dataframe(frame))

    assert len(charts) <= MAX_CHARTS
