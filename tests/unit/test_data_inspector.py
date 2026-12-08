import pandas as pd
import pytest

from src.data.inspector import inspect_dataframe


def test_inspect_dataframe_reports_shape_missing_duplicates_and_label_counts() -> None:
    data = pd.DataFrame(
        {
            "category": ["normal", "normal", None, "attack"],
            "score": [0.2, 0.2, 0.5, None],
        }
    )

    summary = inspect_dataframe(data, label_column="category")

    assert summary["row_count"] == 4
    assert summary["column_count"] == 2
    assert summary["column_names"] == ["category", "score"]
    assert summary["data_types"] == {
        column: str(dtype) for column, dtype in data.dtypes.items()
    }
    assert summary["missing_values"] == {"category": 1, "score": 1}
    assert summary["duplicate_row_count"] == 1
    assert summary["label_distribution"] == {
        "normal": 2,
        "attack": 1,
        None: 1,
    }


def test_inspect_dataframe_omits_label_distribution_without_label_column() -> None:
    summary = inspect_dataframe(pd.DataFrame({"value": [1, 2]}))

    assert "label_distribution" not in summary


def test_inspect_dataframe_rejects_unknown_label_column() -> None:
    with pytest.raises(ValueError, match="Label column not found"):
        inspect_dataframe(pd.DataFrame({"value": [1]}), label_column="label")
