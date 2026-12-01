"""Tối ưu lặp CV trên development và khóa lựa chọn trước test mới."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report
from xgboost import XGBClassifier

from src.data.advanced_split import ADVANCED_DATA, prepare_advanced_split
from src.data.inspect_datasets import file_sha256
from src.explainability.real_explainer import RealDataExplainer
from src.onnx_utils import make_session, probability
from src.paths import BENCHMARK_REPORTS, FIGURES, REAL_MODELS, ROOT
from src.training.benchmark import probabilities
from src.training.export_onnx import export_model
from src.training.repeated_search import (
    build_estimator,
    run_search,
    scored_metrics,
    search_trials,
)
from src.training.train_synthetic import benchmark_latency
from src.training_device import TrainingDevice, resolve_training_backend

RUN = REAL_MODELS / "runs/repeated_cv_v1"
INITIAL = REAL_MODELS / "runs/initial_single_cv"
PROTOCOL = "repeated_cv_v1"


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def archive_initial_run() -> None:
    marker = INITIAL / "preserved_hashes.json"
    if marker.exists():
        return
    report = json.loads(
        (REAL_MODELS / "benchmark_report.json").read_text(encoding="utf-8")
    )
    if report.get("protocol_id") == PROTOCOL:
        raise RuntimeError(
            "Thiếu bản bảo tồn trước tối ưu; không viết lại lịch sử."
        )
    source_files = [
        path
        for path in REAL_MODELS.rglob("*")
        if path.is_file() and "runs" not in path.relative_to(REAL_MODELS).parts
    ]
    hashes = {}
    for source in source_files:
        relative = source.relative_to(REAL_MODELS)
        target = INITIAL / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        checksum = file_sha256(source)
        if target.exists() and file_sha256(target) != checksum:
            raise FileExistsError("Bản bảo tồn khác nội dung; không ghi đè.")
        if not target.exists():
            shutil.copy2(source, target)
        hashes[relative.as_posix()] = checksum
    for source in BENCHMARK_REPORTS.glob("real_v2_*"):
        if source.is_file():
            target = INITIAL / "reports" / source.name
            target.parent.mkdir(exist_ok=True)
            if not target.exists():
                shutil.copy2(source, target)
    for source in FIGURES.glob("*.png"):
        target = INITIAL / "figures" / source.name
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            shutil.copy2(source, target)
    write_json(marker, hashes)


def rank_key(row: dict[str, Any]) -> tuple[float, ...]:
    measured = row["oof_metrics"]
    return (
        measured["recall"],
        -measured["fpr"],
        measured["precision"],
        measured["composite_score"],
        measured["pr_auc"],
    )


def publish(run: Path) -> None:
    # Bản đầu đã được bảo tồn trước khi cập nhật đường dẫn chuẩn real_v2.
    if not (INITIAL / "preserved_hashes.json").exists():
        raise RuntimeError("Chưa có bản bảo tồn, từ chối công bố artifact.")
    existing = REAL_MODELS / "benchmark_report.json"
    already_current = False
    if existing.exists():
        recorded = json.loads(existing.read_text(encoding="utf-8"))
        current = json.loads(
            (run / "benchmark_report.json").read_text(encoding="utf-8")
        )
        already_current = (
            recorded.get("protocol_id") == PROTOCOL
            and file_sha256(REAL_MODELS / "best_model.onnx")
            == current["onnx_sha256"]
            and file_sha256(REAL_MODELS / "best_model.joblib")
            == current["native_sha256"]
        )
    filenames = (
        ()
        if already_current
        else (
            "best_model.onnx",
            "best_model.joblib",
            "benchmark_report.json",
            "schema.json",
            "model_card.json",
            "shap_background.npy",
            "test_evaluation_claim.json",
        )
    )
    for filename in filenames:
        shutil.copy2(run / filename, REAL_MODELS / filename)
    for filename in (
        "all_hyperparameter_trials.csv",
        "cross_validation_results.csv",
        "best_hyperparameters.json",
        "model_comparison.csv",
    ):
        shutil.copy2(run / filename, BENCHMARK_REPORTS / filename)
    shutil.copy2(
        run / "benchmark_report.json",
        BENCHMARK_REPORTS / "real_v2_benchmark.json",
    )
    shutil.copy2(
        run / "shap_examples.json",
        BENCHMARK_REPORTS / "real_v2_shap_examples.json",
    )


def optimize(
    device: TrainingDevice = "cuda",
    minimum_precision: float = 0.9,
    maximum_fpr: float = 0.05,
) -> dict[str, Any]:
    if not 0 < minimum_precision <= 1 or not 0 <= maximum_fpr < 1:
        raise ValueError("Giới hạn precision/FPR không hợp lệ.")
    manifest = prepare_advanced_split()
    archive_initial_run()
    RUN.mkdir(parents=True, exist_ok=True)
    completed = RUN / "benchmark_report.json"
    if completed.exists():
        report = json.loads(completed.read_text(encoding="utf-8"))
        if not report["validation_passed"]:
            raise RuntimeError(
                "Run không đạt kiểm định kỹ thuật, không công bố."
            )
        if (
            report["minimum_oof_precision"] != minimum_precision
            or report["maximum_oof_fpr"] != maximum_fpr
        ):
            raise ValueError(
                "Không đổi mục tiêu sau khi chấm test; cần run mới."
            )
        for filename, key in (
            ("best_model.onnx", "onnx_sha256"),
            ("best_model.joblib", "native_sha256"),
        ):
            if file_sha256(RUN / filename) != report[key]:
                raise ValueError("Artifact run bị thay đổi.")
        publish(RUN)
        print("Doc run da hoan tat; khong fit/cham lai test.")
        return report
    if (RUN / "test_evaluation_claim.json").exists():
        raise RuntimeError(
            "Test mới đã được giữ chỗ; không tự chấm lại sau gián đoạn."
        )
    backend = resolve_training_backend(device)
    plan = {
        "protocol_id": PROTOCOL,
        "dataset_sha256": manifest["dataset_sha256"],
        "seeds": [42, 2026],
        "folds": 3,
        "trials": search_trials(),
        "minimum_precision": minimum_precision,
        "maximum_fpr": maximum_fpr,
        "refit_seed": 42,
        "expected_cv_fits": 108,
        "preprocessing": (
            "StandardScaler bên trong Pipeline của LogisticRegression."
        ),
    }
    plan_path = RUN / "search_plan.json"
    if (
        plan_path.exists()
        and json.loads(plan_path.read_text(encoding="utf-8")) != plan
    ):
        raise ValueError("Kế hoạch đã khóa không khớp.")
    write_json(plan_path, plan)
    data = np.load(ADVANCED_DATA / "dataset.npz", allow_pickle=False)
    training = data["split"] == "train"
    features, labels = data["features"][training], data["labels"][training]
    families, groups, ids = (
        data["families"][training],
        data["groups"][training],
        data["sample_ids"][training],
    )
    trials, folds = run_search(
        features,
        labels,
        families,
        groups,
        ids,
        RUN,
        backend.xgboost_device,
        minimum_precision,
        maximum_fpr,
    )
    if len(trials) < 18 or len(folds) < 108:
        raise RuntimeError("Chưa thực thi đủ cấu hình/lượt fit CV.")
    selected_per_model, models, refit_count = [], {}, 0
    candidates = RUN / "candidates"
    candidates.mkdir(exist_ok=True)
    for name in ("LogisticRegression", "RandomForest", "XGBoost", "LightGBM"):
        ranked = sorted(
            [
                row
                for row in trials
                if row["model"] == name and row["constraint_met"]
            ],
            key=rank_key,
            reverse=True,
        )
        accepted = None
        for trial in ranked:
            model = build_estimator(
                name, trial["params"], 42, backend.xgboost_device
            )
            model.fit(features, labels)
            refit_count += 1
            training_device = "cpu"
            if isinstance(model, XGBClassifier):
                actual = json.loads(model.get_booster().save_config())[
                    "learner"
                ]["generic_param"]["device"]
                if actual != backend.xgboost_device:
                    raise RuntimeError(
                        "Thiết bị fit không khớp CUDA đã yêu cầu."
                    )
                training_device = actual
                model.set_params(device="cpu")
            path = candidates / f"{trial['trial_id']}.onnx"
            export_model(name, model, path, len(manifest["feature_names"]))
            session = make_session(path)
            native, converted = (
                probabilities(model, features[:256]),
                probability(session, features[:256]),
            )
            timing = benchmark_latency(session, features)
            eligible = (
                bool(np.allclose(native, converted, atol=1e-4, rtol=1e-4))
                and path.stat().st_size < 5_000_000
                and timing["latency_p99_ms"] < 50
            )
            if not eligible:
                continue
            accepted = {
                **trial,
                "name": name,
                "best_params": trial["params"],
                "training_device": training_device,
                "eligible": True,
                "size_bytes": path.stat().st_size,
                "size_kb": path.stat().st_size / 1024,
                "parity_max_error_train": float(
                    np.max(abs(native - converted))
                ),
                "parity_verified_on_train": True,
                **timing,
            }
            joblib.dump(model, candidates / f"{trial['trial_id']}.joblib")
            models[name] = model
            break
        if accepted is None:
            raise RuntimeError(
                f"{name} không đạt mục tiêu OOF và ràng buộc kỹ thuật."
            )
        selected_per_model.append(accepted)
    winner = max(selected_per_model, key=rank_key)
    selected_name, selected_id = winner["model"], winner["trial_id"]
    # Khóa cả bốn cấu hình để bảng test hậu kiểm không thay đổi lựa chọn.
    locked = {
        "selected_model": selected_name,
        "selected_trial_id": selected_id,
        "selection_source": "repeated_train_oof_only",
        "models": {
            row["model"]: {
                "trial_id": row["trial_id"],
                "params": row["params"],
                "threshold": row["threshold"],
            }
            for row in selected_per_model
        },
        "dataset_sha256": manifest["dataset_sha256"],
        "fresh_test_rows": manifest["fresh_test_samples"],
    }
    with (RUN / "test_evaluation_claim.json").open(
        "x", encoding="utf-8"
    ) as stream:
        json.dump(locked, stream, ensure_ascii=False, indent=2)
    held_out = data["split"] == "test"
    test_x, test_y = data["features"][held_out], data["labels"][held_out]
    prediction_table = pd.DataFrame(
        {
            "sample_id": data["sample_ids"][held_out],
            "family": data["families"][held_out],
            "label": test_y,
        }
    )
    for row in selected_per_model:
        model = models[row["model"]]
        scores = probabilities(model, test_x)
        converted = probability(
            make_session(candidates / f"{row['trial_id']}.onnx"), test_x
        )
        row["test_metrics"] = scored_metrics(test_y, scores, row["threshold"])
        row["classification_report"] = classification_report(
            test_y,
            scores >= row["threshold"],
            labels=[0, 1],
            target_names=["Benign", "Banking_or_SMS"],
            output_dict=True,
            zero_division=0,
        )
        row["native_onnx_parity_test"] = bool(
            np.allclose(scores, converted, atol=1e-4, rtol=1e-4)
        )
        row["decision_parity_test"] = bool(
            np.array_equal(
                scores >= row["threshold"], converted >= row["threshold"]
            )
        )
        row["parity_max_error_test"] = float(np.max(abs(scores - converted)))
        prediction_table[f"{row['model']}_score"] = scores
        prediction_table[f"{row['model']}_predicted"] = (
            scores >= row["threshold"]
        ).astype(int)
    # winner trỏ đúng phần tử đã khóa, không sắp xếp theo điểm test.
    shutil.copy2(candidates / f"{selected_id}.onnx", RUN / "best_model.onnx")
    joblib.dump(models[selected_name], RUN / "best_model.joblib")
    background = features[
        np.random.default_rng(42).choice(len(features), 64, replace=False)
    ]
    np.save(RUN / "shap_background.npy", background)
    explainer = RealDataExplainer(
        models[selected_name], background, manifest["feature_names"]
    )
    examples = []
    for family in ("Benign", "Banking", "SMS"):
        index = int(np.flatnonzero(families == family)[0])
        examples.append(
            {
                "sample_id": str(ids[index]),
                "family": family,
                "source_split": "train",
                **explainer.explain(features[index : index + 1]),
            }
        )
    write_json(RUN / "shap_examples.json", examples)
    technical = (
        winner["native_onnx_parity_test"]
        and winner["decision_parity_test"]
        and winner["eligible"]
    )
    report = {
        "version": "real_v2",
        "protocol_id": PROTOCOL,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "schema_id": manifest["schema_id"],
        "feature_names": manifest["feature_names"],
        "feature_count": len(manifest["feature_names"]),
        "dataset_directory": ADVANCED_DATA.relative_to(ROOT).as_posix(),
        "dataset_sha256": manifest["dataset_sha256"],
        "source_sha256": manifest["source_sha256"],
        "train_samples": len(labels),
        "test_samples": len(test_y),
        "selected_model": selected_name,
        "selected_metrics": winner,
        "models": selected_per_model,
        "test_metrics": winner["test_metrics"],
        "minimum_oof_precision": minimum_precision,
        "maximum_oof_fpr": maximum_fpr,
        "selection_rule": (
            "Recall OOF cao nhất với precision>=90%, "
            "FPR<=5%; hòa thì FPR, precision, composite và"
            " PR-AUC. Không chọn theo test."
        ),
        "threshold_source": "repeated_train_oof_only",
        "cv_seeds": [42, 2026],
        "cv_folds": 3,
        "hyperparameter_configurations": len(trials),
        "cv_fit_count": len(folds),
        "refit_count": refit_count,
        "total_fit_count": len(folds) + refit_count,
        "test_evaluation_count": 1,
        "test_evaluation_count_per_model": {
            row["model"]: 1 for row in selected_per_model
        },
        "training_backend": backend.to_dict(),
        "onnx_sha256": file_sha256(RUN / "best_model.onnx"),
        "native_sha256": file_sha256(RUN / "best_model.joblib"),
        "native_onnx_parity_test": winner["native_onnx_parity_test"],
        "decision_parity_test": winner["decision_parity_test"],
        "parity_max_error_test": winner["parity_max_error_test"],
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
        "versions": {
            package: version(package)
            for package in (
                "numpy",
                "scikit-learn",
                "xgboost",
                "lightgbm",
                "onnxruntime",
                "shap",
            )
        },
        "validation_passed": bool(technical),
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
            "Tín hiệu hành vi không thay được bộ quét APK tĩnh 35 chiều.",
            "Không có hash APK/package để chặn mọi repack/họ gần trùng.",
            (
                "Mean/std CV sau chọn ngưỡng OOF có thể lạc "
                "quan; có thêm mean/std ở ngưỡng cố định 0,5."
            ),
            "Số đo độ trễ desktop không phải độ trễ Android.",
        ],
    }
    write_json(RUN / "schema.json", manifest)
    write_json(RUN / "training_result.json", report)
    write_json(
        RUN / "best_hyperparameters.json",
        {
            **locked,
            "minimum_precision": minimum_precision,
            "maximum_fpr": maximum_fpr,
            "cv_fit_count": len(folds),
        },
    )
    write_json(
        RUN / "model_card.json",
        {
            "version": "real_v2",
            "protocol_id": PROTOCOL,
            "status": "research_only",
            "selected_model": selected_name,
            "activation_allowed": False,
            "static_extractor_compatible": False,
            "technical_validation_passed": bool(technical),
            "full_validation_passed": False,
            "onnx_sha256": report["onnx_sha256"],
        },
    )
    comparison = []
    for row in selected_per_model:
        comparison.append(
            {
                "model": row["model"],
                "trial_id": row["trial_id"],
                "params_json": row["params_json"],
                "training_device": row["training_device"],
                "threshold": row["threshold"],
                **{
                    key: value
                    for key, value in row.items()
                    if key.endswith(("_mean", "_std"))
                },
                **{
                    f"test_{key}": row["test_metrics"][key]
                    for key in (
                        "precision",
                        "recall",
                        "f1",
                        "roc_auc",
                        "pr_auc",
                        "fnr",
                        "fpr",
                        "composite_score",
                    )
                },
                "size_kb": row["size_kb"],
                **{
                    key: row[key]
                    for key in (
                        "latency_p50_ms",
                        "latency_p95_ms",
                        "latency_p99_ms",
                    )
                },
            }
        )
    pd.DataFrame(comparison).to_csv(RUN / "model_comparison.csv", index=False)
    prediction_table.to_csv(RUN / "fresh_test_predictions.csv", index=False)
    if not technical:
        raise RuntimeError(
            "Run đã ghi kết quả nhưng kiểm định ONNX thất bại; không công bố."
        )
    write_json(RUN / "benchmark_report.json", report)
    publish(RUN)
    print(
        pd.DataFrame(comparison)[
            [
                "model",
                "calibrated_recall_mean",
                "calibrated_recall_std",
                "test_recall",
                "test_fpr",
                "size_kb",
                "latency_p99_ms",
            ]
        ].to_string(index=False)
    )
    print(
        f"Da chon truoc test: {selected_name}; "
        f"{len(folds)} fit CV va {refit_count} refit."
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "cuda"],
        default=os.getenv("PREFLIGHT_TRAIN_DEVICE", "cuda"),
    )
    parser.add_argument("--minimum-precision", type=float, default=0.9)
    parser.add_argument("--maximum-fpr", type=float, default=0.05)
    args = parser.parse_args()
    optimize(args.device, args.minimum_precision, args.maximum_fpr)
