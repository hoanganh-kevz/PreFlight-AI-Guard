# Tóm tắt đánh giá mô hình

## Model đang hoạt động: synthetic_v1

API nạp `RandomForest` ONNX, 35 trường. Báo cáo tổng hợp lưu tại `models/synthetic_v1/benchmark_report.json`.

- Tập giữ lại tổng hợp: 1.000 mẫu (350 dương, 650 âm).
- `wallet_hold`: TP 350, TN 650, FP 0, FN 0; F1 1.000, ROC-AUC 1.000.
- `critical_block`: TP 339, TN 650, FP 0, FN 11; F1 0.984, ROC-AUC 1.000.
- Kích thước ONNX khoảng 106.8 KiB; latency ONNX inference trung bình trong benchmark là 0.044 ms (p95 0.070 ms).
- Sai khác xác suất tối đa native/ONNX được ghi nhận khoảng `7.12e-7`.

Các con số này chỉ đo hiệu quả trên dữ liệu tổng hợp được tạo theo quy tắc. Chúng không chứng minh hiệu quả trên ứng dụng Android ngoài đời. Latency model không phải tổng thời gian quét APK hay gọi API.

## real_v2: giữ nghiên cứu, không kích hoạt

`LightGBM`, 470 thuộc tính trace động, lựa chọn bằng repeated stratified 3-fold CV với hai seed. Dữ liệu đầu vào là CICMalDroid; protocol và hash được lưu trong `models/real_v2/benchmark_report.json`.

- Kết quả OOF từ 18 cấu hình, Stratified 3-fold lặp với seed 42 và 2026 (108 lần fit): precision 0.975, recall 0.979, F1 0.977, ROC-AUC 0.996, PR-AUC 0.998, FNR 0.0216, FPR 0.0500.
- Tập internal test 600 mẫu: 200 benign, 400 malware. Ma trận nhầm lẫn `[[181, 19], [7, 393]]`: FPR 9.5%, recall 98.25%, F1 0.968, ROC-AUC 0.993, PR-AUC 0.997.
- Mỗi mô hình được đánh giá một lần trên test; ngưỡng lấy từ OOF và không được điều chỉnh theo test.
- Latency ONNX LightGBM trong benchmark: trung bình 0.058 ms, p95 0.095 ms; artifact 446 KiB; sai số parity tối đa `2.07e-7`.
- Zenodo external set không được chấm vì schema không tương thích trace động 470 chiều.

Test có 19 false positive trong 200 mẫu benign. Tỷ lệ 9.5% cao hơn mục tiêu FPR OOF 5%; không chọn lại ngưỡng bằng test. Đây là mô hình nghiên cứu và không tương thích luồng APK tĩnh.

## static_v2: extractor, chưa phải model

`static_v2_32_v1` xuất 32 bằng chứng với `PRESENT / ABSENT / UNKNOWN`. Phase 11 ghi nhận 0 APK Banking/SMS có nhãn ground truth được xác minh và 0 corpus độc lập để train/test classifier. Vì vậy Phase 12 giữ trạng thái NO-GO: không có xác suất malware, không có SHAP, không tuyên bố phát hiện.

## Phân biệt giải thích

- **SHAP**: đóng góp của trường đầu vào vào điểm của synthetic_v1 trong chế độ mô phỏng.
- **Bằng chứng trích xuất**: giá trị manifest/DEX và nguồn dữ liệu static_v2.
- **Cảnh báo quy tắc**: thông điệp hướng dẫn dựa trên khai báo nhạy cảm; không phải giải thích SHAP, cũng không phải ground truth.
