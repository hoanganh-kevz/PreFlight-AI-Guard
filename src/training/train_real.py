"""Chọn cấu hình/ngưỡng từ train-OOF, chấm test nội bộ đúng một lần."""

from __future__ import annotations

import argparse
import json
import os
import platform
from datetime import datetime, timezone
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedGroupKFold,
    train_test_split,
)
from xgboost import XGBClassifier

from src.data.inspect_datasets import file_sha256
from src.explainability.real_explainer import RealDataExplainer
from src.onnx_utils import make_session, probability
from src.paths import BENCHMARK_REPORTS, PROCESSED, REAL_MODELS, create_layout
from src.training.benchmark import (
    ap_scorer,
    choose_threshold,
    metrics,
    model_definitions,
    probabilities,
)
from src.training.export_onnx import export_model
from src.training.train_synthetic import benchmark_latency
from src.training_device import TrainingDevice, resolve_training_backend


def train_real(
    device: TrainingDevice = "auto", minimum_precision: float = 0.9
) -> dict[str, Any]:
    directory = REAL_MODELS
    archived = REAL_MODELS / "runs/initial_single_cv"
    if (archived / "preserved_hashes.json").exists():
        directory = archived
    create_layout()
    manifest = json.loads(
        (PROCESSED / "real_train/schema.json").read_text(encoding="utf-8")
    )
    dataset = PROCESSED / "real_train/dataset.npz"
    if (
        manifest["source_dataset"] != "cicmaldroid2020"
        or manifest["external_used_for_training"]
    ):
        raise ValueError(
            "Huấn luyện chỉ nhận dữ liệu CIC, không nhận bộ ngoài."
        )
    if manifest["dataset_sha256"] != file_sha256(dataset):
        raise ValueError("Dữ liệu đã thay đổi sau chuẩn bị.")
    report_path = directory / "benchmark_report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report["minimum_oof_precision"] != minimum_precision:
            raise FileExistsError(
                "Không đổi ràng buộc sau khi đã chấm test. Cần phiên bản mới."
            )
        if report["dataset_sha256"] != manifest["dataset_sha256"]:
            raise FileExistsError(
                (
                    "Giữ nguyên real_v2 đã đánh giá; cần phiên bản "
                    "mới cho dữ liệu khác."
                )
            )
        for filename, key in (
            ("best_model.onnx", "onnx_sha256"),
            ("best_model.joblib", "native_sha256"),
        ):
            if file_sha256(directory / filename) != report[key]:
                raise ValueError("Artifact đã đổi; không xác nhận báo cáo cũ.")
        print(
            f"Doc ban single-CV bao ton tai {directory}; khong cham lai test."
        )
        return report
    if (directory / "test_evaluation_claim.json").exists():
        raise RuntimeError(
            (
                "Lượt chấm test đã được giữ; không tự đọc lại sau"
                " một lần bị gián đoạn."
            )
        )
    if (directory / "best_model.onnx").exists():
        raise FileExistsError("Không ghi đè artifact real_v2 đã tồn tại.")
    backend = resolve_training_backend(device)
    data = np.load(dataset, allow_pickle=False)
    features, labels = data["features"], data["labels"]
    families, groups, ids = (
        data["families"],
        data["groups"],
        data["sample_ids"],
    )
    names = manifest["feature_names"]
    if features.shape[1] != len(names) or len(set(groups)) != len(groups):
        raise ValueError("Sai lược đồ hoặc còn vector trùng.")
    train_ids, test_ids = train_test_split(
        np.arange(len(labels)),
        test_size=0.2,
        random_state=42,
        stratify=families,
    )
    if set(groups[train_ids]) & set(groups[test_ids]):
        raise ValueError("Nhóm mẫu bị rò rỉ qua train/test.")
    train_x, train_y = features[train_ids], labels[train_ids]
    folds = list(
        StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=42).split(
            train_x, families[train_ids], groups[train_ids]
        )
    )
    split_rows = []
    for split, indices in (("train", train_ids), ("test", test_ids)):
        split_rows.extend(
            {
                "sample_id": str(ids[index]),
                "group_id": str(groups[index]),
                "family": str(families[index]),
                "split": split,
            }
            for index in indices
        )
    pd.DataFrame(split_rows).to_csv(
        PROCESSED / "real_train/split_manifest.csv", index=False
    )
    candidates = directory / "candidates"
    candidates.mkdir(exist_ok=True)
    rows, searches, fitted, oof_arrays = [], [], {}, {}
    for name, (estimator, grid) in model_definitions(
        backend.xgboost_device
    ).items():
        print(f"Dang CV: {name}", flush=True)
        search = GridSearchCV(
            estimator,
            grid,
            scoring=ap_scorer,
            refit=True,
            cv=folds,
            n_jobs=1,
            error_score="raise",
        )
        search.fit(train_x, train_y)
        model = search.best_estimator_
        scores = np.zeros(len(train_y), dtype=float)
        for fitting, validation in folds:
            fold_model = clone(model).fit(train_x[fitting], train_y[fitting])
            scores[validation] = probabilities(fold_model, train_x[validation])
        threshold, validation_metrics = choose_threshold(
            train_y, scores, minimum_precision
        )
        training_device = (
            backend.xgboost_device
            if isinstance(model, XGBClassifier)
            else "cpu"
        )
        if isinstance(model, XGBClassifier):
            actual_device = json.loads(model.get_booster().save_config())[
                "learner"
            ]["generic_param"]["device"]
            if actual_device != backend.xgboost_device:
                raise RuntimeError("XGBoost fit không khớp thiết bị yêu cầu.")
            model.set_params(device="cpu")
        path = candidates / f"{name}.onnx"
        export_model(name, model, path, len(names))
        session = make_session(path)
        native = probabilities(model, train_x[:256])
        converted = probability(session, train_x[:256])
        parity = bool(np.allclose(native, converted, atol=1e-4, rtol=1e-4))
        timings = benchmark_latency(session, train_x)
        row = {
            "name": name,
            "training_device": training_device,
            "best_params": search.best_params_,
            "cv_pr_auc": float(search.best_score_),
            "oof_metrics": validation_metrics,
            "threshold": threshold,
            "size_bytes": path.stat().st_size,
            "size_kb": path.stat().st_size / 1024,
            "parity_verified_on_train": parity,
            "parity_max_error_train": float(np.max(abs(native - converted))),
            **timings,
        }
        row["eligible"] = (
            parity
            and row["size_bytes"] < 5_000_000
            and row["latency_p99_ms"] < 50
        )
        rows.append(row)
        fitted[name], oof_arrays[name] = model, scores
        details = pd.DataFrame(search.cv_results_)
        details.insert(0, "model", name)
        searches.append(details)
        joblib.dump(model, candidates / f"{name}.joblib")
    eligible = [row for row in rows if row["eligible"]]
    if not eligible:
        raise RuntimeError("Không có ứng viên đáp ứng ONNX/latency/parity.")
    winner = max(
        eligible,
        key=lambda row: (
            row["oof_metrics"]["recall"],
            row["oof_metrics"]["precision"],
            row["oof_metrics"]["pr_auc"],
            row["oof_metrics"]["roc_auc"],
            -row["size_bytes"],
        ),
    )
    selected_name, threshold = winner["name"], winner["threshold"]
    model = fitted[selected_name]
    joblib.dump(model, directory / "best_model.joblib")
    (directory / "best_model.onnx").write_bytes(
        (candidates / f"{selected_name}.onnx").read_bytes()
    )
    background = train_x[
        np.random.default_rng(42).choice(
            len(train_x), min(64, len(train_x)), replace=False
        )
    ]
    np.save(directory / "shap_background.npy", background)
    explainer = RealDataExplainer(model, background, names)
    examples = []
    for family in ("Benign", "Banking", "SMS"):
        index = int(np.flatnonzero(families[train_ids] == family)[0])
        examples.append(
            {
                "sample_id": str(ids[train_ids[index]]),
                "source_split": "train",
                "family": family,
                **explainer.explain(train_x[index : index + 1]),
            }
        )
    # Mọi lựa chọn đã khóa trước khi đọc vector/nhãn test cho việc chấm điểm.
    lock = {
        "dataset_sha256": manifest["dataset_sha256"],
        "selected_model": selected_name,
        "threshold": threshold,
        "best_params": winner["best_params"],
        "test_evaluation_count": 1,
        "selection_source": "train_oof_only",
    }
    with (directory / "test_evaluation_claim.json").open(
        "x", encoding="utf-8"
    ) as stream:
        json.dump(lock, stream, ensure_ascii=False, indent=2)
    test_x, test_y = features[test_ids], labels[test_ids]
    native_test = probabilities(model, test_x)
    onnx_test = probability(
        make_session(directory / "best_model.onnx"), test_x
    )
    final_parity = bool(
        np.allclose(native_test, onnx_test, atol=1e-4, rtol=1e-4)
    )
    test_metrics = metrics(test_y, native_test, threshold)
    predictions = pd.DataFrame(
        {
            "sample_id": ids[test_ids],
            "family": families[test_ids],
            "label": test_y,
            "score": native_test,
            "predicted": (native_test >= threshold).astype(int),
        }
    )
    predictions.to_csv(
        BENCHMARK_REPORTS / "real_v2_test_predictions.csv", index=False
    )
    pd.concat(searches, ignore_index=True).to_csv(
        BENCHMARK_REPORTS / "real_v2_parameter_search.csv", index=False
    )
    oof = pd.DataFrame(
        {"sample_id": ids[train_ids], "label": train_y, **oof_arrays}
    )
    oof.to_csv(BENCHMARK_REPORTS / "real_v2_oof_predictions.csv", index=False)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": "real_v2",
        "schema_id": manifest["schema_id"],
        "feature_names": names,
        "feature_count": len(names),
        "dataset_sha256": manifest["dataset_sha256"],
        "source_sha256": manifest["source_sha256"],
        "train_samples": len(train_ids),
        "test_samples": len(test_ids),
        "selected_model": selected_name,
        "selected_metrics": winner,
        "models": rows,
        "test_metrics": test_metrics,
        "minimum_oof_precision": minimum_precision,
        "selection_rule": (
            "Tối đa recall OOF khi precision OOF >= mức sàn; "
            "hòa thì precision, PR-AUC, ROC-AUC, dung lượng."
        ),
        "test_evaluation_count": 1,
        "threshold_source": "train_oof_only",
        "training_backend": backend.to_dict(),
        "onnx_sha256": file_sha256(directory / "best_model.onnx"),
        "native_sha256": file_sha256(directory / "best_model.joblib"),
        "native_onnx_parity_test": final_parity,
        "parity_max_error_test": float(np.max(abs(native_test - onnx_test))),
        "decision_parity_test": bool(
            np.array_equal(native_test >= threshold, onnx_test >= threshold)
        ),
        "hardware": {
            "platform": platform.platform(),
            "cpu": platform.processor(),
            "logical_cpu_count": os.cpu_count(),
            "onnx_provider": "CPUExecutionProvider",
            "onnx_threads": 1,
            "batch_size": 1,
            "warmup_runs": 20,
            "measured_runs": 400,
        },
        "validation_passed": final_parity and bool(winner["eligible"]),
        "activation_allowed": False,
        "active_api_version": "synthetic_v1",
        "external_evaluation": {
            "status": "not_evaluated_incompatible_schema",
            "metrics": None,
            "reason": "Zenodo không có trace động 470 chiều.",
        },
        "baseline_comparison": {
            "status": "incompatible_feature_schemas",
            "metrics": None,
        },
        "limitations": [
            "Mô hình nghiên cứu trace động; không thay bộ quét APK tĩnh.",
            (
                "Không có hash/package để xác minh nhóm APK; chỉ "
                "loại vector trùng."
            ),
            "Mẫu 3.000 ưu tiên Banking, chưa đại diện tần suất thực tế.",
            (
                "OOF của cấu hình đã tuning có thể lạc quan; test"
                " chỉ chấm sau khóa cấu hình."
            ),
            "Thời gian đo trên CPU máy tính; chưa đo thiết bị Android.",
        ],
    }
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (directory / "schema.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (BENCHMARK_REPORTS / "real_v2_shap_examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (BENCHMARK_REPORTS / "real_v2_benchmark.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        pd.DataFrame(
            [
                {
                    "model": row["name"],
                    "device": row["training_device"],
                    **{
                        f"oof_{key}": row["oof_metrics"][key]
                        for key in ("precision", "recall", "f1", "fnr")
                    },
                    "KB": row["size_kb"],
                    "p99_ms": row["latency_p99_ms"],
                }
                for row in rows
            ]
        ).to_string(index=False)
    )
    print(
        json.dumps(
            {
                "selected_model": selected_name,
                "test_metrics": test_metrics,
                "validation_passed": report["validation_passed"],
                "activation_allowed": False,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "cuda"],
        default=os.getenv("PREFLIGHT_TRAIN_DEVICE", "auto"),
    )
    parser.add_argument("--minimum-precision", type=float, default=0.9)
    args = parser.parse_args()
    train_real(args.device, args.minimum_precision)
