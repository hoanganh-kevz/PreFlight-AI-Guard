"""Tạo dữ liệu tổng hợp và APK mẫu vô hại phục vụ benchmark có thể tái lập."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.feature_extractor import build_features
from src.paths import ROOT, SYNTHETIC_DATA
from src.scenarios import scenario_app
from src.schemas import (
    API_FEATURES,
    FEATURE_NAMES,
    AppFeatures,
    CustomApp,
)

DATA_FILE = SYNTHETIC_DATA / "android_malware_dataset.csv"


def sample_app(
    rng: np.random.Generator, malicious: bool, index: int
) -> tuple[CustomApp, str]:
    ai = bool(rng.random() < (0.83 if malicious else 0.65))
    family = (
        str(
            rng.choice(
                ["access_sms", "stealth_access", "sms_loader", "dropper"],
                p=[0.5, 0.25, 0.15, 0.1],
            )
        )
        if malicious
        else str(
            rng.choice(
                ["ai_tool", "utility", "accessibility", "messaging"],
                p=[0.6, 0.23, 0.07, 0.1],
            )
        )
    )
    permissions = {"INTERNET"}
    counts = {name: 0 for name in API_FEATURES}
    for permission, probability in (
        ("CAMERA", 0.65 if ai else 0.25),
        ("RECORD_AUDIO", 0.55 if ai else 0.2),
        ("READ_EXTERNAL_STORAGE", 0.65),
        ("WAKE_LOCK", 0.45),
        ("READ_CONTACTS", 0.12),
        ("READ_PHONE_STATE", 0.12),
    ):
        if rng.random() < probability:
            permissions.add(permission)
    counts["HttpURLConnection"] = int(rng.poisson(2))
    counts["loadUrl"] = int(rng.poisson(1))
    can_read = False
    if malicious:
        if family in {"access_sms", "stealth_access"}:
            permissions.add("BIND_ACCESSIBILITY_SERVICE")
            can_read = bool(rng.random() < 0.95)
            for permission in (
                "SYSTEM_ALERT_WINDOW",
                "GET_TASKS",
                "RECEIVE_BOOT_COMPLETED",
                "WRITE_SETTINGS",
            ):
                if rng.random() < 0.88:
                    permissions.add(permission)
            counts["getRootInActiveWindow"] = int(rng.integers(2, 13))
            counts["performGlobalAction"] = int(rng.integers(1, 9))
        if family in {"access_sms", "sms_loader"}:
            permissions.update({"RECEIVE_SMS", "READ_SMS"})
            if rng.random() < 0.8:
                permissions.add("SEND_SMS")
            counts["SmsManager"] = int(rng.integers(1, 8))
        if family in {"sms_loader", "dropper"} or rng.random() < 0.6:
            permissions.add("REQUEST_INSTALL_PACKAGES")
            counts["DexClassLoader"] = int(rng.integers(1, 7))
        for api, probability in (
            ("setComponentEnabledSetting", 0.8),
            ("getInstalledPackages", 0.7),
            ("getDeviceId", 0.65),
            ("Runtime.exec", 0.4),
        ):
            if rng.random() < probability:
                counts[api] = int(rng.integers(1, 6))
    else:
        if family == "accessibility":
            permissions.add("BIND_ACCESSIBILITY_SERVICE")
            can_read = True
            counts["getRootInActiveWindow"] = int(rng.integers(1, 8))
            counts["performGlobalAction"] = int(rng.integers(0, 3))
        if family == "messaging":
            permissions.update({"RECEIVE_SMS", "READ_SMS", "SEND_SMS"})
            counts["SmsManager"] = int(rng.integers(1, 6))
        for permission, probability in (
            ("SYSTEM_ALERT_WINDOW", 0.12),
            ("REQUEST_INSTALL_PACKAGES", 0.04),
            ("RECEIVE_BOOT_COMPLETED", 0.2),
            ("WRITE_SETTINGS", 0.06),
        ):
            if rng.random() < probability:
                permissions.add(permission)
        if rng.random() < 0.06:
            counts["DexClassLoader"] = 1
        if rng.random() < 0.04:
            counts["setComponentEnabledSetting"] = 1
    calls = [name for name, count in counts.items() for _ in range(count)]
    app = CustomApp(
        app_name=f"{'Lumina AI Photo' if ai else 'Orion Utility'} {index}",
        package_name=f"synthetic.app.p{index}",
        permissions=sorted(permissions),
        api_calls=calls,
        is_debug_or_self_signed=bool(rng.random() < 0.82)
        if malicious
        else bool(not ai and rng.random() < 0.15),
        can_retrieve_window_content=can_read,
        uses_cleartext_traffic=bool(
            rng.random() < (0.7 if malicious else 0.15)
        ),
        exported_services_count=int(
            min(10, rng.poisson(2.5 if malicious else 0.6))
        ),
        min_sdk_version=int(rng.choice([21, 23, 26, 28, 29, 30, 31, 33, 34])),
    )
    return app, family


def write_fixture(path: Path, app: CustomApp) -> None:
    """ZIP có manifest văn bản và chuỗi tham chiếu, không chứa DEX thực thi."""
    from xml.etree.ElementTree import Element, SubElement, tostring

    android = "{http://schemas.android.com/apk/res/android}"
    root = Element("manifest", {"package": app.package_name})
    SubElement(
        root, "uses-sdk", {android + "minSdkVersion": str(app.min_sdk_version)}
    )
    for permission in app.permissions:
        if permission not in {
            "BIND_ACCESSIBILITY_SERVICE",
            "BIND_NOTIFICATION_LISTENER_SERVICE",
        }:
            SubElement(
                root,
                "uses-permission",
                {android + "name": "android.permission." + permission},
            )
    application = SubElement(
        root,
        "application",
        {
            android + "label": app.app_name,
            android + "debuggable": str(app.is_debug_or_self_signed).lower(),
            android + "usesCleartextTraffic": str(
                app.uses_cleartext_traffic
            ).lower(),
        },
    )
    if "BIND_ACCESSIBILITY_SERVICE" in app.permissions:
        SubElement(
            application,
            "service",
            {
                android + "name": ".DemoService",
                android + "exported": "true",
                android + "permission": (
                    "android.permission.BIND_ACCESSIBILITY_SERVICE"
                ),
            },
        )
    with zipfile.ZipFile(
        path, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        archive.writestr(
            "AndroidManifest.xml", tostring(root, encoding="utf-8")
        )
        archive.writestr("assets/static_signals.txt", "\n".join(app.api_calls))
        archive.writestr(
            "res/xml/accessibility.xml",
            '<accessibility-service canRetrieveWindowContent="'
            + str(app.can_retrieve_window_content).lower()
            + '"/>',
        )
        archive.writestr(
            "NOTICE.txt",
            (
                "Mẫu tổng hợp vô hại. Không có DEX. Không cài đặt "
                "được như ứng dụng Android thực."
            ),
        )


def generate_dataset(seed: int = 42) -> Path:
    rng = np.random.default_rng(seed)
    labels = np.array([0] * 3250 + [1] * 1750)
    rng.shuffle(labels)
    rows: list[dict[str, Any]] = []
    seen: set[tuple[float, ...]] = set()
    for index, label in enumerate(labels):
        while True:
            app, family = sample_app(rng, bool(label), index)
            features = build_features(app)
            key = tuple(features.vector().flatten().tolist())
            if key not in seen:
                seen.add(key)
                break
        rows.append(
            {
                "sample_id": f"synthetic-{index:05d}",
                **features.model_dump(),
                "label": int(label),
                "scenario_family": family,
                "source": "synthetic_v1",
            }
        )
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(DATA_FILE, index=False)
    metadata = {
        "source": (
            "Dữ liệu tổng hợp tự sinh, không phải mẫu thực từ CICMalDroid."
        ),
        "seed": seed,
        "samples": len(frame),
        "benign": 3250,
        "malicious": 1750,
        "features": list(FEATURE_NAMES),
        "sha256": hashlib.sha256(DATA_FILE.read_bytes()).hexdigest(),
        "inspiration": "https://www.unb.ca/cic/datasets/maldroid-2020.html",
        "limitation": (
            "Tỷ lệ 65/35 do thiết kế demo. Cần APK thật có nhãn"
            " và kiểm định theo họ mã độc để đánh giá thực tế."
        ),
    }
    DATA_FILE.with_suffix(".metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    fixtures = ROOT / "data/raw_apks"
    fixtures.mkdir(parents=True, exist_ok=True)
    for identifier in (
        "benign_ai_photo",
        "fake_ai_trojan_accessibility",
        "stealth_overlay_malware",
    ):
        write_fixture(fixtures / f"{identifier}.apk", scenario_app(identifier))
    (fixtures / "corrupted.apk").write_bytes(
        b"Corrupted APK fixture for fallback verification"
    )
    print(frame.groupby("label").size().to_string())
    print(
        f"Da tao {len(frame)} mau, "
        f"{len(AppFeatures.model_fields)} dac trung tai {DATA_FILE}"
    )
    return DATA_FILE


if __name__ == "__main__":
    generate_dataset()
