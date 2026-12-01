"""Kiểm thử 7 trang và các nút của giao diện ScamGuard (desktop/mobile).

Chạy khi API đang mở:
    .venv\\Scripts\\python.exe scripts\\verify_scamguard_ui.py
        --base-url http://127.0.0.1:8000 [--screenshots THƯ_MỤC]

Mạng ngoài (Google Fonts) bị chặn để xác nhận giao diện vẫn chạy offline.
Script không ghi file vào dự án, trừ khi truyền --screenshots.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import zipfile
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data/fixtures/static_v2"
PAGES = {
    "overview": "Tổng quan",
    "scan": "Quét bảo mật",
    "apps": "Phân tích ứng dụng",
    "report": "Báo cáo & giải thích",
    "about": "Giới thiệu dự án",
    "guide": "Hướng dẫn xử lý",
    "settings": "Cài đặt demo",
}
VIEWPORTS = ((1440, 1000), (390, 844), (320, 740))
OPEN = re.compile(r"\bopen\b")
SELECTED = re.compile(r"\bselected\b")
XSS_NAME = "<img src=x onerror=window.injected=true>"


RING_RGB = {
    "CRITICAL_BLOCK": "rgb(255, 92, 104)",
    "WARNING": "rgb(242, 169, 59)",
    "SAFE": "rgb(0, 197, 165)",
}
VERIFY_APP = {
    "app_name": "Thu VERIFY",
    "permissions": [
        "BIND_ACCESSIBILITY_SERVICE",
        "INTERNET",
        "GET_TASKS",
        "SYSTEM_ALERT_WINDOW",
    ],
    "api_calls": ["getRootInActiveWindow", "performGlobalAction"],
    "can_retrieve_window_content": True,
}


def check_verdict_colors(page: Page, level: str) -> None:
    """Vòng tiến trình mang màu kết luận; nhãn bước luôn trung tính."""
    expect(page.locator("#scanner")).to_have_attribute("data-level", level)
    ring = page.evaluate(
        "getComputedStyle(document.querySelector('#scanring'))"
        ".backgroundImage"
    )
    assert RING_RGB[level] in ring, (level, ring)
    for step in ("#step1", "#step2", "#step3"):
        expect(page.locator(step)).to_have_class("tag neutral")


def chrome_path() -> str | None:
    chrome = (
        Path(os.getenv("PROGRAMFILES", "C:/Program Files"))
        / "Google/Chrome/Application/chrome.exe"
    )
    return str(chrome) if chrome.exists() else None


def nav(page: Page, name: str) -> None:
    """Mở trang bằng menu bên; màn hình hẹp phải mở menu trước."""
    button = page.locator(f'.nav[data-page="{name}"]')
    box = button.bounding_box()
    if box is None or box["x"] < 0:
        page.locator("#mobilemenu").click()
        expect(page.locator("#sidebar")).to_have_class(OPEN)
    button.click()
    expect(page.locator(f"#page-{name}")).to_be_visible()
    expect(page.locator("#sidebar")).not_to_have_class(OPEN)


def no_overflow(page: Page) -> bool:
    script = "document.documentElement.scrollWidth <= innerWidth"
    return bool(page.evaluate(script))


def shot(page: Page, folder: Path | None, name: str) -> None:
    if folder:
        page.screenshot(path=str(folder / f"{name}.png"), full_page=True)


def custom_scan(page: Page, payload: dict[str, Any]) -> int:
    details = page.locator("details.custom")
    if details.get_attribute("open") is None:
        details.locator("summary").click()
    page.locator("#custom-json").fill(json.dumps(payload))
    with page.expect_response("**/api/simulate-scan") as response:
        page.locator("#custom-button").click()
    details.locator("summary").click()
    return response.value.status


def xss_apk() -> bytes:
    manifest = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/'
        'android" package="test"><application android:label="&lt;img '
        'src=x onerror=window.injected=true&gt;"/></manifest>'
    )
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("AndroidManifest.xml", manifest)
    return stream.getvalue()


def check_viewport(
    browser: Browser,
    base_url: str,
    size: tuple[int, int],
    folder: Path | None,
) -> dict[str, Any]:
    width, height = size
    context = browser.new_context(
        viewport={"width": width, "height": height},
        reduced_motion="reduce",
        accept_downloads=True,
    )
    context.grant_permissions(
        ["clipboard-read", "clipboard-write"], origin=base_url
    )
    context.route("https://**/*", lambda route: route.abort())
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    health = page.request.get(base_url + "/api/health").json()
    schema = page.request.get(base_url + "/api/static/schema").json()
    page.goto(base_url, wait_until="networkidle")
    expect(page.locator("#health-text")).to_have_text("Hệ thống sẵn sàng")
    checks: list[str] = []

    # 1. Tổng quan lấy số liệu thật từ API.
    body = page.locator("body")
    expect(body).to_have_attribute("data-page", "overview")
    expect(page.locator("#stat-model")).to_have_text(health["active_model"])
    expect(page.locator("#stat-static")).to_have_text(
        str(len(schema["features"]))
    )
    expect(page.locator("#stat-scenarios")).to_have_text("03")
    expect(page.locator(".mode-tabs")).to_be_hidden()
    checks.append("overview_stats_from_api")

    # Logo phải tải được ảnh thật (naturalWidth > 0).
    broken = page.evaluate(
        "[...document.querySelectorAll('img')]"
        ".filter((i) => !i.complete || !i.naturalWidth).map((i) => i.src)"
    )
    assert not broken, broken
    checks.append("logo_images_load")

    # 2. Đủ 7 trang, mỗi lúc chỉ một trang, breadcrumb đúng.
    for name, label in PAGES.items():
        nav(page, name)
        expect(page.locator(".page.active")).to_have_count(1)
        expect(page.locator("#crumb")).to_have_text(label)
        assert no_overflow(page), (width, name)
        shot(page, folder, f"{width}-{name}-empty")
    expect(page.locator("#about-model")).to_contain_text(
        health["active_model"]
    )
    nav(page, "overview")
    page.locator("#cta-about").click()
    expect(page.locator("#page-about")).to_be_visible()
    checks.append("seven_pages_navigation")

    # 3. Hộp thoại luồng hoạt động mở và đóng bằng Escape.
    nav(page, "overview")
    page.locator("#watchFlow").click()
    expect(page.locator("#modalback")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#modalback")).to_be_hidden()
    checks.append("flow_modal")

    # 4. "Thử AI Voice Pro" quét thật; ví giữ khóa khi rủi ro.
    with page.expect_response("**/api/simulate-scan") as response:
        page.locator("#quickThreat").click()
    assert response.value.status == 200
    expect(page.locator("#page-scan")).to_be_visible()
    expect(body).to_have_attribute("data-stage", "results")
    expect(page.locator("#percent")).to_have_text("100%")
    expect(page.locator("#scanStatus")).to_contain_text("HOÀN TẤT")
    expect(page.locator("#wallet-button")).to_be_disabled()
    check_verdict_colors(page, "CRITICAL_BLOCK")
    expect(
        page.locator('[data-scenario="fake_ai_trojan_accessibility"]')
    ).to_have_class(SELECTED)
    shot(page, folder, f"{width}-scan-result")
    checks.append("quick_threat_scan")

    # 5. "Quét lại" gửi lại đúng kịch bản đang chọn.
    with page.expect_response("**/api/simulate-scan") as response:
        page.locator("#rescan").click()
    sent = json.loads(response.value.request.post_data or "{}")
    assert sent == {"scenario_id": "fake_ai_trojan_accessibility"}, sent
    expect(page.locator("#scanStatus")).to_contain_text("HOÀN TẤT")
    checks.append("rescan")

    # 6. "Làm mới" đưa màn hình về trạng thái chờ.
    page.locator("#reset-scan").click()
    expect(body).to_have_attribute("data-stage", "launch")
    expect(page.locator("#percent")).to_have_text("0%")
    expect(page.locator("#risk-score")).to_have_text("-")
    expect(page.locator("#wallet-button")).to_be_disabled()
    expect(page.locator("#rescan")).to_be_disabled()
    expect(page.locator(".scenario.selected")).to_have_count(0)
    expect(page.locator("#scan-screen")).to_be_hidden()
    assert page.locator("#scanner").get_attribute("data-level") is None
    checks.append("reset_scan")

    # 7. Lỗi API (JSON sai schema) không làm kẹt điều hướng.
    assert custom_scan(page, {"khong_hop_le": 1}) == 422
    expect(page.locator("#error")).to_be_visible()
    expect(page.locator("#scanStatus")).to_have_text("CHƯA HOÀN TẤT")
    expect(body).to_have_attribute("data-stage", "results")
    expect(page.locator("#mode-static")).to_be_enabled()
    expect(page.locator("#static-file")).to_be_enabled()
    expect(page.locator("#scanner")).to_have_attribute("data-level", "FAILED")
    nav(page, "overview")
    nav(page, "scan")
    checks.append("api_error_does_not_lock_ui")

    # 7b. Kết luận VERIFY: vòng màu cam, ví vẫn khóa.
    assert custom_scan(page, VERIFY_APP) == 200
    expect(page.locator("#action-title")).to_contain_text("VERIFY")
    check_verdict_colors(page, "WARNING")
    expect(page.locator("#wallet-button")).to_be_disabled()
    checks.append("verdict_colors")

    # 8. Kịch bản lành tính: ví mô phỏng mở được.
    with page.expect_response("**/api/simulate-scan") as response:
        page.locator('[data-scenario="benign_ai_photo"]').click()
    benign = response.value.json()
    check_verdict_colors(page, "SAFE")
    expect(page.locator("#wallet-button")).to_be_enabled()
    page.locator("#wallet-button").click()
    expect(page.locator("#balance")).to_have_text("12.800.000 đ")
    checks.append("benign_wallet_opens")

    # 9. Báo cáo: dữ liệu thật, xuất JSON, sao chép, lịch sử.
    page.locator('#scan-screen [data-go="report"]').click()
    expect(page.locator("#page-report")).to_be_visible()
    expect(page.locator("#reportFacts")).to_contain_text(benign["app_name"])
    expect(page.locator("#signalBars .barline")).to_have_count(6)
    with page.expect_download() as download:
        page.locator("#downloadReport").click()
    exported = json.loads(
        Path(download.value.path()).read_text(encoding="utf-8")
    )
    assert exported["mode"] == "SIMULATION"
    assert exported["result"]["scan_id"] == benign["scan_id"]
    page.locator("#copyReport").click()
    page.wait_for_function(
        "document.querySelector('#toast').classList.contains('show')"
        " || document.querySelector('#modalback').classList.contains('show')"
    )
    if page.locator("#modalback").is_visible():
        expect(page.locator("#modalTitle")).to_have_text("Sao chép thủ công")
        page.keyboard.press("Escape")
    else:
        expect(page.locator("#toast")).to_have_text("Đã sao chép tóm tắt")
        copied = page.evaluate("navigator.clipboard.readText()")
        assert benign["app_name"] in copied, copied
    expect(page.locator("#historyBox tbody tr")).to_have_count(4)
    shot(page, folder, f"{width}-report-simulation")
    page.locator("#clearHistory").click()
    page.locator("#modalActions .btn.danger").click()
    expect(page.locator("#historyBox .empty")).to_be_visible()
    expect(page.locator("#scanCount")).to_have_text("00")
    page.locator('[data-report="static"]').click()
    expect(page.locator("#downloadReport")).to_be_disabled()
    checks.append("report_export_copy_history")

    # 10. APK tĩnh vào báo cáo; tên độc hại chỉ hiển thị dạng chữ.
    nav(page, "apps")
    expect(page.locator(".mode-tabs")).to_be_visible()
    with page.expect_response("**/api/static/inspect"):
        page.locator("#static-file").set_input_files(
            str(FIXTURES / "controlled_accessibility.apk")
        )
    expect(page.locator("#static-features .feature")).to_have_count(32)
    shot(page, folder, f"{width}-apps-result")
    page.locator('.static-summary [data-go="report"]').click()
    expect(page.locator("#report-kind-tag")).to_have_text("APK TĨNH")
    expect(page.locator("#reportFacts")).to_contain_text("COMPLETE")
    expect(page.locator("#signalBars .barline")).to_have_count(3)
    shot(page, folder, f"{width}-report-static")
    nav(page, "apps")
    with page.expect_response("**/api/static/inspect"):
        page.locator("#static-file").set_input_files(
            {
                "name": "xss.apk",
                "mimeType": "application/octet-stream",
                "buffer": xss_apk(),
            }
        )
    nav(page, "scan")
    assert custom_scan(page, {"app_name": XSS_NAME}) == 200
    expect(page.locator("#app-name")).to_have_text(XSS_NAME)
    nav(page, "report")
    expect(page.locator("#reportFacts")).to_contain_text(XSS_NAME)
    expect(page.locator("#historyBox")).to_contain_text(XSS_NAME)
    assert page.evaluate("window.injected === undefined")
    checks.append("static_report_and_xss")

    # 11. Hướng dẫn: checklist 4 bước, quay lại đúng chế độ.
    nav(page, "guide")
    expect(page.locator("#remediation-screen")).to_be_visible()
    expect(body).to_have_attribute("data-stage", "remediation")
    done = page.locator("#guideDone")
    expect(done).to_be_disabled()
    boxes = page.locator("#guideItems input[type=checkbox]")
    expect(boxes).to_have_count(4)
    boxes.nth(0).check()
    # Bấm vùng trống không được chạy lại điều hướng (dựng lại checklist).
    page.locator("#page-guide h1").click()
    expect(boxes.nth(0)).to_be_checked()
    for index in range(1, 4):
        boxes.nth(index).check()
    expect(done).to_be_enabled()
    done.click()
    expect(page.locator("#modalTitle")).to_have_text(
        "Đã hoàn thành checklist"
    )
    page.locator("#modalClose").click()
    page.locator("#guideReset").click()
    expect(done).to_be_disabled()
    mode = body.get_attribute("data-mode")
    page.locator("#back-results").click()
    target = "apps" if mode == "static" else "scan"
    expect(page.locator(f"#page-{target}")).to_be_visible()
    expect(body).to_have_attribute("data-stage", "results")
    checks.append("guide_checklist")

    # 12. Cài đặt: tự mở báo cáo, lưu và xóa dữ liệu cục bộ.
    nav(page, "settings")
    page.locator("#autoReport").click()
    page.locator("#saveSettings").click()
    prefs = page.evaluate("JSON.parse(localStorage.getItem('sg_prefs'))")
    assert prefs == {"autoReport": True}, prefs
    nav(page, "scan")
    with page.expect_response("**/api/simulate-scan"):
        page.locator('[data-scenario="stealth_overlay_malware"]').click()
    expect(page.locator("#page-report")).to_be_visible()
    nav(page, "settings")
    page.locator("#resetData").click()
    page.locator("#modalActions .btn.danger").click()
    expect(page.locator("#autoReport")).to_have_attribute(
        "aria-pressed", "false"
    )
    stored = page.evaluate(
        "['sg_prefs', 'sg_history'].map((key) => localStorage.getItem(key))"
    )
    assert stored == ['{"autoReport":false}', "[]"], stored
    checks.append("settings_auto_report_reset")

    # 13. Không tràn ngang ở mọi trang; menu di động đóng bằng lớp phủ.
    for name in PAGES:
        nav(page, name)
        assert no_overflow(page), (width, name)
    if width <= 820:
        page.locator("#mobilemenu").click()
        expect(page.locator("#sidebar")).to_have_class(OPEN)
        page.locator("#sidebar-scrim").click(
            position={"x": width - 20, "y": height // 2}
        )
        expect(page.locator("#sidebar")).not_to_have_class(OPEN)
        checks.append("mobile_menu")
    assert not errors, errors
    context.close()
    return {
        "width": width,
        "height": height,
        "checks": checks,
        "javascript_errors": errors,
        "external_network_blocked": True,
        "horizontal_overflow": False,
    }


def verify(base_url: str, folder: Path | None = None) -> dict[str, Any]:
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"status": "passed", "viewports": []}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True, executable_path=chrome_path()
        )
        for size in VIEWPORTS:
            report["viewports"].append(
                check_viewport(browser, base_url, size, folder)
            )
        browser.close()
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--screenshots", type=Path, default=None)
    arguments = parser.parse_args()
    verify(arguments.base_url.rstrip("/"), arguments.screenshots)
