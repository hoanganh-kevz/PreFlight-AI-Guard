"""Tạo hai PDF dự thi bằng Chromium, không gọi dịch vụ font bên ngoài."""

# HTML/CSS nằm trong template string; E501 của Python không áp dụng cho nội dung này.
# ruff: noqa: E501

from __future__ import annotations

import base64
import os
import re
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


PRODUCT_HTML = """<!doctype html><html lang="vi"><meta charset="utf-8"><title>Hướng dẫn Pre-Flight AI Guard</title>
<style>
@page{size:A4 portrait;margin:0}*{box-sizing:border-box}body{margin:0;background:#fff7fb;color:#261923;font:14px/1.45 'Segoe UI',Arial,sans-serif}
.page{width:8.267in;height:11.69in;padding:.52in .58in;overflow:hidden;position:relative;background:linear-gradient(145deg,#fff7fb,#fff)}
.top{display:flex;align-items:center;gap:12px;color:#a50064;font-weight:800;font-size:13px;letter-spacing:.1em;text-transform:uppercase}
.logo{width:40px;height:40px;border-radius:13px;background:#a50064;color:white;display:grid;place-items:center;font-size:21px}
h1{font-size:30px;line-height:1.12;margin:20px 0 7px;color:#681044;letter-spacing:-.7px}
.sub{font-size:15px;color:#645766;margin:0 0 20px}
.hero{padding:17px 20px;border-radius:18px;background:#681044;color:white;margin-bottom:18px}
.hero strong{font-size:18px}.hero p{margin:6px 0 0;color:#f9deed}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.card{border:1px solid #ead6e3;border-radius:15px;background:white;padding:15px 16px;break-inside:avoid}
.card h2{font-size:16px;color:#681044;margin:0 0 7px}.card p{margin:0;color:#554b56}
.wide{grid-column:1/-1}.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:9px}
.step{border-radius:12px;background:#fff7fb;padding:11px;color:#453a45}.num{color:#a50064;font-weight:800;font-size:19px;display:block;margin-bottom:3px}
.pill{display:inline-block;background:#f8e7f0;color:#8c0058;border-radius:20px;padding:4px 9px;font-size:12px;font-weight:700;margin:3px 4px 2px 0}
.warning{border-color:#edc470;background:#fff8e7}.warning h2{color:#a85f00}.fine{font-size:11px;color:#706672;margin-top:12px;border-top:1px solid #eadfe7;padding-top:9px}
.foot{position:absolute;bottom:.28in;left:.58in;right:.58in;display:flex;justify-content:space-between;color:#847985;font-size:10px}
</style><main class="page">
<div class="top"><span class="logo">✚</span><span>Pre-Flight AI Guard<br><small style="letter-spacing:0;text-transform:none;color:#746b75;font-weight:500">Kiểm tra trước khi mở ví</small></span></div>
<h1>Mở ví an tâm hơn,<br>hiểu rõ bằng chứng trước</h1>
<p class="sub">Prototype fintech security giúp người dùng nhận biết tín hiệu đáng chú ý từ ứng dụng Android trước khi tiếp tục.</p>
<section class="hero"><strong>Hai chế độ. Một ranh giới rõ ràng.</strong><p>AI mô phỏng tạo điểm và SHAP trên dữ liệu tổng hợp. APK tĩnh chỉ hiện bằng chứng, không giả vờ có classifier.</p></section>
<div class="grid">
<section class="card"><h2>01 · Mô phỏng AI</h2><p>Dùng synthetic_v1 (35 đặc trưng) cho ba kịch bản dựng sẵn. Xem mức rủi ro, giải thích SHAP và hành động ALLOW / VERIFY / BLOCK.</p><span class="pill">SHAP</span><span class="pill">ONNX</span><span class="pill">Chỉ trong simulator</span></section>
<section class="card"><h2>02 · Kiểm tra APK tĩnh</h2><p>Androguard đọc metadata, quyền, dịch vụ Trợ năng và tham chiếu API. Mỗi trường là PRESENT, ABSENT hoặc UNKNOWN.</p><span class="pill">static_v2 · 32 trường</span><span class="pill">Không có xác suất malware</span></section>
<section class="card wide"><h2>Chạy thử trong 3 bước</h2><div class="steps"><div class="step"><span class="num">1</span>Chọn chế độ và kịch bản hoặc APK được phép chia sẻ.</div><div class="step"><span class="num">2</span>Đọc điểm mô phỏng hoặc kiểm tra từng bằng chứng, nguồn và trạng thái.</div><div class="step"><span class="num">3</span>Mở hướng xử lý. Khi thiếu dữ liệu, giữ INDETERMINATE.</div></div></section>
<section class="card warning wide"><h2>Giới hạn cần nhớ</h2><p>Benchmark synthetic_v1 chỉ dùng dữ liệu tổng hợp. real_v2 dùng trace động và không tương thích APK tĩnh. Chưa có tập APK thật có nhãn Banking/SMS đủ tin cậy để huấn luyện static_v2. Prototype không kết nối MoMo/ngân hàng, không gửi OTP, không cài/chạy APK và không chặn giao dịch thật.</p></section>
<section class="card wide"><h2>Khởi động cục bộ</h2><p>Windows: chạy <b>powershell -ExecutionPolicy Bypass -File .\\run_demo.ps1</b>, rồi mở <b>http://127.0.0.1:8000</b>. Swagger API: <b>/docs</b>. Dừng máy chủ bằng Ctrl+C.</p><p style="margin-top:6px">Mobile cùng Wi-Fi: bind `0.0.0.0`, mở IPv4 LAN của máy trên điện thoại; chỉ dùng mạng riêng.</p></section>
<p class="fine wide">Chỉ dùng APK fixture vô hại hoặc ứng dụng có quyền kiểm tra. Kết quả tĩnh là tín hiệu tham khảo; quyền khai báo không đồng nghĩa quyền đã bật hay API đã thực thi. Khi có nghi ngờ, dừng thao tác tài chính và xác minh nhà phát hành qua kênh chính thức.</p>
</div><div class="foot"><span>Nguyên mẫu nghiên cứu · Bản demo nội bộ</span><span>Pre-Flight AI Guard</span></div></main></html>"""


def deck_html() -> str:
    launch = image_data("launch-1440.png")
    shap = image_data("simulation-result.png")
    static = image_data("static-complete-summary.png")
    styles = """<!doctype html><html lang="vi"><meta charset="utf-8"><title>Pre-Flight AI Guard · Pitch deck</title><style>
@page{size:13.333in 7.5in;margin:0}*{box-sizing:border-box}html,body{margin:0;background:#fff7fb;color:#261923;font:18px/1.42 'Segoe UI',Arial,sans-serif}
.slide{width:13.333in;height:7.5in;padding:.48in .68in .42in;position:relative;overflow:hidden;page-break-after:always;background:radial-gradient(ellipse at 92% 5%,#f9e0ee 0,transparent 38%),linear-gradient(135deg,#fff7fb,#fff)}
.brand{font-weight:800;color:#a50064;font-size:15px;letter-spacing:.13em;text-transform:uppercase}.brand:before{content:'✚';background:#a50064;color:white;padding:7px 10px;border-radius:10px;margin-right:9px}
h1{font-size:40px;line-height:1.08;letter-spacing:-1.3px;color:#681044;margin:26px 0 12px}h2{font-size:32px;line-height:1.12;color:#681044;margin:20px 0 10px}p{margin:0 0 12px;color:#554b56}.lead{font-size:22px;max-width:930px}.footer{position:absolute;bottom:.2in;left:.68in;right:.68in;border-top:1px solid #eadfe7;padding-top:8px;color:#857987;font-size:11px;display:flex;justify-content:space-between}.tag{display:inline-block;background:#f8e7f0;color:#8c0058;border-radius:20px;padding:7px 13px;font-size:14px;font-weight:700;margin:5px 6px 0 0}.row{display:grid;grid-template-columns:1fr 1fr;gap:22px;align-items:center;margin-top:24px}.row3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:24px}.card{background:white;border:1px solid #ead6e3;border-radius:17px;padding:18px 20px;box-shadow:0 10px 30px #6810440a}.card h3{color:#681044;margin:0 0 7px;font-size:20px}.card p{font-size:15px}.shot{width:100%;height:4.55in;object-fit:contain;object-position:top center;border:1px solid #ead6e3;border-radius:14px;background:#fff}.mini{font-size:13px;color:#776d79}.metric{font-size:35px;font-weight:800;color:#a50064;line-height:1}.metric-label{font-size:13px;color:#746b75;margin-top:8px}.flow{display:flex;align-items:center;gap:12px;margin:24px 0}.flow span{background:#fff;border:1px solid #ead6e3;border-radius:14px;padding:16px;font-weight:700;color:#681044;flex:1;text-align:center}.flow b{color:#a50064}.alert{background:#fff5de;border-color:#edc470}.dark{background:#681044;color:#fff;border:0}.dark h3,.dark p{color:white}.end{font-size:43px;color:#681044;margin-top:65px;max-width:850px}
</style>"""
    slides = [
        f"""<section class="slide"><div class="brand">Pre-Flight AI Guard</div><div class="row"><div><h1>Kiểm tra ứng dụng<br>trước khi mở ví</h1><p class="lead">Một lớp giải thích bằng tiếng Việt, giúp người dùng nhìn thấy tín hiệu bảo mật và biết bước xác minh tiếp theo.</p><span class="tag">Fintech Security Prototype</span><span class="tag">Demo nội bộ</span></div><img class="shot" src="{launch}" alt="Giao diện mô phỏng"></div><div class="footer"><span>Nguyên mẫu nghiên cứu · Không kết nối ví thật</span><span>01 / 08</span></div></section>""",
        """<section class="slide"><div class="brand">01 · Vấn đề</div><h2>Quyền nhạy cảm khó đọc<br>khi người dùng đang vội</h2><p class="lead">Ứng dụng giả mạo có thể dùng tên công cụ AI để tạo cảm giác tin cậy, trong khi người dùng khó hiểu quyền Trợ năng, SMS hoặc hiển thị đè.</p><div class="flow"><span>Ứng dụng lạ</span><b>→</b><span>Yêu cầu quyền mạnh</span><b>→</b><span>Nguy cơ trước khi mở ví</span></div><div class="row3"><article class="card"><h3>Người lớn tuổi</h3><p>Thông báo kỹ thuật khó diễn giải nhanh.</p></article><article class="card"><h3>Gia đình</h3><p>Cần hướng dẫn dễ hiểu để kiểm tra trước thao tác tiền bạc.</p></article><article class="card"><h3>Prototype</h3><p>Biến tín hiệu thành cảnh báo có nguồn và bước xử lý.</p></article></div><div class="footer"><span>Không khẳng định mọi quyền nhạy cảm là độc hại</span><span>02 / 08</span></div></section>""",
        f"""<section class="slide"><div class="brand">02 · Trải nghiệm</div><h2>Pre-flight trước khi mở ví</h2><p class="lead">Người thử chọn một kịch bản hoặc APK được phép chia sẻ, đọc kết quả và chọn hướng xử lý.</p><div class="flow"><span>Chuẩn bị</span><b>→</b><span>Kiểm tra</span><b>→</b><span>Kết quả & giải thích</span><b>→</b><span>Hướng xử lý</span></div><img class="shot" style="height:3.85in;object-position:top center" src="{launch}" alt="Màn hình mở ví demo"><div class="footer"><span>Giao diện responsive đã kiểm tra bằng Playwright ở 320 px trở lên</span><span>03 / 08</span></div></section>""",
        """<section class="slide"><div class="brand">03 · Hai chế độ</div><h2>Bằng chứng phù hợp với từng nguồn dữ liệu</h2><div class="row"><article class="card"><span class="tag">A · Mô phỏng AI</span><h3>synthetic_v1 · 35 trường</h3><p>RandomForest ONNX + SHAP trên kịch bản tổng hợp; hành động ALLOW / VERIFY / BLOCK chỉ diễn ra trong simulator.</p><p class="mini">Đã có benchmark synthetic; không suy rộng thành hiệu quả malware ngoài đời.</p></article><article class="card"><span class="tag">B · Kiểm tra APK</span><h3>static_v2 · 32 bằng chứng</h3><p>Androguard đọc tĩnh manifest, metadata, service và tham chiếu API; hiển thị PRESENT / ABSENT / UNKNOWN.</p><p class="mini">Không có classifier hay điểm xác suất; thiếu dữ liệu là INDETERMINATE.</p></article></div><div class="footer"><span>Schema không bị trộn: 35, 32 và 470 chiều có vai trò khác nhau</span><span>04 / 08</span></div></section>""",
        f"""<section class="slide"><div class="brand">04 · Giải thích</div><div class="row"><div><h2>Không chỉ cho điểm</h2><p class="lead">Trong chế độ mô phỏng, biểu đồ SHAP cho thấy trường nào làm điểm tăng/giảm.</p><div class="card"><h3>Tách rõ ba loại thông tin</h3><p>SHAP = đóng góp vào model; static evidence = dữ liệu Androguard quan sát; RULE_BASED = cảnh báo quy tắc, không phải SHAP.</p></div></div><img class="shot" src="{shap}" alt="Kết quả mô phỏng và giải thích"></div><div class="footer"><span>Ngôn ngữ giải thích và hành động chỉ có hiệu lực trong mô phỏng</span><span>05 / 08</span></div></section>""",
        """<section class="slide"><div class="brand">05 · Kết quả nghiên cứu</div><h2>Giữ model nghiên cứu tách khỏi sản phẩm demo</h2><div class="row3"><article class="card"><h3>synthetic_v1</h3><div class="metric">0.044 ms</div><div class="metric-label">ONNX inference trung bình</div><p class="mini">Wallet-hold F1=1.000 · critical-block F1=0.984 · 106.8 KiB. Chỉ synthetic data.</p></article><article class="card"><h3>real_v2 · LightGBM</h3><div class="metric">98.25%</div><div class="metric-label">Recall trên internal test 600 mẫu</div><p class="mini">FPR 9.5% (19/200 benign) · research-only · 470 trace động</p></article><article class="card alert"><h3>static_v2</h3><div class="metric">NO-GO</div><div class="metric-label">Chưa đủ APK thực có nhãn Banking/SMS để train/test độc lập</div><p class="mini">Không đưa ra xác suất malware.</p></article></div><div class="row"><div class="card"><h3>real_v2 internal test</h3><p>Ma trận nhầm lẫn: TN 181 · FP 19 · FN 7 · TP 393.</p><p class="mini">Ngưỡng được chọn từ OOF; không retune theo test.</p></div><div class="card"><h3>Latency</h3><p>ONNX inference khác tổng thời gian API. APK tĩnh còn khởi chạy tiến trình parser; phải báo riêng theo benchmark local.</p></div></div><div class="footer"><span>Kết quả thật được trích từ các báo cáo trong repository</span><span>06 / 08</span></div></section>""",
        f"""<section class="slide"><div class="brand">06 · Kiểm tra tĩnh</div><div class="row"><div><h2>Thiếu bằng chứng thì không kết luận an toàn</h2><p class="lead">Một APK fixture Trợ năng vô hại cho thấy nguồn khai báo. Nếu thiếu cấu hình, UI giữ UNKNOWN và INDETERMINATE.</p><div class="card alert"><h3>Không gán số 0 thay dữ liệu thiếu</h3><p>Ứng dụng hỗ trợ hợp lệ cũng có thể khai báo Trợ năng. Cảnh báo nhắc người dùng xác minh mục đích và nhà phát hành.</p></div></div><img class="shot" src="{static}" alt="Tóm tắt bằng chứng APK tĩnh"></div><div class="footer"><span>APK chỉ được đọc, không cài hoặc thực thi</span><span>07 / 08</span></div></section>""",
        """<section class="slide"><div class="brand">07 · Lộ trình</div><h2>Prototype trung thực, sẵn sàng cho bước kiểm định</h2><div class="row"><div><div class="flow"><span>Thu thập APK có nguồn/nhãn rõ</span><b>→</b><span>Kiểm định độc lập</span><b>→</b><span>Pilot cùng ngân hàng</span></div><p>Để tích hợp thật cần corpus phù hợp, thẩm định false positive, threat modeling, privacy review và thiết kế cùng ngân hàng. Những việc đó chưa nằm trong demo.</p><div class="card dark"><h3>Trạng thái hiện tại</h3><p>API + giao diện local; synthetic_v1 chạy mô phỏng; static_v2 hiển thị evidence; real_v2 giữ research-only.</p></div></div><div><h2 class="end">An toàn bắt đầu từ một bước xác minh dễ hiểu.</h2><p class="lead">Pre-Flight AI Guard · Demo nội bộ</p></div></div><div class="footer"><span>Không publish hoặc tích hợp ngân hàng trong Phase 12</span><span>08 / 08</span></div></section>""",
    ]
    return styles + "<body>" + "".join(slides) + "</body></html>"


def main() -> None:
    RELEASE.mkdir(parents=True, exist_ok=True)
    product_path = DOCS / "product_guide.html"
    deck_path = DOCS / "pitch_deck.html"
    product_path.write_text(PRODUCT_HTML, encoding="utf-8", newline="\n")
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
        page.goto(deck_path.as_uri(), wait_until="load")
        page.pdf(
            path=str(RELEASE / "pitch_deck.pdf"),
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()
    for path in (RELEASE / "product_guide.pdf", RELEASE / "pitch_deck.pdf"):
        data = path.read_bytes()
        pages = len(re.findall(rb"/Type\s*/Page(?!s)", data))
        print(f"{path.name}: {path.stat().st_size} bytes, {pages} pages")


if __name__ == "__main__":
    main()
