"""Tiến trình chỉ đọc APK qua stdin; không cài/chạy hoặc nạp mô hình."""

import sys

from loguru import logger

from src.static_v2 import extract_static_apk
from src.static_v2.archive import DEFAULT_LIMITS


def main() -> None:
    logger.disable("androguard")
    data = sys.stdin.buffer.read(DEFAULT_LIMITS.upload_bytes + 1)
    result = extract_static_apk(data)
    sys.stdout.buffer.write(result.model_dump_json().encode("utf-8"))


if __name__ == "__main__":
    main()
