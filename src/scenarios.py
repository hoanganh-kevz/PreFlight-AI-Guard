"""Ba kịch bản mô phỏng dùng chung cho API và sinh fixture APK."""

from typing import Any

from src.schemas import CustomApp, ScenarioId


def scenario_app(identifier: ScenarioId) -> CustomApp:
    scenarios: dict[str, dict[str, Any]] = {
        "benign_ai_photo": {
            "app_name": "Lumina AI Photo",
            "package_name": "demo.lumina.photo",
            "permissions": [
                "CAMERA",
                "RECORD_AUDIO",
                "INTERNET",
                "READ_EXTERNAL_STORAGE",
            ],
            "api_calls": ["HttpURLConnection", "loadUrl"],
            "min_sdk_version": 29,
        },
        "fake_ai_trojan_accessibility": {
            "app_name": "AI Voice Pro · mẫu rủi ro",
            "package_name": "demo.fake.voice",
            "permissions": [
                "BIND_ACCESSIBILITY_SERVICE",
                "SYSTEM_ALERT_WINDOW",
                "RECEIVE_SMS",
                "READ_SMS",
                "SEND_SMS",
                "REQUEST_INSTALL_PACKAGES",
                "READ_CONTACTS",
                "READ_PHONE_STATE",
                "INTERNET",
                "RECEIVE_BOOT_COMPLETED",
                "WRITE_SETTINGS",
                "GET_TASKS",
            ],
            "api_calls": ["getRootInActiveWindow"] * 7
            + ["performGlobalAction"] * 5
            + ["SmsManager"] * 4
            + [
                "DexClassLoader",
                "getDeviceId",
                "setComponentEnabledSetting",
                "HttpURLConnection",
            ],
            "is_debug_or_self_signed": True,
            "can_retrieve_window_content": True,
            "uses_cleartext_traffic": True,
            "exported_services_count": 4,
            "min_sdk_version": 21,
        },
        "stealth_overlay_malware": {
            "app_name": "AI Banking · Trojan mô phỏng",
            "package_name": "demo.fake.bank",
            "permissions": [
                "BIND_ACCESSIBILITY_SERVICE",
                "SYSTEM_ALERT_WINDOW",
                "INTERNET",
                "GET_TASKS",
                "WRITE_SETTINGS",
                "RECEIVE_BOOT_COMPLETED",
            ],
            "api_calls": ["getRootInActiveWindow"] * 8
            + ["performGlobalAction"] * 6
            + ["setComponentEnabledSetting"] * 3
            + ["getInstalledPackages", "DexClassLoader"],
            "is_debug_or_self_signed": True,
            "can_retrieve_window_content": True,
            "exported_services_count": 3,
            "min_sdk_version": 23,
        },
    }
    return CustomApp.model_validate(scenarios[identifier])
