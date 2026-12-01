# Dàn ý pitching 8 trang

1. **Vấn đề:** người dùng có thể mở ví khi ứng dụng giả mạo đang xin quyền mạnh; người lớn tuổi khó đánh giá các quyền kỹ thuật.
2. **Ý tưởng:** điểm kiểm tra Pre-Flight trước khi mở ví, với cảnh báo bằng tiếng Việt và hướng dẫn tiếp theo.
3. **Trải nghiệm:** minh họa màn hình ví, chọn ứng dụng cần xem, nhận lý do, chuyển sang hướng xử lý.
4. **Demo AI:** synthetic_v1 + SHAP; ba tình huống AI hợp lệ, giả mạo có Trợ năng và lớp phủ ẩn. Điểm/khóa chỉ trong mô phỏng.
5. **Kiểm tra APK:** static_v2 hiển thị nguồn quyền, dịch vụ và tham chiếu API với PRESENT/ABSENT/UNKNOWN; không tạo xác suất malware.
6. **Bằng chứng kỹ thuật:** schema tách biệt; API, ONNX, SHAP, parser tĩnh cách ly, timeout, thông báo thiếu dữ liệu fail-closed.
7. **Trung thực với dữ liệu:** synthetic_v1 chỉ đo trên dữ liệu tổng hợp; real_v2 CIC là hành vi động, không tương thích APK tĩnh; thiếu APK thực có nhãn nên chưa huấn luyện classifier static_v2.
8. **Lộ trình và lời mời:** hợp tác với ngân hàng/nhà phát hành ví để kiểm định APK, tích hợp gate nội bộ và thử nghiệm có giám sát; không cấp quyền chặn giao dịch thật ở prototype.

Khi trình bày, không mô tả prototype là sản phẩm đã sẵn sàng tích hợp vào MoMo hoặc đã xác nhận malware ngoài đời.
