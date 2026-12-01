"Giải thích SHAP có kiểm tra tính cộng và diễn giải tiếng Việt theo tín hiệu."

from __future__ import annotations

from threading import Lock
from typing import Any

import numpy as np
import shap
from sklearn.pipeline import Pipeline

from src.schemas import (
    FEATURE_NAMES,
    AppFeatures,
    Explanation,
    FeatureAttribution,
)

LABELS: dict[str, str] = {
    "bind_accessibility_service": "Dịch vụ Trợ năng",
    "system_alert_window": "Hiển thị đè màn hình",
    "receive_sms": "Nhận SMS",
    "read_sms": "Đọc SMS",
    "send_sms": "Gửi SMS",
    "request_install_packages": "Cài ứng dụng khác",
    "read_contacts": "Đọc danh bạ",
    "record_audio": "Thu âm",
    "camera": "Máy ảnh",
    "get_tasks": "Theo dõi tác vụ",
    "write_settings": "Đổi cài đặt hệ thống",
    "internet": "Kết nối mạng",
    "read_external_storage": "Đọc bộ nhớ dùng chung",
    "read_phone_state": "Đọc trạng thái điện thoại",
    "receive_boot_completed": "Khởi động cùng thiết bị",
    "wake_lock": "Giữ thiết bị hoạt động",
    "bind_notification_listener_service": "Dịch vụ đọc thông báo",
    "api_get_root_in_active_window": "Tham chiếu đọc màn hình đang mở",
    "api_perform_global_action": "Tham chiếu thao tác toàn cục",
    "api_sms_manager": "Tham chiếu xử lý SMS",
    "api_dex_class_loader": "Tham chiếu nạp mã động",
    "api_http_url_connection": "Tham chiếu kết nối HTTP",
    "api_get_device_id": "Tham chiếu định danh thiết bị",
    "api_set_component_enabled_setting": "Đổi trạng thái thành phần ứng dụng",
    "api_get_installed_packages": "Liệt kê ứng dụng",
    "api_runtime_exec": "Tham chiếu chạy lệnh",
    "api_webview_load_url": "Nạp nội dung WebView",
    "has_ai_keyword_in_name": "Tên có từ khóa AI",
    "is_sideloaded_signature": "Chỉ báo chứng thư tự ký/debug",
    "permission_to_api_ratio": "Tỷ lệ quyền trên tham chiếu API",
    "exported_services_count": "Số dịch vụ công khai",
    "min_sdk_version": "Phiên bản Android tối thiểu",
    "accessibility_can_retrieve_window_content": (
        "Cấu hình đọc nội dung cửa sổ"
    ),
    "uses_cleartext_traffic": "Cho phép lưu lượng không mã hóa",
    "sensitive_permission_count": "Số quyền được theo dõi",
}


def describe(feature: str, positive: bool, features: AppFeatures) -> str:
    label = LABELS[feature]
    if not positive:
        return f"{label} góp phần giảm điểm rủi ro theo mô hình."
    if getattr(features, feature) == 0:
        return (
            f"Không quan sát tín hiệu {label.lower()}. Sự vắng mặt này "
            "góp phần tăng điểm trong tổ hợp mà mô hình đã học."
        )
    if feature in {
        "bind_accessibility_service",
        "api_get_root_in_active_window",
        "api_perform_global_action",
        "accessibility_can_retrieve_window_content",
    }:
        if features.has_ai_keyword_in_name:
            return (
                "Ứng dụng mang tên công cụ AI có tín hiệu Trợ "
                "năng/đọc hoặc thao tác màn hình; cần xác minh "
                "trước khi mở ví."
            )
        return (
            "Tín hiệu Trợ năng có thể cho phép đọc hoặc tác "
            "động giao diện; cần xác minh mục đích sử dụng."
        )
    if feature in {
        "receive_sms",
        "read_sms",
        "send_sms",
        "api_sms_manager",
        "bind_notification_listener_service",
    }:
        return (
            "Có tín hiệu xử lý SMS hoặc thông báo; mã xác thực "
            "có thể bị lộ nếu ứng dụng bị lạm dụng."
        )
    if feature == "system_alert_window":
        return (
            "Quyền hiển thị đè có thể được dùng để che giao "
            "diện hoặc tạo màn hình đăng nhập giả."
        )
    if feature in {
        "api_dex_class_loader",
        "request_install_packages",
        "api_runtime_exec",
    }:
        return (
            "Có khả năng nạp mã hoặc cài thêm ứng dụng, làm "
            "tăng bề mặt rủi ro."
        )
    if feature == "is_sideloaded_signature":
        return (
            "Chứng thư có chỉ báo tự ký/debug; cần kiểm tra nhà"
            " phát hành và nguồn cài đặt thực tế."
        )
    if feature == "api_set_component_enabled_setting":
        return (
            "Có tham chiếu thay đổi trạng thái thành phần; API "
            "này cũng có thể phục vụ chức năng hợp lệ."
        )
    return (
        f"{label} làm tăng điểm rủi ro trong tổ hợp đặc trưng "
        "mà mô hình đã học."
    )


class RiskExplainer:
    def __init__(self, model: Any, background: np.ndarray) -> None:
        self.model = model
        self.lock = Lock()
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

    def explain(self, features: AppFeatures) -> Explanation:
        row = features.vector()
        values = self.scaler.transform(row) if self.linear else row
        with self.lock:
            explanation = self.explainer(values)
        contributions = np.asarray(explanation.values)
        base = np.asarray(explanation.base_values)
        if contributions.ndim == 3:
            contributions = contributions[0, :, 1]
            expected = float(base.reshape(-1, base.shape[-1])[0, 1])
        else:
            contributions = contributions.reshape(-1)
            expected = float(base.reshape(-1)[0])
        output = (
            float(self.model.decision_function(row)[0])
            if self.linear
            else float(self.model.predict_proba(row)[0, 1])
        )
        error = abs(expected + float(contributions.sum()) - output)
        if (
            len(contributions) != len(FEATURE_NAMES)
            or not np.isfinite(contributions).all()
            or error > 0.001
        ):
            raise ValueError("Giải thích SHAP không khớp đầu ra mô hình.")
        attributions = [
            FeatureAttribution(
                feature=name,
                label=LABELS[name],
                value=float(getattr(features, name)),
                shap_value=float(value),
                direction="INCREASE" if value > 0 else "DECREASE",
                reason=describe(name, bool(value > 0), features),
            )
            for name, value in zip(FEATURE_NAMES, contributions, strict=True)
        ]
        attributions.sort(key=lambda item: abs(item.shap_value), reverse=True)
        return Explanation(
            method="LinearExplainer" if self.linear else "TreeExplainer",
            units="log_odds" if self.linear else "probability",
            base_value=expected,
            output_value=output,
            additivity_error=error,
            all_attributions=attributions,
        )
