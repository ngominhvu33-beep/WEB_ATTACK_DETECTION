import pandas as pd
import pytest

from src.data.dataset_audit import (
    ATTACK_LABELS,
    LABEL_COLUMNS,
    NORMAL_LABEL,
    DatasetAuditError,
    audit_dataset,
)


def _write_test_dataset(path) -> None:
    rows = []
    normal_row = {
        "timestamp": "17/Jul/2020:11:23:34 +0000",
        "request_http_method": "GET",
        "request_http_request": "/normal",
        "request_user_agent": "test-agent",
        "request_cookie": None,
        "constant_column": "same",
        "all_null_column": None,
    }
    for column in LABEL_COLUMNS:
        normal_row[column] = 0
    normal_row[NORMAL_LABEL] = 1
    normal_row[ATTACK_LABELS[7]] = None
    rows.append(normal_row)

    multi_attack_row = {
        "timestamp": "not-a-timestamp",
        "request_http_method": "POST",
        "request_http_request": "/attack",
        "request_user_agent": "test-agent",
        "request_cookie": None,
        "constant_column": "same",
        "all_null_column": None,
    }
    for column in LABEL_COLUMNS:
        multi_attack_row[column] = 0
    multi_attack_row[ATTACK_LABELS[0]] = 1
    multi_attack_row[ATTACK_LABELS[1]] = 1
    rows.append(multi_attack_row)
    rows.append(dict(multi_attack_row))

    conflict_row = dict(multi_attack_row)
    conflict_row["timestamp"] = "18/Jul/2020:11:23:34 +0000"
    conflict_row[ATTACK_LABELS[0]] = 0
    conflict_row[ATTACK_LABELS[1]] = 0
    conflict_row[ATTACK_LABELS[4]] = 1
    conflict_row[ATTACK_LABELS[9]] = "2"
    conflict_row[NORMAL_LABEL] = 1
    rows.append(conflict_row)

    pd.DataFrame(rows).to_csv(path, index=False)


def test_audit_dataset_reports_labels_timestamps_duplicates_and_columns(
    tmp_path,
) -> None:
    dataset_path = tmp_path / "small.csv"
    _write_test_dataset(dataset_path)

    report = audit_dataset(dataset_path, chunksize=2)

    assert report["row_count"] == 4
    assert report["column_count"] == 21
    assert report["label_values"][ATTACK_LABELS[7]]["nan_count"] == 1
    assert report["label_values"][ATTACK_LABELS[9]]["non_binary_count"] == 1
    assert report["label_values"][ATTACK_LABELS[9]]["common_non_binary_values"] == [
        {"value": "2", "count": 1}
    ]
    assert report["label_consistency"]["normal_only"] == 1
    assert report["label_consistency"]["attack_only"] == 2
    assert report["label_consistency"]["normal_and_attack"] == 1
    assert report["label_consistency"]["no_label"] == 0
    assert report["attack_count_distribution"] == {
        str(count): expected
        for count, expected in {
            0: 1,
            1: 1,
            2: 2,
            **{count: 0 for count in range(3, 14)},
        }.items()
    }
    assert report["multi_attack_rows"]["record_numbers"] == [2, 3]
    assert report["invalid_timestamps"]["records"] == [
        {"record_number": 2, "value": "not-a-timestamp"},
        {"record_number": 3, "value": "not-a-timestamp"},
    ]
    assert report["exact_duplicates"]["duplicate_groups"] == 1
    assert report["exact_duplicates"]["duplicate_rows_after_first"] == 1
    assert report["request_duplicates"]["duplicate_groups"] == 1
    assert report["request_duplicates"]["duplicate_rows_after_first"] == 2
    assert report["request_duplicates"]["rows_in_duplicate_groups"] == 3
    assert report["column_cardinality"]["constant_columns"]["constant_column"] == "same"
    assert report["column_cardinality"]["constant_columns"][ATTACK_LABELS[2]] == "0"
    assert set(report["column_cardinality"]["all_null_columns"]) == {
        "request_cookie",
        "all_null_column",
    }
    assert report["missing_values_by_column"]["all_null_column"] == 4


def test_audit_dataset_rejects_missing_required_label_column(tmp_path) -> None:
    dataset_path = tmp_path / "incomplete.csv"
    pd.DataFrame(
        {
            "timestamp": ["17/Jul/2020:11:23:34 +0000"],
            NORMAL_LABEL: [1],
        }
    ).to_csv(dataset_path, index=False)

    with pytest.raises(DatasetAuditError, match="missing required columns"):
        audit_dataset(dataset_path, chunksize=1)


def test_audit_dataset_rejects_invalid_chunksize(tmp_path) -> None:
    with pytest.raises(ValueError, match="chunksize must be a positive integer"):
        audit_dataset(tmp_path / "unused.csv", chunksize=0)
