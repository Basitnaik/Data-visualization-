# Data Analysis Dashboard

Analyze any CSV dataset with a shared Python pipeline that cleans data,
profiles columns, creates charts, and reports explainable insights. Use it
from the command line or the Streamlit web interface. Column names and
business domains are not predefined.

## Setup

Python 3.11 or 3.12 is supported. Create an environment and install the
project:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

For the web interface, install the optional extra:

```bash
python -m pip install -e ".[web]"
```

On Windows, activate the environment with `.venv\Scripts\activate`.

## Use the command line

```bash
data-dashboard path/to/data.csv
data-dashboard path/to/data.csv --output results/
data-dashboard path/to/data.csv --output results/ --charts --rolling-window 7 --json
```

The report includes data-quality counts, inferred column profiles,
correlations when available, and plain-language insights. Use
`python -m dashboard.cli path/to/data.csv` if the console command is not on
your `PATH`.

| Option | Effect |
|---|---|
| `--remove-duplicates` | Remove exact duplicate rows; otherwise report and keep them |
| `--output DIR` | Save `cleaned.csv` and `report.txt` |
| `--charts` | Save PNG charts in `DIR/charts/`; requires `--output` |
| `--rolling-window N` | Overlay a rolling mean on time-series charts; `N` must be at least 2 |
| `--json` | Save a JSON-safe `report.json`; requires `--output` |

CSV exports prefix formula-like text cells (`=`, `+`, `-`, `@`) with an
apostrophe by default. Numeric values are not changed.

## Use the web interface

```bash
streamlit run src/dashboard/interfaces/streamlit_app.py
```

Upload a CSV, review quality metrics, column details, charts, and insights, or
download the cleaned CSV. Raw rows are hidden unless the data-preview option
is selected. The preview is limited to the first 50 rows.

## How column types are detected

Text columns are converted only when all non-empty values parse as the same
type. Otherwise, their text is retained. Type checks are applied in this
order:

| Kind | Detection |
|---|---|
| Boolean | Pandas reads the column as boolean |
| Numeric | Pandas reads the column as numeric, or all text values convert to numeric |
| Date | All non-empty text values parse as dates |
| Categorical | At most 20 distinct non-empty values, with at least one repeated value |
| Text | Any remaining text column |

The cleaner trims surrounding text whitespace, normalizes column names,
removes fully empty rows and columns, and reports missing values. It never
fills missing cells. Duplicate rows are retained unless explicitly removed.

## Explainable insight rules

Insights use fixed, documented rules rather than machine learning:

| Finding | Rule |
|---|---|
| Missing data warning | At least 20% of rows are missing a column value |
| Dominant category | One value occurs in at least 50% of entries |
| Imbalanced boolean | At least 80% of values are `True` or at most 20% are `True` |
| Unusual numeric values | Values outside 1.5 times the interquartile range |
| Strong correlation | Absolute correlation is at least 0.70 and the dataset has at least 10 rows |
| Possible identifier | Every row has a unique text value or unique whole-number value |

Correlation is descriptive and does not imply causation. Identifier detection
is heuristic; review the data before drawing conclusions.

## Project structure

```text
src/dashboard/
├── application/       # Pipeline orchestration and JSON/CSV export
├── core/              # Cleaning, profiling, insights, and chart generation
├── domain/            # Contracts and expected errors
├── infrastructure/    # CSV file and uploaded-byte loading
├── interfaces/        # Streamlit app and pure display presenters
└── cli.py             # Command-line adapter
tests/                 # Unit, integration, and architecture tests
```

## Development

Run the test suite with:

```bash
python -m pytest
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for layer boundaries and extension
guidance.

## Limitations

- CSV files are limited to 50 MB.
- One tabular dataset is read from each file.
- Date conversion requires every non-empty value in a candidate column to parse.
- Identifier detection is heuristic and may misclassify legitimate measurements.
- Correlation insights require at least 10 rows and do not imply causation.
- No missing values are imputed, and duplicate rows are not removed by default.
