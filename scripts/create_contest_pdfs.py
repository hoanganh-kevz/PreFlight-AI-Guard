"""Tạo hai PDF dự thi bằng Chromium, không gọi dịch vụ font bên ngoài."""

# HTML/CSS nằm trong template string; E501 của Python không áp dụng cho nội dung này.
# ruff: noqa: E501

from __future__ import annotations

import base64
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/contest"
RELEASE = ROOT / "release"
SCREENSHOTS = ROOT / "reports/contest_release"
CHROME = (
    Path(os.getenv("PROGRAMFILES", "C:/Program Files"))
    / "Google/Chrome/Application/chrome.exe"
)


def image_data(filename: str) -> str:
    raw = (SCREENSHOTS / filename).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


LIVE_URL = "https://zuongziy-scamguard.hf.space"
REPO_URL = "https://github.com/MissioDuong/Momo-project"
LOGO = ROOT / "frontend/assets/brand/scamguard-logo.png"
LOGO_LIGHT = ROOT / "frontend/assets/brand/scamguard-logo-light.png"


def logo_data(light: bool = False) -> str:
    raw = (LOGO_LIGHT if light else LOGO).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def product_html() -> str:
    live = LIVE_URL.replace("https://", "")
    return f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>Hướng dẫn sử dụng ScamGuard AI</title>
<style>
@page{{size:A4 portrait;margin:0}}*{{box-sizing:border-box}}body{{margin:0;color:#16313c;font:12.5px/1.45 'Segoe UI',Arial,sans-serif}}
a{{color:inherit}}.page{{width:8.267in;height:11.69in;padding:.42in .5in .55in;position:relative;overflow:hidden;background:#f5f8f7}}
.head{{display:flex;align-items:center;justify-content:space-between;gap:16px}}.head img{{height:58px}}
.kicker{{text-align:right;font-size:10.5px;font-weight:800;letter-spacing:.12em;color:#0d9b86;text-transform:uppercase;line-height:1.5}}
.kicker span{{display:block;color:#56717a;letter-spacing:0;text-transform:none;font-weight:600;font-size:11px}}
.live{{margin:16px 0 12px;border-radius:16px;padding:16px 20px;background:linear-gradient(112deg,#062a37,#0c4050 65%,#0b6a6b);color:#fff}}
.live small{{font-size:10.5px;font-weight:800;letter-spacing:.12em;color:#80f3da;text-transform:uppercase}}
.live a{{display:block;font-size:24px;font-weight:800;color:#fff;text-decoration:none;margin:4px 0 6px;letter-spacing:-.3px}}
.live p{{margin:0;color:#c9dfe1;font-size:11.5px}}
h1{{font-size:20px;margin:0 0 5px;letter-spacing:-.4px}}.lead{{margin:0 0 12px;color:#3f5d65}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}.card{{background:#fff;border:1px solid #e4ebe9;border-radius:13px;padding:11px 13px}}
.card h2{{font-size:13px;margin:0 0 5px;color:#0c4050}}.card p{{margin:0;color:#3f5d65}}.wide{{grid-column:1/-1}}
ol{{margin:4px 0 0;padding-left:18px}}li{{margin:3px 0;color:#2b4952}}li b{{color:#16313c}}
.tag{{display:inline-block;border-radius:20px;padding:2px 8px;font-size:10.5px;font-weight:800;margin-right:4px}}
.ok{{background:#e8faf4;color:#0a7563}}.bad{{background:#ffeeef;color:#b3303d}}.warn{{background:#fff2e7;color:#9a6618}}
.ai{{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:6px}}.ai div{{border-radius:9px;padding:7px 8px;font-size:11px;background:#f1f6f5;color:#2b4952}}
.ai div.core{{background:#0c4050;color:#fff}}.ai b{{display:block;font-size:11.5px}}
.limit{{background:#fff8ec;border-color:#f2dcb6}}.limit h2{{color:#8a5f22}}
.foot{{position:absolute;left:.5in;right:.5in;bottom:.25in;display:flex;justify-content:space-between;font-size:9.5px;color:#6b8389;border-top:1px solid #dbe6e4;padding-top:6px}}
</style><main class="page">
<div class="head"><img src="{logo_data()}" alt="ScamGuard AI"><div class="kicker">Hướng dẫn sử dụng<span>MoMo TechDay 2026 · Chống lừa đảo · An ninh mạng</span></div></div>
<section class="live"><small>Dùng thử trực tuyến · không cần tài khoản</small><a href="{LIVE_URL}">{live}</a>
<p>Mở bằng Chrome, Edge hoặc Safari trên máy tính hoặc điện thoại. Nếu trang chưa hiện ngay, chờ khoảng 30 giây để máy chủ khởi động rồi tải lại.</p></section>
<h1>Kiểm tra AI trước khi mở ví điện tử</h1>
<p class="lead">ScamGuard AI phát hiện ứng dụng giả mạo "công cụ AI" xin quyền Trợ năng, lớp phủ hoặc SMS để chiếm phiên thanh toán. Mô hình AI chấm điểm rủi ro, giải thích lý do bằng tiếng Việt và quyết định có cho mở ví hay không. Người dùng: chủ ví cá nhân, đặc biệt người lớn tuổi; đội vận hành và bảo mật ví.</p>
<div class="grid">
<section class="card wide"><h2>Dùng thử trong 4 bước</h2><ol>
<li><b>Quét bảo mật</b> (menu trái) → bấm thẻ <b>AI Voice Pro</b>: điểm cao, <span class="tag bad">BLOCK</span> ví trên điện thoại mô phỏng bị khóa; đọc biểu đồ SHAP và 3 lý do chính.</li>
<li>Bấm thẻ <b>AI chỉnh ảnh</b>: <span class="tag ok">ALLOW</span> → nút <b>Mở ví mô phỏng</b> được bật. Bấm <b>Xem hướng xử lý</b> để xem checklist 4 bước.</li>
<li><b>Phân tích ứng dụng</b> → chọn tệp <code>.apk</code> (tối đa 25 MiB): đọc tĩnh 32 trường PRESENT / ABSENT / UNKNOWN, không cài hay chạy APK. APK mẫu vô hại: thư mục <code>data/fixtures/static_v2</code> trên GitHub.</li>
<li><b>Báo cáo &amp; giải thích</b>: xem lại kết quả, <b>Xuất báo cáo JSON</b>, lịch sử quét. <b>Giới thiệu dự án</b>: AI nằm ở đâu và cách đáp ứng đề bài.</li></ol></section>
<section class="card wide"><h2>AI nằm ở đâu</h2><div class="ai">
<div><b>1. Tín hiệu</b>35 đặc trưng: quyền, API, metadata</div>
<div class="core"><b>2. Mô hình AI</b>RandomForest chạy ONNX, khoảng 0,2 ms</div>
<div class="core"><b>3. Giải thích AI</b>SHAP cho từng lý do tăng/giảm rủi ro</div>
<div><b>4. Chính sách</b>Dưới 35: ALLOW · 35-85: VERIFY · từ 85: BLOCK</div></div></section>
<section class="card"><h2>Liên kết</h2><p>Sản phẩm: <a href="{LIVE_URL}">{live}</a><br>Tài liệu API: <a href="{LIVE_URL}/docs">{live}/docs</a><br>Mã nguồn: <a href="{REPO_URL}">github.com/MissioDuong/Momo-project</a></p></section>
<section class="card"><h2>Ba nhóm chức năng</h2><p><span class="tag ok">AI</span>Mô phỏng ví, điểm rủi ro, SHAP<br><span class="tag warn">Tĩnh</span>Bằng chứng APK, không phân loại malware<br><span class="tag ok">Hỗ trợ</span>Báo cáo, hướng dẫn, checklist</p></section>
<section class="card limit wide"><h2>Giới hạn cần biết</h2><p>Mô hình synthetic_v1 được huấn luyện và đánh giá trên dữ liệu tổng hợp; điểm không phải tỷ lệ phát hiện ngoài đời. Kiểm tra APK tĩnh chưa có classifier vì chưa có APK Banking/SMS thật được gán nhãn. Sản phẩm không kết nối MoMo/ngân hàng, không đọc ứng dụng trên điện thoại thật và không chặn giao dịch thật; quyết định mở ví chỉ có hiệu lực trong ví mô phỏng.</p></section>
</div><div class="foot"><span>ScamGuard AI · Pre-Flight Security</span><span>Chỉ tải APK vô hại hoặc được phép kiểm tra</span></div></main></html>"""


DECK_SHOTS = {
    "deck-overview.png": "Trang Tổng quan",
    "deck-scan-block.png": "Quét AI Voice Pro: BLOCK",
    "deck-shap.png": "Giải thích SHAP",
    "deck-static.png": "Kiểm tra APK tĩnh",
    "deck-pipeline.png": "AI nằm ở đâu",
}


def capture_screenshots(base_url: str) -> None:
    """Chụp giao diện thật (bản trực tuyến hoặc local) cho slide."""
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / "data/fixtures/static_v2/controlled_accessibility.apk"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(CHROME) if CHROME.exists() else None,
        )
        page = browser.new_page(
            viewport={"width": 1440, "height": 900}, device_scale_factor=1
        )
        page.set_default_timeout(90_000)
        page.goto(base_url, wait_until="networkidle")
        page.wait_for_function(
            "document.querySelector('#health-text').textContent.includes('sẵn sàng')"
        )
        page.wait_for_timeout(800)
        page.screenshot(path=str(SCREENSHOTS / "deck-overview.png"))
        page.locator("#cta-scan").click()
        page.locator('[data-scenario="fake_ai_trojan_accessibility"]').click()
        page.wait_for_function(
            "document.querySelector('#action-title').textContent.includes('BLOCK')"
        )
        page.evaluate("window.scrollTo(0, 170)")
        page.wait_for_timeout(600)
        page.screenshot(path=str(SCREENSHOTS / "deck-scan-block.png"))
        page.locator("#explain-screen").screenshot(
            path=str(SCREENSHOTS / "deck-shap.png")
        )
        page.locator("#mode-static").click()
        page.locator("#static-file").set_input_files(str(fixture))
        page.wait_for_function(
            "document.querySelector('#static-status').textContent.includes('CHƯA PHÂN LOẠI')"
        )
        page.locator(".static-summary").screenshot(
            path=str(SCREENSHOTS / "deck-static.png")
        )
        page.locator('.nav[data-page="about"]').click()
        page.wait_for_timeout(500)
        page.locator(".pipeline").screenshot(
            path=str(SCREENSHOTS / "deck-pipeline.png")
        )
        browser.close()


def deck_html() -> str:
    logo = logo_data()
    logo_light = logo_data(light=True)
    overview = image_data("deck-overview.png")
    scan = image_data("deck-scan-block.png")
    shap = image_data("deck-shap.png")
    static = image_data("deck-static.png")
    pipeline = image_data("deck-pipeline.png")
    live = LIVE_URL.replace("https://", "")
    styles = """<!doctype html><html lang="vi"><meta charset="utf-8"><title>ScamGuard AI · Slide</title><style>
@page{size:13.333in 7.5in;margin:0}*{box-sizing:border-box}html,body{margin:0;color:#16313c;font:20px/1.42 'Segoe UI',Arial,sans-serif}
.slide{width:13.333in;height:7.5in;padding:.45in .68in .62in;position:relative;overflow:hidden;page-break-after:always;background:#f5f8f7;display:flex;flex-direction:column;justify-content:center}
.dark{background:linear-gradient(112deg,#062a37 0%,#0c4050 62%,#0b6a6b 100%);color:#fff}.dark p,.dark li{color:#c9dfe1}.dark h1,.dark h2{color:#fff}
.kicker{font-size:14px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:#0d9b86}.dark .kicker{color:#80f3da}
h1{font-size:52px;line-height:1.08;letter-spacing:-1.2px;margin:16px 0 14px}h2{font-size:40px;line-height:1.12;letter-spacing:-.8px;margin:10px 0 14px;color:#0c2a37}
p{margin:0 0 12px;color:#3f5d65}.lead{font-size:23px;max-width:940px}.small{font-size:14px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:center}.row3{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.row4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.card{background:#fff;border:1px solid #e4ebe9;border-radius:18px;padding:22px 24px;box-shadow:0 14px 40px rgba(18,45,55,.07)}.card h3{margin:0 0 8px;font-size:23px;color:#0c4050}.card p{font-size:17.5px;margin:0}
.navy{background:#0c4050;border-color:#0c4050}.navy h3{color:#fff}.navy p{color:#c9dfe1}.warn{background:#fff8ec;border-color:#f2dcb6}.warn h3{color:#8a5f22}
.shot{width:100%;border-radius:14px;border:1px solid #dbe6e4;box-shadow:0 18px 50px rgba(7,29,41,.16);background:#fff;display:block}
.metric{font-size:50px;font-weight:800;line-height:1;color:#0d9b86}.dark .metric{color:#5ff0d2}.metric-label{font-size:15.5px;color:#56717a;margin-top:6px}
.tag{display:inline-block;border-radius:20px;padding:6px 14px;font-size:15px;font-weight:800;margin:4px 6px 0 0;background:#e4faf4;color:#0a7563}.tag.bad{background:#ffeeef;color:#b3303d}.tag.warn{background:#fff2e7;color:#9a6618}
.dark .tag{background:#164f54;color:#9ff7e1}
.flow{display:flex;align-items:stretch;gap:10px;margin:18px 0}.flow div{flex:1;background:#fff;border:1px solid #e4ebe9;border-radius:14px;padding:18px;font-size:17px}.flow b{display:block;color:#0c4050;font-size:19px;margin-bottom:4px}.flow .ai{background:#0c4050;color:#c9dfe1;border-color:#0c4050}.flow .ai b{color:#fff}
.foot{position:absolute;left:.68in;right:.68in;bottom:.2in;display:flex;justify-content:space-between;align-items:center;font-size:11px;color:#6b8389;border-top:1px solid #dbe6e4;padding-top:7px}.dark .foot{color:#8fb4b8;border-color:#ffffff22}
.foot img{height:22px}.logo{height:78px;align-self:flex-start}table{width:100%;border-collapse:collapse;font-size:19px}td{padding:15px 12px;border-bottom:1px solid #e4ebe9;vertical-align:top}td:first-child{font-weight:800;color:#0c4050;width:28%}
.link{font-size:30px;font-weight:800;color:#fff;text-decoration:none}
</style>"""

    def foot(number: int, dark: bool = False) -> str:
        mark = logo_light if dark else logo
        return f'<div class="foot"><span><img src="{mark}" alt=""></span><span>{number:02d} / 10</span></div>'

    slides = [
        f"""<section class="slide dark"><img class="logo" src="{logo_light}" alt="ScamGuard AI"><div class="row" style="margin-top:28px"><div><div class="kicker">MoMo TechDay 2026 · Imagine the Future Workspace</div><h1>Kiểm tra AI<br>trước khi mở ví</h1><p class="lead">Phát hiện ứng dụng giả mạo "công cụ AI" đang chiếm quyền Trợ năng, giải thích lý do bằng tiếng Việt và khóa luồng mở ví trước khi người dùng mất tiền.</p><span class="tag">Chống lừa đảo</span><span class="tag">An ninh mạng</span><p style="margin-top:22px">Dùng thử: <a class="link" href="{LIVE_URL}" style="font-size:22px">{live}</a></p></div><img class="shot" src="{overview}" alt="Trang Tổng quan"></div>{foot(1, dark=True)}</section>""",
        f"""<section class="slide"><div class="kicker">01 · Vấn đề</div><h2>Trojan ngân hàng đội lốt ứng dụng AI</h2><p class="lead">Ứng dụng giả danh trợ lý AI, chỉnh ảnh hay giọng nói dụ người dùng bật quyền Trợ năng. Từ đó chúng đọc màn hình, vẽ lớp phủ lên ứng dụng ví và tự bấm thay người dùng.</p><div class="flow"><div><b>1. Tải app "AI"</b>Tên và giao diện tạo cảm giác tin cậy</div><div><b>2. Xin quyền mạnh</b>Trợ năng, hiển thị đè, SMS</div><div><b>3. Mở ví điện tử</b>App độc hại đọc và điều khiển màn hình</div><div><b>4. Mất tiền, mất OTP</b>Giao dịch bị thực hiện thay người dùng</div></div><div class="row3"><div class="card"><h3>Người lớn tuổi</h3><p>Khó hiểu ý nghĩa quyền Trợ năng và cảnh báo kỹ thuật.</p></div><div class="card"><h3>Cảnh báo chung chung</h3><p>Hệ điều hành chỉ hỏi cấp quyền, không giải thích rủi ro tài chính.</p></div><div class="card"><h3>Thời điểm then chốt</h3><p>Khoảnh khắc mở ví là lúc cần kiểm tra nhất, nhưng hiện chưa có bước nào.</p></div></div>{foot(2)}</section>""",
        f"""<section class="slide"><div class="kicker">02 · Giải pháp</div><h2>Pre-Flight: một bước kiểm tra AI ngay trước khi ví mở</h2><div class="row" style="align-items:start"><div><p class="lead">Mô hình AI chấm điểm rủi ro từ quyền, lời gọi API và metadata của ứng dụng, giải thích từng lý do bằng SHAP và quyết định luồng mở ví.</p><div class="row3" style="margin-top:18px"><div class="card"><span class="tag">ALLOW</span><p style="margin-top:8px">Dưới 35 điểm: ví được mở</p></div><div class="card"><span class="tag warn">VERIFY</span><p style="margin-top:8px">35 đến dưới 85: tạm giữ để xác minh</p></div><div class="card"><span class="tag bad">BLOCK</span><p style="margin-top:8px">Từ 85: khóa luồng mở ví</p></div></div></div><div class="card navy"><h3>Human Centered · AI Powered</h3><p>Giải thích bằng tiếng Việt, 3 lý do chính, checklist 4 bước tự xử lý. AI đề xuất; con người quyết định. Không có thao tác nào tự động thay đổi điện thoại.</p><p style="margin-top:12px">Người dùng: chủ ví cá nhân, đặc biệt người lớn tuổi. Đối tượng phụ: đội vận hành và bảo mật ví dùng API và báo cáo JSON.</p></div></div>{foot(3)}</section>""",
        f"""<section class="slide"><div class="kicker">03 · Trải nghiệm</div><div class="row" style="grid-template-columns:1.25fr 1fr"><img class="shot" src="{scan}" alt="Quét AI Voice Pro"><div><h2>Ví khóa ngay khi phát hiện rủi ro</h2><p>Người dùng chọn ứng dụng cần kiểm tra trên điện thoại ví mô phỏng. Kết quả do mô hình trên máy chủ trả về trong khoảng 0,1 giây.</p><div class="card" style="margin-top:14px"><h3>AI Voice Pro (mẫu rủi ro)</h3><p>Điểm 99,9/100 · BLOCK · nút mở ví bị khóa · hướng xử lý hiện ngay.</p></div><div class="card" style="margin-top:12px"><h3>AI chỉnh ảnh (mẫu hợp lệ)</h3><p>Điểm 0,3/100 · ALLOW · ví mô phỏng mở bình thường.</p></div></div></div>{foot(4)}</section>""",
        f"""<section class="slide"><div class="kicker">04 · AI nằm ở đâu</div><h2>AI là lõi quyết định, không phải tính năng phụ</h2><img class="shot" src="{pipeline}" alt="Luồng AI" style="margin:6px 0 18px"><div class="row3"><div class="card navy"><h3>Mô hình AI</h3><p>RandomForest 35 đặc trưng, chọn từ 4 mô hình (LogisticRegression, RandomForest, XGBoost, LightGBM), chạy ONNX Runtime.</p></div><div class="card navy"><h3>Giải thích AI</h3><p>SHAP TreeExplainer tính mức đóng góp của từng đặc trưng vào điểm rủi ro.</p></div><div class="card"><h3>Bỏ AI là hết sản phẩm</h3><p>Quyết định ALLOW / VERIFY / BLOCK và lời giải thích đều đến từ mô hình.</p></div></div>{foot(5)}</section>""",
        f"""<section class="slide"><div class="kicker">05 · Giải thích được</div><div class="row" style="grid-template-columns:1fr 1.15fr"><div><h2>Mỗi cảnh báo đều có lý do</h2><p class="lead">Biểu đồ SHAP cho biết tín hiệu nào đẩy điểm lên (đỏ) hay kéo xuống (xanh), kèm câu giải thích tiếng Việt.</p><div class="card"><h3>Ba loại thông tin tách bạch</h3><p><b>SHAP</b>: đóng góp vào mô hình. <b>Bằng chứng tĩnh</b>: dữ liệu đọc từ APK. <b>RULE_BASED</b>: cảnh báo theo quy tắc, không phải SHAP.</p></div></div><img class="shot" src="{shap}" alt="Giải thích SHAP"></div>{foot(6)}</section>""",
        f"""<section class="slide"><div class="kicker">06 · Kiểm tra APK thật</div><div class="row" style="grid-template-columns:1fr 1.1fr"><div><h2>Đọc APK, không chạy APK</h2><p class="lead">Androguard đọc tĩnh manifest, resource và DEX trong tiến trình riêng có timeout: 32 trường PRESENT / ABSENT / UNKNOWN cùng nguồn bằng chứng.</p><div class="card warn"><h3>Trung thực với dữ liệu</h3><p>Chưa có APK Banking/SMS thật được gán nhãn, nên chế độ này chưa có classifier và không đưa xác suất malware. Thiếu dữ liệu là INDETERMINATE, không bao giờ báo SAFE.</p></div></div><img class="shot" src="{static}" alt="Kiểm tra APK tĩnh"></div>{foot(7)}</section>""",
        f"""<section class="slide dark"><div class="kicker">07 · Bằng chứng kỹ thuật</div><h2>Đã chạy trực tuyến và được kiểm thử tự động</h2><div class="row4" style="margin-top:18px"><div class="card" style="background:#0f3a48;border-color:#1d5a5e"><div class="metric">~0,2 ms</div><div class="metric-label" style="color:#9fc3c7">Suy luận ONNX mỗi lượt quét</div></div><div class="card" style="background:#0f3a48;border-color:#1d5a5e"><div class="metric">0,984</div><div class="metric-label" style="color:#9fc3c7">F1 chặn trên 1.000 mẫu test tổng hợp (giữ ví: 1,000)</div></div><div class="card" style="background:#0f3a48;border-color:#1d5a5e"><div class="metric">98,25%</div><div class="metric-label" style="color:#9fc3c7">Recall mô hình nghiên cứu real_v2 trên CICMalDroid (FPR 9,5%)</div></div><div class="card" style="background:#0f3a48;border-color:#1d5a5e"><div class="metric">3</div><div class="metric-label" style="color:#9fc3c7">Kích thước màn hình kiểm thử giao diện tự động</div></div></div><div class="row" style="margin-top:22px;align-items:start"><div><p><b style="color:#fff">Kiến trúc:</b> FastAPI + ONNX Runtime + SHAP + Androguard; giao diện web 7 trang; triển khai trên Hugging Face Spaces.</p><p><b style="color:#fff">Kiểm thử:</b> pytest cho API và parser; Playwright kiểm tra 7 trang, mọi nút, chống XSS, chạy cả trên bản trực tuyến.</p></div><div><p><b style="color:#fff">Lưu ý:</b> F1 của synthetic_v1 đo trên dữ liệu tổng hợp, chưa phản ánh tỷ lệ phát hiện ngoài đời. real_v2 dùng đặc trưng hành vi động nên chưa bật trong sản phẩm.</p></div></div>{foot(8, dark=True)}</section>""",
        f"""<section class="slide"><div class="kicker">08 · Bám sát đề bài</div><h2>Đáp ứng từng yêu cầu của cuộc thi</h2><div class="card" style="padding:8px 18px"><table><tr><td>Chủ đề</td><td>Chống lừa đảo (cảnh báo trước khi mất tiền, OTP) và An ninh mạng (phát hiện tổ hợp quyền, API nguy hiểm; đọc tĩnh APK).</td></tr><tr><td>Người dùng</td><td>Chủ ví cá nhân, đặc biệt người lớn tuổi; đội vận hành, bảo mật ví.</td></tr><tr><td>AI là cốt lõi</td><td>Quyết định mở ví và lời giải thích đến trực tiếp từ mô hình RandomForest (ONNX) và SHAP.</td></tr><tr><td>Dùng được trực tuyến</td><td>{live}: ban giám khảo tự dùng thử, không cần tài khoản, không phụ thuộc máy của đội.</td></tr><tr><td>Human Centered</td><td>Tiếng Việt, lý do cụ thể, checklist tự xử lý; con người giữ quyền quyết định.</td></tr></table></div>{foot(9)}</section>""",
        f"""<section class="slide dark"><div class="kicker">09 · Lộ trình</div><div class="row" style="align-items:start;margin-top:10px"><div><h2>Từ demo đến lớp bảo vệ trong ví thật</h2><div class="flow"><div style="background:#0f3a48;border-color:#1d5a5e;color:#c9dfe1"><b style="color:#fff">1. Dữ liệu thật</b>Thu thập APK có nguồn và nhãn rõ</div><div style="background:#0f3a48;border-color:#1d5a5e;color:#c9dfe1"><b style="color:#fff">2. Kiểm định</b>Huấn luyện static_v2, đo false positive độc lập</div><div style="background:#0f3a48;border-color:#1d5a5e;color:#c9dfe1"><b style="color:#fff">3. Thí điểm</b>Tích hợp gate trong ứng dụng ví, có giám sát</div></div><p>Giới hạn hiện tại: mô hình đang chạy học trên dữ liệu tổng hợp; quyết định mở ví chỉ có hiệu lực trong ví mô phỏng; chưa kết nối MoMo hay ngân hàng.</p></div><div><h1 style="font-size:40px;margin-top:6px">An toàn bắt đầu từ một bước kiểm tra dễ hiểu.</h1><p style="margin-top:18px">Dùng thử</p><a class="link" href="{LIVE_URL}">{live}</a><p style="margin-top:14px">Mã nguồn: github.com/MissioDuong/Momo-project</p></div></div>{foot(10, dark=True)}</section>""",
    ]
    return styles + "<body>" + "".join(slides) + "</body></html>"


def main(product_only: bool = False) -> None:
    RELEASE.mkdir(parents=True, exist_ok=True)
    product_path = DOCS / "product_guide.html"
    deck_path = DOCS / "pitch_deck.html"
    product_path.write_text(product_html(), encoding="utf-8", newline="\n")
    if not product_only:
        deck_path.write_text(deck_html(), encoding="utf-8", newline="\n")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(CHROME) if CHROME.exists() else None,
        )
        page = browser.new_page(
            viewport={"width": 1280, "height": 960}, device_scale_factor=1
        )
        page.goto(product_path.as_uri(), wait_until="load")
        page.pdf(
            path=str(RELEASE / "product_guide.pdf"),
            print_background=True,
            prefer_css_page_size=True,
        )
        if not product_only:
            page.goto(deck_path.as_uri(), wait_until="load")
            page.pdf(
                path=str(RELEASE / "pitch_deck.pdf"),
                print_background=True,
                prefer_css_page_size=True,
            )
        browser.close()
    outputs = ["product_guide.pdf"]
    if not product_only:
        outputs.append("pitch_deck.pdf")
    for path in (RELEASE / name for name in outputs):
        data = path.read_bytes()
        pages = len(re.findall(rb"/Type\s*/Page(?!s)", data))
        print(f"{path.name}: {path.stat().st_size} bytes, {pages} pages")


if __name__ == "__main__":
    if "--capture" in sys.argv:
        capture_screenshots(
            sys.argv[sys.argv.index("--capture") + 1]
            if len(sys.argv) > sys.argv.index("--capture") + 1
            and sys.argv[sys.argv.index("--capture") + 1].startswith("http")
            else LIVE_URL
        )
    main(product_only="--product-only" in sys.argv)
