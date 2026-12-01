"Giữ ngoài hoàn toàn bộ Zenodo; chỉ xác minh nhãn/định danh và lưu kiểm tra."

from __future__ import annotations

import hashlib
import json
from typing import Any

import pandas as pd

from src.data.inspect_datasets import file_sha256
from src.paths import (
    INTERIM,
    METADATA,
    PROCESSED,
    QUALITY_REPORTS,
    RAW,
    create_layout,
)

SOURCE_URL = "https://zenodo.org/records/18627925"
OFFICIAL_MD5 = "92692cf3fbaeef184de3a5eb2ffe2006"


def prepare_external() -> dict[str, Any]:
    create_layout()
    source = RAW / "android_2024_2025/android_malware_dataset.csv"
    frame = pd.read_csv(source)
    required = {"label", "label_text", "sha256", "package_name"}
    if not required.issubset(frame.columns):
        raise ValueError("Thiếu trường nhãn/định danh của dữ liệu ngoài.")
    if not frame.label.isin([0, 1]).all():
        raise ValueError("Nhãn ngoài không phải nhị phân 0/1.")
    expected = frame.label.map({0: "benign", 1: "malware"})
    if not frame.label_text.eq(expected).all():
        raise ValueError("label và label_text mâu thuẫn.")
    if not frame.sha256.astype(str).str.fullmatch(r"[a-fA-F0-9]{64}").all():
        raise ValueError("SHA-256 mẫu không hợp lệ.")
    if frame.sha256.duplicated().any():
        raise ValueError("Có APK trùng SHA-256 trong bộ ngoài.")
    permissions = [column for column in frame if column.startswith("perm_")]
    if not frame[permissions].isin([0, 1]).all().all():
        raise ValueError("Quyền có ô trống hoặc khác giá trị nhị phân.")
    frame.to_csv(
        INTERIM / "android_2024_2025/validated_external.csv", index=False
    )
    frame.to_csv(
        PROCESSED / "external_test/android_2024_2025.csv", index=False
    )
    digest = hashlib.md5(source.read_bytes()).hexdigest()
    report = {
        "source_url": SOURCE_URL,
        "version": "v1",
        "license": "CC-BY-4.0",
        "rows": len(frame),
        "columns": len(frame.columns),
        "class_distribution": frame.label_text.value_counts().to_dict(),
        "sha256": file_sha256(source),
        "md5": digest,
        "official_md5_matches": digest == OFFICIAL_MD5,
        "metadata_description_rows": 59,
        "description_count_mismatch": len(frame) != 59,
        "duplicate_package_names": int(frame.package_name.duplicated().sum()),
        "permission_vector_duplicates": int(
            frame[permissions].duplicated().sum()
        ),
        "analysis_date_range": [
            str(frame.analysis_date.min()),
            str(frame.analysis_date.max()),
        ],
        "role": "external_only",
        "used_for_training_tuning_selection_thresholds": False,
        "applicable_model_evaluation": "pending_feature_compatibility",
        "missing_row_policy": "Không tạo thêm mẫu để khớp mô tả 59.",
        "metadata_leakage_columns": [
            c for c in frame if not c.startswith("perm_")
        ],
    }
    for destination in (
        METADATA / "external_provenance.json",
        QUALITY_REPORTS / "external_preprocessing.json",
    ):
        destination.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    prepare_external()
