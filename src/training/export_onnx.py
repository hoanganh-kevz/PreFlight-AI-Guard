"""Xuất ONNX với số chiều tường minh, giữ nguyên thứ tự lược đồ nguồn."""

from pathlib import Path
from typing import Any

import onnx
from onnxmltools import convert_lightgbm, convert_xgboost
from onnxmltools.convert.common.data_types import FloatTensorType as TreeType
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType


def export_model(
    name: str, model: Any, path: Path, feature_count: int
) -> None:
    if feature_count < 1:
        raise ValueError("Số đặc trưng phải dương.")
    if name in {"LogisticRegression", "RandomForest"}:
        graph = convert_sklearn(
            model,
            initial_types=[
                ("features", FloatTensorType([None, feature_count]))
            ],
            target_opset=15,
            options={id(model): {"zipmap": False}},
        )
    elif name == "LightGBM":
        graph = convert_lightgbm(
            model,
            initial_types=[("features", TreeType([None, feature_count]))],
            target_opset=15,
            zipmap=False,
        )
    elif name == "XGBoost":
        graph = convert_xgboost(
            model,
            initial_types=[("features", TreeType([None, feature_count]))],
            target_opset=15,
        )
    else:
        raise ValueError("Chưa hỗ trợ xuất thuật toán này.")
    for output in graph.graph.output:
        if output.type.tensor_type.shape.dim:
            output.type.tensor_type.shape.dim[0].dim_param = "batch"
    onnx.checker.check_model(graph)
    path.write_bytes(graph.SerializeToString())
