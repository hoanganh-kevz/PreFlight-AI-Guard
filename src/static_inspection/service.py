"""Cách ly parser bằng tiến trình có timeout, tách bằng chứng và quy tắc."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from src.paths import ROOT
from src.static_v2.schema import Observations, StaticExtraction

WORKER_TIMEOUT_SECONDS = 20


class RuleFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    rule_id: str
    severity: Literal["INFO", "REVIEW", "INCOMPLETE"]
    explanation_type: Literal["RULE_BASED"] = "RULE_BASED"
    feature_names: tuple[str, ...]
    message: str


class InspectionResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    inspection_id: str
    mode: Literal["STATIC_INSPECTION"] = "STATIC_INSPECTION"
    inspection_status: Literal["COMPLETE", "ANALYSIS_INCOMPLETE"]
    classification_status: Literal["NOT_PERFORMED"] = "NOT_PERFORMED"
    security_verdict: Literal["NOT_CLASSIFIED", "INDETERMINATE"]
    processing_time_ms: float
    model_used: Literal[False] = False
    extraction: StaticExtraction
    rule_findings: tuple[RuleFinding, ...]
    remediation: tuple[str, ...]
    scope_note: str


def unavailable(data: bytes, reason: str) -> StaticExtraction:
    return StaticExtraction(
        sha256=hashlib.sha256(data).hexdigest(),
        format="UNREADABLE",
        features=Observations().ordered(),
        coverage={
            "archive": False,
            "manifest": False,
            "application": False,
            "dex": False,
        },
        errors=(reason,),
        warnings=(
            "Chưa đủ bằng chứng; không được kết luận ứng dụng an toàn.",
        ),
    )


def extract_in_worker(data: bytes) -> StaticExtraction:
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    environment = {
        **os.environ,
        "PYTHONIOENCODING": "utf-8",
        "LOGURU_LEVEL": "ERROR",
    }
    try:
        process = subprocess.run(
            [sys.executable, "-m", "src.static_inspection.worker"],
            input=data,
            capture_output=True,
            timeout=WORKER_TIMEOUT_SECONDS,
            cwd=ROOT,
            env=environment,
            creationflags=flags,
            check=False,
        )
        if process.returncode or len(process.stdout) > 32 * 1024 * 1024:
            return unavailable(data, "Tiến trình parser chưa hoàn tất hợp lệ.")
        result = StaticExtraction.model_validate_json(process.stdout)
        if result.sha256 != hashlib.sha256(data).hexdigest():
            return unavailable(
                data, "Không khớp SHA-256 đầu vào và kết quả parser."
            )
        return result
    except subprocess.TimeoutExpired:
        return unavailable(
            data, "Hết thời hạn phân tích; tiến trình parser đã dừng."
        )
    except (OSError, ValueError):
        return unavailable(data, "Không đọc được kết quả tiến trình parser.")


def rules(extraction: StaticExtraction) -> tuple[RuleFinding, ...]:
    features = extraction.by_name()
    findings = []
    if not extraction.vector_complete:
        findings.append(
            RuleFinding(
                rule_id="incomplete_evidence",
                severity="INCOMPLETE",
                feature_names=tuple(
                    item.name
                    for item in extraction.features
                    if item.value is None
                ),
                message=(
                    "Có dữ liệu chưa xác định. Không có cơ sở kết luận "
                    "an toàn hoặc mã độc."
                ),
            )
        )
    if features["service_binds_accessibility"].value == 1:
        findings.append(
            RuleFinding(
                rule_id="accessibility_declared",
                severity="REVIEW",
                feature_names=("service_binds_accessibility",),
                message=(
                    "Ứng dụng khai báo dịch vụ Trợ năng. "
                    "Hãy xác minh mục đích "
                    "và nhà phát hành; ứng dụng hỗ trợ hợp lệ cũng có thể "
                    "khai báo dịch vụ này."
                ),
            )
        )
    sms = tuple(
        name
        for name in (
            "perm_requested_read_sms",
            "perm_requested_receive_sms",
            "service_binds_notification_listener",
        )
        if features[name].value == 1
    )
    if sms:
        findings.append(
            RuleFinding(
                rule_id="message_access_declared",
                severity="REVIEW",
                feature_names=sms,
                message=(
                    "Có khai báo liên quan SMS hoặc thông báo. Chỉ cấp quyền "
                    "khi hiểu rõ chức năng; chưa biết quyền đã được bật "
                    "hay chưa."
                ),
            )
        )
    if features["perm_requested_system_alert_window"].value == 1:
        findings.append(
            RuleFinding(
                rule_id="overlay_declared",
                severity="REVIEW",
                feature_names=("perm_requested_system_alert_window",),
                message=(
                    "Có khai báo hiển thị đè. Đây là chỉ báo cần kiểm tra, "
                    "không chứng minh ứng dụng đang che giao diện."
                ),
            )
        )
    findings.append(
        RuleFinding(
            rule_id="no_classifier",
            severity="INFO",
            feature_names=(),
            message=(
                "Đây là cảnh báo quy tắc từ bằng chứng tĩnh, không phải SHAP "
                "hoặc xác suất malware. static_v2 chưa có classifier "
                "được kiểm định."
            ),
        )
    )
    return tuple(findings)


def inspect_bytes(data: bytes) -> InspectionResult:
    started = time.perf_counter()
    extraction = extract_in_worker(data)
    findings = rules(extraction)
    return InspectionResult(
        inspection_id=uuid4().hex,
        inspection_status="COMPLETE"
        if extraction.vector_complete
        else "ANALYSIS_INCOMPLETE",
        security_verdict="NOT_CLASSIFIED"
        if extraction.vector_complete
        else "INDETERMINATE",
        processing_time_ms=(time.perf_counter() - started) * 1000,
        extraction=extraction,
        rule_findings=findings,
        remediation=(
            (
                "Đối chiếu tên ứng dụng và nhà phát hành với nguồn chính thức "
                "trước khi sử dụng ví."
            ),
            (
                "Xem các quyền và dịch vụ Trợ năng trong Cài đặt Android. "
                "Xác minh trước khi thay đổi công cụ hỗ trợ mà bạn đang cần."
            ),
            (
                "Nếu còn nghi ngờ hoặc phân tích thiếu dữ liệu, tạm dừng "
                "thao tác tài chính và nhờ người tin cậy hỗ trợ."
            ),
        ),
        scope_note=(
            "Chỉ đọc tĩnh APK trong tiến trình riêng. Không cài/chạy APK, "
            "không quét thiết bị, không khóa ví thật và "
            "không kết luận malware."
        ),
    )
