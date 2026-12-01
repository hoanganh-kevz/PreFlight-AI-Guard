"""Ghi video thao tác demo thật qua Playwright; chỉ dùng fixture vô hại.

Mặc định quay bản đang chạy trực tuyến trên Hugging Face. Video thô (.webm)
được ghi vào release/video_source/ (không commit); chuyển sang MP4 bằng ffmpeg:
    ffmpeg -i release/video_source/preflight_demo.webm -c:v libx264
        -pix_fmt yuv420p -crf 23 -movflags +faststart -an
        release/preflight_demo.mp4
"""

# Phụ đề tiếng Việt là nội dung hiển thị; giữ nguyên câu cho dễ đọc.
# ruff: noqa: E501

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release/video_source"
FIXTURES = ROOT / "data/fixtures/static_v2"
LIVE_URL = "https://zuongziy-scamguard.hf.space"
NARRATION_DIR = OUT / "narration"
# Thời lượng từng câu thoại (giây) và mốc xuất hiện từng phụ đề trong video.
DURATIONS: list[float] = []
TIMELINE: list[float] = []
CLOCK = {"start": 0.0}

CAPTION_JS = """() => {
  const n = document.createElement('div'); n.id = 'demo-caption';
  n.style.cssText = [
    'position:fixed;z-index:99999;left:50%;transform:translateX(-50%);',
    'bottom:14px;max-width:88%;padding:12px 22px;border-radius:14px;',
    'background:#071d29ee;color:#fff;border:1px solid #1d5a5e;',
    'font:600 18px/1.4 Manrope,Segoe UI,Arial,sans-serif;text-align:center;',
    'box-shadow:0 10px 30px #0006;pointer-events:none'
  ].join('');
  document.body.appendChild(n);
}"""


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
            record_video_dir=str(OUT),
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()
        CLOCK["start"] = time.monotonic()
        page.set_default_timeout(90_000)
        page.goto(base_url, wait_until="networkidle")
        expect(page.locator("#health-text")).to_have_text("Hệ thống sẵn sàng")
        page.evaluate(CAPTION_JS)
        run_story(page)
        video = page.video
        source = video.path() if video else None
        context.close()
        browser.close()
        if source is None:
            raise RuntimeError("Playwright không tạo video capture.")
        final_source = OUT / "preflight_demo.webm"
        Path(source).replace(final_source)
        (OUT / "timeline.json").write_text(json.dumps(TIMELINE), encoding="utf-8")
        return final_source


def caption(page: Page, message: str, seconds: float = 5) -> None:
    page.locator("#demo-caption").evaluate(
        "(node, message) => node.textContent = message", message
    )
    index = len(TIMELINE)
    TIMELINE.append(round(time.monotonic() - CLOCK["start"], 3))
    if index < len(DURATIONS):
        # Giữ phụ đề đủ lâu cho câu thuyết minh tương ứng.
        seconds = max(seconds, DURATIONS[index] + 0.6)
    page.wait_for_timeout(round(seconds * 1000))


def show(page: Page, selector: str, block: str = "start") -> None:
    page.locator(selector).first.evaluate(
        "(node, block) => node.scrollIntoView({behavior: 'smooth', block})",
        block,
    )
    page.wait_for_timeout(900)


def top(page: Page) -> None:
    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
    page.wait_for_timeout(700)


def run_story(page: Page) -> None:
    # 1. Giới thiệu
    caption(page, "ScamGuard AI · MoMo TechDay 2026 · Chống lừa đảo", 4)
    caption(
        page,
        "Vấn đề: app giả mạo 'công cụ AI' xin quyền Trợ năng để chiếm "
        "phiên thanh toán",
        6,
    )
    show(page, ".grid.cols4", "center")
    caption(
        page,
        "Số liệu lấy trực tiếp từ API: mô hình RandomForest, 3 kịch bản, "
        "32 trường APK",
        5,
    )

    # 2. Kịch bản rủi ro: AI Voice Pro
    top(page)
    page.locator("#cta-scan").click()
    caption(
        page,
        "Quét bảo mật: điện thoại ví mô phỏng · ví chờ kiểm tra trước khi mở",
        5,
    )
    page.locator('[data-scenario="fake_ai_trojan_accessibility"]').click()
    expect(page.locator("#action-title")).to_contain_text("BLOCK")
    caption(
        page,
        "AI Voice Pro: mô hình chấm điểm thật trên máy chủ → BLOCK, ví bị khóa",
        6,
    )
    show(page, "#scan-screen")
    caption(
        page,
        "Điểm rủi ro 0-100 từ mô hình ONNX · ALLOW / VERIFY / BLOCK theo ngưỡng",
        6,
    )
    show(page, "#explain-screen")
    caption(
        page,
        "AI giải thích bằng SHAP: Trợ năng, thao tác toàn cục, định danh "
        "thiết bị làm tăng rủi ro",
        7,
    )

    # 3. Hướng xử lý
    page.locator("#simulation-remediation").click()
    expect(page.locator("#remediation-screen")).to_be_visible()
    caption(
        page,
        "Hướng xử lý: xác minh nhà phát hành, kiểm tra Trợ năng, không chia "
        "sẻ OTP",
        5,
    )
    show(page, "#guideItems")
    page.locator("#guideItems input").nth(0).check()
    page.locator("#guideItems input").nth(1).check()
    caption(page, "Checklist 4 bước giúp người dùng tự xử lý trên điện thoại", 5)
    page.locator("#back-results").click()

    # 4. Kịch bản an toàn: mở ví
    top(page)
    page.locator('[data-scenario="benign_ai_photo"]').click()
    expect(page.locator("#wallet-button")).to_be_enabled()
    caption(
        page, "AI chỉnh ảnh hợp lệ → ALLOW: nút mở ví được bật", 4
    )
    page.locator("#wallet-button").click()
    expect(page.locator("#balance")).to_have_text("12.800.000 đ")
    caption(page, "Ví mô phỏng mở sau khi vượt qua kiểm tra bảo mật", 5)
    page.locator('[data-scenario="stealth_overlay_malware"]').click()
    expect(page.locator("#action-title")).to_contain_text("BLOCK")
    caption(
        page,
        "Trojan ngân hàng: Trợ năng + lớp phủ, không dùng SMS → vẫn BLOCK",
        5,
    )

    # 5. Kiểm tra APK tĩnh
    page.locator("#mode-static").click()
    caption(
        page,
        "Phân tích ứng dụng: đọc tĩnh APK thật, không cài và không chạy APK",
        4,
    )
    page.locator("#static-file").set_input_files(
        str(FIXTURES / "controlled_accessibility.apk")
    )
    expect(page.locator("#static-status")).to_contain_text("CHƯA PHÂN LOẠI")
    show(page, ".static-summary")
    caption(
        page,
        "32 trường bằng chứng: khai báo Trợ năng PRESENT · cảnh báo theo quy tắc",
        6,
    )
    show(page, ".feature-panel")
    page.locator('[data-feature-filter="PRESENT"]').click()
    caption(page, "Lọc PRESENT / ABSENT / UNKNOWN để xem nguồn bằng chứng", 5)
    page.locator('[data-feature-filter="ALL"]').click()
    page.locator("#static-file").set_input_files(
        str(FIXTURES / "controlled_missing_config.apk")
    )
    expect(page.locator("#static-status")).to_contain_text("INDETERMINATE")
    show(page, ".static-summary")
    caption(
        page,
        "Thiếu dữ liệu → UNKNOWN / INDETERMINATE · không bao giờ báo SAFE",
        5,
    )

    # 6. Báo cáo
    page.locator('.static-summary [data-go="report"]').click()
    page.locator('[data-report="simulation"]').click()
    caption(
        page,
        "Báo cáo: 6 đặc trưng SHAP lớn nhất, hồ sơ phân tích, xuất JSON",
        6,
    )
    show(page, "#historyBox", "center")
    caption(page, "Lịch sử quét lưu trên trình duyệt của từng người dùng", 4)

    # 7. AI nằm ở đâu + bám đề
    page.locator('.nav[data-page="about"]').click()
    caption(page, "Giới thiệu dự án: vấn đề, giải pháp và người dùng mục tiêu", 4)
    show(page, ".contest-table")
    caption(
        page,
        "Đối chiếu đề bài: Chống lừa đảo · An ninh mạng · AI là thành phần "
        "cốt lõi",
        6,
    )
    show(page, ".pipeline", "center")
    caption(
        page,
        "AI nằm ở đâu: mô hình RandomForest (ONNX) chấm điểm, SHAP giải thích",
        7,
    )

    # 8. Kết
    page.locator('.nav[data-page="overview"]').click()
    caption(
        page,
        "Dùng thử: zuongziy-scamguard.hf.space · Mã nguồn: "
        "github.com/MissioDuong/Momo-project",
        6,
    )
    caption(
        page,
        "Mô hình huấn luyện trên dữ liệu tổng hợp · Ví chỉ mở trong mô phỏng",
        4,
    )


def mux(ffmpeg: str, video: Path, output: Path) -> None:
    """Ghép từng câu thuyết minh NN.mp3 vào đúng mốc phụ đề rồi xuất MP4."""
    timeline = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
    clips = sorted(NARRATION_DIR.glob("[0-9][0-9].mp3"))
    if len(clips) != len(timeline):
        raise RuntimeError(f"{len(clips)} câu thoại nhưng {len(timeline)} phụ đề.")
    command = [ffmpeg, "-y", "-loglevel", "error", "-i", str(video)]
    for clip in clips:
        command += ["-i", str(clip)]
    delays = [
        f"[{i + 1}:a]adelay={round(start * 1000)}:all=1[a{i}]"
        for i, start in enumerate(timeline)
    ]
    mix = "".join(f"[a{i}]" for i in range(len(clips)))
    graph = ";".join(delays) + f";{mix}amix=inputs={len(clips)}:normalize=0[voice]"
    command += [
        "-filter_complex", graph, "-map", "0:v", "-map", "[voice]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
        "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(output),
    ]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=LIVE_URL)
    parser.add_argument(
        "--narration",
        action="store_true",
        help="Dùng release/video_source/narration/durations.json để khớp thoại.",
    )
    parser.add_argument("--ffmpeg", help="Đường dẫn ffmpeg để ghép thoại ra MP4.")
    arguments = parser.parse_args()
    if arguments.narration:
        DURATIONS.extend(
            json.loads((NARRATION_DIR / "durations.json").read_text(encoding="utf-8"))
        )
    webm = record(arguments.base_url.rstrip("/"))
    print(webm)
    if arguments.ffmpeg:
        mux(arguments.ffmpeg, webm, ROOT / "release/preflight_demo.mp4")
        print(ROOT / "release/preflight_demo.mp4")
