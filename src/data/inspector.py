from typing import Any, Optional

import pandas as pd


def inspect_dataframe(
    data: pd.DataFrame, label_column: Optional[str] = None
) -> dict[str, Any]:
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")
    if label_column is not None and label_column not in data.columns:
        raise ValueError(f"Label column not found: {label_column}")

    summary: dict[str, Any] = {
        "row_count": int(data.shape[0]),
        "column_count": int(data.shape[1]),
        "column_names": [str(column) for column in data.columns],
        "data_types": {
            str(column): str(dtype) for column, dtype in data.dtypes.items()
        },
        "missing_values": {
            str(column): int(count)
            for column, count in data.isna().sum().items()
        },
        "duplicate_row_count": int(data.duplicated().sum()),
    }

    if label_column is not None:
        label_distribution = {}
        for label, count in data[label_column].value_counts(dropna=False).items():
            label_key = None if pd.isna(label) else label
            label_distribution[label_key] = int(count)
        summary["label_distribution"] = label_distribution

    return summary
