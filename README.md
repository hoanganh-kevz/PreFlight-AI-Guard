# ScamGuard AI - Pre-Flight Security Lab

**Bản demo bảo vệ người dùng trước khi mở ví điện tử.** Giao diện web 7 trang mô phỏng một điện thoại có ví điện tử: trước khi ví mở, ứng dụng cần kiểm tra được chấm điểm bằng mô hình `synthetic_v1` và giải thích bằng SHAP. Ngoài ra có một chế độ đọc tĩnh APK riêng bằng bộ trích xuất `static_v2`. Đây là nguyên mẫu nghiên cứu, không kết nối MoMo/ngân hàng, không kiểm soát điện thoại và không chặn giao dịch thật.

**Dùng thử trực tuyến (không cần tài khoản): https://zuongziy-scamguard.hf.space**

Giao diện mang thương hiệu **ScamGuard AI**. Tên kỹ thuật của dự án là **Pre-Flight AI Guard**, vẫn dùng trong tên thư mục, tiêu đề API (`/docs`), các PDF và video trong `release/`.

## Chạy nhanh trên Windows

Dùng Python 3.14 và mở PowerShell tại thư mục gốc của dự án (nơi có `run_demo.ps1`):

```powershell
powershell -ExecutionPolicy Bypass -File .\run_demo.ps1
```

Lần đầu cần Internet để cài các thư viện runtime. Máy chủ kiểm tra checksum artifact; nếu thiếu hoặc sai phiên bản, chương trình dừng và báo lỗi, **không tự huấn luyện lại**. Mở [http://127.0.0.1:8000](http://127.0.0.1:8000). Dừng máy chủ bằng `Ctrl+C`.

Khi có Internet, giao diện tải font DM Sans và Manrope từ Google Fonts. Khi offline, trang vẫn chạy đầy đủ với font Arial.

Linux/macOS/Git Bash:

```bash
chmod +x run_demo.sh
./run_demo.sh
```

## Giao diện 7 trang

Chuyển trang bằng menu bên trái; trên điện thoại hoặc cửa sổ hẹp, bấm nút ☰ ở góc trên để mở menu.

| Trang | Nội dung và nút chính |
|---|---|
| Tổng quan | Mô hình đang chạy và số trường bằng chứng APK (lấy từ API), số kịch bản, số lượt quét đã lưu. Nút **Bắt đầu quét thử**, **Xem luồng hoạt động**, **Thử AI Voice Pro**. |
| Quét bảo mật | Điện thoại ví mô phỏng, ba kịch bản, vòng tiến trình chạy theo phản hồi thật của API, kết quả mô hình và SHAP. Nút **Quét lại**, **Làm mới**, **Xem hướng xử lý**, **Xem báo cáo**; mục thu gọn cho JSON tùy chỉnh và scanner APK cũ. |
| Phân tích ứng dụng | Kiểm tra APK tĩnh: metadata, cảnh báo theo quy tắc và 32 trường `PRESENT / ABSENT / UNKNOWN`. |
| Báo cáo & giải thích | Kết quả gần nhất (mô phỏng AI hoặc APK tĩnh), **Xuất báo cáo JSON**, **Sao chép tóm tắt**, bảng đối chiếu mô hình và lịch sử quét. |
| Giới thiệu dự án | Vấn đề và giải pháp, bảng đối chiếu với đề bài MoMo TechDay 2026, sơ đồ AI nằm ở đâu, công nghệ và công cụ AI đã dùng. |
| Hướng dẫn xử lý | Các bước xác minh trước khi tiếp tục và checklist 4 bước. |
| Cài đặt demo | **Tự mở báo cáo sau quét**, **Xóa dữ liệu demo cục bộ**, thông tin mô hình. |

Ví mô phỏng chỉ mở khi kết quả là ALLOW; VERIFY và BLOCK giữ ví khóa. Lịch sử quét và tùy chọn được lưu trong `localStorage` của trình duyệt, không gửi lên máy chủ. Cách dùng từng nút có trong [Hướng dẫn sử dụng](docs/contest/user_guide.md).

## Hai chế độ phân tích

- **Mô phỏng AI** (trang Quét bảo mật): dùng mô hình ONNX `synthetic_v1` 35 đặc trưng, SHAP và ba kịch bản dựng sẵn. Các hành động ALLOW / VERIFY / BLOCK chỉ tác động đến màn hình ví mô phỏng. Kết quả benchmark của mô hình dựa trên dữ liệu tổng hợp.
- **Kiểm tra APK tĩnh** (trang Phân tích ứng dụng): route riêng chạy Androguard trong tiến trình con có timeout. Màn hình hiển thị metadata, khai báo quyền/dịch vụ, tham chiếu API và trạng thái `PRESENT / ABSENT / UNKNOWN`. Chế độ này **không có classifier**, không tạo xác suất malware và không kết luận APK an toàn. Thiếu dữ liệu được ghi là `INDETERMINATE`.

Hai schema không được trộn: `static_v2` có 32 trường, `synthetic_v1` có 35 trường, còn `real_v2` dùng 470 đặc trưng hành vi động. `real_v2` được giữ cho nghiên cứu và không hoạt động trong API quét APK.

## Công nghệ, tài sản có sẵn và công cụ AI

**Công nghệ sử dụng**

- Máy chủ và AI: Python 3.14, FastAPI, Uvicorn, Pydantic, python-multipart, scikit-learn, ONNX Runtime, SHAP, NumPy, pandas, joblib, Androguard, defusedxml.
- Huấn luyện và xuất mô hình: scikit-learn, XGBoost, LightGBM, ONNX, skl2onnx, onnxmltools.
- Giao diện: HTML, CSS và JavaScript thuần, Chart.js.
- Kiểm thử: pytest, httpx, Playwright, Ruff.

**Tài sản có sẵn và thư viện mã nguồn mở**

- Các thư viện Python ở trên, phiên bản ghim trong `requirements-runtime.txt`, `requirements-test.txt` và `requirements-release.txt`.
- Chart.js, đóng gói sẵn tại `frontend/assets/vendor/chart.umd.min.js`.
- Font DM Sans và Manrope, nạp từ Google Fonts.
- Bộ dữ liệu CICMalDroid 2020 (Canadian Institute for Cybersecurity, UNB), chỉ dùng cho mô hình nghiên cứu `real_v2` và không phân phối trong gói này. Xem [nguồn dữ liệu và giấy phép](docs/contest/dataset_provenance.md).
- Logo ScamGuard AI tại `frontend/assets/brand/`.

Dữ liệu huấn luyện `synthetic_v1` do `src/dataset_generator.py` của dự án sinh ra; 4 APK mẫu vô hại trong `data/fixtures/static_v2` do dự án tự biên dịch.

**Công cụ AI đã dùng trong quá trình phát triển**

- Claude Code (Anthropic): ghép giao diện ScamGuard với chức năng có sẵn, viết kiểm thử giao diện và cập nhật tài liệu.
- ChatGPT (OpenAI).
- VieNeu V4 (giọng Thái Duy Bình): đọc lời thuyết minh cho video demo; lời thoại tại `docs/contest/video_narration.json`.

## API

- `GET /` - giao diện demo.
- `GET /api/health` - trạng thái, model đang chạy và thông tin benchmark.
- `POST /api/simulate-scan` - phân tích một trong ba tình huống mô phỏng hoặc cấu hình JSON.
- `POST /api/scan-apk` - scanner tương thích ban đầu, dùng schema 35 chiều.
- `GET /api/static/schema` - schema tĩnh `static_v2_32_v1`.
- `POST /api/static/inspect` - trích xuất bằng chứng tĩnh, không gọi model.
- `GET /docs` - tài liệu OpenAPI.

## Kiểm thử và tài liệu

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe scripts\verify_contest_ui.py --base-url http://127.0.0.1:8000
.\.venv\Scripts\python.exe scripts\verify_scamguard_ui.py --base-url http://127.0.0.1:8000
```

Hai script cuối kiểm thử giao diện trong trình duyệt ở 3 kích thước màn hình (1440, 390 và 320 px), với mạng ngoài bị chặn, nên cần máy chủ đang chạy. Script dùng Google Chrome cài sẵn nếu có; nếu không, chạy `.\.venv\Scripts\python.exe -m playwright install chromium` một lần trước.

- `verify_contest_ui.py` kiểm tra hai chế độ phân tích, ghi ảnh chụp và `browser_validation.json` vào `reports/contest_release/` (ghi đè bản cũ).
- `verify_scamguard_ui.py` kiểm tra 7 trang và các nút. Script không ghi file nào, trừ khi thêm `--screenshots <thư mục>`.

Bộ kiểm thử đầy đủ có thể cần dữ liệu nghiên cứu vốn không được đưa vào ZIP phát hành. Kết quả và giới hạn dữ liệu phải đọc cùng [báo cáo sẵn sàng dữ liệu](reports/static_v2_readiness/data_readiness_report.md).

- [Hướng dẫn sản phẩm](docs/contest/product_guide.md)
- [Kiến trúc](docs/contest/architecture.md)
- [Đánh giá model và giới hạn](docs/contest/model_evaluation.md)
- [Nguồn dữ liệu và giấy phép](docs/contest/dataset_provenance.md)
- [Hướng dẫn triển khai](docs/contest/deployment.md)
- [Hướng dẫn sử dụng](docs/contest/user_guide.md)
- [Kịch bản demo](docs/contest/demo_scenarios.md)
- [Dàn ý pitching](docs/contest/pitch_outline.md)
- [Lời thoại video demo](docs/contest/video_script.md)
- [Danh mục model](docs/contest/model_registry.md)
- [Trạng thái phát hành Phase 12](docs/contest/release_report.md)
- [Kiểm kê và cleanup repository](docs/contest/repository_cleanup_audit.md)

Thư mục `release/` của workspace chứa các PDF, ZIP và MP4 đã tạo tại chỗ. Source ZIP chứa hai PDF và MP4 nhưng không chứa bản sao lồng của chính nó. Các tệp nộp bài đều theo giao diện ScamGuard: `product_guide.pdf` (hướng dẫn 1 trang có link dùng thử), `pitch_deck.pdf` (slide 10 trang) và `preflight_demo.mp4` (video 2 phút 33 giây quay bản trực tuyến, thuyết minh giọng VieNeu).
