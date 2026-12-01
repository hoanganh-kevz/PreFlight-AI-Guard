"""Đối chiếu method-ID chính xác, không đếm chuỗi hoặc số lần thực thi."""

from __future__ import annotations

import hashlib
import re
import struct
import zlib
from typing import Any, Iterable

from src.static_v2.archive import AnalysisError, Archive
from src.static_v2.schema import SCHEMA, Observations

API_SPECS = tuple(SCHEMA["features"][20:30])


def validate_dex(data: bytes, maximum_methods: int) -> None:
    if len(data) < 112 or not re.fullmatch(
        rb"dex\n0(?:3[5-9]|40)\x00", data[:8]
    ):
        raise AnalysisError("DEX không hợp lệ hoặc phiên bản chưa hỗ trợ.")
    size, header_size, endian = struct.unpack_from("<III", data, 32)
    if size != len(data) or header_size != 112 or endian != 0x12345678:
        raise AnalysisError(
            "DEX có kích thước/header/endianness không hợp lệ."
        )
    if struct.unpack_from("<I", data, 8)[0] != zlib.adler32(data[12:]):
        raise AnalysisError("DEX không khớp Adler-32.")
    if data[12:32] != hashlib.sha1(data[32:]).digest():
        raise AnalysisError("DEX không khớp SHA-1 nội bộ.")
    for position, unit in (
        (56, 4),
        (64, 4),
        (72, 12),
        (80, 8),
        (88, 8),
        (96, 32),
    ):
        count, offset = struct.unpack_from("<II", data, position)
        if count and (
            offset < 112 or offset % 4 or offset + count * unit > size
        ):
            raise AnalysisError("Bảng DEX nằm ngoài giới hạn tệp.")
        if position == 88 and count > maximum_methods:
            raise AnalysisError("DEX vượt giới hạn method-ID.")
    method_count, method_offset = struct.unpack_from("<II", data, 88)
    string_count = struct.unpack_from("<I", data, 56)[0]
    type_count = struct.unpack_from("<I", data, 64)[0]
    proto_count = struct.unpack_from("<I", data, 72)[0]
    for index in range(method_count):
        owner, proto, name = struct.unpack_from(
            "<HHI", data, method_offset + 8 * index
        )
        if owner >= type_count or proto >= proto_count or name >= string_count:
            raise AnalysisError("Method-ID tham chiếu chỉ số ngoài bảng DEX.")
    map_offset = struct.unpack_from("<I", data, 52)[0]
    if map_offset < 112 or map_offset + 4 > size:
        raise AnalysisError("DEX không có map hợp lệ để xác minh method-ID.")
    map_size = struct.unpack_from("<I", data, map_offset)[0]
    if map_offset + 4 + map_size * 12 > size:
        raise AnalysisError("Map DEX bị cắt ngắn.")
    method_maps = []
    for index in range(map_size):
        kind, _, count, offset = struct.unpack_from(
            "<HHII", data, map_offset + 4 + index * 12
        )
        if kind == 0x0005:
            method_maps.append((count, offset))
    expected = [(method_count, method_offset)] if method_count else []
    if method_maps != expected:
        raise AnalysisError("Map và header method-ID của DEX không khớp.")


def match_methods(methods: Iterable[Any]) -> dict[str, tuple[str, ...]]:
    evidence: dict[str, set[str]] = {spec["name"]: set() for spec in API_SPECS}
    for method in methods:
        owner, name = method.get_class_name(), method.get_name()
        for spec in API_SPECS:
            if owner in spec["owners_exact"] and (
                spec["method_exact_or_any"] == "*"
                or name == spec["method_exact_or_any"]
            ):
                # Chỉ giữ một số bằng chứng, không thay đổi kết luận hiện diện.
                if len(evidence[spec["name"]]) < 5:
                    evidence[spec["name"]].add(owner + "->" + name)
    return {key: tuple(sorted(value)) for key, value in evidence.items()}


def extract_dex(
    archive: Archive, observations: Observations
) -> tuple[bool, list[str]]:
    paths = sorted(
        name
        for name in archive.names
        if re.fullmatch(r"classes\d*\.dex", name)
    )
    if not paths:
        return False, ["Không có DEX chính để xác minh 10 trường method-ID."]
    complete = len(paths) <= archive.limits.dex_files
    errors: list[str] = []
    if not complete:
        errors.append(
            (
                "DEX vượt giới hạn; chỉ các tham chiếu đã xác minh được "
                "giữ PRESENT."
            )
        )
    combined: dict[str, list[str]] = {spec["name"]: [] for spec in API_SPECS}
    for path in paths[: archive.limits.dex_files]:
        try:
            from androguard.core.dex import DEX

            data = archive.read(path)
            validate_dex(data, archive.limits.method_ids)
            methods = list(DEX(data).get_methods())
            if len(methods) != struct.unpack_from("<I", data, 88)[0]:
                raise AnalysisError("Androguard không đọc đủ method-ID.")
            matches = match_methods(methods)
            for feature, values in matches.items():
                combined[feature].extend(
                    path + ":" + value for value in values
                )
        except Exception:
            complete = False
            errors.append(path + ": DEX thiếu, hỏng hoặc chưa được hỗ trợ.")
    for name, evidence in combined.items():
        value = 1 if evidence else 0 if complete else None
        observations.set(
            name,
            value,
            "Method-ID trong classes*.dex",
            (
                "Khớp owner+method; không phải invocation hoặc bằng "
                "chứng đã thực thi."
            ),
            tuple(sorted(evidence)[:10]),
        )
    return complete, errors
