"""Tests for the CSV loader."""

import pytest

from dashboard.domain.errors import DashboardError, DataLoadError, EmptyDataError
from dashboard.infrastructure.csv_loader import load_csv


def test_loads_students(students_path):
    assert load_csv(students_path).shape == (7, 7)


def test_loads_simple(simple_path):
    assert load_csv(simple_path).shape == (10, 5)


def test_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(DataLoadError, match="File not found"):
        load_csv(tmp_path / "nope.csv")


def test_wrong_extension_is_rejected(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("a,b\n1,2\n")
    with pytest.raises(DataLoadError):
        load_csv(path)


def test_empty_file_raises_a_dashboard_error(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(DashboardError):
        load_csv(path)


def test_header_only_file_raises_a_dashboard_error(tmp_path):
    path = tmp_path / "header_only.csv"
    path.write_text("a,b\n")
    with pytest.raises(DashboardError):
        load_csv(path)


def test_semicolon_separated_file_is_detected(tmp_path):
    path = tmp_path / "semi.csv"
    path.write_text("a;b\n1;2\n3;4\n")
    assert load_csv(path).shape == (2, 2)


def test_non_utf8_file_is_decoded(tmp_path):
    path = tmp_path / "latin.csv"
    path.write_bytes("name,city\nJosé,Srinagar\n".encode("cp1252"))
    assert load_csv(path)["name"].iloc[0] == "José"