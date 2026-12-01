"""Xác minh CUDA thật, tránh âm thầm ghi nhận CPU là huấn luyện GPU."""

from __future__ import annotations

import json
import logging
import subprocess
from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
from xgboost import XGBClassifier, build_info
from xgboost.core import XGBoostError

TrainingDevice = Literal["auto", "cpu", "cuda"]
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class TrainingBackend:
    requested: TrainingDevice
    xgboost_device: str
    cuda_verified: bool
    gpu_inventory: str
    note: str

    def to_dict(self) -> dict[str, str | bool]:
        return asdict(self)


def resolve_training_backend(requested: TrainingDevice) -> TrainingBackend:
    if requested not in {"auto", "cpu", "cuda"}:
        raise ValueError("Thiết bị huấn luyện phải là auto, cpu hoặc cuda.")
    if requested == "cpu":
        return TrainingBackend("cpu", "cpu", False, "", "Chọn CPU rõ ràng.")
    try:
        if not build_info().get("USE_CUDA", False):
            raise RuntimeError("Bản XGBoost hiện tại không có CUDA.")
        rng = np.random.default_rng(42)
        features = rng.normal(size=(2048, 35)).astype(np.float32)
        labels = (features[:, 0] + features[:, 1] > 0).astype(np.int64)
        probe = XGBClassifier(
            n_estimators=4,
            max_depth=2,
            tree_method="hist",
            device="cuda:0",
            n_jobs=2,
            random_state=42,
        )
        probe.fit(features, labels)
        actual = json.loads(probe.get_booster().save_config())["learner"][
            "generic_param"
        ]["device"]
        if not str(actual).startswith("cuda:"):
            raise RuntimeError(
                "XGBoost đã chuyển về CPU; chưa xác minh được CUDA."
            )
    except (XGBoostError, RuntimeError) as exc:
        if requested == "cuda":
            raise RuntimeError(
                "Đã yêu cầu CUDA nhưng kiểm tra GPU thất bại. "
                "Không tự chuyển sang CPU."
            ) from exc
        LOGGER.warning("cuda_unavailable", extra={"reason": str(exc)})
        return TrainingBackend("auto", "cpu", False, "", str(exc))
    try:
        inventory = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=index,name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        inventory = f"Không đọc được nvidia-smi: {type(exc).__name__}"
    return TrainingBackend(
        requested,
        str(actual),
        True,
        inventory,
        "XGBoost đã fit thử và xác minh cấu hình CUDA của booster. "
        "Các thuật toán CPU được ghi thiết bị riêng trong benchmark.",
    )
