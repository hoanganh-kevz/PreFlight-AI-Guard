"""Xác minh artifact phát hành; không tự huấn luyện hoặc ghi đè."""

from __future__ import annotations

import hashlib
import json
import logging
from importlib.metadata import version

from src.logging_config import configure_logging
from src.paths import SYNTHETIC_DATA, SYNTHETIC_MODELS
from src.schemas import FEATURE_NAMES

LOGGER = logging.getLogger(__name__)


def prepare() -> None:
    directory = SYNTHETIC_MODELS
    required = (
        "best_model.onnx",
        "best_model.joblib",
        "shap_background.npy",
        "benchmark_report.json",
    )
    if not all((directory / name).is_file() for name in required):
        raise FileNotFoundError(
            "Thiếu artifact synthetic_v1. Khôi phục từ bản phát hành; "
            "không tự train."
        )
    report = json.loads(
        (directory / "benchmark_report.json").read_text(encoding="utf-8")
    )
    if report["feature_names"] != list(FEATURE_NAMES):
        raise RuntimeError(
            "Sai schema synthetic_v1; không được thay bằng static32 "
            "hoặc dynamic470."
        )
    for filename, key in (
        ("best_model.onnx", "onnx_sha256"),
        ("best_model.joblib", "native_sha256"),
    ):
        if (
            hashlib.sha256((directory / filename).read_bytes()).hexdigest()
            != report[key]
        ):
            raise RuntimeError("Artifact không khớp SHA-256: " + filename)
    for package in ("numpy", "scikit-learn", "shap"):
        if report["versions"][package] != version(package):
            raise RuntimeError(
                "Thư viện không khớp artifact: "
                + package
                + ". Cài requirements-lock.txt; không tự train lại."
            )
    dataset = SYNTHETIC_DATA / "android_malware_dataset.csv"
    if (
        dataset.exists()
        and hashlib.sha256(dataset.read_bytes()).hexdigest()
        != report["dataset"]["sha256"]
    ):
        raise RuntimeError(
            "Dữ liệu synthetic đã đổi so với benchmark được bảo tồn."
        )
    LOGGER.info("artifacts_verified", extra={"model": "synthetic_v1"})


if __name__ == "__main__":
    configure_logging()
    prepare()
