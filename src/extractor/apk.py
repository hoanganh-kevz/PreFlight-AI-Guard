"""Phân tích APK tĩnh, giới hạn tài nguyên và suy giảm an toàn khi APK hỏng."""

from __future__ import annotations

import hashlib
import io
import logging
import re
import zipfile
from pathlib import Path
from typing import Any

from defusedxml import ElementTree

from src.schemas import (
    API_FEATURES,
    PERMISSION_FEATURES,
    AppFeatures,
    CustomApp,
    ExtractionResult,
)

LOGGER = logging.getLogger(__name__)
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_EXPANDED_BYTES = 64 * 1024 * 1024
MAX_ENTRY_BYTES = 16 * 1024 * 1024
ANDROID = "{http://schemas.android.com/apk/res/android}"
AI_WORDS = re.compile(
    r"(?:\bai\b|gpt|voice|photo|chat|\bart\b)", re.IGNORECASE
)


def build_features(
    app: CustomApp, api_counts: dict[str, int] | None = None
) -> AppFeatures:
    """Dùng cùng cách tạo đặc trưng cho dữ liệu, mô phỏng và APK."""
    values: dict[str, float] = {}
    for permission in app.permissions:
        name = permission.rsplit(".", 1)[-1]
        if name in PERMISSION_FEATURES:
            values[PERMISSION_FEATURES[name]] = 1.0
    counts = api_counts or {
        name: app.api_calls.count(name) for name in API_FEATURES
    }
    for name, feature in API_FEATURES.items():
        values[feature] = float(min(100, max(0, counts.get(name, 0))))
    permission_count = sum(
        values.get(name, 0) for name in PERMISSION_FEATURES.values()
    )
    api_count = sum(values[name] for name in API_FEATURES.values())
    values.update(
        has_ai_keyword_in_name=float(
            bool(AI_WORDS.search(app.app_name + " " + app.package_name))
        ),
        is_sideloaded_signature=float(app.is_debug_or_self_signed),
        permission_to_api_ratio=min(
            35.0, permission_count / max(1, api_count)
        ),
        exported_services_count=float(app.exported_services_count),
        min_sdk_version=float(app.min_sdk_version),
        accessibility_can_retrieve_window_content=float(
            app.can_retrieve_window_content
        ),
        uses_cleartext_traffic=float(app.uses_cleartext_traffic),
        sensitive_permission_count=permission_count,
    )
    return AppFeatures(**values)


def _manifest_app(root: Any, filename: str) -> CustomApp:
    application = root.find("application")
    permissions = [
        node.get(ANDROID + "name", "")
        for node in root.findall("uses-permission")
    ]
    permissions.extend(
        node.get(ANDROID + "permission", "")
        for node in root.findall(".//service")
    )
    sdk_node = root.find("uses-sdk")
    sdk_text = (
        sdk_node.get(ANDROID + "minSdkVersion", "1")
        if sdk_node is not None
        else "1"
    )
    sdk = int(sdk_text) if str(sdk_text).isdigit() else 1
    label = (
        application.get(ANDROID + "label", filename)
        if application is not None
        else filename
    )
    return CustomApp(
        app_name=str(label)[:120],
        package_name=str(root.get("package", "unknown.package"))[:160],
        permissions=permissions[:100],
        min_sdk_version=min(100, max(1, sdk)),
        exported_services_count=min(
            100,
            sum(
                node.get(ANDROID + "exported") == "true"
                for node in root.findall(".//service")
            ),
        ),
        uses_cleartext_traffic=application is not None
        and application.get(ANDROID + "usesCleartextTraffic") == "true",
        is_debug_or_self_signed=application is not None
        and application.get(ANDROID + "debuggable") == "true",
    )


def _count_markers(blob: bytes) -> dict[str, int]:
    counts = {
        name: min(100, blob.count(name.encode("ascii")))
        for name in API_FEATURES
    }
    counts["Runtime.exec"] = min(
        100, counts["Runtime.exec"] + blob.count(b"Ljava/lang/Runtime;->exec")
    )
    return counts


def extract_apk(
    data: bytes, filename: str = "uploaded.apk"
) -> ExtractionResult:
    """Đọc ZIP/manifest/DEX, tuyệt đối không cài hoặc chạy nội dung APK."""
    digest = hashlib.sha256(data).hexdigest()
    warnings: list[str] = []
    app = CustomApp(app_name=Path(filename).name[:120] or "unknown.apk")
    mode = "STATIC_FALLBACK"
    complete = False
    markers = data[:262144]
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if (
                len(entries) > 1000
                or sum(entry.file_size for entry in entries)
                > MAX_EXPANDED_BYTES
            ):
                raise ValueError(
                    "APK vượt giới hạn số tệp hoặc dung lượng giải nén."
                )
            if any(entry.file_size > MAX_ENTRY_BYTES for entry in entries):
                raise ValueError("Có tệp con vượt giới hạn phân tích tĩnh.")
            manifest = archive.read("AndroidManifest.xml")
            if len(manifest) > 1024 * 1024:
                raise ValueError("Manifest vượt giới hạn 1 MiB.")
            if manifest.lstrip().startswith(b"<"):
                app = _manifest_app(
                    ElementTree.fromstring(manifest), app.app_name
                )
                warnings.append(
                    "Manifest XML văn bản được đọc bằng bộ phân tích dự phòng."
                )
            else:
                from androguard.core.apk import APK
                from loguru import logger as androguard_logger

                androguard_logger.disable("androguard")

                apk = APK(data, raw=True)
                if not apk.is_valid_APK():
                    raise ValueError(
                        "Androguard không xác nhận được manifest APK."
                    )
                app = _manifest_app(
                    apk.get_android_manifest_xml(), app.app_name
                )
                app.app_name = str(apk.get_app_name() or app.app_name)[:120]
                certificates = apk.get_certificates()
                if certificates:
                    app.is_debug_or_self_signed = any(
                        certificate.issuer == certificate.subject
                        or "android debug"
                        in certificate.subject.human_friendly.lower()
                        for certificate in certificates
                    )
                else:
                    warnings.append("Chưa đọc được chứng thư ký APK.")
                mode = "ANDROGUARD"
                complete = bool(certificates)
            chunks: list[bytes] = []
            dex_files = [
                entry
                for entry in entries
                if re.fullmatch(r"classes\d*\.dex", entry.filename)
            ]
            if len(dex_files) > 8:
                complete = False
                warnings.append(
                    "APK có hơn 8 DEX; kết quả chỉ bao phủ 8 tệp đầu."
                )
            for entry in dex_files[:8]:
                dex_bytes = archive.read(entry)
                if mode == "ANDROGUARD":
                    from androguard.core.dex import DEX

                    dex = DEX(dex_bytes)
                    references = [
                        method.get_class_name() + "->" + method.get_name()
                        for method in dex.get_methods()
                    ]
                    chunks.append("\n".join(references).encode("utf-8"))
                else:
                    chunks.append(dex_bytes)
            for entry in entries:
                if (
                    entry.filename.startswith("res/xml/")
                    and entry.file_size <= 65536
                ):
                    value = archive.read(entry)
                    if not value.lstrip().startswith(b"<"):
                        from androguard.core.axml import AXMLPrinter

                        printer = AXMLPrinter(value)
                        value = (
                            printer.get_xml() if printer.is_valid() else b""
                        )
                    if value:
                        config = ElementTree.fromstring(value)
                        app.can_retrieve_window_content = (
                            app.can_retrieve_window_content
                            or config.get(ANDROID + "canRetrieveWindowContent")
                            == "true"
                            or config.get("canRetrieveWindowContent") == "true"
                        )
            if "assets/static_signals.txt" in archive.namelist():
                info = archive.getinfo("assets/static_signals.txt")
                if info.file_size <= 65536:
                    chunks.append(archive.read(info))
                    warnings.append(
                        (
                            "Tín hiệu dạng chuỗi trong tài sản APK "
                            "chỉ là bằng "
                            "chứng tham chiếu tĩnh."
                        )
                    )
            if not dex_files:
                complete = False
                warnings.append("APK không có DEX để kiểm tra tham chiếu API.")
            markers = b"\n".join(chunks) if chunks else manifest
    except Exception as exc:
        LOGGER.info(
            "apk_static_fallback",
            extra={"reason": type(exc).__name__, "sha256": digest},
        )
        complete = False
        mode = "STATIC_FALLBACK"
        warnings.append(
            (
                "APK hỏng hoặc thiếu cấu trúc. Kết quả chỉ dựa trên"
                " chuỗi quan sát được."
            )
        )
        for permission in PERMISSION_FEATURES:
            if permission.encode("ascii") in markers:
                app.permissions.append(permission)
    counts = _count_markers(markers)
    if not app.permissions and not any(counts.values()):
        warnings.append(
            "Chưa đủ bằng chứng tĩnh để xác nhận ứng dụng an toàn."
        )
    warnings.append(
        (
            "APK tĩnh không cho biết quyền Trợ năng đã được bật"
            " hoặc ứng dụng được cài từ nguồn nào."
        )
    )
    if app.is_debug_or_self_signed:
        warnings.append(
            (
                "Chứng thư tự ký/debug là chỉ báo cần xác minh nhà "
                "phát hành, không chứng minh cài ngoài kho."
            )
        )
    return ExtractionResult(
        app_name=app.app_name,
        package_name=app.package_name,
        sha256=digest,
        analysis_mode=mode,
        analysis_complete=complete,
        features=build_features(app, counts),
        warnings=warnings,
    )
