"""18 cấu hình lấy mẫu tái lập, 6 fold mỗi cấu hình và ngưỡng chỉ từ OOF."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import ParameterSampler, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from src.training.benchmark import metrics, probabilities

METRIC_NAMES = (
    "precision",
    "recall",
    "f1",
    "roc_auc",
    "pr_auc",
    "fnr",
    "fpr",
    "composite_score",
)
SEEDS = (42, 2026)


def search_trials() -> list[dict[str, Any]]:
    spaces = {
        "LogisticRegression": (
            {
                "classifier__C": [0.01, 0.1, 1, 10],
                "classifier__class_weight": [None, "balanced"],
            },
            4,
        ),
        "RandomForest": (
            {
                "n_estimators": [100, 200, 300],
                "max_depth": [5, 10, 15, None],
                "min_samples_leaf": [1, 2, 5],
                "class_weight": [None, "balanced"],
            },
            5,
        ),
        "XGBoost": (
            {
                "n_estimators": [100, 200, 300],
                "max_depth": [3, 5, 7],
                "learning_rate": [0.01, 0.05, 0.1],
                "subsample": [0.8, 1.0],
            },
            5,
        ),
        "LightGBM": (
            {
                "n_estimators": [100, 200, 300],
                "num_leaves": [15, 31, 63],
                "learning_rate": [0.01, 0.05, 0.1],
                "min_child_samples": [10, 20, 30],
            },
            4,
        ),
    }
    trials = []
    for model, (space, count) in spaces.items():
        sampled = list(ParameterSampler(space, n_iter=count, random_state=42))
        if model == "RandomForest":
            anchor = {
                "n_estimators": 100,
                "max_depth": 5,
                "min_samples_leaf": 2,
                "class_weight": "balanced",
            }
            sampled = [anchor] + [
                params for params in sampled if params != anchor
            ][: count - 1]
        for params in sampled:
            serial = json.dumps(params, sort_keys=True)
            trials.append(
                {
                    "trial_id": f"T{len(trials) + 1:02d}",
                    "model": model,
                    "params": params,
                    "params_json": serial,
                    "params_sha256": hashlib.sha256(
                        serial.encode()
                    ).hexdigest(),
                }
            )
    return trials


def build_estimator(
    name: str, params: dict[str, Any], seed: int, device: str
) -> Any:
    if name == "LogisticRegression":
        estimator = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "classifier",
                    LogisticRegression(max_iter=3000, random_state=seed),
                ),
            ]
        )
    elif name == "RandomForest":
        estimator = RandomForestClassifier(n_jobs=2, random_state=seed)
    elif name == "XGBoost":
        estimator = XGBClassifier(
            tree_method="hist",
            device=device,
            max_bin=256,
            base_score=0.5,
            eval_metric="logloss",
            n_jobs=2,
            random_state=seed,
        )
    elif name == "LightGBM":
        estimator = LGBMClassifier(n_jobs=2, verbosity=-1, random_state=seed)
    else:
        raise ValueError("Thuật toán không được hỗ trợ.")
    return estimator.set_params(**params)


def scored_metrics(
    labels: np.ndarray, scores: np.ndarray, threshold: float
) -> dict[str, Any]:
    result = metrics(labels, scores, threshold)
    result["composite_score"] = (
        0.5 * result["f1"] + 0.3 * result["roc_auc"] - 0.2 * result["fnr"]
    )
    return result


def constrained_threshold(
    labels: np.ndarray,
    scores: np.ndarray,
    minimum_precision: float,
    maximum_fpr: float,
) -> tuple[float, dict[str, Any]]:
    if not 0 < minimum_precision <= 1 or not 0 <= maximum_fpr < 1:
        raise ValueError("Sai giới hạn precision/FPR.")
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    positives = int((labels == 1).sum())
    negatives = int((labels == 0).sum())
    tp = recall[:-1] * positives
    fp = (
        np.divide(
            tp, precision[:-1], out=np.zeros_like(tp), where=precision[:-1] > 0
        )
        - tp
    )
    fpr = fp / negatives
    valid = np.flatnonzero(
        (precision[:-1] >= minimum_precision)
        & (fpr <= maximum_fpr + 1e-12)
        & (recall[:-1] > 0)
    )
    if not len(valid):
        raise ValueError("Không đạt ràng buộc precision/FPR trên OOF.")
    index = max(valid, key=lambda i: (recall[i], precision[i], -fpr[i]))
    lower = thresholds[index - 1] if index else thresholds[index]
    threshold = float((lower + thresholds[index]) / 2)
    return threshold, scored_metrics(labels, scores, threshold)


def repeated_folds(
    features: np.ndarray, families: np.ndarray, groups: np.ndarray
) -> list[tuple[int, int, np.ndarray, np.ndarray]]:
    result = []
    for seed in SEEDS:
        splitter = StratifiedGroupKFold(
            n_splits=3, shuffle=True, random_state=seed
        )
        for fold, (fitting, validation) in enumerate(
            splitter.split(features, families, groups)
        ):
            if set(groups[fitting]) & set(groups[validation]):
                raise ValueError("Nhóm dữ liệu giao nhau trong CV.")
            result.append((seed, fold, fitting, validation))
    return result


def run_search(
    features: np.ndarray,
    labels: np.ndarray,
    families: np.ndarray,
    groups: np.ndarray,
    ids: np.ndarray,
    directory: Path,
    device: str,
    minimum_precision: float,
    maximum_fpr: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    checkpoints = directory / "cv_checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    folds = repeated_folds(features, families, groups)
    assignments = [
        {
            "seed": seed,
            "fold": fold,
            "sample_id": str(ids[index]),
            "group_id": str(groups[index]),
        }
        for seed, fold, _, validation in folds
        for index in validation
    ]
    pd.DataFrame(assignments).to_csv(
        directory / "fold_manifest.csv", index=False
    )
    all_folds, all_trials = [], []
    for trial_index, trial in enumerate(search_trials()):
        oof = np.zeros((2, len(labels)), dtype=float)
        trial_folds = []
        for repeat, (seed, fold, fitting, validation) in enumerate(folds):
            name = f"{trial['trial_id']}_{seed}_{fold}"
            prediction_path = checkpoints / f"{name}.npz"
            metric_path = checkpoints / f"{name}.json"
            if prediction_path.exists() and metric_path.exists():
                saved = np.load(prediction_path, allow_pickle=False)
                record = json.loads(metric_path.read_text(encoding="utf-8"))
                if record["params_sha256"] != trial[
                    "params_sha256"
                ] or not np.array_equal(saved["validation"], validation):
                    raise ValueError("Checkpoint không khớp kế hoạch CV.")
                scores = saved["scores"]
            else:
                estimator = build_estimator(
                    trial["model"], trial["params"], seed, device
                )
                started = time.perf_counter()
                estimator.fit(features[fitting], labels[fitting])
                scores = probabilities(estimator, features[validation])
                record = {
                    "trial_id": trial["trial_id"],
                    "model": trial["model"],
                    "params_sha256": trial["params_sha256"],
                    "seed": seed,
                    "fold": fold,
                    "train_rows": len(fitting),
                    "validation_rows": len(validation),
                    "fit_and_predict_seconds": time.perf_counter() - started,
                    **{
                        key: value
                        for key, value in scored_metrics(
                            labels[validation], scores, 0.5
                        ).items()
                        if key in METRIC_NAMES
                    },
                }
                np.savez_compressed(
                    prediction_path, scores=scores, validation=validation
                )
                metric_path.write_text(
                    json.dumps(record, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            oof[SEEDS.index(seed), validation] = scores
            trial_folds.append(record)
            print(
                f"CV {trial_index * 6 + repeat + 1}/108: "
                f"{trial['trial_id']} {trial['model']} "
                f"seed={seed} fold={fold}",
                flush=True,
            )
        pooled_labels = np.tile(labels, 2)
        try:
            threshold, operating = constrained_threshold(
                pooled_labels, oof.ravel(), minimum_precision, maximum_fpr
            )
            constraint_met = True
        except ValueError:
            threshold, operating, constraint_met = (
                0.5,
                scored_metrics(pooled_labels, oof.ravel(), 0.5),
                False,
            )
        for record, (seed, _, _, validation) in zip(
            trial_folds, folds, strict=True
        ):
            calibrated = scored_metrics(
                labels[validation],
                oof[SEEDS.index(seed), validation],
                threshold,
            )
            record.update(
                {f"calibrated_{key}": calibrated[key] for key in METRIC_NAMES}
            )
        summary = {
            **trial,
            "cv_fit_count": 6,
            "threshold": threshold,
            "constraint_met": constraint_met,
            "oof_metrics": operating,
        }
        for prefix in ("", "calibrated_"):
            for metric in METRIC_NAMES:
                values = [
                    float(row[f"{prefix}{metric}"]) for row in trial_folds
                ]
                summary[f"{prefix}{metric}_mean"] = float(np.mean(values))
                summary[f"{prefix}{metric}_std"] = float(
                    np.std(values, ddof=1)
                )
        all_trials.append(summary)
        all_folds.extend(trial_folds)
        np.savez_compressed(
            directory / f"{trial['trial_id']}_oof.npz",
            scores=oof,
            labels=labels,
        )
        pd.DataFrame(all_folds).to_csv(
            directory / "cross_validation_results.csv", index=False
        )
        pd.DataFrame(
            [
                {
                    key: value
                    for key, value in row.items()
                    if key not in {"params", "oof_metrics"}
                }
                for row in all_trials
            ]
        ).to_csv(directory / "all_hyperparameter_trials.csv", index=False)
    return all_trials, all_folds
