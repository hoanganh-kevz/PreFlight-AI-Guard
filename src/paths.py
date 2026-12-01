"Đường dẫn tập trung, phân biệt baseline bảo tồn và nghiên cứu dữ liệu thật."

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
INTERIM = ROOT / "data/interim"
PROCESSED = ROOT / "data/processed"
METADATA = ROOT / "data/metadata"
SYNTHETIC_DATA = PROCESSED / "synthetic"
SYNTHETIC_MODELS = ROOT / "models/synthetic_v1"
REAL_MODELS = ROOT / "models/real_v2"
QUALITY_REPORTS = ROOT / "reports/data_quality"
BENCHMARK_REPORTS = ROOT / "reports/benchmarks"
FIGURES = ROOT / "reports/figures"


def create_layout() -> None:
    for path in (
        RAW / "synthetic",
        RAW / "cicmaldroid2020",
        RAW / "android_2024_2025",
        INTERIM / "cicmaldroid2020",
        INTERIM / "android_2024_2025",
        SYNTHETIC_DATA,
        PROCESSED / "real_train",
        PROCESSED / "external_test",
        METADATA,
        SYNTHETIC_MODELS,
        REAL_MODELS,
        QUALITY_REPORTS,
        BENCHMARK_REPORTS,
        FIGURES,
        ROOT / "docs",
    ):
        path.mkdir(parents=True, exist_ok=True)
