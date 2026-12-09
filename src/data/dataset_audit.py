import argparse
import hashlib
import json
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "data_capec_multilabel.csv"
DEFAULT_CHUNKSIZE = 20_000
NORMAL_LABEL = "000 - Normal"
ATTACK_LABELS = (
    "272 - Protocol Manipulation",
    "242 - Code Injection",
    "88 - OS Command Injection",
    "126 - Path Traversal",
    "66 - SQL Injection",
    "16 - Dictionary-based Password Attack",
    "310 - Scanning for Vulnerable Software",
    "153 - Input Data Manipulation",
    "248 - Command Injection",
    "274 - HTTP Verb Tampering",
    "194 - Fake the Source of Data",
    "34 - HTTP Response Splitting",
    "33 - HTTP Request Smuggling",
)
LABEL_COLUMNS = (NORMAL_LABEL,) + ATTACK_LABELS
TIMESTAMP_FORMAT = "%d/%b/%Y:%H:%M:%S %z"
INVALID_VALUE_EXAMPLE_LIMIT = 10


class DatasetAuditError(Exception):
    """Raised when a dataset cannot be audited with the expected schema."""


def _canonical_row(values: Iterable[Any]) -> bytes:
    normalized = [None if pd.isna(value) else str(value) for value in values]
    return json.dumps(
        normalized, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")


def _fingerprints(rows: Iterable[Iterable[Any]]) -> Iterable[tuple[bytes]]:
    for row in rows:
        yield (hashlib.blake2b(_canonical_row(row), digest_size=32).digest(),)


def _add_fingerprints(
    connection: sqlite3.Connection,
    table: str,
    rows: Iterable[Iterable[Any]],
) -> None:
    connection.executemany(
        f"""
        INSERT INTO {table} (fingerprint, occurrences)
        VALUES (?, 1)
        ON CONFLICT(fingerprint)
        DO UPDATE SET occurrences = occurrences + 1
        """,
        _fingerprints(rows),
    )


def _duplicate_summary(
    connection: sqlite3.Connection, table: str
) -> dict[str, int]:
    groups, redundant_rows, rows_in_groups = connection.execute(
        f"""
        SELECT
            COUNT(*),
            COALESCE(SUM(occurrences - 1), 0),
            COALESCE(SUM(occurrences), 0)
        FROM {table}
        WHERE occurrences > 1
        """
    ).fetchone()
    return {
        "duplicate_groups": int(groups),
        "duplicate_rows_after_first": int(redundant_rows),
        "rows_in_duplicate_groups": int(rows_in_groups),
    }


def _constant_column_summary(
    columns: Sequence[str],
    first_values: dict[str, Optional[str]],
    has_value: dict[str, bool],
    varies: dict[str, bool],
) -> dict[str, Any]:
    low_cardinality = {}
    constant_columns = {}
    all_null_columns = []

    for column in columns:
        if varies[column]:
            continue
        if not has_value[column]:
            low_cardinality[column] = {
                "distinct_non_missing_values": 0,
                "value": None,
            }
            all_null_columns.append(column)
            continue

        value = first_values[column]
        low_cardinality[column] = {
            "distinct_non_missing_values": 1,
            "value": value,
        }
        constant_columns[column] = value

    return {
        "constant_columns": constant_columns,
        "all_null_columns": all_null_columns,
        "low_cardinality_columns": low_cardinality,
    }


def audit_dataset(
    path: Path = DEFAULT_DATASET_PATH,
    *,
    chunksize: int = DEFAULT_CHUNKSIZE,
    label_columns: Sequence[str] = LABEL_COLUMNS,
    timestamp_column: str = "timestamp",
    request_columns: Optional[Sequence[str]] = None,
) -> dict[str, Any]:
    """Audit a CSV incrementally without modifying the source file."""
    if isinstance(chunksize, bool) or not isinstance(chunksize, int) or chunksize <= 0:
        raise ValueError("chunksize must be a positive integer")

    dataset_path = Path(path).resolve()
    if dataset_path.suffix.lower() != ".csv":
        raise DatasetAuditError(f"Expected a .csv file: {dataset_path}")
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    try:
        columns = list(pd.read_csv(dataset_path, nrows=0, dtype=str).columns)
    except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise DatasetAuditError(
            f"Unable to read CSV header from {dataset_path}: {error}"
        ) from error

    required_columns = set(label_columns) | {timestamp_column}
    missing_columns = sorted(required_columns.difference(columns))
    if missing_columns:
        raise DatasetAuditError(
            "Dataset is missing required columns: " + ", ".join(missing_columns)
        )

    if request_columns is None:
        selected_request_columns = [
            column for column in columns if column.startswith("request_")
        ]
    else:
        selected_request_columns = list(request_columns)
        missing_request_columns = sorted(
            set(selected_request_columns).difference(columns)
        )
        if missing_request_columns:
            raise DatasetAuditError(
                "Dataset is missing request columns: "
                + ", ".join(missing_request_columns)
            )

    missing_counts = {column: 0 for column in columns}
    label_nan_counts = {column: 0 for column in label_columns}
    label_invalid_counts = {column: 0 for column in label_columns}
    positive_label_counts = {column: 0 for column in label_columns}
    attack_count_distribution: Counter[int] = Counter()
    consistency_counts = {
        "normal_only": 0,
        "attack_only": 0,
        "normal_and_attack": 0,
        "no_label": 0,
        "rows_with_invalid_label_values": 0,
    }
    invalid_timestamps = []
    multi_attack_record_numbers = []
    rows_processed = 0

    first_values: dict[str, Optional[str]] = {column: None for column in columns}
    has_value = {column: False for column in columns}
    varies = {column: False for column in columns}

    with tempfile.TemporaryDirectory(prefix="web_attack_dataset_audit_") as temp_dir:
        database_path = Path(temp_dir) / "fingerprints.sqlite3"
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA journal_mode = OFF")
            connection.execute("PRAGMA synchronous = OFF")
            connection.execute("PRAGMA temp_store = FILE")
            connection.execute(
                """
                CREATE TABLE exact_rows (
                    fingerprint BLOB PRIMARY KEY,
                    occurrences INTEGER NOT NULL
                ) WITHOUT ROWID
                """
            )
            connection.execute(
                """
                CREATE TABLE request_rows (
                    fingerprint BLOB PRIMARY KEY,
                    occurrences INTEGER NOT NULL
                ) WITHOUT ROWID
                """
            )
            connection.execute(
                """
                CREATE TABLE invalid_label_values (
                    label TEXT NOT NULL,
                    value TEXT NOT NULL,
                    occurrences INTEGER NOT NULL,
                    PRIMARY KEY (label, value)
                ) WITHOUT ROWID
                """
            )

            try:
                reader = pd.read_csv(
                    dataset_path,
                    chunksize=chunksize,
                    dtype=str,
                )
                try:
                    for chunk in reader:
                        chunk_rows = len(chunk)
                        if list(chunk.columns) != columns:
                            raise DatasetAuditError(
                                "CSV columns changed while reading the dataset"
                            )

                        missing_in_chunk = chunk.isna().sum()
                        for column, count in missing_in_chunk.items():
                            missing_counts[column] += int(count)

                        for column in columns:
                            if varies[column]:
                                continue
                            values = chunk[column].dropna()
                            if values.empty:
                                continue
                            if not has_value[column]:
                                first_values[column] = str(values.iloc[0])
                                has_value[column] = True
                            if not values.eq(first_values[column]).all():
                                varies[column] = True

                        numeric_labels = {}
                        invalid_rows = pd.Series(False, index=chunk.index)
                        invalid_value_batches = []
                        for column in label_columns:
                            values = chunk[column]
                            numeric_values = pd.to_numeric(values, errors="coerce")
                            missing_mask = values.isna()
                            valid_mask = numeric_values.isin((0, 1))
                            invalid_mask = ~missing_mask & ~valid_mask

                            label_nan_counts[column] += int(missing_mask.sum())
                            invalid_count = int(invalid_mask.sum())
                            label_invalid_counts[column] += invalid_count
                            invalid_rows |= invalid_mask
                            positive_label_counts[column] += int(
                                numeric_values.eq(1).sum()
                            )
                            numeric_labels[column] = numeric_values

                            if invalid_count:
                                value_counts = values[invalid_mask].value_counts()
                                invalid_value_batches.extend(
                                    (column, str(value), int(count))
                                    for value, count in value_counts.items()
                                )

                        if invalid_value_batches:
                            connection.executemany(
                                """
                                INSERT INTO invalid_label_values
                                    (label, value, occurrences)
                                VALUES (?, ?, ?)
                                ON CONFLICT(label, value)
                                DO UPDATE SET occurrences =
                                    occurrences + excluded.occurrences
                                """,
                                invalid_value_batches,
                            )

                        normal_positive = numeric_labels[NORMAL_LABEL].eq(1)
                        attack_positive = pd.DataFrame(
                            {
                                column: numeric_labels[column].eq(1)
                                for column in label_columns
                                if column != NORMAL_LABEL
                            },
                            index=chunk.index,
                        )
                        attack_counts = attack_positive.sum(axis=1)
                        has_attack = attack_counts.gt(0)
                        consistency_counts["normal_only"] += int(
                            (normal_positive & ~has_attack).sum()
                        )
                        consistency_counts["attack_only"] += int(
                            (~normal_positive & has_attack).sum()
                        )
                        consistency_counts["normal_and_attack"] += int(
                            (normal_positive & has_attack).sum()
                        )
                        consistency_counts["no_label"] += int(
                            (~normal_positive & ~has_attack).sum()
                        )
                        consistency_counts["rows_with_invalid_label_values"] += int(
                            invalid_rows.sum()
                        )

                        chunk_start = rows_processed
                        for offset, attack_count in enumerate(
                            attack_counts.tolist(), start=1
                        ):
                            count = int(attack_count)
                            attack_count_distribution[count] += 1
                            if count > 1:
                                multi_attack_record_numbers.append(
                                    chunk_start + offset
                                )

                        timestamps = pd.to_datetime(
                            chunk[timestamp_column],
                            format=TIMESTAMP_FORMAT,
                            errors="coerce",
                            utc=True,
                        )
                        for offset, invalid in enumerate(
                            timestamps.isna().tolist(), start=1
                        ):
                            if invalid:
                                raw_timestamp = chunk[timestamp_column].iloc[offset - 1]
                                invalid_timestamps.append(
                                    {
                                        "record_number": chunk_start + offset,
                                        "value": (
                                            None
                                            if pd.isna(raw_timestamp)
                                            else str(raw_timestamp)
                                        ),
                                    }
                                )

                        _add_fingerprints(
                            connection,
                            "exact_rows",
                            chunk.itertuples(index=False, name=None),
                        )
                        if selected_request_columns:
                            _add_fingerprints(
                                connection,
                                "request_rows",
                                chunk[selected_request_columns].itertuples(
                                    index=False, name=None
                                ),
                            )

                        rows_processed += chunk_rows
                        connection.commit()
                finally:
                    reader.close()
            except (
                OSError,
                UnicodeError,
                pd.errors.ParserError,
                pd.errors.EmptyDataError,
                ValueError,
            ) as error:
                if isinstance(error, DatasetAuditError):
                    raise
                raise DatasetAuditError(
                    f"Unable to read dataset {dataset_path}: {error}"
                ) from error

            invalid_label_details = {}
            for column in label_columns:
                distinct_invalid_values = connection.execute(
                    "SELECT COUNT(*) FROM invalid_label_values WHERE label = ?",
                    (column,),
                ).fetchone()[0]
                common_values = connection.execute(
                    """
                    SELECT value, occurrences
                    FROM invalid_label_values
                    WHERE label = ?
                    ORDER BY occurrences DESC, value
                    LIMIT ?
                    """,
                    (column, INVALID_VALUE_EXAMPLE_LIMIT),
                ).fetchall()
                invalid_label_details[column] = {
                    "non_binary_count": label_invalid_counts[column],
                    "nan_count": label_nan_counts[column],
                    "positive_count": positive_label_counts[column],
                    "distinct_non_binary_values": int(distinct_invalid_values),
                    "common_non_binary_values": [
                        {"value": value, "count": int(count)}
                        for value, count in common_values
                    ],
                }

            exact_duplicate_summary = _duplicate_summary(connection, "exact_rows")
            request_duplicate_summary = _duplicate_summary(
                connection, "request_rows"
            )
        finally:
            connection.close()

    consistency_counts["row_partition_count"] = (
        consistency_counts["normal_only"]
        + consistency_counts["attack_only"]
        + consistency_counts["normal_and_attack"]
        + consistency_counts["no_label"]
    )

    return {
        "dataset_path": str(dataset_path),
        "chunksize": chunksize,
        "row_count": rows_processed,
        "column_count": len(columns),
        "label_columns": list(label_columns),
        "label_values": invalid_label_details,
        "label_consistency": consistency_counts,
        "attack_count_distribution": {
            str(count): attack_count_distribution.get(count, 0)
            for count in range(len(label_columns))
        },
        "multi_attack_rows": {
            "count": len(multi_attack_record_numbers),
            "record_number_basis": (
                "1-based logical CSV data record; header excluded"
            ),
            "record_numbers": multi_attack_record_numbers,
        },
        "invalid_timestamps": {
            "count": len(invalid_timestamps),
            "record_number_basis": (
                "1-based logical CSV data record; header excluded"
            ),
            "records": invalid_timestamps,
        },
        "exact_duplicates": {
            **exact_duplicate_summary,
            "comparison": "all parsed CSV columns",
            "fingerprint": "BLAKE2b-256",
        },
        "request_duplicates": {
            **request_duplicate_summary,
            "comparison": "all columns beginning with request_",
            "columns": selected_request_columns,
            "fingerprint": "BLAKE2b-256",
        },
        "column_cardinality": _constant_column_summary(
            columns, first_values, has_value, varies
        ),
        "missing_values_by_column": missing_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audit dataset quality using bounded-memory CSV chunks."
    )
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="CSV file to audit (defaults to the SR-BH 2020 project dataset)",
    )
    parser.add_argument(
        "--chunksize",
        type=int,
        default=DEFAULT_CHUNKSIZE,
        help=f"Rows per chunk (default: {DEFAULT_CHUNKSIZE})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path for writing the JSON report",
    )
    arguments = parser.parse_args()

    report = audit_dataset(arguments.path, chunksize=arguments.chunksize)
    rendered_report = json.dumps(report, ensure_ascii=False, indent=2)
    if arguments.output is None:
        print(rendered_report)
    else:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(rendered_report + "\n", encoding="utf-8")
        print(f"Audit report written to {arguments.output}")


if __name__ == "__main__":
    main()
