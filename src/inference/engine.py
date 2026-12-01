"Nạp ONNX một lần, kiểm tra artifact và điều phối quyết định trước khi mở ví."

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

import joblib
import numpy as np

from src.explainability.shap_explainer import RiskExplainer
from src.onnx_utils import make_session, probability
from src.paths import SYNTHETIC_MODELS
from src.policy import threat_level
from src.schemas import FEATURE_NAMES, ExtractionResult, ScanResult


class GuardEngine:
    def __init__(self, models: Path | None = None) -> None:
        directory = models or SYNTHETIC_MODELS
        self.report: dict[str, Any] = json.loads(
            (directory / "benchmark_report.json").read_text(encoding="utf-8")
        )
        if self.report["feature_names"] != list(FEATURE_NAMES):
            raise ValueError(
                "Thứ tự đặc trưng của artifact khác phiên bản API."
            )
        for filename, key in (
            ("best_model.onnx", "onnx_sha256"),
            ("best_model.joblib", "native_sha256"),
        ):
            if (
                hashlib.sha256((directory / filename).read_bytes()).hexdigest()
                != self.report[key]
            ):
                raise ValueError(
                    "Artifact mô hình có mã băm không khớp báo cáo."
                )
        self.session = make_session(directory / "best_model.onnx")
        model = joblib.load(directory / "best_model.joblib")
        self.explainer = RiskExplainer(
            model,
            np.load(directory / "shap_background.npy", allow_pickle=False),
        )
        self.name = str(self.report["selected_model"])
        self.session.run(
            None,
            {"features": np.zeros((1, len(FEATURE_NAMES)), dtype=np.float32)},
        )

    def scan(
        self, extracted: ExtractionResult, started: float | None = None
    ) -> ScanResult:
        total_start = started if started is not None else time.perf_counter()
        inference_start = time.perf_counter_ns()
        score = float(
            probability(self.session, extracted.features.vector())[0]
        )
        inference_ms = (time.perf_counter_ns() - inference_start) / 1_000_000
        explanation = self.explainer.explain(extracted.features)
        reasons = [
            item
            for item in explanation.all_attributions
            if item.shap_value > 0
        ][:3]
        if len(reasons) < 3:
            reasons.extend(
                item
                for item in explanation.all_attributions
                if item not in reasons
            )
            reasons = reasons[:3]
        level = threat_level(score, extracted.analysis_complete)
        if level == "CRITICAL_BLOCK":
            action = (
                "Khóa luồng mở ví mô phỏng. Xác minh ứng dụng và "
                "quyền Trợ năng trước khi tiếp tục."
            )
        elif level == "WARNING":
            action = (
                "Tạm dừng mở ví để xác minh ứng dụng; bằng chứng "
                "hiện tại chưa đủ để cho phép."
            )
        else:
            action = "Cho phép mở ví mô phỏng theo kết quả kiểm tra hiện tại."
        return ScanResult(
            scan_id=uuid4().hex,
            app_name=extracted.app_name,
            package_name=extracted.package_name,
            sha256=extracted.sha256,
            analysis_mode=extracted.analysis_mode,
            analysis_complete=extracted.analysis_complete,
            risk_score=round(score * 100, 4),
            threat_level=level,
            inference_time_ms=inference_ms,
            total_scan_time_ms=(time.perf_counter() - total_start) * 1000,
            model_name=self.name,
            top_reasons=reasons,
            explanation=explanation,
            action_recommended=action,
            wallet_allowed=level == "SAFE",
            features=extracted.features,
            warnings=extracted.warnings,
        )
