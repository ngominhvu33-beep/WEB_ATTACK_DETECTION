from collections.abc import Iterator
from pathlib import Path
from typing import Optional, Union

import pandas as pd


RAW_DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


class DataLoadError(Exception):
    """Base exception for input data loading errors."""


class DataFileNotFoundError(DataLoadError):
    """Raised when an input file does not exist in the raw data directory."""


class UnsupportedDataFormatError(DataLoadError):
    """Raised when an input file is not a CSV file."""


class CSVReadError(DataLoadError):
    """Raised when a CSV file cannot be decoded or parsed."""


def _chunk_iterator(
    reader: pd.io.parsers.TextFileReader, path: Path
) -> Iterator[pd.DataFrame]:
    try:
        yield from reader
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        OSError,
        UnicodeError,
        ValueError,
        LookupError,
    ) as error:
        raise CSVReadError(f"Unable to read CSV file {path}: {error}") from error
    finally:
        reader.close()


def load_csv(
    filename: Union[str, Path],
    *,
    encoding: str = "utf-8",
    delimiter: str = ",",
    chunksize: Optional[int] = None,
    raw_dir: Path = RAW_DATA_DIR,
) -> Union[pd.DataFrame, Iterator[pd.DataFrame]]:
    if not isinstance(encoding, str) or not encoding:
        raise ValueError("encoding must be a non-empty string")
    if not isinstance(delimiter, str) or not delimiter:
        raise ValueError("delimiter must be a non-empty string")
    if chunksize is not None and (
        isinstance(chunksize, bool)
        or not isinstance(chunksize, int)
        or chunksize <= 0
    ):
        raise ValueError("chunksize must be a positive integer")

    data_root = Path(raw_dir).resolve()
    requested_path = Path(filename)
    path = (
        requested_path if requested_path.is_absolute() else data_root / requested_path
    ).resolve()

    try:
        path.relative_to(data_root)
    except ValueError as error:
        raise DataLoadError(
            f"CSV path must be inside the raw data directory: {path}"
        ) from error

    if path.suffix.lower() != ".csv":
        raise UnsupportedDataFormatError(f"Expected a .csv file: {path}")
    if not path.is_file():
        raise DataFileNotFoundError(f"CSV file not found: {path}")

    try:
        result = pd.read_csv(
            path,
            encoding=encoding,
            sep=delimiter,
            chunksize=chunksize,
        )
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        OSError,
        UnicodeError,
        ValueError,
        LookupError,
    ) as error:
        raise CSVReadError(f"Unable to read CSV file {path}: {error}") from error

    if chunksize is not None:
        return _chunk_iterator(result, path)
    return result
