"""Đọc AXML và resource thực sự được manifest tham chiếu."""

from __future__ import annotations

import re
from typing import Any

from defusedxml import ElementTree

from src.static_v2.archive import AnalysisError, Archive

ANDROID = "{http://schemas.android.com/apk/res/android}"


def parse_xml(data: bytes) -> tuple[Any, str]:
    if data.lstrip().startswith(b"<"):
        return ElementTree.fromstring(data), "TEXT_XML_FIXTURE"
    from androguard.core.axml import AXMLPrinter

    printer = AXMLPrinter(data)
    if not printer.is_valid() or printer.is_packed():
        raise AnalysisError("AXML không hợp lệ hoặc đã được đóng gói lại.")
    root = printer.get_xml_obj()
    if root is None:
        raise AnalysisError("AXML không có cây XML đọc được.")
    return root, "BINARY_APK"


class Resources:
    def __init__(self, archive: Archive, package: str | None) -> None:
        self.archive = archive
        self.package = package
        self.table: Any = None
        self.table_attempted = False

    def values(self, raw: str | None) -> list[str] | None:
        """Không chọn tùy tiện một biến thể resource theo thiết bị."""
        if raw is None:
            return None
        if not raw.startswith("@"):
            return (
                [raw] if "${" not in raw and not raw.startswith("?") else None
            )
        try:
            if not self.table_attempted:
                self.table_attempted = True
                from androguard.core.axml import ARSCParser

                self.table = ARSCParser(self.archive.read("resources.arsc"))
            if self.table is None:
                return None
            hex_match = re.fullmatch(r"@(?:0x)?([0-9a-fA-F]{8})", raw)
            if hex_match:
                resource_id = int(hex_match.group(1), 16)
            else:
                match = re.fullmatch(r"@(?:(\w[\w.]*):)?(\w+)/(\w+)", raw)
                if match is None:
                    return None
                package = match.group(1) or self.package
                if package is None:
                    return None
                resource_id = self.table.get_res_id_by_key(
                    package, match.group(2), match.group(3)
                )
            if not resource_id:
                return None
            resolved = self.table.get_resolved_res_configs(resource_id)
            if not resolved:
                return None
            values = [str(value) for _, value in resolved]
            if any(value.startswith(("@", "?")) for value in values):
                return None
            return sorted(set(values))
        except Exception:
            return None

    def scalar(self, raw: str | None) -> str | None:
        values = self.values(raw)
        return values[0] if values is not None and len(values) == 1 else None

    def boolean(self, raw: str | None) -> bool | None:
        value = self.scalar(raw)
        if value in ("true", "1", "0xffffffff", "-1"):
            return True
        if value in ("false", "0", "0x00000000"):
            return False
        return None

    def accessibility_config(
        self, service: Any
    ) -> tuple[int | None, tuple[str, ...]]:
        records = []
        ambiguous_name = False
        for metadata in service.findall("meta-data"):
            name = self.scalar(metadata.get(ANDROID + "name"))
            if name is None:
                ambiguous_name = True
            if name == "android.accessibilityservice":
                records.append(metadata)
        if len(records) != 1 or ambiguous_name:
            return None, ()
        raw = records[0].get(ANDROID + "resource")
        paths = self.values(raw)
        if not paths:
            return None, ()
        observations: list[bool] = []
        evidence: list[str] = []
        try:
            for path in paths:
                if not re.fullmatch(r"res/[\w-]+/[\w.]+\.xml", path):
                    return None, tuple(evidence)
                root, _ = parse_xml(
                    self.archive.read(path, self.archive.limits.xml_bytes)
                )
                if root.tag != "accessibility-service":
                    return None, tuple(evidence)
                raw_bool = root.get(ANDROID + "canRetrieveWindowContent")
                value = False if raw_bool is None else self.boolean(raw_bool)
                if value is None:
                    return None, tuple(evidence)
                observations.append(value)
                evidence.append(path + ":canRetrieveWindowContent")
        except Exception:
            return None, tuple(evidence)
        if len(set(observations)) != 1:
            return None, tuple(evidence)
        return int(observations[0]), tuple(evidence)
