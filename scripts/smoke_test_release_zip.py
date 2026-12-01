"""Giải nén ZIP vào thư mục tạm rồi chạy smoke test runtime của gói."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "release/preflight_ai_guard_source.zip"


def main() -> None:
    temporary_root = ROOT / "tmp"
    temporary_root.mkdir(exist_ok=True)
    with (
        ZipFile(ARCHIVE) as archive,
        tempfile.TemporaryDirectory(
            prefix="release_smoke_", dir=temporary_root
        ) as folder,
    ):
        names = archive.namelist()
        if any(
            PurePosixPath(name).is_absolute()
            or ".." in PurePosixPath(name).parts
            for name in names
        ):
            raise RuntimeError(
                "ZIP chứa đường dẫn thoát khỏi thư mục giải nén."
            )
        archive.extractall(folder)
        command = [
            sys.executable,
            "-m",
            "pytest",
            "tests/test_contest_release.py",
            "-q",
        ]
        completed = subprocess.run(command, cwd=folder, check=False)
        if completed.returncode:
            raise SystemExit(completed.returncode)
    print("Smoke test ZIP đã chạy xong; thư mục tạm được dọn tự động.")


if __name__ == "__main__":
    main()
