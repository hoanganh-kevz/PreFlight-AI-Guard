"""Đọc ZIP có giới hạn; không giải nén ra đĩa hoặc thực thi APK."""

from __future__ import annotations

import io
import stat
import zipfile
from dataclasses import dataclass
from pathlib import PurePosixPath


class AnalysisError(ValueError):
    """Đầu vào không đủ điều kiện để suy ra sự vắng mặt của feature."""


@dataclass(frozen=True)
class Limits:
    upload_bytes: int = 25 * 1024 * 1024
    expanded_bytes: int = 64 * 1024 * 1024
    entry_bytes: int = 16 * 1024 * 1024
    xml_bytes: int = 1024 * 1024
    entries: int = 1000
    dex_files: int = 32
    method_ids: int = 2_000_000


DEFAULT_LIMITS = Limits()


class Archive:
    def __init__(self, data: bytes, limits: Limits) -> None:
        self.limits = limits
        if not data or len(data) > limits.upload_bytes:
            raise AnalysisError("Tệp trống hoặc vượt giới hạn upload.")
        try:
            self.zip = zipfile.ZipFile(io.BytesIO(data))
        except (zipfile.BadZipFile, ValueError) as exc:
            raise AnalysisError("Không đọc được cấu trúc ZIP/APK.") from exc
        try:
            entries = self.zip.infolist()
            names = [entry.filename for entry in entries]
            if len(entries) > limits.entries:
                raise AnalysisError("ZIP vượt giới hạn số entry.")
            if len(names) != len(set(names)):
                raise AnalysisError("ZIP có tên entry trùng, nguồn mơ hồ.")
            if (
                sum(entry.file_size for entry in entries)
                > limits.expanded_bytes
            ):
                raise AnalysisError("ZIP vượt giới hạn dung lượng giải nén.")
            for entry in entries:
                path = PurePosixPath(entry.filename)
                mode = entry.external_attr >> 16
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or "\\" in entry.filename
                    or "\x00" in entry.filename
                    or stat.S_ISLNK(mode)
                    or entry.flag_bits & 1
                ):
                    raise AnalysisError("ZIP có entry không được hỗ trợ.")
                if entry.file_size > limits.entry_bytes:
                    raise AnalysisError("Entry vượt giới hạn phân tích.")
            self.names = frozenset(names)
        except Exception:
            self.zip.close()
            raise

    def read(self, name: str, maximum: int | None = None) -> bytes:
        bound = maximum if maximum is not None else self.limits.entry_bytes
        try:
            info = self.zip.getinfo(name)
            if info.file_size > bound:
                raise AnalysisError("Nguồn vượt giới hạn đọc.")
            with self.zip.open(info) as stream:
                data = stream.read(bound + 1)
            if len(data) > bound or len(data) != info.file_size:
                raise AnalysisError("Không đọc được toàn bộ nội dung entry.")
            return data
        except (KeyError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
            raise AnalysisError(
                "Entry thiếu, hỏng hoặc CRC không hợp lệ."
            ) from exc

    def close(self) -> None:
        self.zip.close()
