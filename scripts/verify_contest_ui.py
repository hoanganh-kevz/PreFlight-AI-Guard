"""Kiểm thử hai chế độ, bốn màn hình và giao diện desktop/mobile offline."""

from __future__ import annotations

import argparse
import io
import json
import os
import zipfile
from pathlib import Path
from typing import Any

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/contest_release"


def verify(base_url: str) -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = (
        Path(os.getenv("PROGRAMFILES", "C:/Program Files"))
        / "Google/Chrome/Application/chrome.exe"
    )
    report: dict[str, Any] = {"viewports": [], "status": "passed"}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(chrome) if chrome.exists() else None,
        )
        for width, height in ((1440, 1000), (390, 844), (320, 740)):
            context = browser.new_context(
                viewport={"width": width, "height": height},
                reduced_motion="reduce",
            )
            context.route("https://**/*", lambda route: route.abort())
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base_url, wait_until="networkidle")
            expect(page.locator("#health-text")).to_have_text(
                "Hệ thống sẵn sàng"
            )
            expect(page.locator("body")).to_have_attribute(
                "data-stage", "launch"
            )
            expect(page.locator("#wallet-button")).to_be_disabled()
            assert page.evaluate("typeof Chart === 'function'")
            page.screenshot(
                path=str(OUT / f"launch-{width}.png"), full_page=True
            )
            # Giao diện ScamGuard mở ở trang Tổng quan; vào trang Quét.
            page.locator("#cta-scan").click()
            for scenario in (
                "benign_ai_photo",
                "fake_ai_trojan_accessibility",
                "stealth_overlay_malware",
            ):
                with page.expect_response("**/api/simulate-scan") as response:
                    page.locator(f'[data-scenario="{scenario}"]').click()
                assert response.value.status == 200
                expect(page.locator("body")).to_have_attribute(
                    "data-stage", "results"
                )
                expect(page.locator("#reasons .reason")).to_have_count(3)
                expect(page.locator("#simulation-roundtrip")).to_contain_text(
                    "Toàn yêu cầu"
                )
                if scenario == "benign_ai_photo":
                    expect(page.locator("#wallet-button")).to_be_enabled()
                    page.locator("#wallet-button").click()
                    expect(page.locator("#balance")).to_have_text(
                        "12.800.000 đ"
                    )
                else:
                    expect(page.locator("#wallet-button")).to_be_disabled()
                    expect(page.locator("#action-title")).to_contain_text(
                        "mô phỏng"
                    )
            page.screenshot(
                path=str(OUT / f"simulation-{width}.png"), full_page=True
            )
            if width == 1440:
                page.locator("#explain-screen").screenshot(
                    path=str(OUT / "shap-evidence.png")
                )
                page.locator("#scan-screen").screenshot(
                    path=str(OUT / "simulation-result.png")
                )
            page.locator("#simulation-remediation").click()
            expect(page.locator("#remediation-screen")).to_be_visible()
            page.screenshot(
                path=str(OUT / f"remediation-{width}.png"), full_page=True
            )
            page.locator("#back-results").click()
            page.locator("#mode-static").click()
            expect(page.locator("#simulation-layout")).to_be_hidden()
            for fixture, expected_status in (
                ("controlled_accessibility.apk", "COMPLETE"),
                ("controlled_missing_config.apk", "ANALYSIS_INCOMPLETE"),
                ("controlled_resource_variants.apk", "ANALYSIS_INCOMPLETE"),
            ):
                with page.expect_response("**/api/static/inspect") as response:
                    page.locator("#static-file").set_input_files(
                        str(ROOT / "data/fixtures/static_v2" / fixture)
                    )
                data = response.value.json()
                assert data["inspection_status"] == expected_status
                assert "risk_score" not in data
                expect(
                    page.locator("#static-features .feature")
                ).to_have_count(32)
                expect(page.locator("#gauge")).to_be_hidden()
                if expected_status != "COMPLETE":
                    expect(page.locator("#static-status")).to_contain_text(
                        "INDETERMINATE"
                    )
                if fixture == "controlled_accessibility.apk":
                    page.screenshot(
                        path=str(OUT / f"static-complete-{width}.png"),
                        full_page=True,
                    )
                    if width == 1440:
                        page.locator(".static-summary").screenshot(
                            path=str(OUT / "static-complete-summary.png")
                        )
            page.screenshot(
                path=str(OUT / f"static-incomplete-{width}.png"),
                full_page=True,
            )
            if width == 1440:
                page.locator(".static-summary").screenshot(
                    path=str(OUT / "static-incomplete-summary.png")
                )
            page.locator('[data-feature-filter="UNKNOWN"]').click()
            expect(page.locator("#static-features .feature")).to_have_count(1)
            with page.expect_response("**/api/static/inspect"):
                page.locator("#static-file").set_input_files(
                    {
                        "name": "broken.apk",
                        "mimeType": "application/octet-stream",
                        "buffer": b"broken",
                    }
                )
            expect(page.locator("#static-features .feature")).to_have_count(32)
            expect(page.locator("#static-status")).to_contain_text(
                "ANALYSIS_INCOMPLETE"
            )
            # Metadata không được trở thành HTML thực thi.
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr(
                    "AndroidManifest.xml",
                    (
                        '<manifest xmlns:android="http://schemas.android.com/'
                        'apk/res/android" package="test"><application '
                        'android:label="&lt;img src=x '
                        'onerror=window.injected=true&gt;"/></manifest>'
                    ),
                )
            with page.expect_response("**/api/static/inspect"):
                page.locator("#static-file").set_input_files(
                    {
                        "name": "xss.apk",
                        "mimeType": "application/octet-stream",
                        "buffer": stream.getvalue(),
                    }
                )
            assert page.evaluate("window.injected === undefined")
            page.locator("#static-file").set_input_files(
                {"name": "wrong.txt", "mimeType": "text/plain", "buffer": b"x"}
            )
            expect(page.locator("#static-error")).to_be_visible()
            expect(page.locator("#static-metadata")).to_be_empty()
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), width
            assert not errors, errors
            report["viewports"].append(
                {
                    "width": width,
                    "height": height,
                    "external_network_blocked": True,
                    "javascript_errors": errors,
                    "static_and_simulation_separated": True,
                    "xss_prevented": True,
                    "horizontal_overflow": False,
                }
            )
            context.close()
        browser.close()
    (OUT / "browser_validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8012")
    verify(parser.parse_args().base_url)
