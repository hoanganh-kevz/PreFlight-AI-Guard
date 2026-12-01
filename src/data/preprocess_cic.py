"Chuẩn bị CIC có nhãn ngay trong bảng hành vi, không ghép static theo dòng."

from __future__ import annotations

import argparse
import json
from typing import Any

import numpy as np
import pandas as pd

from src.data.inspect_datasets import file_sha256
from src.data.validate_dataset import numeric_matrix, remove_conflicts
from src.paths import (
    INTERIM,
    METADATA,
    PROCESSED,
    QUALITY_REPORTS,
    RAW,
    create_layout,
)

SOURCE_URL = "https://www.unb.ca/cic/datasets/maldroid-2020.html"
PUBLISHED_COUNTS = {
    "Adware": 1253,
    "Banking": 2100,
    "SMS": 3904,
    "Riskware": 2546,
    "Benign": 1795,
}
SCHEMA_ID = "cic_dynamic_470_v2"


def derive_class_mapping(labels: pd.Series) -> dict[int, str]:
    numeric = pd.to_numeric(labels, errors="raise")
    if numeric.isna().any() or not (numeric == np.floor(numeric)).all():
        raise ValueError("Nhãn Class không phải số nguyên đầy đủ.")
    counts = numeric.astype(int).value_counts().to_dict()
    reverse = {count: family for family, count in PUBLISHED_COUNTS.items()}
    if len(counts) != 5 or set(counts.values()) != set(reverse):
        raise ValueError(
            "Phân bố nhãn không khớp bản đầy đủ CIC. "
            "Cần bảng ánh xạ nhãn có nguồn xác nhận, không đoán mã lớp."
        )
    return {int(code): reverse[count] for code, count in counts.items()}


def prepare_cic(sample_size: int = 3000, seed: int = 42) -> dict[str, Any]:
    if not 1500 <= sample_size <= 3000:
        raise ValueError("Đợt đầu dùng từ 1.500 đến 3.000 mẫu.")
    create_layout()
    existing = PROCESSED / "real_train/schema.json"
    if existing.exists():
        previous = json.loads(existing.read_text(encoding="utf-8"))
        if previous["sample_size"] != sample_size or previous["seed"] != seed:
            raise FileExistsError(
                "Giữ bản dữ liệu đã dùng cho real_v2; "
                "không thay seed/cỡ mẫu trong cùng phiên bản."
            )
    source = (
        RAW
        / "cicmaldroid2020/feature_vectors_syscallsbinders_frequency_5_Cat.csv"
    )
    frame = pd.read_csv(source)
    names = [column for column in frame if column != "Class"]
    if len(names) != 470:
        raise ValueError("Bảng nghiên cứu cần đúng 470 đặc trưng hành vi.")
    mapping = derive_class_mapping(frame.Class)
    frame["_source_row"] = np.arange(len(frame))
    frame["_family"] = frame.Class.astype(int).map(mapping)
    cleaned, quality = remove_conflicts(frame, names, "Class")
    selected_families = cleaned._family.isin(["Benign", "Banking", "SMS"])
    eligible = cleaned.loc[selected_families].copy()
    quotas = {"Banking": sample_size // 2, "Benign": sample_size // 3}
    quotas["SMS"] = sample_size - sum(quotas.values())
    for family in quotas:
        available = int((eligible._family == family).sum())
        if available < quotas[family]:
            raise ValueError(f"Thiếu mẫu hợp lệ của lớp {family}.")
    selected = (
        pd.concat(
            [
                eligible.loc[eligible._family == family].sample(
                    n=count, random_state=seed
                )
                for family, count in quotas.items()
            ]
        )
        .sample(frac=1, random_state=seed)
        .reset_index(drop=True)
    )
    selected["_label"] = (selected._family != "Benign").astype(int)
    selected["_sample_id"] = selected._source_row.map(
        lambda row: f"cic-dynamic-row-{int(row):05d}"
    )
    values = numeric_matrix(selected, names)
    output = PROCESSED / "real_train"
    np.savez_compressed(
        output / "dataset.npz",
        features=values,
        labels=selected._label.to_numpy(dtype=np.int64),
        families=selected._family.to_numpy(dtype=str),
        groups=selected._group_id.to_numpy(dtype=str),
        sample_ids=selected._sample_id.to_numpy(dtype=str),
    )
    selected.drop(columns="Class").to_csv(
        output / "cic_dynamic_470.csv", index=False
    )
    cleaned.to_csv(
        INTERIM / "cicmaldroid2020/validated_dynamic470.csv", index=False
    )
    checksum = file_sha256(source)
    manifest = {
        "schema_id": SCHEMA_ID,
        "source_dataset": "cicmaldroid2020",
        "source_url": SOURCE_URL,
        "source_sha256": checksum,
        "feature_names": names,
        "feature_count": len(names),
        "source_kind": "observed_dynamic_trace",
        "sample_size": len(selected),
        "seed": seed,
        "class_mapping": mapping,
        "mapping_basis": (
            "Đối chiếu duy nhất số mẫu từng mã Class với số lượng từng "
            "nhóm công bố trên trang UNB; không dựa vào thứ tự tên lớp."
        ),
        "class_distribution": selected._family.value_counts().to_dict(),
        "excluded_categories": cleaned.loc[~selected_families, "_family"]
        .value_counts()
        .to_dict(),
        "quality": quality,
        "dataset_sha256": file_sha256(output / "dataset.npz"),
        "original_apk_hashes_available": False,
        "grouping_limit": (
            "Chỉ chặn vector trùng; chưa nhận diện APK/họ/repack cùng nguồn."
        ),
        "static_labels_joined_by_row": False,
        "external_used_for_training": False,
        "deployable_with_static_extractor": False,
    }
    (output / "schema.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (METADATA / "cic_provenance.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (QUALITY_REPORTS / "cic_preprocessing.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in manifest.items() if k != "feature_names"},
            ensure_ascii=False,
            indent=2,
        )
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-size", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    prepare_cic(args.sample_size, args.seed)
