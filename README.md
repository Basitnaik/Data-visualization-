# CSV Data Explorer

A general-purpose CSV analysis dashboard for exploring data without assuming
fixed column names or a particular business domain. It provides a local
Streamlit interface and a command-line tool, both powered by the same
cleaning, profiling, charting, and insight pipeline.

## Contents

- [Features](#features)
- [Requirements and installation](#requirements-and-installation)
- [Run the dashboard](#run-the-dashboard)
- [Use the command line](#use-the-command-line)
- [How analysis works](#how-analysis-works)
- [Project structure](#project-structure)
- [Development and tests](#development-and-tests)
- [Limitations](#limitations)

## Features

- Load CSV files with common delimiter and text-encoding fallbacks.
- Search, filter, paginate, and choose visible columns in the data table.
- Clean column names and text whitespace, remove fully empty rows and columns,
  and convert columns to numeric or date types when all non-empty values can
  be converted.
- Review missing values, duplicate rows, column profiles, numeric statistics,
  correlations, and plain-language insights.
- Keep duplicate rows by default, or remove exact duplicates with an explicit
  option. The dashboard keeps the uploaded table visible and adds a separate
  **Deduplicated** table when duplicate removal is enabled.
- Explore automatic charts or select a suitable chart type: bar, histogram,
  pie, donut, line, area, and correlation heatmap.
- Add a rolling-average line to eligible time-series charts to make trends
  easier to see.
- Export cleaned CSV data and reports as text or JSON. Formula-like text in CSV
  exports is prefixed safely by default; numeric values are unchanged.

## Requirements and installation

- Python 3.11 or 3.12
- pip

Create and activate a virtual environment, then install the project with its
web and development dependencies:

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell (run instead of the command above)
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -e ".[dev,web]"
```

If you only need the command-line tool, install the development extra without
the web extra:

```bash
python -m pip install -e ".[dev]"
```

## Run the dashboard

From the project directory, with the virtual environment activated:

```bash
streamlit run src/dashboard/interfaces/streamlit_app.py
```

Open the local address printed by Streamlit (usually
`http://localhost:8501`) in your browser. The app processes the uploaded CSV
in the local Streamlit process and accepts files up to 50 MB.

### Dashboard tabs

| Tab | What it shows |
|---|---|
| **Table** | Uploaded rows with search, filters, pagination, and column visibility controls |
| **Deduplicated** | Cleaned rows after duplicate removal; appears when **Remove exact duplicate rows** is enabled |
| **JSON Tree** | A preview of the first 100 cleaned records |
| **Chart** | Automatic charts or a user-selected chart type, when supported by the columns |
| **Statistics** | Numeric summaries, correlations, and generated insights |
| **Schema** | Detected column types, missing values, and duplicate counts |
| **Raw** | A preview of the first 50 rows loaded from the CSV |

Chart options depend on the dataset. For example, line and area charts require
a date column and a numeric column. Pie and donut charts show the most frequent
categories and group the remaining categories as **Other**.

**Time-series smoothing** overlays a rolling mean; it does not change the
underlying table or exported data. Its window is the number of date
observations included in each average. Repeated rows for the same date are
averaged first.

## Use the command line

The `data-dashboard` command is installed with the package:

```bash
data-dashboard path/to/data.csv
data-dashboard path/to/data.csv --output results/
data-dashboard path/to/data.csv --output results/ --remove-duplicates --charts --rolling-window 7 --json
```

The report is printed to the terminal. When `--output` is supplied, the tool
also writes `cleaned.csv` and `report.txt` to that directory.

| Option | Description |
|---|---|
| `--remove-duplicates` | Remove exact duplicate rows; otherwise report and keep them |
| `--output DIR` | Save the cleaned CSV and text report to `DIR` |
| `--charts` | Save automatically generated PNG charts under `DIR/charts/`; requires `--output` |
| `--rolling-window N` | Add a rolling mean to eligible time-series charts; `N` must be at least 2 |
| `--json` | Also save a JSON report as `DIR/report.json`; requires `--output` |

If the console command is not on your `PATH`, run the module instead:

```bash
python -m dashboard.cli path/to/data.csv
```

## How analysis works

### Cleaning and type detection

The cleaning pipeline does not modify the input DataFrame. It normalizes column
names, trims surrounding whitespace in text cells, treats blank text as
missing, removes fully empty rows and columns, and attempts conservative type
conversion. A text column is converted to numeric or date values only when all
of its non-empty values can be parsed as that type. Missing values are
reported, not filled.

Duplicate detection is performed after these cleaning and conversion steps.
Rows are retained unless duplicate removal is explicitly enabled.

The profiler classifies columns as boolean, numeric, date, categorical, or
text. A text-like column is considered categorical when it has at most 20
distinct non-empty values and at least one repeated value; otherwise, it
remains text.

### Explainable insights

Insights use explicit statistical rules rather than machine learning:

| Finding | Rule |
|---|---|
| Missing data warning | At least 20% of rows are missing a value in a column |
| Dominant category | One category occurs in at least 50% of entries |
| Imbalanced boolean | At least 80% of values are `True`, or at most 20% are `True` |
| Unusual numeric values | Values outside 1.5 times the interquartile range |
| Strong correlation | Absolute correlation is at least 0.70 and the dataset has at least 10 rows |
| Possible identifier | Every row has a unique text value or whole-number value |

Identifier detection is heuristic. Correlation is descriptive and does not
show that one variable causes another.

## Project structure

```text
src/dashboard/
├── application/       # Analysis orchestration and export
├── core/              # Cleaning, profiling, insights, and visualization
├── domain/            # Data contracts and expected errors
├── infrastructure/    # CSV loading
├── interfaces/        # Streamlit app and presentation helpers
└── cli.py             # Command-line interface
tests/                 # Unit, integration, and architecture tests
```

The application service provides the shared analysis pipeline. The CLI and
Streamlit app are separate interfaces over that service. See
[ARCHITECTURE.md](ARCHITECTURE.md) for layer boundaries and extension
guidance.

## Development and tests

Install the development dependencies if you have not already:

```bash
python -m pip install -e ".[dev]"
```

Run the test suite:

```bash
python -m pytest
```

## Limitations

- Input is limited to CSV files up to 50 MB.
- One tabular dataset is read from each file.
- Date conversion requires all non-empty values in a candidate column to parse.
- Duplicate removal is opt-in and does not happen by default.
- Identifier detection and inferred column types are heuristics; review them
  before using the results for decisions.
- No missing values are imputed, and correlations do not imply causation.
