# Kịch bản video demo (khoảng 90-120 giây)

**0:00-0:08 - Mở đầu.** “Pre-Flight AI Guard minh họa bước kiểm tra bảo mật trước khi mở ví. Đây là prototype cục bộ.” Hiển thị trang mở ví và hai chế độ.

**0:08-0:23 - Kịch bản lành tính.** Chọn ứng dụng AI chỉnh ảnh. Chỉ vào điểm tổng hợp, nhãn `synthetic_v1`, SHAP và latency ONNX. Mở ví mô phỏng để cho thấy luồng ALLOW chỉ nằm trong trình duyệt.

**0:23-0:43 - Kịch bản đáng ngờ.** Chọn AI Voice Pro giả mạo rồi AI Banking giả mạo. Hiển thị cảnh báo, lý do SHAP và nút khóa mô phỏng. Nhấn hướng xử lý. Nói rõ đây là kịch bản tổng hợp, không phải kết luận từ APK thực.

**0:43-1:15 - APK tĩnh.** Chuyển chế độ, tải fixture Trợ năng vô hại. Chỉ ra bằng chứng khai báo và nhãn RULE_BASED. Tải fixture thiếu cấu hình; chỉ ra UNKNOWN và INDETERMINATE. Nhấn mạnh APK không được cài/chạy và static_v2 chưa có classifier.

**1:15-1:35 - Kiểm chứng.** Hiển thị `/api/health`, rồi trang README nói về ranh giới: synthetic model đang hoạt động, real_v2 giữ nghiên cứu, static_v2 chỉ trích xuất bằng chứng. Kết thúc bằng mục tiêu kiểm định cùng ngân hàng khi có dữ liệu phù hợp.

## Ghi hình

- Mở giao diện ở `http://127.0.0.1:8000` trên Chrome/Edge 1280×720 hoặc 1920×1080.
- Dùng fixtures vô hại trong `data/fixtures/static_v2`; không dùng dữ liệu cá nhân.
- Thu âm lời thoại trực tiếp hoặc đọc kịch bản ở trên. Không để hiện email, token, đường dẫn cá nhân hay tab IDE.
- Giữ tổng video dưới 3 phút; MP4 phát hành được dựng không có audio track, có thể thu âm thuyết minh riêng trước khi nộp.
