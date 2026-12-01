"Chọn siêu tham số bằng CV, đối chiếu bốn mô hình và xuất ONNX đã kiểm tra."

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import platform
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any, cast

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import joblib
import numpy as np
import onnx
import onnxruntime as ort
import pandas as pd
from lightgbm import LGBMClassifier
from onnxmltools import convert_lightgbm, convert_xgboost
from onnxmltools.convert.common.data_types import (
    FloatTensorType as TreeFloatTensorType,
)
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from src.dataset_generator import DATA_FILE, ROOT, generate_dataset
from src.logging_config import configure_logging
from src.onnx_utils import make_session, probability
from src.paths import SYNTHETIC_MODELS
from src.policy import CRITICAL_THRESHOLD, WARNING_THRESHOLD
from src.schemas import FEATURE_NAMES
from src.training_device import TrainingDevice, resolve_training_backend

LOGGER = logging.getLogger(__name__)
MODELS = SYNTHETIC_MODELS
SIZE_LIMIT = 5_000_000


def evaluate(
    labels: np.ndarray, scores: np.ndarray, threshold: float = 0.5
) -> dict[str, float | int]:
    predicted = scores >= threshold
    tn, fp, fn, tp = (
        int(value)
        for value in confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
    )
    f1 = float(f1_score(labels, predicted, zero_division=0))
    auc = float(roc_auc_score(labels, scores))
    fnr = fn / max(1, fn + tp)
    return {
        "f1": f1,
        "roc_auc": auc,
        "fnr": fnr,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "composite_score": 0.5 * f1 + 0.3 * auc - 0.2 * fnr,
    }


def composite(
    estimator: Any, features: np.ndarray, labels: np.ndarray
) -> float:
    return float(
        evaluate(labels, estimator.predict_proba(features)[:, 1])[
            "composite_score"
        ]
    )


def export_model(name: str, model: Any, path: Path) -> None:
    if name in {"LogisticRegression", "RandomForest"}:
        graph = convert_sklearn(
            model,
            initial_types=[
                ("features", FloatTensorType([None, len(FEATURE_NAMES)]))
            ],
            target_opset=15,
            options={id(model): {"zipmap": False}},
        )
    elif name == "LightGBM":
        graph = convert_lightgbm(
            model,
            initial_types=[
                ("features", TreeFloatTensorType([None, len(FEATURE_NAMES)]))
            ],
            target_opset=15,
            zipmap=False,
        )
    else:
        graph = convert_xgboost(
            model,
            initial_types=[
                ("features", TreeFloatTensorType([None, len(FEATURE_NAMES)]))
            ],
            target_opset=15,
        )
    # Một số converter để nhãn có batch cố định 1 dù đầu vào là động.
    for output in graph.graph.output:
        shape = output.type.tensor_type.shape
        if shape.dim:
            shape.dim[0].dim_param = "batch"
    onnx.checker.check_model(graph)
    path.write_bytes(graph.SerializeToString())


def benchmark_latency(
    session: ort.InferenceSession, features: np.ndarray, repeats: int = 400
) -> dict[str, float]:
    for _ in range(20):
        probability(session, features[:1])
    measured = []
    for index in range(repeats):
        row = features[index % len(features) : index % len(features) + 1]
        started = time.perf_counter_ns()
        probability(session, row)
        measured.append((time.perf_counter_ns() - started) / 1_000_000)
    return {
        "latency_mean_ms": float(np.mean(measured)),
        "latency_p50_ms": float(np.median(measured)),
        "latency_p95_ms": float(np.percentile(measured, 95)),
        "latency_p99_ms": float(np.percentile(measured, 99)),
        "latency_max_ms": float(np.max(measured)),
    }


def train_benchmark(
    device: TrainingDevice | None = None, output_dir: Path | None = None
) -> dict[str, Any]:
    global MODELS
    MODELS = output_dir or SYNTHETIC_MODELS
    if (MODELS / "best_model.onnx").exists():
        raise FileExistsError(
            "Giữ nguyên baseline đã học. Hãy chọn --output-dir mới."
        )
    requested = device or cast(
        TrainingDevice, os.getenv("PREFLIGHT_TRAIN_DEVICE", "auto")
    )
    backend = resolve_training_backend(requested)
    print(f"Thiet bi XGBoost: {backend.xgboost_device}")
    if not DATA_FILE.exists():
        generate_dataset()
    MODELS.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(DATA_FILE)
    if len(frame) != 5000 or not set(FEATURE_NAMES).issubset(frame.columns):
        raise ValueError("Dữ liệu cần có 5.000 mẫu và đúng lược đồ đặc trưng.")
    features = frame.loc[:, list(FEATURE_NAMES)].to_numpy(dtype=np.float32)
    labels = frame.label.to_numpy(dtype=np.int64)
    train_ids, test_ids = train_test_split(
        np.arange(len(frame)), test_size=0.2, random_state=42, stratify=labels
    )
    train_x, test_x, train_y, test_y = (
        features[train_ids],
        features[test_ids],
        labels[train_ids],
        labels[test_ids],
    )
    definitions: dict[str, tuple[Any, dict[str, list[Any]]]] = {
        "LogisticRegression": (
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "classifier",
                        LogisticRegression(max_iter=1500, random_state=42),
                    ),
                ]
            ),
            {
                "classifier__C": [0.1, 1.0, 10.0],
                "classifier__class_weight": [None, "balanced"],
            },
        ),
        "RandomForest": (
            RandomForestClassifier(
                n_estimators=100, random_state=42, n_jobs=2
            ),
            {"max_depth": [5, 8], "min_samples_leaf": [2, 6]},
        ),
        "XGBoost": (
            XGBClassifier(
                n_estimators=100,
                random_state=42,
                n_jobs=2,
                tree_method="hist",
                device=backend.xgboost_device,
                max_bin=256,
                eval_metric="logloss",
                base_score=0.5,
            ),
            {"max_depth": [3, 5], "learning_rate": [0.05, 0.1]},
        ),
        "LightGBM": (
            LGBMClassifier(
                n_estimators=100, random_state=42, n_jobs=2, verbosity=-1
            ),
            {"num_leaves": [7, 15], "learning_rate": [0.05, 0.1]},
        ),
    }
    rows: list[dict[str, Any]] = []
    sweeps: list[pd.DataFrame] = []
    fitted: dict[str, Any] = {}
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    for name, (estimator, grid) in definitions.items():
        LOGGER.info("training_model", extra={"model": name})
        search = GridSearchCV(
            estimator,
            grid,
            scoring=composite,
            cv=cv,
            n_jobs=1,
            error_score="raise",
        )
        search.fit(train_x, train_y)
        model = search.best_estimator_
        training_device = (
            backend.xgboost_device if name == "XGBoost" else "cpu"
        )
        if name == "XGBoost":
            actual = json.loads(model.get_booster().save_config())["learner"][
                "generic_param"
            ]["device"]
            if actual != training_device:
                raise RuntimeError("Thiết bị fit không khớp báo cáo.")
            # Cây đã học trên CUDA được xuất và triển khai trên CPU.
            model.set_params(device="cpu")
        fitted[name] = model
        native_scores = model.predict_proba(test_x)[:, 1]
        row: dict[str, Any] = {
            "name": name,
            "training_device": training_device,
            "native_inference_device": "cpu",
            "best_params": search.best_params_,
            "cv_composite": float(search.best_score_),
            **evaluate(test_y, native_scores),
        }
        path = MODELS / f"{name}.onnx"
        export_model(name, model, path)
        session = make_session(path)
        converted = probability(session, test_x)
        parity = bool(
            np.allclose(native_scores, converted, atol=0.0001, rtol=0.0001)
        )
        if not parity:
            raise RuntimeError(
                f"ONNX lệch dự đoán của {name}, "
                f"sai số {np.max(abs(native_scores - converted))}."
            )
        row.update(
            wallet_hold_metrics=evaluate(
                test_y, native_scores, WARNING_THRESHOLD
            ),
            critical_block_metrics=evaluate(
                test_y, native_scores, CRITICAL_THRESHOLD
            ),
            size_bytes=path.stat().st_size,
            size_kb=path.stat().st_size / 1024,
            parity_max_error=float(np.max(abs(native_scores - converted))),
            parity_verified=parity,
            **benchmark_latency(session, test_x),
        )
        row["eligible"] = (
            row["size_bytes"] < SIZE_LIMIT and row["latency_p99_ms"] < 50
        )
        rows.append(row)
        joblib.dump(model, MODELS / f"{name}.joblib")
        details = pd.DataFrame(search.cv_results_)
        details.insert(0, "model", name)
        sweeps.append(details)
    eligible = [row for row in rows if row["eligible"]]
    if not eligible:
        raise RuntimeError(
            "Chưa có mô hình đạt giới hạn dung lượng và độ trễ."
        )
    # Áp dụng đúng công thức đề bài; khi bằng điểm ưu tiên CV rồi dung lượng.
    winner = max(
        eligible,
        key=lambda row: (
            row["composite_score"],
            row["cv_composite"],
            -row["size_bytes"],
        ),
    )
    selected_name = str(winner["name"])
    selected = fitted[selected_name]
    (MODELS / "best_model.onnx").write_bytes(
        (MODELS / f"{selected_name}.onnx").read_bytes()
    )
    joblib.dump(selected, MODELS / "best_model.joblib")
    scaler = fitted["LogisticRegression"].named_steps["scaler"]
    joblib.dump(scaler, MODELS / "scaler.joblib")
    background = train_x[
        np.random.default_rng(42).choice(len(train_x), 64, replace=False)
    ]
    np.save(MODELS / "shap_background.npy", background)
    pd.DataFrame(
        {
            "sample_id": frame.sample_id,
            "split": np.where(
                np.isin(np.arange(len(frame)), train_ids), "train", "test"
            ),
        }
    ).to_csv(ROOT / "data/processed/split_manifest.csv", index=False)
    np.savez_compressed(
        MODELS / "verification_data.npz", features=test_x, labels=test_y
    )
    pd.concat(sweeps, ignore_index=True).to_csv(
        ROOT / "data/processed/hyperparameter_search.csv", index=False
    )
    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "versions": {
            package: version(package)
            for package in (
                "numpy",
                "scikit-learn",
                "xgboost",
                "lightgbm",
                "onnx",
                "onnxruntime",
                "shap",
                "skl2onnx",
                "onnxmltools",
            )
        },
        "selected_model": selected_name,
        "training_backend": backend.to_dict(),
        "selected_metrics": winner,
        "models": rows,
        "feature_names": list(FEATURE_NAMES),
        "feature_count": len(FEATURE_NAMES),
        "policy": {
            "benchmark_threshold": 0.5,
            "wallet_hold_threshold": WARNING_THRESHOLD,
            "critical_block_threshold": CRITICAL_THRESHOLD,
            "incomplete_analysis_holds_wallet": True,
            "threshold_status": "Ngưỡng demo, chưa hiệu chuẩn trên APK thực.",
        },
        "dataset": {
            "source": "synthetic_v1",
            "samples": len(frame),
            "train": len(train_ids),
            "test": len(test_ids),
            "benign_ratio": 0.65,
            "malicious_ratio": 0.35,
            "sha256": hashlib.sha256(DATA_FILE.read_bytes()).hexdigest(),
        },
        "selection_rule": (
            "Maximize test 0.5*F1 + 0.3*ROC_AUC - 0.2*FNR "
            "subject to ONNX <5MB and p99 latency <50ms; ties "
            "use train CV then smaller size"
        ),
        "runtime": {
            "provider": "CPUExecutionProvider",
            "threads": 1,
            "platform": platform.platform(),
        },
        "onnx_sha256": hashlib.sha256(
            (MODELS / "best_model.onnx").read_bytes()
        ).hexdigest(),
        "native_sha256": hashlib.sha256(
            (MODELS / "best_model.joblib").read_bytes()
        ).hexdigest(),
        "limitations": [
            "Kết quả chỉ đo trên dữ liệu tổng hợp cùng bộ sinh.",
            (
                "Chưa chứng minh hiệu quả trên CICMalDroid thực "
                "hoặc thiết bị Android."
            ),
            "Độ trễ đo suy luận ONNX, tách khỏi đọc APK, SHAP và mạng.",
        ],
    }
    (MODELS / "benchmark_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        pd.DataFrame(rows)[
            [
                "name",
                "training_device",
                "f1",
                "roc_auc",
                "fnr",
                "cv_composite",
                "size_kb",
                "latency_p99_ms",
            ]
        ].to_string(index=False)
    )
    print(f"Mo hinh duoc chon: {selected_name}")
    return report


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "cuda"],
        default=os.getenv("PREFLIGHT_TRAIN_DEVICE", "auto"),
        help="auto ưu tiên CUDA; cuda bắt buộc GPU và báo lỗi nếu thiếu.",
    )
    parser.add_argument("--output-dir", type=Path, default=None)
    arguments = parser.parse_args()
    train_benchmark(device=arguments.device, output_dir=arguments.output_dir)


if __name__ == "__main__":
    main()
