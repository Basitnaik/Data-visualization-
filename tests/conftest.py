"""Shared test setup."""

from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def students_path():
    return FIXTURES / "sample_students.csv"


@pytest.fixture
def simple_path():
    return FIXTURES / "simple.csv"