"""Tests for the CSV loader."""

import pytest
import pandas as pd

from dashboard.domain.errors import DashboardError, DataLoadError, EmptyDataError
from dashboard.infrastructure.csv_loader import load_csv, load_csv_bytes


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


def test_bytes_and_path_load_to_equal_dataframes(simple_path):
    from_bytes = load_csv_bytes(simple_path.read_bytes())

    pd.testing.assert_frame_equal(from_bytes, load_csv(simple_path))


def test_oversized_csv_bytes_are_rejected(monkeypatch):
    monkeypatch.setattr("dashboard.infrastructure.csv_loader.MAX_FILE_SIZE_MB", 0)

    with pytest.raises(DataLoadError, match="limit"):
        load_csv_bytes(b"a\n1\n")


def test_cp1252_csv_bytes_are_decoded():
    data = "name,city\nJosé,Srinagar\n".encode("cp1252")

    assert load_csv_bytes(data)["name"].iloc[0] == "José"