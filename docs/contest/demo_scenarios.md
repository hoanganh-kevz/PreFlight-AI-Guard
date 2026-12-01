# Kịch bản kiểm thử demo

| Mã | Chế độ | Thao tác | Kết quả mong đợi |
|---|---|---|---|
| D1 | Mô phỏng AI | Chọn AI chỉnh ảnh hợp lệ | Điểm và SHAP do synthetic_v1 sinh; cho mở ví mô phỏng theo policy |
| D2 | Mô phỏng AI | Chọn AI Voice Pro giả mạo | Cảnh báo/khóa mô phỏng; SHAP nêu tín hiệu đầu vào |
| D3 | Mô phỏng AI | Chọn AI Banking · Trojan giả ngân hàng | Cảnh báo/khóa mô phỏng; Trợ năng/lớp phủ, không dùng SMS; không gọi hệ điều hành hay ví thật |
| D4 | APK tĩnh | Tải `controlled_benign.apk` | 32 trạng thái tĩnh từ fixture vô hại; không có classifier |
| D5 | APK tĩnh | Tải `controlled_accessibility.apk` | Khai báo Trợ năng ở PRESENT, cảnh báo RULE_BASED; không suy ra ác ý |
| D6 | APK tĩnh | Tải `controlled_missing_config.apk` | Thiếu cấu hình tạo UNKNOWN và INDETERMINATE |
| D7 | APK tĩnh | Tải `controlled_resource_variants.apk` | Biến thể resource không chắc chắn giữ UNKNOWN |
| D8 | APK tĩnh | Tải tệp hỏng/không có manifest | ANALYSIS_INCOMPLETE; không hiện SAFE |
| D9 | APK tĩnh | Chọn tệp >25 MiB hoặc `.txt` | API từ chối 413/422; giao diện nêu lỗi |
| D10 | Cả hai | Xem `/api/health` | synthetic_v1 active; real_v2 research-only; static_v2 không model |

Fixture APK trong `data/fixtures/static_v2` do dự án tự biên dịch, vô hại; xem provenance.json. Không tải hay chạy mẫu malware trong demo. Không dùng nội dung người dùng ngoài mẫu có quyền chia sẻ.
