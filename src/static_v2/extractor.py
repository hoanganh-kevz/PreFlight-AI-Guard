"""Điều phối trích xuất tĩnh riêng biệt; không gọi bất kỳ mô hình nào."""

from __future__ import annotations

import hashlib
import logging

from src.static_v2.archive import (
    DEFAULT_LIMITS,
    AnalysisError,
    Archive,
    Limits,
)
from src.static_v2.dex import extract_dex
from src.static_v2.manifest import extract_manifest
from src.static_v2.resources import Resources, parse_xml
from src.static_v2.schema import (
    Component,
    MetadataValue,
    Observations,
    StaticExtraction,
)

LOGGER = logging.getLogger(__name__)


def extract_static_apk(
    data: bytes, *, limits: Limits = DEFAULT_LIMITS
) -> StaticExtraction:
    observations = Observations()
    warnings = [
        (
            "Chỉ khai báo/tham chiếu tĩnh; trạng thái quyền, Trợ "
            "năng và thực thi API đều UNKNOWN."
        ),
        (
            "Không phải bộ phát hiện mã độc; không có risk score "
            "hoặc quyết định mở ví."
        ),
    ]
    errors: list[str] = []
    coverage = {
        "archive": False,
        "manifest": False,
        "application": False,
        "dex": False,
    }
    metadata: dict[str, MetadataValue] = {}
    components: tuple[Component, ...] = ()
    format_name = "UNREADABLE"
    archive = None
    try:
        archive = Archive(data, limits)
        coverage["archive"] = True
        try:
            root, parsed_format = parse_xml(
                archive.read("AndroidManifest.xml", limits.xml_bytes)
            )
            if root.tag != "manifest":
                raise AnalysisError("Không có root manifest đúng cấu trúc.")
            resources = Resources(archive, root.get("package"))
            # Chỉ công bố quan sát manifest sau khi hoàn thành toàn nhánh.
            manifest_observations = Observations()
            result = extract_manifest(root, resources, manifest_observations)
            for name in (
                tuple(manifest_observations.items)[:20]
                + tuple(manifest_observations.items)[30:]
            ):
                observations.items[name] = manifest_observations.items[name]
            metadata, components = result.metadata, result.components
            coverage["manifest"] = True
            coverage["application"] = result.application_complete
            format_name = parsed_format
            if format_name == "TEXT_XML_FIXTURE":
                warnings.append(
                    (
                        "Manifest văn bản chỉ là fixture; "
                        "không xác nhận APK cài được."
                    )
                )
        except Exception as exc:
            errors.append("Không hoàn tất manifest: " + type(exc).__name__)
        coverage["dex"], dex_errors = extract_dex(archive, observations)
        errors.extend(dex_errors)
        if any(
            name.endswith(".dex") and "/" in name for name in archive.names
        ):
            warnings.append(
                (
                    "Có DEX ngoài classes*.dex; không nằm trong phạm vi 10 "
                    "trường method-ID chính."
                )
            )
    except Exception as exc:
        LOGGER.info(
            "static_v2_unreadable", extra={"error_type": type(exc).__name__}
        )
        errors.append("Không hoàn tất ZIP/APK: " + type(exc).__name__)
    finally:
        if archive is not None:
            archive.close()
    return StaticExtraction(
        sha256=hashlib.sha256(data).hexdigest(),
        format=format_name,
        features=observations.ordered(),
        metadata=metadata,
        components=components,
        coverage=coverage,
        warnings=tuple(warnings),
        errors=tuple(errors),
    )
