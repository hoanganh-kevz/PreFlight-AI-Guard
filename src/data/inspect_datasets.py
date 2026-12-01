"""Đọc toàn bộ CSV theo dòng, không suy diễn nhãn hoặc điền ô trống."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.paths import RAW, ROOT

CIC = RAW / "cicmaldroid2020"
EXTERNAL = RAW / "android_2024_2025"
OUTPUT = ROOT / "reports/data_quality"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inspect_static(path: Path) -> dict[str, Any]:
    full_hashes: Counter[str] = Counter()
    feature_hashes: Counter[str] = Counter()
    invalid = 0
    rows = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        headers = next(reader)
        missing = np.zeros(len(headers), dtype=np.int64)
        nonnumeric = np.zeros(len(headers), dtype=np.int64)
        negatives = np.zeros(len(headers), dtype=np.int64)
        nonfinite = np.zeros(len(headers), dtype=np.int64)
        for row in reader:
            rows += 1
            if len(row) != len(headers):
                invalid += 1
                continue
            array = np.asarray(row, dtype=object)
            absent = (array == "") | (array == "NA") | (array == "NaN")
            missing += absent
            positions = np.flatnonzero(~absent)
            try:
                values = array[positions].astype(np.float64)
                negatives[positions] += values < 0
                nonfinite[positions] += ~np.isfinite(values)
            except ValueError:
                for position in positions:
                    try:
                        value = float(array[position])
                        negatives[position] += value < 0
                        nonfinite[position] += not np.isfinite(value)
                    except ValueError:
                        nonnumeric[position] += 1
            full_hashes[
                hashlib.sha256("\x1f".join(row).encode()).hexdigest()
            ] += 1
            feature_hashes[
                hashlib.sha256("\x1f".join(row[1:]).encode()).hexdigest()
            ] += 1
            if rows % 2000 == 0:
                print(f"Static: da doc {rows} dong", flush=True)
    schema = pd.DataFrame(
        {
            "column_index": np.arange(len(headers)),
            "column": headers,
            "inferred_type": np.where(nonnumeric > 0, "mixed", "numeric"),
            "missing_count": missing,
            "non_numeric_count": nonnumeric,
            "negative_count": negatives,
            "nonfinite_count": nonfinite,
        }
    )
    schema.to_csv(OUTPUT / "cic_static_schema.csv", index=False)
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "kind": "static",
        "rows": rows,
        "columns": len(headers),
        "label_columns": [
            h for h in headers if h.lower() in {"class", "label"}
        ],
        "hash_columns": [],
        "missing_cells": int(missing.sum()),
        "duplicate_full_rows": sum(n - 1 for n in full_hashes.values()),
        "duplicate_feature_rows": sum(n - 1 for n in feature_hashes.values()),
        "duplicate_column_names": sum(
            n - 1 for n in Counter(headers).values()
        ),
        "invalid_width_rows": invalid,
        "nonnumeric_cells": int(nonnumeric.sum()),
        "nonfinite_cells": int(nonfinite.sum()),
        "negative_cells": int(negatives.sum()),
        "sha256": file_sha256(path),
        "supervised_training_allowed": False,
        "reason": "Không có nhãn hay khóa mẫu; cấm ghép theo vị trí dòng.",
    }


def inspect_table(path: Path, name: str) -> dict[str, Any]:
    frame = pd.read_csv(path)
    schema = pd.DataFrame(
        {
            "column": frame.columns,
            "dtype": frame.dtypes.astype(str).values,
            "missing_count": frame.isna().sum().values,
            "unique_count": frame.nunique(dropna=False).values,
        }
    )
    schema.to_csv(OUTPUT / f"{name}_schema.csv", index=False)
    label = (
        "Class" if "Class" in frame else "label" if "label" in frame else None
    )
    excluded = [column for column in (label, "label_text") if column]
    features = frame.drop(columns=excluded, errors="ignore")
    numeric = features.select_dtypes(include="number")
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "rows": len(frame),
        "columns": len(frame.columns),
        "label_column": label,
        "class_distribution": {
            str(key): int(value)
            for key, value in frame[label].value_counts().items()
        }
        if label
        else {},
        "missing_cells": int(frame.isna().sum().sum()),
        "duplicate_full_rows": int(frame.duplicated().sum()),
        "duplicate_feature_rows": int(features.duplicated().sum()),
        "nonfinite_cells": int((~np.isfinite(numeric.to_numpy())).sum()),
        "negative_cells": int((numeric.to_numpy() < 0).sum()),
        "hash_columns": [c for c in ("sha256", "sha1", "md5") if c in frame],
        "duplicate_sha256": int(frame.sha256.duplicated().sum())
        if "sha256" in frame
        else None,
        "sha256": file_sha256(path),
        "md5": hashlib.md5(path.read_bytes()).hexdigest(),
        "columns_list": frame.columns.tolist(),
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name, filename in (
        (
            "cic_dynamic470",
            "feature_vectors_syscallsbinders_frequency_5_Cat.csv",
        ),
        ("cic_dynamic139", "feature_vectors_syscalls_frequency_5_Cat.csv"),
    ):
        reports[name] = inspect_table(CIC / filename, name)
    reports["android_2024_2025"] = inspect_table(
        EXTERNAL / "android_malware_dataset.csv", "android_2024_2025"
    )
    static_source = CIC / "feature_vectors_static.csv"
    initial = OUTPUT / "initial_dataset_inspection.json"
    if initial.exists():
        cached = json.loads(initial.read_text(encoding="utf-8"))["cic_static"]
    else:
        cached = {}
    if cached.get("sha256") == file_sha256(static_source):
        reports["cic_static"] = dict(cached)
        reports["cic_static"]["path"] = static_source.relative_to(
            ROOT
        ).as_posix()
        reports["cic_static"]["inspection_cache_verified_by_sha256"] = True
    else:
        reports["cic_static"] = inspect_static(static_source)
    reports["sources"] = {
        "cic": {
            "url": "https://www.unb.ca/cic/datasets/maldroid-2020.html",
            "version": "2020",
            "license": "CIC yêu cầu trích dẫn bài báo gốc.",
            "published_counts": {
                "Adware": 1253,
                "Banking": 2100,
                "SMS": 3904,
                "Riskware": 2546,
                "Benign": 1795,
            },
        },
        "android_2024_2025": {
            "url": "https://zenodo.org/records/18627925",
            "version": "v1",
            "license": "CC-BY-4.0",
            "published_md5": "92692cf3fbaeef184de3a5eb2ffe2006",
            "description_counts": {"malware": 38, "benign": 21},
            "note": (
                "CSV chính thức có 58 dòng; mô tả ghi 59. Không "
                "tự bổ sung mẫu."
            ),
        },
    }
    destination = OUTPUT / "dataset_inspection.json"
    destination.write_text(
        json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for name, report in reports.items():
        if name != "sources":
            print(
                name,
                json.dumps(
                    {k: v for k, v in report.items() if k != "columns_list"},
                    ensure_ascii=False,
                    indent=2,
                ),
            )
    print(f"Bao cao: {destination}")


if __name__ == "__main__":
    main()
