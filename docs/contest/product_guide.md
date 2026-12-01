# Tờ hướng dẫn sản phẩm

Bản PDF 1 trang A4 (`release/product_guide.pdf`) được tạo từ nội dung này bằng `scripts/create_contest_pdfs.py --product-only`.

## ScamGuard AI - Kiểm tra AI trước khi mở ví điện tử

**Dùng thử trực tuyến, không cần tài khoản: https://zuongziy-scamguard.hf.space**

Mở bằng Chrome, Edge hoặc Safari trên máy tính hoặc điện thoại. Nếu trang chưa hiện ngay, chờ khoảng 30 giây để máy chủ khởi động rồi tải lại.

ScamGuard AI phát hiện ứng dụng giả mạo "công cụ AI" xin quyền Trợ năng, lớp phủ hoặc SMS để chiếm phiên thanh toán. Mô hình AI chấm điểm rủi ro, giải thích lý do bằng tiếng Việt và quyết định có cho mở ví hay không. Người dùng: chủ ví cá nhân, đặc biệt người lớn tuổi; đội vận hành và bảo mật ví. Chủ đề cuộc thi: Chống lừa đảo, An ninh mạng.

### Dùng thử trong 4 bước

1. **Quét bảo mật** (menu trái) → bấm thẻ **AI Voice Pro**: điểm cao, BLOCK, ví trên điện thoại mô phỏng bị khóa; đọc biểu đồ SHAP và 3 lý do chính.
2. Bấm thẻ **AI chỉnh ảnh**: ALLOW → nút **Mở ví mô phỏng** được bật. Bấm **Xem hướng xử lý** để xem checklist 4 bước.
3. **Phân tích ứng dụng** → chọn tệp `.apk` (tối đa 25 MiB): đọc tĩnh 32 trường PRESENT / ABSENT / UNKNOWN, không cài hay chạy APK. APK mẫu vô hại: thư mục `data/fixtures/static_v2` trên GitHub.
4. **Báo cáo & giải thích**: xem lại kết quả, **Xuất báo cáo JSON**, lịch sử quét. **Giới thiệu dự án**: AI nằm ở đâu và cách đáp ứng đề bài.

### AI nằm ở đâu

1. Tín hiệu: 35 đặc trưng (quyền, API, metadata).
2. **Mô hình AI**: RandomForest chạy ONNX, khoảng 0,2 ms.
3. **Giải thích AI**: SHAP cho từng lý do tăng/giảm rủi ro.
4. Chính sách: dưới 35 ALLOW, từ 35 đến dưới 85 VERIFY, từ 85 BLOCK.

### Liên kết

- Sản phẩm: https://zuongziy-scamguard.hf.space
- Tài liệu API: https://zuongziy-scamguard.hf.space/docs
- Mã nguồn: https://github.com/MissioDuong/Momo-project

### Giới hạn cần biết

Mô hình `synthetic_v1` được huấn luyện và đánh giá trên dữ liệu tổng hợp; điểm không phải tỷ lệ phát hiện ngoài đời. Kiểm tra APK tĩnh chưa có classifier vì chưa có APK Banking/SMS thật được gán nhãn. Sản phẩm không kết nối MoMo/ngân hàng, không đọc ứng dụng trên điện thoại thật và không chặn giao dịch thật; quyết định mở ví chỉ có hiệu lực trong ví mô phỏng. Chỉ tải APK vô hại hoặc được phép kiểm tra.
