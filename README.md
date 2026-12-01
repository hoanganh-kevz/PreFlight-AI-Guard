# Pre-Flight AI Guard

**Bản demo bảo vệ người dùng trước khi mở ví điện tử.** Ứng dụng mô phỏng kết quả của mô hình `synthetic_v1` và cung cấp một chế độ đọc tĩnh APK riêng bằng bộ trích xuất `static_v2`. Đây là nguyên mẫu nghiên cứu, không kết nối MoMo/ngân hàng, không kiểm soát điện thoại và không chặn giao dịch thật.

## Chạy nhanh trên Windows

Dùng Python 3.14 và mở PowerShell tại thư mục `preflight-ai-guard`:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_demo.ps1
```

Lần đầu cần Internet để cài các thư viện runtime. Máy chủ kiểm tra checksum artifact; nếu thiếu hoặc sai phiên bản, chương trình dừng và báo lỗi, **không tự huấn luyện lại**. Mở [http://127.0.0.1:8000](http://127.0.0.1:8000). Dừng máy chủ bằng `Ctrl+C`.

Linux/macOS/Git Bash:

```bash
chmod +x run_demo.sh
./run_demo.sh
```

## Hai chế độ

- **Mô phỏng AI:** dùng mô hình ONNX `synthetic_v1` 35 đặc trưng, SHAP và ba kịch bản dựng sẵn. Các hành động ALLOW / VERIFY / BLOCK chỉ tác động đến màn hình ví mô phỏng. Kết quả benchmark của mô hình dựa trên dữ liệu tổng hợp.
- **Kiểm tra APK tĩnh:** route riêng chạy Androguard trong tiến trình con có timeout. Màn hình hiển thị metadata, khai báo quyền/dịch vụ, tham chiếu API và trạng thái `PRESENT / ABSENT / UNKNOWN`. Chế độ này **không có classifier**, không tạo xác suất malware và không kết luận APK an toàn. Thiếu dữ liệu được ghi là `INDETERMINATE`.

Hai schema không được trộn: `static_v2` có 32 trường, `synthetic_v1` có 35 trường, còn `real_v2` dùng 470 đặc trưng hành vi động. `real_v2` được giữ cho nghiên cứu và không hoạt động trong API quét APK.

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
```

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

Thư mục `release/` của workspace chứa các PDF, ZIP và MP4 đã tạo tại chỗ. Source ZIP chứa hai PDF và MP4 nhưng không chứa bản sao lồng của chính nó. Chưa có nội dung nào được xuất bản ra ngoài.
