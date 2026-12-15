import pandas as pd
import pytest

from dashboard.application.service import analyze_dataframe, analyze_file
from dashboard.domain.errors import DataLoadError


def test_analyze_dataframe_returns_pipeline_results_for_generic_data():
    frame = pd.DataFrame(
        {
            "city": ["A", "B", "C"],
            "temp_c": [12.5, 14.0, 9.5],
            "rain": ["yes", "no", "no"],
        }
    )

    result = analyze_dataframe(frame)

    assert result.cleaned.shape == (3, 3)
    assert result.cleaning.rows_after == 3
    assert result.summary.rows == 3
    assert [profile.kind for profile in result.summary.profiles] == [
        "text",
        "numeric",
        "categorical",
    ]
    assert result.insights


def test_analyze_file_keeps_duplicates_by_default(students_path):
    result = analyze_file(students_path)

    assert len(result.cleaned) == 7
    assert result.cleaning.duplicate_rows_found == 1
    assert result.cleaning.duplicate_rows_removed == 0


def test_analyze_file_removes_duplicates_when_requested(students_path):
    result = analyze_file(students_path, remove_duplicates=True)

    assert len(result.cleaned) == 6
    assert result.cleaning.duplicate_rows_found == 1
    assert result.cleaning.duplicate_rows_removed == 1


def test_analyze_file_propagates_missing_file_error(tmp_path):
    with pytest.raises(DataLoadError, match="File not found"):
        analyze_file(tmp_path / "missing.csv")
