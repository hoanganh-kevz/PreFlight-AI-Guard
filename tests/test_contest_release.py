"""Hồi quy bản dự thi: tách ML, bằng chứng tĩnh và lỗi parser."""

from __future__ import annotations

import hashlib
import io
import subprocess
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from src import prepare_demo
from src.api import app
from src.static_inspection import service

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data/fixtures/static_v2"


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as connection:
        yield connection


def zipped(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def test_new_schema_route_and_old_health_contract(client: TestClient) -> None:
    schema = client.get("/api/static/schema").json()
    assert schema["schema_id"] == "static_v2_32_v1"
    assert len(schema["features"]) == 32
    health = client.get("/api/health").json()
    assert health["active_model_version"] == "synthetic_v1"
    assert health["feature_count"] == 35
    assert not health["model_versions"]["real_v2"]["active"]
    assert client.get("/assets/release.js").status_code == 200
    assert client.get("/assets/vendor/chart.umd.min.js").status_code == 200


def test_static_route_does_not_call_model(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Không chuyển 32 trường cho mô hình 35 chiều.")

    monkeypatch.setattr(app.state.engine, "scan", forbidden)
    payload = (FIXTURES / "controlled_accessibility.apk").read_bytes()
    response = client.post(
        "/api/static/inspect", files={"file": ("a.apk", payload)}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["inspection_status"] == "COMPLETE"
    assert body["security_verdict"] == "NOT_CLASSIFIED"
    assert not body["model_used"]
    assert body["classification_status"] == "NOT_PERFORMED"
    assert "risk_score" not in body and "wallet_allowed" not in body
    assert body["extraction"]["sha256"] == hashlib.sha256(payload).hexdigest()
    assert all(
        item["explanation_type"] == "RULE_BASED"
        for item in body["rule_findings"]
    )
    assert any(
        item["rule_id"] == "accessibility_declared"
        for item in body["rule_findings"]
    )
    assert body["processing_time_ms"] > 0


@pytest.mark.parametrize(
    "case",
    ["corrupt", "manifest_missing", "unsupported_dex", "config_missing"],
)
def test_incomplete_inspection_never_safe(
    client: TestClient, case: str
) -> None:
    if case == "corrupt":
        data = b"not-apk"
    elif case == "config_missing":
        data = (FIXTURES / "controlled_missing_config.apk").read_bytes()
    else:
        entries = {"classes.dex": b"dex\n041\x00" + b"\x00" * 120}
        if case != "manifest_missing":
            entries["AndroidManifest.xml"] = (
                b'<manifest package="test"><application/></manifest>'
            )
        data = zipped(entries)
    response = client.post(
        "/api/static/inspect", files={"file": ("test.apk", data)}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["inspection_status"] == "ANALYSIS_INCOMPLETE"
    assert body["security_verdict"] == "INDETERMINATE"
    assert not body["extraction"]["vector_complete"]
    assert any(
        item["state"] == "UNKNOWN" for item in body["extraction"]["features"]
    )
    assert all(
        (item["state"] == "UNKNOWN") == (item["value"] is None)
        for item in body["extraction"]["features"]
    )


@pytest.mark.parametrize(
    "name,data,expected",
    [
        ("empty.apk", b"", 422),
        ("a.txt", b"x", 422),
        ("large.apk", b"x" * (25 * 1024 * 1024 + 1), 413),
    ],
)
def test_static_upload_validation(
    client: TestClient, name: str, data: bytes, expected: int
) -> None:
    assert (
        client.post(
            "/api/static/inspect", files={"file": (name, data)}
        ).status_code
        == expected
    )


@pytest.mark.parametrize("failure", ["timeout", "bad_json", "worker_exit"])
def test_worker_failure_is_unknown_not_safe(
    monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    def failed(*args: object, **kwargs: object) -> object:
        if failure == "timeout":
            raise subprocess.TimeoutExpired("parser", 20)
        return SimpleNamespace(
            returncode=1 if failure == "worker_exit" else 0,
            stdout=b"invalid-json",
        )

    monkeypatch.setattr(service.subprocess, "run", failed)
    result = service.inspect_bytes(b"input")
    assert result.security_verdict == "INDETERMINATE"
    assert all(item.value is None for item in result.extraction.features)
    assert result.extraction.sha256 == hashlib.sha256(b"input").hexdigest()


def test_startup_never_retrains_missing_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(prepare_demo, "SYNTHETIC_MODELS", tmp_path)
    with pytest.raises(FileNotFoundError, match="không tự train"):
        prepare_demo.prepare()


def test_startup_validates_existing_artifact() -> None:
    prepare_demo.prepare()
