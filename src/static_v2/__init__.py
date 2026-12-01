"""Extractor APK tĩnh độc lập; không nạp mô hình hoặc sửa API hiện hành."""

from src.static_v2.extractor import extract_static_apk
from src.static_v2.schema import FEATURE_NAMES, StaticExtraction

__all__ = ["FEATURE_NAMES", "StaticExtraction", "extract_static_apk"]
