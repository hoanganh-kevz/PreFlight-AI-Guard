"""Khóa test mới, loại toàn bộ mẫu cũ khỏi nguồn chọn test tiếp theo."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd

from src.data.inspect_datasets import file_sha256
from src.data.preprocess_cic import derive_class_mapping
from src.data.validate_dataset import numeric_matrix, remove_conflicts
from src.paths import PROCESSED, QUALITY_REPORTS, RAW

ADVANCED_DATA = PROCESSED / "real_train/advanced"


def prepare_advanced_split() -> dict[str, Any]:
    source = (
        RAW
        / "cicmaldroid2020/feature_vectors_syscallsbinders_frequency_5_Cat.csv"
    )
    inspected = json.loads(
        (QUALITY_REPORTS / "dataset_inspection.json").read_text(
            encoding="utf-8"
        )
    )
    aligned = json.loads(
        (QUALITY_REPORTS / "feature_compatibility.json").read_text(
            encoding="utf-8"
        )
    )
    original = json.loads(
        (PROCESSED / "real_train/schema.json").read_text(encoding="utf-8")
    )
    if inspected["cic_dynamic470"]["sha256"] != file_sha256(source):
        raise ValueError(
            "Nguồn đã đổi; cần kiểm tra dữ liệu trước huấn luyện."
        )
    if aligned["real_v2_external"]["full_model_evaluation_allowed"]:
        raise ValueError("Cần kiểm tra lại đánh giá tương thích bộ ngoài.")
    ADVANCED_DATA.mkdir(parents=True, exist_ok=True)
    manifest_path = ADVANCED_DATA / "schema.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["dataset_sha256"] != file_sha256(
            ADVANCED_DATA / "dataset.npz"
        ):
            raise ValueError("Tập advanced đã thay đổi sau khi khóa.")
        return manifest
    frame = pd.read_csv(source)
    names = [name for name in frame if name != "Class"]
    if names != original["feature_names"]:
        raise ValueError("Không khớp thứ tự lược đồ hành vi 470 chiều.")
    mapping = derive_class_mapping(frame.Class)
    frame["_source_row"] = np.arange(len(frame))
    frame["_family"] = frame.Class.astype(int).map(mapping)
    cleaned, quality = remove_conflicts(frame, names, "Class")
    cleaned["_sample_id"] = cleaned._source_row.map(
        lambda n: f"cic-dynamic-row-{int(n):05d}"
    )
    old = pd.read_csv(PROCESSED / "real_train/split_manifest.csv")
    old_groups = set(old.group_id)
    development_ids = old.loc[old.split == "train", "sample_id"].tolist()
    indexed = cleaned.set_index("_sample_id", drop=False)
    development = indexed.loc[development_ids].copy()
    pool = cleaned.loc[~cleaned._group_id.isin(old_groups)]
    quotas = {"Benign": 200, "Banking": 300, "SMS": 100}
    test_parts = []
    for family, count in quotas.items():
        candidates = pool.loc[pool._family == family]
        if len(candidates) < count:
            raise ValueError(f"Thiếu mẫu test mới thuộc {family}.")
        test_parts.append(candidates.sample(n=count, random_state=42))
    test = pd.concat(test_parts).sample(frac=1, random_state=42)
    if set(test._group_id) & old_groups:
        raise ValueError("Test mới giao với dữ liệu đã dùng trước đây.")
    combined = pd.concat([development, test], ignore_index=True)
    combined["_label"] = (combined._family != "Benign").astype(int)
    split = np.array(["train"] * len(development) + ["test"] * len(test))
    np.savez_compressed(
        ADVANCED_DATA / "dataset.npz",
        features=numeric_matrix(combined, names),
        labels=combined._label.to_numpy(dtype=np.int64),
        families=combined._family.to_numpy(dtype=str),
        groups=combined._group_id.to_numpy(dtype=str),
        sample_ids=combined._sample_id.to_numpy(dtype=str),
        split=split,
    )
    pd.DataFrame(
        {
            "sample_id": combined._sample_id,
            "group_id": combined._group_id,
            "family": combined._family,
            "split": split,
        }
    ).to_csv(ADVANCED_DATA / "split_manifest.csv", index=False)
    manifest = {
        **original,
        "protocol_id": "repeated_cv_v1",
        "seed": 42,
        "dataset_sha256": file_sha256(ADVANCED_DATA / "dataset.npz"),
        "development_samples": len(development),
        "fresh_test_samples": len(test),
        "prior_test_quarantined": int((old.split == "test").sum()),
        "test_excludes_all_prior_3000_groups": True,
        "sample_size": len(combined),
        "study_feature_alignment_validated": True,
        "class_distribution": combined._family.value_counts().to_dict(),
        "quality": quality,
        "cv_seeds": [42, 2026],
        "cv_folds": 3,
        "external_used_for_training": False,
        "split_manifest_sha256": file_sha256(
            ADVANCED_DATA / "split_manifest.csv"
        ),
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    result = prepare_advanced_split()
    print(
        json.dumps(
            {
                key: value
                for key, value in result.items()
                if key != "feature_names"
            },
            ensure_ascii=False,
            indent=2,
        )
    )
