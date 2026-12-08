import pandas as pd
import pytest

from src.data.loader import (
    CSVReadError,
    DataFileNotFoundError,
    UnsupportedDataFormatError,
    load_csv,
)


def test_load_csv_supports_configured_encoding_and_delimiter(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "small.csv").write_bytes("name;count\ncafé;2\n".encode("cp1252"))

    result = load_csv(
        "small.csv",
        raw_dir=raw_dir,
        encoding="cp1252",
        delimiter=";",
    )

    assert result.to_dict(orient="records") == [{"name": "café", "count": 2}]


def test_load_csv_can_return_chunks(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "small.csv").write_text("value\n1\n2\n3\n", encoding="utf-8")

    chunks = list(load_csv("small.csv", raw_dir=raw_dir, chunksize=2))

    assert [len(chunk) for chunk in chunks] == [2, 1]
    assert pd.concat(chunks, ignore_index=True)["value"].tolist() == [1, 2, 3]


def test_load_csv_raises_for_missing_file(tmp_path) -> None:
    with pytest.raises(DataFileNotFoundError, match="CSV file not found"):
        load_csv("missing.csv", raw_dir=tmp_path)


def test_load_csv_rejects_non_csv_file(tmp_path) -> None:
    with pytest.raises(UnsupportedDataFormatError, match="Expected a .csv file"):
        load_csv("data.json", raw_dir=tmp_path)


def test_load_csv_raises_for_read_errors(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "encoded.csv").write_bytes("value\ncafé\n".encode("cp1252"))

    with pytest.raises(CSVReadError, match="Unable to read CSV file"):
        load_csv("encoded.csv", raw_dir=raw_dir, encoding="ascii")


def test_load_csv_rejects_invalid_chunksize(tmp_path) -> None:
    with pytest.raises(ValueError, match="chunksize must be a positive integer"):
        load_csv("data.csv", raw_dir=tmp_path, chunksize=0)
