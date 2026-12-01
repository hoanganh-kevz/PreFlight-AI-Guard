"""Lược đồ số, hash vector và loại nhóm trùng có nhãn mâu thuẫn."""

from __future__ import annotations

import hashlib
from typing import Any

import numpy as np
import pandas as pd


def numeric_matrix(frame: pd.DataFrame, names: list[str]) -> np.ndarray:
    if not names or len(set(names)) != len(names):
        raise ValueError("Danh sách đặc trưng phải không trống và duy nhất.")
    if not set(names).issubset(frame.columns):
        raise ValueError("Thiếu đặc trưng; không tự điền bằng 0.")
    matrix = frame.loc[:, names].apply(pd.to_numeric, errors="raise")
    values = matrix.to_numpy(dtype=np.float32)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError(
            "Đặc trưng có ô trống, giá trị âm hoặc không hữu hạn."
        )
    return values


def feature_hashes(values: np.ndarray) -> pd.Series:
    canonical = np.ascontiguousarray(values, dtype="<f4")
    return pd.Series(
        [hashlib.sha256(row.tobytes()).hexdigest() for row in canonical],
        dtype="str",
    )


def remove_conflicts(
    frame: pd.DataFrame, names: list[str], label: str
) -> tuple[pd.DataFrame, dict[str, Any]]:
    values = numeric_matrix(frame, names)
    working = frame.copy()
    working["_group_id"] = feature_hashes(values).to_numpy()
    diversity = working.groupby("_group_id")[label].nunique(dropna=False)
    conflicts = set(diversity[diversity > 1].index)
    bad = working._group_id.isin(conflicts)
    cleaned = working.loc[~bad].drop_duplicates("_group_id").copy()
    return cleaned, {
        "input_rows": len(frame),
        "conflicting_groups": len(conflicts),
        "conflicting_rows_removed": int(bad.sum()),
        "same_label_duplicates_removed": int((~bad).sum() - len(cleaned)),
        "remaining_rows": len(cleaned),
        "grouping_basis": "SHA-256 của vector float32, không phải hash APK.",
    }
