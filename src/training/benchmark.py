"""Đánh giá và chọn ngưỡng trên tập huấn luyện/OOF, không dùng tập ngoài."""

from __future__ import annotations

from typing import Any

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import DMatrix, XGBClassifier


def probabilities(model: Any, features: np.ndarray) -> np.ndarray:
    if isinstance(model, XGBClassifier):
        return model.get_booster().predict(DMatrix(features)).astype(float)
    return model.predict_proba(features)[:, 1].astype(float)


def ap_scorer(model: Any, features: np.ndarray, labels: np.ndarray) -> float:
    return float(
        average_precision_score(labels, probabilities(model, features))
    )


def metrics(
    labels: np.ndarray, scores: np.ndarray, threshold: float
) -> dict[str, Any]:
    predicted = scores >= threshold
    tn, fp, fn, tp = [
        int(n)
        for n in confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
    ]
    return {
        "precision": float(
            precision_score(labels, predicted, zero_division=0)
        ),
        "recall": float(recall_score(labels, predicted, zero_division=0)),
        "f1": float(f1_score(labels, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(labels, scores)),
        "pr_auc": float(average_precision_score(labels, scores)),
        "pr_auc_method": "average_precision",
        "fnr": fn / (fn + tp),
        "fpr": fp / (fp + tn),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "threshold": threshold,
    }


def choose_threshold(
    labels: np.ndarray, scores: np.ndarray, minimum_precision: float = 0.9
) -> tuple[float, dict[str, Any]]:
    if not 0 < minimum_precision <= 1:
        raise ValueError("Ràng buộc precision phải trong (0, 1].")
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    eligible = np.flatnonzero(
        (precision[:-1] >= minimum_precision) & (recall[:-1] > 0)
    )
    if not len(eligible):
        raise ValueError("Không có ngưỡng OOF đạt precision tối thiểu.")
    selected = max(
        eligible, key=lambda i: (recall[i], precision[i], -thresholds[i])
    )
    lower = thresholds[selected - 1] if selected > 0 else thresholds[selected]
    threshold = float((lower + thresholds[selected]) / 2)
    return threshold, metrics(labels, scores, threshold)


def model_definitions(
    device: str,
) -> dict[str, tuple[Any, dict[str, list[Any]]]]:
    return {
        "LogisticRegression": (
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "classifier",
                        LogisticRegression(max_iter=2500, random_state=42),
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
                n_estimators=120, random_state=42, n_jobs=2
            ),
            {"max_depth": [6, 12], "min_samples_leaf": [2, 5]},
        ),
        "XGBoost": (
            XGBClassifier(
                n_estimators=120,
                device=device,
                tree_method="hist",
                max_bin=256,
                base_score=0.5,
                n_jobs=2,
                random_state=42,
                eval_metric="logloss",
            ),
            {"max_depth": [3, 5], "learning_rate": [0.05, 0.1]},
        ),
        "LightGBM": (
            LGBMClassifier(
                n_estimators=120, n_jobs=2, random_state=42, verbosity=-1
            ),
            {"num_leaves": [7, 15], "learning_rate": [0.05, 0.1]},
        ),
    }
