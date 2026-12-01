"""Hợp đồng 32 trường, trạng thái quan sát và vector không đệm dữ liệu."""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from pathlib import Path
from typing import Any, Literal

import numpy as np
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    computed_field,
    model_validator,
)

SCHEMA = json.loads(
    Path(__file__).with_name("schema.json").read_text(encoding="utf-8")
)
SCHEMA_ID: str = SCHEMA["schema_id"]
EXTRACTOR_VERSION = "1.0.0"
FEATURE_NAMES: tuple[str, ...] = tuple(
    item["name"] for item in SCHEMA["features"]
)
FEATURE_ORDER_SHA256 = hashlib.sha256(
    json.dumps(list(FEATURE_NAMES), separators=(",", ":")).encode()
).hexdigest()
if len(FEATURE_NAMES) != 32 or len(set(FEATURE_NAMES)) != 32:
    raise ValueError("Schema static_v2 phải có đúng 32 tên duy nhất.")


class State(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    UNKNOWN = "UNKNOWN"


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str
    state: State
    value: StrictInt | None
    source: str
    evidence: tuple[str, ...] = ()
    detail: str

    @model_validator(mode="after")
    def consistent_state(self) -> Observation:
        if self.state == State.UNKNOWN:
            if self.value is not None:
                raise ValueError("UNKNOWN không được chứa giá trị thay thế.")
        elif self.value is None or self.value < 0:
            raise ValueError("Quan sát đã biết phải có số nguyên không âm.")
        elif (self.state == State.ABSENT) != (self.value == 0):
            raise ValueError("ABSENT phải bằng 0; PRESENT phải lớn hơn 0.")
        return self


class MetadataValue(BaseModel):
    """Trạng thái của thuộc tính; PRESENT có thể chứa boolean false."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    state: State
    value: str | int | bool | None = None
    detail: str


class Component(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal[
        "activity", "activity-alias", "service", "receiver", "provider"
    ]
    name: MetadataValue
    exported_declared: MetadataValue
    enabled_declared: MetadataValue
    permission_declared: MetadataValue


class StaticExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_id: Literal["static_v2_32_v1"] = "static_v2_32_v1"
    extractor_version: str = EXTRACTOR_VERSION
    feature_order_sha256: str = FEATURE_ORDER_SHA256
    sha256: str
    format: Literal["BINARY_APK", "TEXT_XML_FIXTURE", "UNREADABLE"]
    features: tuple[Observation, ...]
    metadata: dict[str, MetadataValue] = Field(default_factory=dict)
    components: tuple[Component, ...] = ()
    coverage: dict[str, bool] = Field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    runtime_permission_granted: Literal["UNKNOWN"] = "UNKNOWN"
    runtime_accessibility_enabled: Literal["UNKNOWN"] = "UNKNOWN"
    actual_api_execution: Literal["UNKNOWN"] = "UNKNOWN"
    model_inference_performed: Literal[False] = False

    @model_validator(mode="before")
    @classmethod
    def validate_serialized_computed_fields(cls, data: Any) -> Any:
        """Đọc lại JSON xuất ra, nhưng không chấp nhận vector bị sửa."""
        if not isinstance(data, dict):
            return data
        if not {"ordered_values", "vector_complete"}.intersection(data):
            return data
        copied = dict(data)
        features = tuple(
            Observation.model_validate(item) for item in copied["features"]
        )
        expected = {
            "ordered_values": [item.value for item in features],
            "vector_complete": all(
                item.state != State.UNKNOWN for item in features
            ),
        }
        for key, value in expected.items():
            if key in copied and copied.pop(key) != value:
                raise ValueError("Trường suy ra không khớp bằng chứng: " + key)
        copied["features"] = features
        return copied

    @model_validator(mode="after")
    def ordered_contract(self) -> StaticExtraction:
        if (
            self.feature_order_sha256 != FEATURE_ORDER_SHA256
            or self.extractor_version != EXTRACTOR_VERSION
        ):
            raise ValueError("Sai phiên bản extractor hoặc hash thứ tự.")
        if tuple(item.name for item in self.features) != FEATURE_NAMES:
            raise ValueError("Sai số lượng hoặc thứ tự 32 trường static_v2.")
        for item, spec in zip(self.features, SCHEMA["features"]):
            if item.value is None:
                continue
            if spec["type"] == "binary" and item.value not in (0, 1):
                raise ValueError("Cờ binary phải bằng 0 hoặc 1.")
            if spec["type"] == "positive_integer" and item.value < 1:
                raise ValueError("SDK đã xác định phải lớn hơn 0.")
        return self

    @computed_field
    @property
    def ordered_values(self) -> list[int | None]:
        return [item.value for item in self.features]

    @computed_field
    @property
    def vector_complete(self) -> bool:
        return all(item.state != State.UNKNOWN for item in self.features)

    def vector(self) -> np.ndarray:
        """Chỉ xuất vector đầy đủ; không suy luận và không tự điền 0."""
        if not self.vector_complete:
            raise ValueError("Có trường UNKNOWN; không được tạo vector ML.")
        return np.asarray([self.ordered_values], dtype=np.float32)

    def by_name(self) -> dict[str, Observation]:
        return {item.name: item for item in self.features}


class Observations:
    """Bộ dựng nội bộ, luôn bắt đầu với 32 giá trị UNKNOWN."""

    def __init__(self) -> None:
        self.items = {
            name: Observation(
                name=name,
                state=State.UNKNOWN,
                value=None,
                source=spec["source"],
                detail="Chưa đọc được nguồn bằng chứng bắt buộc.",
            )
            for name, spec in zip(FEATURE_NAMES, SCHEMA["features"])
        }

    def set(
        self,
        name: str,
        value: int | None,
        source: str,
        detail: str,
        evidence: tuple[str, ...] = (),
    ) -> None:
        state = (
            State.UNKNOWN
            if value is None
            else State.PRESENT
            if value > 0
            else State.ABSENT
        )
        self.items[name] = Observation(
            name=name,
            state=state,
            value=value,
            source=source,
            evidence=evidence,
            detail=detail,
        )

    def ordered(self) -> tuple[Observation, ...]:
        return tuple(self.items[name] for name in FEATURE_NAMES)


def schema_document() -> dict[str, Any]:
    return {**SCHEMA, "feature_order_sha256": FEATURE_ORDER_SHA256}
