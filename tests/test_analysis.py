import pandas as pd

from dashboard.core.analysis import summarize


def test_summarize_empty_datetime_column_returns_empty_stats():
    frame = pd.DataFrame({"when": pd.to_datetime([None, None])})

    summary = summarize(frame)

    assert summary.profiles[0].stats == {
        "earliest": None,
        "latest": None,
        "span_days": None,
    }


def test_summarize_empty_numeric_column_does_not_report_zero_sum():
    frame = pd.DataFrame({"value": pd.Series([], dtype="float64")})

    summary = summarize(frame)

    assert summary.profiles[0].stats["sum"] is None
