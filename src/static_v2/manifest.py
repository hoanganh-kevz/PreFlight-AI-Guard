"""Trích khai báo manifest, không suy đoán trạng thái runtime."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from src.static_v2.resources import ANDROID, Resources
from src.static_v2.schema import (
    SCHEMA,
    Component,
    MetadataValue,
    Observations,
    State,
)

MANIFEST = "AndroidManifest.xml"


@dataclass
class ManifestResult:
    metadata: dict[str, MetadataValue]
    components: tuple[Component, ...]
    application_complete: bool


def attribute(
    node: Any, key: str, resources: Resources, boolean: bool = False
) -> MetadataValue:
    raw = node.get(ANDROID + key)
    if raw is None:
        return MetadataValue(
            state=State.ABSENT, detail="Không khai báo thuộc tính."
        )
    value = resources.boolean(raw) if boolean else resources.scalar(raw)
    return MetadataValue(
        state=State.UNKNOWN if value is None else State.PRESENT,
        value=value,
        detail="Giá trị khai báo tĩnh; không phải trạng thái đang chạy.",
    )


def any_present(values: list[int | None]) -> int | None:
    if 1 in values:
        return 1
    return None if None in values else 0


def sdk_number(raw: str | None, resources: Resources) -> int | None:
    value = resources.scalar(raw)
    if (
        value is None
        or re.fullmatch(r"(?:[0-9]+|0x[0-9a-fA-F]+)", value) is None
    ):
        return None
    try:
        number = int(value, 16 if value.startswith("0x") else 10)
    except ValueError:
        return None
    return number if 1 <= number <= 2**31 - 1 else None


def extract_manifest(
    root: Any, resources: Resources, observations: Observations
) -> ManifestResult:
    permission_names: set[str] = set()
    permission_unknown = False
    for node in list(root):
        if node.tag in ("uses-permission", "uses-permission-sdk-23"):
            name = resources.scalar(node.get(ANDROID + "name"))
            if not name:
                permission_unknown = True
            else:
                permission_names.add(name)
    for spec in SCHEMA["features"][:15]:
        name = spec["name"]
        permission = (
            "android.permission."
            + name.removeprefix("perm_requested_").upper()
        )
        value = (
            1
            if permission in permission_names
            else None
            if permission_unknown
            else 0
        )
        observations.set(
            name,
            value,
            MANIFEST,
            (
                "Chỉ ghi nhận uses-permission/uses-permission-sdk-23; "
                "không biết đã cấp quyền."
            ),
            (permission,) if value == 1 else (),
        )
    sdk_nodes = root.findall("uses-sdk")
    minimum = target = None
    default_minimum = default_target = False
    if len(sdk_nodes) <= 1:
        node = sdk_nodes[0] if sdk_nodes else None
        raw_minimum = (
            node.get(ANDROID + "minSdkVersion") if node is not None else None
        )
        raw_target = (
            node.get(ANDROID + "targetSdkVersion")
            if node is not None
            else None
        )
        default_minimum = raw_minimum is None
        default_target = raw_target is None
        minimum = 1 if default_minimum else sdk_number(raw_minimum, resources)
        target = (
            minimum if default_target else sdk_number(raw_target, resources)
        )
    for name, value, default in (
        ("min_sdk_effective", minimum, default_minimum),
        ("target_sdk_effective", target, default_target),
    ):
        observations.set(
            name,
            value,
            MANIFEST,
            "Dùng mặc định Android vì đã xác nhận thuộc tính không khai báo."
            if default
            else "SDK nguyên đã giải được; codename/lỗi đọc là UNKNOWN.",
            ("uses-sdk",),
        )
    package = root.get("package")
    metadata = {
        "package_name": MetadataValue(
            state=State.PRESENT if package else State.ABSENT,
            value=package or None,
            detail="Package khai báo trong manifest.",
        ),
        "version_name": attribute(root, "versionName", resources),
        "version_code": attribute(root, "versionCode", resources),
    }
    applications = root.findall("application")
    if len(applications) != 1:
        for key in ("application_label", "application_enabled_declared"):
            metadata[key] = MetadataValue(
                state=State.UNKNOWN,
                detail="Thiếu hoặc trùng application.",
            )
        return ManifestResult(metadata, (), False)
    application = applications[0]
    metadata["application_label"] = attribute(application, "label", resources)
    metadata["application_enabled_declared"] = attribute(
        application, "enabled", resources, boolean=True
    )
    services = application.findall("service")
    bindings: dict[str, list[int | None]] = {
        "service_binds_accessibility": [],
        "service_binds_notification_listener": [],
    }
    accessibility: list[int | None] = []
    config_evidence: list[str] = []
    for service in services:
        raw = service.get(ANDROID + "permission")
        binding = resources.scalar(raw) if raw is not None else ""
        for name, permission in (
            ("service_binds_accessibility", "BIND_ACCESSIBILITY_SERVICE"),
            (
                "service_binds_notification_listener",
                "BIND_NOTIFICATION_LISTENER_SERVICE",
            ),
        ):
            bindings[name].append(
                None
                if binding is None
                else int(binding == "android.permission." + permission)
            )
        if binding is None:
            accessibility.append(None)
        elif binding == "android.permission.BIND_ACCESSIBILITY_SERVICE":
            value, evidence = resources.accessibility_config(service)
            accessibility.append(value)
            config_evidence.extend(evidence)
    for name, values in bindings.items():
        observations.set(
            name,
            any_present(values),
            MANIFEST,
            (
                "Chỉ android:permission trên service, không gộp "
                "uses-permission hoặc trạng thái bật."
            ),
            ("application/service@android:permission",),
        )
    observations.set(
        "accessibility_can_retrieve_content",
        any_present(accessibility),
        "Manifest/meta-data → resources.arsc → resource XML",
        (
            "Chỉ đọc resource của đúng service; thiếu cấu hình/biến "
            "thể mâu thuẫn là UNKNOWN."
        ),
        tuple(sorted(set(config_evidence))),
    )
    exported: list[bool | None] = []
    for service in services:
        raw = service.get(ANDROID + "exported")
        exported.append(False if raw is None else resources.boolean(raw))
    observations.set(
        "exported_service_count_explicit",
        None if None in exported else sum(value is True for value in exported),
        MANIFEST,
        (
            "Đếm service explicit exported=true; không suy ra export "
            "hiệu lực từ intent-filter."
        ),
    )
    raw_cleartext = application.get(ANDROID + "usesCleartextTraffic")
    cleartext = (
        False if raw_cleartext is None else resources.boolean(raw_cleartext)
    )
    observations.set(
        "uses_cleartext_traffic_explicit",
        None if cleartext is None else int(cleartext),
        MANIFEST,
        "Cờ explicit=true; giá trị 0 không chứng minh lưu lượng đã mã hóa.",
    )
    components: list[Component] = []
    for node in application:
        if node.tag in (
            "activity",
            "activity-alias",
            "service",
            "receiver",
            "provider",
        ):
            components.append(
                Component(
                    kind=node.tag,
                    name=attribute(node, "name", resources),
                    exported_declared=attribute(
                        node, "exported", resources, True
                    ),
                    enabled_declared=attribute(
                        node, "enabled", resources, True
                    ),
                    permission_declared=attribute(
                        node, "permission", resources
                    ),
                )
            )
    return ManifestResult(metadata, tuple(components), True)
