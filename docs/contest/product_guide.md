# Tờ hướng dẫn sản phẩm

## Pre-Flight AI Guard - Kiểm tra trước khi mở ví

Nguyên mẫu minh họa một bước kiểm tra bảo mật trước khi ứng dụng ví điện tử mở. Thiết kế hướng tới việc giúp người dùng nhận biết ứng dụng giả mạo công cụ AI có thể xin quyền Trợ năng, SMS hoặc hiển thị đè.

### Hai chế độ, hai mức bằng chứng

**Mô phỏng AI:** ba tình huống dựng sẵn đi qua `synthetic_v1`; hiển thị điểm mô phỏng, mức cảnh báo, giải thích SHAP và hành động ALLOW / VERIFY / BLOCK. Mô hình được đánh giá trên dữ liệu tổng hợp. Hành động chỉ khóa hoặc mở ví mô phỏng trong trình duyệt.

**Kiểm tra APK tĩnh:** `static_v2` đọc manifest, metadata và tham chiếu trong DEX; từng trường mang trạng thái PRESENT, ABSENT hoặc UNKNOWN. Cảnh báo quy tắc được ghi nhãn riêng, không phải SHAP. Chế độ này chưa có classifier nên không đưa ra xác suất hay verdict malware. Kết quả thiếu dữ liệu là INDETERMINATE.

### Cách thử

1. Chọn **Mô phỏng AI**, thử cả ứng dụng ảnh hợp lệ và hai mẫu đáng ngờ; đọc các giải thích SHAP rồi mở mục hướng xử lý.
2. Chọn **Kiểm tra APK thật**, tải APK mẫu hợp lệ để xem bằng chứng tĩnh.
3. Tải mẫu thiếu dữ liệu hoặc một APK khác; xác nhận giao diện hiện UNKNOWN / INDETERMINATE khi không đủ bằng chứng.

### Ranh giới demo

Không đăng nhập ngân hàng, không gửi OTP, không cài hoặc chạy APK, không đọc ứng dụng khác trên thiết bị, không thay thế xác thực Android và không chặn giao dịch thật. Không tải APK nhạy cảm lên dịch vụ công cộng.

**Trạng thái nghiên cứu:** chưa có tập APK thực có nhãn Banking/SMS đủ tin cậy để huấn luyện và kiểm định classifier `static_v2`. Không được diễn giải demo thành sản phẩm phát hiện malware ngoài thực tế.
