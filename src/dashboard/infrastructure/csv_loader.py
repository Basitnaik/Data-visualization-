"""Load any CSV file into a pandas DataFrame with clear errors."""

import csv
from pathlib import Path

import pandas as pd

from dashboard.domain.errors import DataLoadError, EmptyDataError

MAX_FILE_SIZE_MB = 50

# Tried in order. latin-1 accepts any byte, so it is the last resort.
ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")


def load_csv(path) -> pd.DataFrame:
    """Read a CSV file and return it as a DataFrame."""
    path = Path(path)

    if not path.exists():
        raise DataLoadError(f"File not found: {path}")
    if not path.is_file():
        raise DataLoadError(f"Not a file: {path}")
    if path.suffix.lower() != ".csv":
        raise DataLoadError(f"Expected a .csv file, got '{path.suffix}'")

    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise DataLoadError(
            f"File is {size_mb:.1f} MB; the limit is {MAX_FILE_SIZE_MB} MB"
        )

    df = None
    for encoding in ENCODINGS:
        try:
            # sep=None lets pandas detect comma, semicolon or tab
            df = pd.read_csv(path, encoding=encoding, sep=None, engine="python")
            break
        except UnicodeDecodeError:
            continue  # try the next encoding
        except pd.errors.EmptyDataError as exc:
            raise EmptyDataError("The file is empty.") from exc
        except (pd.errors.ParserError, csv.Error) as exc:
            raise DataLoadError(f"Could not parse the CSV: {exc}") from exc

    if df is None:
        raise DataLoadError("Could not decode the file with any supported encoding.")
    if df.shape[0] == 0:
        raise EmptyDataError("The file has column headers but no data rows.")

    return df