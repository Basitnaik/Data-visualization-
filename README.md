# Data Analysis Dashboard

A Python project for loading, cleaning, and profiling CSV datasets. The current
core provides a CSV loader, a cleaning report, per-column statistics, and
numeric-column correlations. The project is currently a data-processing core;
charts and a user-facing dashboard are not implemented yet.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

## Current API

```python
from dashboard.core.analysis import summarize
from dashboard.core.cleaning import clean_data
from dashboard.infrastructure.csv_loader import load_csv

raw = load_csv("tests/fixtures/sample.csv")
cleaned, cleaning_report = clean_data(raw)
summary = summarize(cleaned)
```

`clean_data` reports exact duplicate rows without removing them by default.
Pass `remove_duplicates=True` only when dropping identical records is
appropriate for the dataset.

## Development

```bash
python -m pytest
```

Sample CSVs are in `tests/fixtures/`. Add focused tests for cleaning,
profiling, and data-loading behavior as the core grows.