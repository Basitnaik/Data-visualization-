"""Load any CSV file into a pandas DataFrame with clear errors."""

import csv
from io import BytesIO
from pathlib import Path
from typing import Callable

import pandas as pd

from dashboard.domain.errors import DataLoadError, EmptyDataError

MAX_FILE_SIZE_MB = 50

# Tried in order. latin-1 accepts any byte, so it is the last resort.
ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")


def _delimiter_sniffer_failed(
    source_factory: Callable[[], str | Path | BytesIO], encoding: str
) -> bool:
    source = source_factory()
    if isinstance(source, BytesIO):
        sample = source.read(8192)
    else:
        with Path(source).open("rb") as file:
            sample = file.read(8192)
    try:
        csv.Sniffer().sniff(sample.decode(encoding))
    except UnicodeDecodeError:
        return False
    except csv.Error:
        return True
    return False


def _read_with_fallbacks(
    source_factory: Callable[[], str | Path | BytesIO],
) -> pd.DataFrame:
    df = None
    for encoding in ENCODINGS:
        try:
            df = pd.read_csv(
                source_factory(), encoding=encoding, sep=None, engine="python"
            )
            if _delimiter_sniffer_failed(source_factory, encoding):
                df = pd.read_csv(
                    source_factory(), encoding=encoding, sep=",", engine="python"
                )
            break
        except UnicodeDecodeError:
            continue
        except pd.errors.EmptyDataError as exc:
            raise EmptyDataError("The file is empty.") from exc
        except (pd.errors.ParserError, csv.Error) as exc:
            raise DataLoadError(f"Could not parse the CSV: {exc}") from exc

    if df is None:
        raise DataLoadError("Could not decode the file with any supported encoding.")
    if df.shape[0] == 0:
        raise EmptyDataError("The file has column headers but no data rows.")
    return df


def _validate_size(size_bytes: int) -> None:
    size_mb = size_bytes / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise DataLoadError(
            f"File is {size_mb:.1f} MB; the limit is {MAX_FILE_SIZE_MB} MB"
        )


def load_csv(path: str | Path) -> pd.DataFrame:
    """Read a CSV file and return it as a DataFrame."""
    path = Path(path)

    if not path.exists():
        raise DataLoadError(f"File not found: {path}")
    if not path.is_file():
        raise DataLoadError(f"Not a file: {path}")
    if path.suffix.lower() != ".csv":
        raise DataLoadError(f"Expected a .csv file, got '{path.suffix}'")

    _validate_size(path.stat().st_size)
    return _read_with_fallbacks(lambda: path)


def load_csv_bytes(data: bytes) -> pd.DataFrame:
    """Read CSV bytes, such as a browser upload, into a DataFrame."""
    _validate_size(len(data))
    return _read_with_fallbacks(lambda: BytesIO(data))