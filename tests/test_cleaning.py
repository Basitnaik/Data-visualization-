import pandas as pd

from dashboard.core.cleaning import clean_data


def test_clean_data_preserves_non_string_values_in_mixed_columns():
    frame = pd.DataFrame(
        {"value": pd.Series([7, " keep ", "   "]), "record": [1, 2, 3]}
    )

    cleaned, _ = clean_data(frame)

    assert cleaned["value"].iloc[0] == 7
    assert cleaned["value"].iloc[1] == "keep"
    assert pd.isna(cleaned["value"].iloc[2])


def test_normalized_column_names_remain_unique_when_suffix_already_exists():
    frame = pd.DataFrame([[1, 2, 3]], columns=["a", "a", "a_2"])

    cleaned, report = clean_data(frame)

    assert cleaned.columns.tolist() == ["a", "a_2", "a_2_2"]
    assert len(report.renamed_columns) == 2


def test_duplicate_rows_are_reported_but_kept_by_default():
    frame = pd.DataFrame({"value": [1, 1]})

    cleaned, report = clean_data(frame)

    assert len(cleaned) == 2
    assert report.duplicate_rows_found == 1
    assert report.duplicate_rows_removed == 0


def test_duplicate_rows_can_be_removed_explicitly():
    frame = pd.DataFrame({"value": [1, 1]})

    cleaned, report = clean_data(frame, remove_duplicates=True)

    assert len(cleaned) == 1
    assert report.duplicate_rows_found == 1
    assert report.duplicate_rows_removed == 1
