"Kiểm định kỹ thuật bằng train; chỉ đọc kết quả test đã khóa, không chấm lại."

from __future__ import annotations

import json
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.data.inspect_datasets import file_sha256
from src.explainability.real_explainer import RealDataExplainer
from src.onnx_utils import make_session, probability
from src.paths import BENCHMARK_REPORTS, REAL_MODELS, ROOT
from src.training.benchmark import probabilities
from src.training.train_synthetic import benchmark_latency


def verify_real() -> dict[str, Any]:
    report = json.loads(
        (REAL_MODELS / "benchmark_report.json").read_text(encoding="utf-8")
    )
    manifest = json.loads(
        (REAL_MODELS / "schema.json").read_text(encoding="utf-8")
    )
    if report["feature_names"] != manifest["feature_names"]:
        raise ValueError("Thứ tự đặc trưng không khớp manifest.")
    for filename, key in (
        ("best_model.onnx", "onnx_sha256"),
        ("best_model.joblib", "native_sha256"),
    ):
        if file_sha256(REAL_MODELS / filename) != report[key]:
            raise ValueError("Artifact đã thay đổi.")
    directory = ROOT / report.get(
        "dataset_directory", "data/processed/real_train"
    )
    data = np.load(directory / "dataset.npz", allow_pickle=False)
    splits = pd.read_csv(directory / "split_manifest.csv")
    train_ids = set(splits.loc[splits.split == "train", "sample_id"])
    features = data["features"][np.isin(data["sample_ids"], list(train_ids))]
    native = joblib.load(REAL_MODELS / "best_model.joblib")
    session = make_session(REAL_MODELS / "best_model.onnx")
    if session.get_inputs()[0].shape[1] != len(manifest["feature_names"]):
        raise ValueError("Số chiều ONNX không khớp.")
    parity = bool(
        np.allclose(
            probabilities(native, features),
            probability(session, features),
            atol=1e-4,
            rtol=1e-4,
        )
    )
    timing = benchmark_latency(session, features)
    explainer = RealDataExplainer(
        native,
        np.load(REAL_MODELS / "shap_background.npy", allow_pickle=False),
        manifest["feature_names"],
    )
    shap_check = explainer.explain(features[:1])
    technical = (
        parity
        and report["native_onnx_parity_test"]
        and report["decision_parity_test"]
        and timing["latency_p99_ms"] < 50
        and (REAL_MODELS / "best_model.onnx").stat().st_size < 5_000_000
    )
    qualification = {
        "technical_validation_passed": bool(technical),
        "classification_precision_gate_passed": report["test_metrics"][
            "precision"
        ]
        >= report["minimum_oof_precision"],
        "test_precision": report["test_metrics"]["precision"],
        "precision_gate": report["minimum_oof_precision"],
        "test_fpr": report["test_metrics"]["fpr"],
        "fpr_gate": report.get("maximum_oof_fpr"),
        "classification_fpr_gate_passed": (
            report["test_metrics"]["fpr"] <= report["maximum_oof_fpr"]
            if "maximum_oof_fpr" in report
            else None
        ),
        "test_results_source": (
            "Kết quả đã khóa, không chạy suy luận lại trên test."
        ),
        "verification_vectors_source": "train_only",
        "parity_train": parity,
        "shap_additivity_error": shap_check["additivity_error"],
        "onnx_latency": timing,
        "activation_allowed": False,
        "static_extractor_compatible": False,
        "external_validation_available": False,
    }
    (BENCHMARK_REPORTS / "real_v2_qualification.json").write_text(
        json.dumps(qualification, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    card = {
        "version": "real_v2",
        "protocol_id": report.get("protocol_id", "single_cv_v1"),
        "selected_model": report["selected_model"],
        "schema_id": manifest["schema_id"],
        "feature_count": len(manifest["feature_names"]),
        "status": "research_only",
        "technical_validation_passed": qualification[
            "technical_validation_passed"
        ],
        "classification_gate_passed": (
            qualification["classification_precision_gate_passed"]
            and qualification["classification_fpr_gate_passed"] is not False
        ),
        "full_validation_passed": False,
        "activation_allowed": False,
        "reason_vi": (
            "Lược đồ trace động không khớp bộ quét APK tĩnh; "
            "xem cổng precision/FPR trong qualification; "
            "chưa có kiểm định ngoài tương thích."
        ),
        "onnx_sha256": report["onnx_sha256"],
    }
    (REAL_MODELS / "model_card.json").write_text(
        json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(qualification, ensure_ascii=False, indent=2))
    return qualification


if __name__ == "__main__":
    verify_real()
