"""Tests for the rule-based insights."""

import pandas as pd

from dashboard.core.analysis import summarize
from dashboard.core.cleaning import clean_data
from dashboard.core.insights import generate_insights
from dashboard.infrastructure.csv_loader import load_csv


def _insights(df, **options):
    cleaned, report = clean_data(df, **options)
    return generate_insights(cleaned, summarize(cleaned), report)


def _texts(insights):
    return [i.text for i in insights]


def test_students_with_duplicates_removed(students_path):
    texts = _texts(_insights(load_csv(students_path), remove_duplicates=True))
    assert texts[0] == (
        "The dataset has 6 rows and 7 columns "
        "(3 numeric, 1 text, 1 categorical, 1 date, 1 true/false)."
    )
    assert "Removed 1 duplicate row." in texts
    assert "gpa has 1 missing value (16.7% of rows)." in texts
    assert "department: 'CSE' is the most common value (50.0% of entries)." in texts
    assert "passed is True for 83.3% of rows." in texts
    assert any("student_id: every value is unique" in t for t in texts)
    assert any("name: every value is unique" in t for t in texts)
    assert not any("strongly related" in t for t in texts)


def test_duplicates_kept_by_default_gives_a_warning(students_path):
    insights = _insights(load_csv(students_path))
    warnings = [i.text for i in insights if i.level == "warning"]
    assert len(warnings) == 1
    assert warnings[0].startswith("Found 1 duplicate row but kept them")


def test_simple_data_has_only_three_quiet_insights(simple_path):
    insights = _insights(load_csv(simple_path))
    assert len(insights) == 3
    assert all(i.level == "info" for i in insights)


def test_strong_correlation_is_reported():
    x = [i + 0.5 for i in range(12)]
    df = pd.DataFrame({"x": x, "y": [3 * v + 0.25 for v in x]})
    texts = _texts(_insights(df))
    assert any("x and y are strongly related" in t for t in texts)


def test_correlation_needs_enough_rows():
    x = [i + 0.5 for i in range(5)]
    df = pd.DataFrame({"x": x, "y": [3 * v + 0.25 for v in x]})
    texts = _texts(_insights(df))
    assert not any("strongly related" in t for t in texts)


def test_outlier_is_flagged():
    df = pd.DataFrame({"v": [1.5, 2.5, 2.0, 2.2, 1.8, 100.5]})
    insights = _insights(df)
    assert any(i.level == "warning" and "unusual value" in i.text for i in insights)