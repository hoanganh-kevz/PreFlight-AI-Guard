"""Giữ đường dẫn import cũ cho bộ đọc APK đã chuyển sang extractor."""

from src.extractor.apk import (
    AI_WORDS,
    ANDROID,
    MAX_ENTRY_BYTES,
    MAX_EXPANDED_BYTES,
    MAX_UPLOAD_BYTES,
    build_features,
    extract_apk,
)

__all__ = [
    "AI_WORDS",
    "ANDROID",
    "MAX_ENTRY_BYTES",
    "MAX_EXPANDED_BYTES",
    "MAX_UPLOAD_BYTES",
    "build_features",
    "extract_apk",
]
