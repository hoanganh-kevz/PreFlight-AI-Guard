"""Giao diện CLI chỉ trích xuất; không tạo risk score hoặc nạp ONNX."""

import argparse
from pathlib import Path

from src.static_v2.archive import DEFAULT_LIMITS
from src.static_v2.extractor import extract_static_apk


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Trích 32 trường static_v2 từ APK, không thực thi."
    )
    parser.add_argument("apk", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        with args.apk.open("rb") as stream:
            data = stream.read(DEFAULT_LIMITS.upload_bytes + 1)
    except OSError as exc:
        parser.error("Không đọc được tệp APK: " + str(exc))
    if len(data) > DEFAULT_LIMITS.upload_bytes:
        parser.error("APK vượt giới hạn 25 MiB; không đọc toàn bộ vào RAM.")
    result = extract_static_apk(data)
    output = result.model_dump_json(indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
