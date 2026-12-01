"Lược đồ dữ liệu và thứ tự 35 đặc trưng dùng chung cho huấn luyện và suy luận."

from __future__ import annotations

from typing import Annotated, Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

Binary = Annotated[float, Field(ge=0, le=1)]
Frequency = Annotated[float, Field(ge=0, le=100)]
ScenarioId = Literal[
    "benign_ai_photo",
    "fake_ai_trojan_accessibility",
    "stealth_overlay_malware",
]


class AppFeatures(BaseModel):
    "Giá trị mặc định biểu diễn tín hiệu chưa quan sát trong phân tích tĩnh."

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    bind_accessibility_service: Binary = 0
    system_alert_window: Binary = 0
    receive_sms: Binary = 0
    read_sms: Binary = 0
    send_sms: Binary = 0
    request_install_packages: Binary = 0
    read_contacts: Binary = 0
    record_audio: Binary = 0
    camera: Binary = 0
    get_tasks: Binary = 0
    write_settings: Binary = 0
    internet: Binary = 0
    read_external_storage: Binary = 0
    read_phone_state: Binary = 0
    receive_boot_completed: Binary = 0
    wake_lock: Binary = 0
    bind_notification_listener_service: Binary = 0
    api_get_root_in_active_window: Frequency = 0
    api_perform_global_action: Frequency = 0
    api_sms_manager: Frequency = 0
    api_dex_class_loader: Frequency = 0
    api_http_url_connection: Frequency = 0
    api_get_device_id: Frequency = 0
    api_set_component_enabled_setting: Frequency = 0
    api_get_installed_packages: Frequency = 0
    api_runtime_exec: Frequency = 0
    api_webview_load_url: Frequency = 0
    has_ai_keyword_in_name: Binary = 0
    is_sideloaded_signature: Binary = 0
    permission_to_api_ratio: Annotated[float, Field(ge=0, le=35)] = 0
    exported_services_count: Annotated[float, Field(ge=0, le=100)] = 0
    min_sdk_version: Annotated[float, Field(ge=1, le=100)] = 23
    accessibility_can_retrieve_window_content: Binary = 0
    uses_cleartext_traffic: Binary = 0
    sensitive_permission_count: Annotated[float, Field(ge=0, le=17)] = 0

    def vector(self) -> np.ndarray:
        """Xuất hàng float32 đúng thứ tự đã ghi trong artifact ONNX."""
        return np.array(
            [[getattr(self, name) for name in FEATURE_NAMES]], dtype=np.float32
        )


FEATURE_NAMES: tuple[str, ...] = tuple(AppFeatures.model_fields)
PERMISSION_FEATURES: dict[str, str] = {
    "BIND_ACCESSIBILITY_SERVICE": "bind_accessibility_service",
    "SYSTEM_ALERT_WINDOW": "system_alert_window",
    "RECEIVE_SMS": "receive_sms",
    "READ_SMS": "read_sms",
    "SEND_SMS": "send_sms",
    "REQUEST_INSTALL_PACKAGES": "request_install_packages",
    "READ_CONTACTS": "read_contacts",
    "RECORD_AUDIO": "record_audio",
    "CAMERA": "camera",
    "GET_TASKS": "get_tasks",
    "WRITE_SETTINGS": "write_settings",
    "INTERNET": "internet",
    "READ_EXTERNAL_STORAGE": "read_external_storage",
    "READ_PHONE_STATE": "read_phone_state",
    "RECEIVE_BOOT_COMPLETED": "receive_boot_completed",
    "WAKE_LOCK": "wake_lock",
    "BIND_NOTIFICATION_LISTENER_SERVICE": "bind_notification_listener_service",
}
API_FEATURES: dict[str, str] = {
    "getRootInActiveWindow": "api_get_root_in_active_window",
    "performGlobalAction": "api_perform_global_action",
    "SmsManager": "api_sms_manager",
    "DexClassLoader": "api_dex_class_loader",
    "HttpURLConnection": "api_http_url_connection",
    "getDeviceId": "api_get_device_id",
    "setComponentEnabledSetting": "api_set_component_enabled_setting",
    "getInstalledPackages": "api_get_installed_packages",
    "Runtime.exec": "api_runtime_exec",
    "loadUrl": "api_webview_load_url",
}


class CustomApp(BaseModel):
    model_config = ConfigDict(extra="forbid")
    app_name: str = Field(
        default="Ứng dụng tùy chỉnh", min_length=1, max_length=120
    )
    package_name: str = Field(default="demo.custom.app", max_length=160)
    permissions: list[str] = Field(default_factory=list, max_length=100)
    api_calls: list[str] = Field(default_factory=list, max_length=100)
    is_debug_or_self_signed: bool = False
    exported_services_count: int = Field(default=0, ge=0, le=100)
    min_sdk_version: int = Field(default=26, ge=1, le=100)
    can_retrieve_window_content: bool = False
    uses_cleartext_traffic: bool = False


class SimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: ScenarioId | None = None
    custom: CustomApp | None = None

    @model_validator(mode="after")
    def one_source(self) -> SimulationRequest:
        if (self.scenario_id is None) == (self.custom is None):
            raise ValueError("Chọn một kịch bản hoặc một ứng dụng tùy chỉnh.")
        return self


class ExtractionResult(BaseModel):
    app_name: str
    package_name: str
    sha256: str
    analysis_mode: Literal["ANDROGUARD", "STATIC_FALLBACK", "SIMULATION"]
    analysis_complete: bool
    features: AppFeatures
    warnings: list[str] = Field(default_factory=list)


class FeatureAttribution(BaseModel):
    feature: str
    label: str
    value: float
    shap_value: float
    direction: Literal["INCREASE", "DECREASE"]
    reason: str


class Explanation(BaseModel):
    method: Literal["TreeExplainer", "LinearExplainer"]
    units: Literal["probability", "log_odds"]
    base_value: float
    output_value: float
    additivity_error: float
    all_attributions: list[FeatureAttribution]


class ScanResult(BaseModel):
    scan_id: str
    app_name: str
    package_name: str
    sha256: str
    analysis_mode: Literal["ANDROGUARD", "STATIC_FALLBACK", "SIMULATION"]
    analysis_complete: bool
    risk_score: float = Field(ge=0, le=100)
    threat_level: Literal["SAFE", "WARNING", "CRITICAL_BLOCK"]
    inference_time_ms: float
    total_scan_time_ms: float
    model_name: str
    top_reasons: list[FeatureAttribution]
    explanation: Explanation
    action_recommended: str
    wallet_allowed: bool
    features: AppFeatures
    warnings: list[str]
    synthetic_training: bool = True


class HealthResponse(BaseModel):
    status: Literal["ok"]
    active_model: str
    runtime: str
    feature_count: int
    synthetic_training: bool
    benchmark: dict[str, Any]
    active_model_version: str = "synthetic_v1"
    model_versions: dict[str, Any] = Field(default_factory=dict)
