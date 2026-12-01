"""SHAP của mô hình trace động, không diễn giải thành quyền APK tĩnh."""

from __future__ import annotations

from typing import Any

import numpy as np
import shap
from sklearn.pipeline import Pipeline


class RealDataExplainer:
    def __init__(
        self, model: Any, background: np.ndarray, names: list[str]
    ) -> None:
        self.model = model
        self.names = names
        self.linear = isinstance(model, Pipeline)
        if self.linear:
            self.scaler = model.named_steps["scaler"]
            self.explainer = shap.LinearExplainer(
                model.named_steps["classifier"],
                self.scaler.transform(background),
            )
        else:
            self.explainer = shap.TreeExplainer(
                model,
                data=background,
                feature_perturbation="interventional",
                model_output="probability",
            )

    def explain(self, row: np.ndarray) -> dict[str, Any]:
        if row.shape != (1, len(self.names)):
            raise ValueError("Vector giải thích không khớp lược đồ thực.")
        explanation = self.explainer(
            self.scaler.transform(row) if self.linear else row
        )
        values = np.asarray(explanation.values)
        bases = np.asarray(explanation.base_values)
        if values.ndim == 3:
            values = values[0, :, 1]
            base = float(bases.reshape(-1, bases.shape[-1])[0, 1])
        else:
            values = values.reshape(-1)
            base = float(bases.reshape(-1)[0])
        output = (
            float(self.model.decision_function(row)[0])
            if self.linear
            else float(self.model.predict_proba(row)[0, 1])
        )
        error = abs(base + float(values.sum()) - output)
        if (
            len(values) != len(self.names)
            or error > 0.001
            or not np.isfinite(values).all()
        ):
            raise ValueError("Giải thích không tái tạo được đầu ra mô hình.")
        contributions = []
        for name, value, contribution in zip(
            self.names, row[0], values, strict=True
        ):
            observed = (
                f"Quan sát {float(value):g} lần"
                if value
                else "Không quan sát trong trace"
            )
            direction = "tăng" if contribution > 0 else "giảm"
            contributions.append(
                {
                    "feature": name,
                    "value": float(value),
                    "shap_value": float(contribution),
                    "reason_vi": (
                        f"{observed} tín hiệu {name}; góp phần {direction} "
                        "điểm mô hình. Đây là chỉ báo, không chứng minh "
                        "đã đánh cắp thông tin."
                    ),
                }
            )
        contributions.sort(
            key=lambda item: abs(item["shap_value"]), reverse=True
        )
        return {
            "method": "LinearExplainer" if self.linear else "TreeExplainer",
            "units": "log_odds" if self.linear else "probability",
            "base_value": base,
            "output_value": output,
            "additivity_error": error,
            "all_attributions": contributions,
            "top_reasons": contributions[:3],
        }
