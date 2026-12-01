"""Đối chiếu 35 tín hiệu, không thay ô thiếu bằng quyền/API bằng 0."""

from __future__ import annotations

import csv
import json
from collections import Counter
from typing import Any

import pandas as pd

from src.paths import QUALITY_REPORTS, RAW, create_layout
from src.schemas import FEATURE_NAMES, PERMISSION_FEATURES


def assess_compatibility() -> dict[str, Any]:
    create_layout()
    external = pd.read_csv(
        RAW / "android_2024_2025/android_malware_dataset.csv"
    )
    with (RAW / "cicmaldroid2020/feature_vectors_static.csv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        static_headers = Counter(next(csv.reader(stream)))
    reverse = {value: key for key, value in PERMISSION_FEATURES.items()}
    mappings = []
    for dataset in ("cic_static", "cic_dynamic470", "android_2024_2025"):
        for feature in FEATURE_NAMES:
            column = ""
            transformation = "Không thể tái dựng; không tự gán 0."
            availability = "UNAVAILABLE"
            status = "missing_semantic_equivalent"
            if feature in reverse:
                permission = reverse[feature]
                candidate = (
                    "perm_"
                    if dataset == "android_2024_2025"
                    else "android.permission."
                ) + permission
                present = (
                    candidate in external
                    if dataset == "android_2024_2025"
                    else candidate in static_headers
                    if dataset == "cic_static"
                    else False
                )
                if present:
                    column = candidate
                    if permission.startswith("BIND_"):
                        status = (
                            "declared_permission_is_not_service_declaration"
                        )
                        transformation = (
                            "Không thay android:permission của service bằng "
                            "uses-permission."
                        )
                    elif dataset == "android_2024_2025":
                        availability = "AVAILABLE"
                        transformation = (
                            "Giữ cờ quyền khai báo 0/1, không suy ra quyền "
                            "đang bật."
                        )
                        status = "validated_binary"
                    else:
                        availability = "PARTIAL"
                        status = (
                            "sparse_missing_and_duplicate_headers_unresolved"
                        )
                        transformation = (
                            "Có cột ứng viên; thiếu giá trị/ý nghĩa ô trống "
                            "chưa xác nhận."
                        )
            elif (
                feature == "min_sdk_version" and dataset == "android_2024_2025"
            ):
                column = "min_sdk"
                if external.min_sdk.between(1, 100).all():
                    availability = "AVAILABLE"
                    transformation = "min_sdk số nguyên; giữ nguyên."
                    status = "validated_range"
                else:
                    availability = "PARTIAL"
                    status = "invalid_range"
            elif (
                feature == "exported_services_count"
                and dataset == "android_2024_2025"
            ):
                column = "services_count"
                status = "total_services_is_not_exported_services"
            elif (
                feature == "has_ai_keyword_in_name"
                and dataset == "android_2024_2025"
            ):
                column = "package_name"
                status = "display_app_name_missing_no_package_proxy"
            elif feature == "is_sideloaded_signature":
                status = "certificate_and_install_source_not_available"
            mappings.append(
                {
                    "feature_name": feature,
                    "source_dataset": dataset,
                    "source_column": column,
                    "transformation": transformation,
                    "availability": availability,
                    "data_type": "float32",
                    "validation_status": status,
                }
            )
    mapping = pd.DataFrame(mappings)
    mapping.to_csv(QUALITY_REPORTS / "feature_mapping.csv", index=False)
    report: dict[str, Any] = {}
    for dataset, rows in mapping.groupby("source_dataset"):
        available = rows.loc[
            rows.availability == "AVAILABLE", "feature_name"
        ].tolist()
        report[str(dataset)] = {
            "available_features": available,
            "available_count": len(available),
            "required_count": 35,
            "full_model_evaluation_allowed": len(available) == 35,
            "unavailable_or_partial": rows.loc[
                rows.availability != "AVAILABLE", "feature_name"
            ].tolist(),
        }
    report["real_v2_external"] = {
        "schema_id": "cic_dynamic_470_v2",
        "available_count": 0,
        "required_count": 470,
        "full_model_evaluation_allowed": False,
        "reason": (
            "Bộ ngoài không có trace syscall/binder/composite 470 chiều."
        ),
    }
    report["static_label_linkage"] = {
        "verified": False,
        "reason": (
            "Không có hash/khóa nối giữa bảng static và nhãn."
            " Cấm ghép theo vị trí."
        ),
    }
    report["baseline_comparison_allowed"] = False
    report["reason"] = (
        "Lược đồ tĩnh 35 và trace động 470 khác ngữ "
        "nghĩa; không so điểm trực tiếp."
    )
    (QUALITY_REPORTS / "feature_compatibility.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    assess_compatibility()
