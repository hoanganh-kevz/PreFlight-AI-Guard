# Dàn ý pitching 10 trang

Slide `release/pitch_deck.pdf` được tạo bằng `scripts/create_contest_pdfs.py --capture` (chụp giao diện từ bản trực tuyến https://zuongziy-scamguard.hf.space rồi dựng PDF). Theo đề, slide dùng cho vòng chung kết và không được sửa sau khi nộp.

1. **Bìa:** ScamGuard AI - Kiểm tra AI trước khi mở ví; chủ đề Chống lừa đảo, An ninh mạng; link dùng thử.
2. **Vấn đề:** trojan ngân hàng đội lốt ứng dụng AI, xin quyền Trợ năng để chiếm phiên thanh toán; người lớn tuổi khó nhận ra.
3. **Giải pháp:** bước Pre-Flight ngay trước khi ví mở; ALLOW / VERIFY / BLOCK; Human Centered · AI Powered; người dùng mục tiêu.
4. **Trải nghiệm:** ảnh màn hình quét AI Voice Pro (BLOCK, ví khóa) và so sánh với mẫu hợp lệ (ALLOW).
5. **AI nằm ở đâu:** luồng 5 bước; RandomForest ONNX chấm điểm, SHAP giải thích; AI là lõi quyết định.
6. **Giải thích được:** biểu đồ SHAP; tách SHAP, bằng chứng tĩnh và cảnh báo RULE_BASED.
7. **Kiểm tra APK thật:** đọc tĩnh 32 trường, không chạy APK; chưa có classifier vì thiếu dữ liệu có nhãn.
8. **Bằng chứng kỹ thuật:** suy luận khoảng 0,2 ms; F1 0,984 trên dữ liệu tổng hợp; recall 98,25% của mô hình nghiên cứu real_v2; kiểm thử tự động; chạy trực tuyến.
9. **Bám sát đề bài:** bảng đối chiếu chủ đề, người dùng, AI cốt lõi, dùng được trực tuyến, Human Centered.
10. **Lộ trình và lời kết:** dữ liệu thật, kiểm định, thí điểm; giới hạn hiện tại; link dùng thử và mã nguồn.

Khi trình bày, không mô tả sản phẩm là đã tích hợp vào MoMo hoặc đã xác nhận phát hiện malware ngoài đời; nói rõ mô hình đang chạy học trên dữ liệu tổng hợp.
