"""Tiện ích ONNX dùng chung, tách biệt thư viện huấn luyện khỏi API."""

from pathlib import Path

import numpy as np
import onnxruntime as ort


def make_session(path: Path) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(path), sess_options=options, providers=["CPUExecutionProvider"]
    )


def probability(
    session: ort.InferenceSession, features: np.ndarray
) -> np.ndarray:
    values = session.run(
        None, {session.get_inputs()[0].name: features.astype(np.float32)}
    )
    for value in values:
        if (
            isinstance(value, np.ndarray)
            and value.ndim == 2
            and value.shape[1] == 2
        ):
            return value[:, 1].astype(float)
    raise ValueError("ONNX không trả ma trận xác suất hai lớp.")
