"""Tạo ZIP demo gọn, không đưa corpus nghiên cứu hoặc APK độc hại vào."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "release/preflight_ai_guard_source.zip"
MAX_BYTES = 100 * 1024 * 1024


def add_tree(
    archive: zipfile.ZipFile, folder: str, suffixes: set[str]
) -> None:
    base = ROOT / folder
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        if any(
            part in {"__pycache__", ".pytest_cache", ".venv", "build"}
            for part in path.parts
        ):
            continue
        archive.write(path, path.relative_to(ROOT).as_posix())


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.unlink()
    with zipfile.ZipFile(
        OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=7
    ) as archive:
        top_files = (
            "README.md",
            "run_demo.ps1",
            "run_demo.sh",
            "requirements-runtime.txt",
            "requirements-test.txt",
            "requirements-release.txt",
        )
        for name in top_files:
            archive.write(ROOT / name, name)
        for name in (
            "release/product_guide.pdf",
            "release/pitch_deck.pdf",
            "release/preflight_demo.mp4",
        ):
            archive.write(ROOT / name, name)
        add_tree(archive, "src", {".py", ".json"})
        add_tree(
            archive,
            "frontend",
            {".html", ".css", ".js", ".svg", ".png", ".woff", ".woff2"},
        )
        add_tree(archive, "docs/contest", {".md", ".html"})
        for name in (
            "docs/static_v2_implementation.md",
            "docs/static_v2_proposed_schema.json",
        ):
            archive.write(ROOT / name, name)
        for name in (
            "models/synthetic_v1/best_model.onnx",
            "models/synthetic_v1/best_model.joblib",
            "models/synthetic_v1/shap_background.npy",
            "models/synthetic_v1/benchmark_report.json",
        ):
            archive.write(ROOT / name, name)
        archive.write(
            ROOT / "data/fixtures/static_v2/provenance.json",
            "data/fixtures/static_v2/provenance.json",
        )
        for path in sorted((ROOT / "data/fixtures/static_v2").glob("*.apk")):
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.write(
            ROOT / "tests/test_contest_release.py",
            "tests/test_contest_release.py",
        )
        for name in (
            "scripts/verify_contest_ui.py",
            "scripts/verify_scamguard_ui.py",
            "scripts/measure_demo_latency.py",
            "scripts/record_demo_video.py",
            "scripts/create_contest_pdfs.py",
            "scripts/build_contest_zip.py",
            "scripts/smoke_test_release_zip.py",
        ):
            archive.write(ROOT / name, name)
        for name in (
            "reports/static_v2_readiness/data_readiness_report.md",
            "reports/contest_release/browser_validation.json",
            "reports/contest_release/latency_report.json",
            "reports/contest_release/text_dash_normalization.json",
        ):
            path = ROOT / name
            if path.is_file():
                archive.write(path, path.relative_to(ROOT).as_posix())
    digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    with zipfile.ZipFile(OUTPUT) as archive:
        file_count = len(archive.namelist())
        bad = archive.testzip()
        if bad is not None:
            raise SystemExit(f"ZIP lỗi CRC tại {bad}")
    manifest = {
        "archive": OUTPUT.name,
        "size_bytes": OUTPUT.stat().st_size,
        "sha256": digest,
        "file_count": file_count,
        "limit_bytes": MAX_BYTES,
        "contains_raw_malware_apks": False,
        "contains_large_training_corpora": False,
        "contains_runtime_venv": False,
        "excluded_research_model_artifacts": (
            "real_v2 model weights, raw CICMalDroid data and training corpora"
        ),
    }
    (OUTPUT.parent / "source_zip_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    if OUTPUT.stat().st_size > MAX_BYTES:
        raise SystemExit("ZIP vượt giới hạn 100 MiB.")


if __name__ == "__main__":
    main()
