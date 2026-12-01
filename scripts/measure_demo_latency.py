"""Đo riêng API mô phỏng, ONNX inference và API kiểm tra APK tĩnh."""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "reports/contest_release/latency_report.json"
FIXTURES = ROOT / "data/fixtures/static_v2"


def summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    p95_index = max(
        0, min(len(ordered) - 1, int(0.95 * len(ordered) + 0.5) - 1)
    )
    return {
        "samples": len(values),
        "mean_ms": round(statistics.fmean(values), 3),
        "median_ms": round(statistics.median(values), 3),
        "p95_ms_nearest_rank": round(ordered[p95_index], 3),
        "min_ms": round(min(values), 3),
        "max_ms": round(max(values), 3),
    }


def measured_post(
    client: TestClient, path: str, **kwargs: Any
) -> tuple[Any, float]:
    started = time.perf_counter()
    response = client.post(path, **kwargs)
    elapsed = (time.perf_counter() - started) * 1000
    if response.status_code != 200:
        raise RuntimeError(
            f"{path} trả HTTP {response.status_code}: {response.text}"
        )
    return response, elapsed


def main() -> None:
    from src.api import app

    simulation_wall: list[float] = []
    simulation_engine: list[float] = []
    simulation_onnx: list[float] = []
    static_complete_wall: list[float] = []
    static_parser: list[float] = []
    static_incomplete_wall: list[float] = []

    with TestClient(app) as client:
        client.get("/api/health")
        for _ in range(7):
            response, wall = measured_post(
                client,
                "/api/simulate-scan",
                json={"scenario_id": "fake_ai_trojan_accessibility"},
            )
            body = response.json()
            simulation_wall.append(wall)
            simulation_engine.append(float(body["total_scan_time_ms"]))
            simulation_onnx.append(float(body["inference_time_ms"]))

        valid = (FIXTURES / "controlled_accessibility.apk").read_bytes()
        incomplete = (FIXTURES / "controlled_missing_config.apk").read_bytes()
        for _ in range(3):
            response, wall = measured_post(
                client,
                "/api/static/inspect",
                files={
                    "file": (
                        "controlled_accessibility.apk",
                        valid,
                        "application/vnd.android.package-archive",
                    )
                },
            )
            body = response.json()
            if body["security_verdict"] != "NOT_CLASSIFIED":
                raise RuntimeError(
                    "APK fixture đầy đủ không ở trạng thái NOT_CLASSIFIED."
                )
            static_complete_wall.append(wall)
            static_parser.append(float(body["processing_time_ms"]))

        response, wall = measured_post(
            client,
            "/api/static/inspect",
            files={
                "file": (
                    "controlled_missing_config.apk",
                    incomplete,
                    "application/vnd.android.package-archive",
                )
            },
        )
        body = response.json()
        if body["security_verdict"] != "INDETERMINATE":
            raise RuntimeError("Thiếu cấu hình không trả INDETERMINATE.")
        static_incomplete_wall.append(wall)

    result = {
        "method": (
            "FastAPI TestClient; local warm process; no external network"
        ),
        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "active_model": "synthetic_v1",
        "simulation": {
            "api_roundtrip_wall_ms": summary(simulation_wall),
            "engine_scan_ms": summary(simulation_engine),
            "onnx_inference_ms": summary(simulation_onnx),
        },
        "static_v2_complete_fixture": {
            "api_roundtrip_wall_ms": summary(static_complete_wall),
            "parser_subprocess_ms": summary(static_parser),
            "note": (
                "APK fixture vô hại; thời gian gồm khởi chạy "
                "subprocess Androguard."
            ),
        },
        "static_v2_incomplete_fixture": {
            "api_roundtrip_wall_ms": summary(static_incomplete_wall),
            "verdict": "INDETERMINATE",
        },
        "limits": (
            "Đo local một lần chạy môi trường hiện tại; không đại diện "
            "production, mạng thật hoặc khởi động lạnh."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
