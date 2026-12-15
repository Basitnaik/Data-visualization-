import pandas as pd

from dashboard.application.service import analyze_dataframe
from dashboard.interfaces.presenters import (
    cleaned_csv_bytes,
    profiles_to_frame,
    quality_metrics,
)


def test_quality_metrics_return_expected_values():
    result = analyze_dataframe(
        pd.DataFrame(
            {
                "reading": [1.0, None, 2.0],
                "group": ["a", "b", "a"],
            }
        )
    )

    assert quality_metrics(result) == {
        "rows": 3,
        "columns": 2,
        "missing": 1,
        "duplicates_found": 0,
        "duplicates_removed": 0,
    }


def test_profiles_to_frame_has_display_columns_and_numeric_details():
    result = analyze_dataframe(
        pd.DataFrame({"reading": [1.0, 3.0, 2.0], "group": ["a", "b", "a"]})
    )

    profiles = profiles_to_frame(result.summary)

    assert profiles.columns.tolist() == [
        "column",
        "kind",
        "values",
        "missing",
        "unique",
        "details",
    ]
    assert profiles.loc[profiles["column"] == "reading", "details"].item() == (
        "mean 2.00, min 1.00, max 3.00"
    )
    assert profiles.loc[profiles["column"] == "group", "details"].item() == "top: a (2)"


def test_cleaned_csv_bytes_are_utf8_without_index():
    result = analyze_dataframe(pd.DataFrame({"city": ["Zürich"], "reading": [1.5]}))

    data = cleaned_csv_bytes(result)

    assert data == "city,reading\nZürich,1.5\n".encode("utf-8")


def test_csv_export_sanitizes_formula_like_text_but_not_numeric_values():
    result = analyze_dataframe(
        pd.DataFrame(
            {
                "text": ["=1+1", "+command", "-text", "@name", "ordinary"],
                "number": [-1.0, 2.0, 3.0, 4.0, 5.0],
            }
        )
    )

    sanitized = cleaned_csv_bytes(result).decode("utf-8")
    unsanitized = cleaned_csv_bytes(result, sanitize=False).decode("utf-8")

    assert "'=1+1,-1.0" in sanitized
    assert "'+command,2.0" in sanitized
    assert "'-text,3.0" in sanitized
    assert "'@name,4.0" in sanitized
    assert "ordinary,5.0" in sanitized
    assert "'=1+1" not in unsanitized
    assert "=1+1,-1.0" in unsanitized
