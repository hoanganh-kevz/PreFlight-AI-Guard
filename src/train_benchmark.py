"""CLI/import cũ được giữ để notebook và kiểm thử tiếp tục hoạt động."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.training.train_synthetic import (
    MODELS,
    SIZE_LIMIT,
    benchmark_latency,
    composite,
    evaluate,
    export_model,
    main,
    make_session,
    probability,
    train_benchmark,
)

__all__ = [
    "MODELS",
    "SIZE_LIMIT",
    "benchmark_latency",
    "composite",
    "evaluate",
    "export_model",
    "make_session",
    "probability",
    "train_benchmark",
]

if __name__ == "__main__":
    main()
