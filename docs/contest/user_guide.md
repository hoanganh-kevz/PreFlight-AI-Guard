# Hướng dẫn người dùng demo

## Mở ứng dụng

Khởi động API trước. Trang đầu có hai lựa chọn: **Mô phỏng AI** và **Kiểm tra APK thật**. Thanh bước giúp theo dõi chuẩn bị, kiểm tra, kết quả và hướng xử lý.

## Mô phỏng AI

Chọn một trong ba thẻ ứng dụng bên trái:

- AI chỉnh ảnh hợp lệ (mẫu benign tổng hợp).
- AI Voice Pro giả mạo (mẫu rủi ro tổng hợp).
- AI Banking giả mạo (mẫu rủi ro tổng hợp dùng Trợ năng và lớp phủ, không dùng SMS).

Kết quả gồm điểm/threat level từ `synthetic_v1`, biểu đồ SHAP, thời gian inference ONNX và tổng thời gian API/trình duyệt. Chỉ **Mở ví mô phỏng** mới được bật nếu chính sách của kịch bản cho phép. Chọn **Xem hướng xử lý** để xem các bước an toàn. Không có giao dịch tài chính thật.

## Kiểm tra APK tĩnh

Chuyển sang **Kiểm tra APK thật**, bấm chọn tệp hoặc kéo thả một tệp `.apk` tối đa 25 MiB. APK chỉ được đọc tĩnh trong tiến trình parser riêng, không cài hay chạy. Kết quả trình bày metadata, 32 trường và nguồn bằng chứng.

- `PRESENT`: quan sát thấy tín hiệu theo định nghĩa trường.
- `ABSENT`: parser có đủ ngữ cảnh để xác nhận không có khai báo/tín hiệu đó.
- `UNKNOWN`: không đọc hoặc không xác định được; không được hiểu thành 0.
- `ANALYSIS_INCOMPLETE / INDETERMINATE`: không đủ bằng chứng để kết luận.

Lọc danh sách bằng nút Có / Không có / Chưa biết. Cảnh báo trong chế độ này là RULE_BASED, không phải SHAP hay phân loại malware.

## Lỗi đầu vào

Tệp rỗng, phần mở rộng sai hoặc quá lớn sẽ bị từ chối. APK hỏng, thiếu manifest, DEX không hỗ trợ, timeout hoặc cấu hình tài nguyên không giải được sẽ cho kết quả chưa xác định. Không dùng tệp APK cá nhân/nhạy cảm trong demo công cộng.
