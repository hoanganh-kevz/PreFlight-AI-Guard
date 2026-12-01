# Biên bản chất lượng Phase 12

## Phạm vi và quyết định

Đóng gói prototype demo nội bộ; không publish. Không train/tune model, tải thêm APK malware, cài hoặc chạy APK. Giữ nguyên bộ model synthetic_v1, model real_v2 nghiên cứu, bộ trích xuất static_v2 và báo cáo benchmark. Artifact research-only được giữ trong workspace nhưng không đưa vào ZIP phát hành.

## Chức năng

- Mô phỏng AI gọi inference `synthetic_v1` và SHAP; điểm/ALLOW/VERIFY/BLOCK chỉ dùng trong simulator.
- Kiểm tra APK gọi `/api/static/inspect`; metadata và bằng chứng 32 trường được hiển thị tách khỏi classifier.
- Trạng thái PRESENT / ABSENT / UNKNOWN; thiếu bằng chứng hiển thị ANALYSIS_INCOMPLETE / INDETERMINATE.
- API hiện có vẫn hoạt động theo route riêng. Active model từ Health API là `synthetic_v1`.

## Kiểm thử đã chạy

- `.venv\Scripts\ruff.exe check src scripts tests`: tất cả kiểm tra lint đạt.
- `.venv\Scripts\python.exe -m pytest tests -q`: **120 passed**, 1 cảnh báo deprecation từ Starlette/httpx; lần chạy cuối sau cleanup mất 41.21 giây.
- Văn bản trong mã nguồn, README, tài liệu, notebook và báo cáo Markdown đã dùng dấu `-` ASCII. Thay đổi được ghi hash trong `reports/contest_release/text_dash_normalization.json`.
- Bung gói ZIP cuối vào thư mục tạm và chạy `tests/test_contest_release.py`: **14 passed**; thư mục tạm được dọn sau kiểm tra.
- Playwright desktop 1440×1000, mobile 390×844 và 320×740: API health, ba kịch bản simulation, SHAP, hành động mở/khóa mô phỏng, remediation, APK hoàn chỉnh/thiếu dữ liệu/tệp hỏng, lỗi phần mở rộng, lọc UNKNOWN, XSS và tràn ngang. Báo cáo lưu tại `reports/contest_release/browser_validation.json`.
- Bản ghi browser cho thấy mạng ngoài bị chặn, không lỗi JavaScript, không tràn ngang ở cả ba viewport; giao diện APK và mô phỏng vẫn tách biệt, kiểm tra XSS đạt.
- API mô phỏng đo local 7 lần: round-trip trung vị 69.0 ms, p95 99.2 ms; ONNX field inference trung vị 0.273 ms, p95 0.640 ms. API static APK fixture hoàn chỉnh đo 3 lần: trung vị 2,669 ms (gồm tiến trình parser). Tệp thiếu cấu hình trả INDETERMINATE. Xem số liệu đầy đủ và phương pháp tại `reports/contest_release/latency_report.json`.
- Video MP4 có caption tiếng Việt, không có audio track, dài 1 phút 18.64 giây, 1280×720 H.264; đã giải mã kiểm tra, vẫn dưới giới hạn 3 phút/100 MB.

## Hạn chế

- Bộ model synthetic_v1 được đánh giá trên dữ liệu tổng hợp, không thể khái quát thành tỷ lệ phát hiện ngoài đời.
- real_v2 không phù hợp schema APK tĩnh.
- static_v2 chưa có classifier do NO-GO dữ liệu nhãn APK thật; kết quả là evidence + rule warnings.
- API demo chưa có đăng nhập, lưu trữ, kiểm soát thiết bị hay bảo vệ production; chỉ chạy trên máy/mạng demo riêng.
- ZIP tránh raw APK/corpus và không bao gồm `.venv`. Model CIC research-only không được phân phối do điều kiện tái sử dụng/tái phân phối chưa xác nhận.

## Kích thước phát hành

Thông tin trang số, byte PDF, byte ZIP và byte MP4 được ghi tại `release/release_manifest.json` trong workspace sau khi tạo và xác minh. Source ZIP có chứa PDF và MP4 nhưng không nhúng manifest tự tham chiếu hoặc chính file ZIP bên trong nó. Mỗi file phải nằm trong giới hạn: product guide ≤1 trang/1 MB; pitch deck ≤10 trang/10 MB; source ZIP ≤100 MB; MP4 ≤3 phút/100 MB.
