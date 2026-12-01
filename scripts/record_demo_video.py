"""Ghi video thao tác demo thật qua Playwright; chỉ dùng fixture vô hại."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release/video_source"


def record(base_url: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = (
        Path(os.getenv("PROGRAMFILES", "C:/Program Files"))
        / "Google/Chrome/Application/chrome.exe"
    )
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(chrome) if chrome.exists() else None,
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=1,
            reduced_motion="reduce",
            record_video_dir=str(OUT),
            record_video_size={"width": 1280, "height": 720},
        )
        context.route("https://**/*", lambda route: route.abort())
        page = context.new_page()
        page.goto(base_url, wait_until="networkidle")
        expect(page.locator("#health-text")).to_have_text("Hệ thống sẵn sàng")
        page.evaluate("""() => {
          const n=document.createElement('div'); n.id='demo-caption';
          n.style.cssText=[
            'position:fixed;z-index:99999;left:5%;right:5%;bottom:12px;',
            'padding:14px 20px;border-radius:12px;background:#261923ed;',
            'color:white;font:600 18px/1.4 Segoe UI,Arial,sans-serif;',
            'box-shadow:0 8px 28px #0005;text-align:center;pointer-events:none'
          ].join('');
          n.textContent='Pre-Flight AI Guard · '+
            'Kiểm tra trước khi mở ví'; document.body.appendChild(n);
        }""")

        def caption(message: str, seconds: float = 5) -> None:
            page.locator("#demo-caption").evaluate(
                "(node, message) => node.textContent = message", message
            )
            page.wait_for_timeout(round(seconds * 1000))

        caption("Kiểm tra ứng dụng trước khi mở ví · Prototype chạy cục bộ", 5)
        caption("Chế độ mô phỏng dùng synthetic_v1 · Kịch bản benign", 2)
        page.locator('[data-scenario="benign_ai_photo"]').click()
        expect(page.locator("#action-title")).to_contain_text("ALLOW")
        page.locator("#scan-screen").scroll_into_view_if_needed()
        caption("Điểm AI và SHAP được đánh giá trên dữ liệu tổng hợp", 6)
        page.locator("#wallet-button").click()
        expect(page.locator("#balance")).to_have_text("12.800.000 đ")
        caption("Ví chỉ mở trong mô phỏng trên trang web", 5)

        page.locator('[data-scenario="fake_ai_trojan_accessibility"]').click()
        expect(page.locator("#action-title")).to_contain_text("BLOCK")
        page.locator("#scan-screen").scroll_into_view_if_needed()
        caption(
            "Tín hiệu rủi ro: Trợ năng, lớp phủ và tham chiếu SMS · "
            "Chặn mô phỏng",
            6,
        )
        page.locator("#explain-screen").scroll_into_view_if_needed()
        caption(
            "SHAP giải thích đóng góp của các đặc trưng vào điểm mô phỏng", 5
        )
        page.locator("#simulation-remediation").click()
        expect(page.locator("#remediation-screen")).to_be_visible()
        caption(
            "Hướng xử lý: đối chiếu nhà phát hành, xem quyền, "
            "tạm dừng khi nghi ngờ",
            6,
        )

        page.locator("#back-results").click()
        page.locator("#mode-simulation").click()
        page.locator('[data-scenario="stealth_overlay_malware"]').click()
        expect(page.locator("#action-title")).to_contain_text("BLOCK")
        page.locator("#scan-screen").scroll_into_view_if_needed()
        caption(
            "Kịch bản Trojan giả ngân hàng · Trợ năng và lớp phủ, "
            "không dùng SMS",
            6,
        )

        page.locator("#mode-static").click()
        caption(
            "Chế độ APK tĩnh · Trích xuất bằng chứng, không có classifier", 5
        )
        benign = ROOT / "data/fixtures/static_v2/controlled_accessibility.apk"
        page.locator("#static-file").set_input_files(str(benign))
        expect(page.locator("#static-status")).to_contain_text(
            "CHƯA PHÂN LOẠI"
        )
        page.locator(".static-summary").scroll_into_view_if_needed()
        caption(
            "Bằng chứng tĩnh: khai báo Trợ năng là PRESENT · "
            "Cảnh báo RULE_BASED",
            6,
        )
        incomplete = (
            ROOT / "data/fixtures/static_v2/controlled_missing_config.apk"
        )
        page.locator("#static-file").set_input_files(str(incomplete))
        expect(page.locator("#static-status")).to_contain_text("INDETERMINATE")
        page.locator(".static-summary").scroll_into_view_if_needed()
        caption("Thiếu dữ liệu → UNKNOWN / INDETERMINATE · Không hiện SAFE", 6)
        caption(
            "Không cài hoặc chạy APK · Không kết luận malware · "
            "Chưa có dữ liệu để train static_v2",
            7,
        )

        video = page.video
        await_path = video.path() if video else None
        context.close()
        browser.close()
        if await_path is None:
            raise RuntimeError("Playwright không tạo video capture.")
        final_source = OUT / "preflight_demo.webm"
        Path(await_path).replace(final_source)
        return final_source


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    print(record(parser.parse_args().base_url))
