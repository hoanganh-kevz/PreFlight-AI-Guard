# Danh mục mô hình và trạng thái sử dụng

| Tên/phiên bản | Artifact chính | Lược đồ đầu vào | Nguồn dữ liệu | Mục đích | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| `synthetic_v1` | `models/synthetic_v1/best_model.onnx` và `best_model.joblib` | 35 đặc trưng tĩnh mô phỏng | 5.000 mẫu do `src/dataset_generator.py` tạo | Demo mô phỏng điểm rủi ro, SHAP và ALLOW/VERIFY/BLOCK trong ví giả lập | Đang dùng bởi API demo |
| `real_v2` | `models/real_v2/best_model.onnx` và `best_model.joblib` | 470 đặc trưng hành vi động | CICMalDroid đã tiền xử lý | Nghiên cứu benchmark dữ liệu thật và đối chiếu kết quả | Chỉ nghiên cứu, không được bật trong APK scanner |
| `static_v2_32_v1` | Không có model | 32 trường bằng chứng trích xuất từ APK | APK fixture vô hại và schema kiểm định | Đọc manifest, DEX, metadata và phát cảnh báo quy tắc | Extractor thử nghiệm; không phân loại malware |

## Chi tiết và giới hạn

- API khởi tạo `GuardEngine` từ `src/paths.py`, trỏ tới `models/synthetic_v1`. Model thắng benchmark tổng hợp là RandomForest. `src/prepare_demo.py` kiểm tra feature order, phiên bản thư viện và SHA-256 trước khi chạy. Không có bước tự huấn luyện khi khởi động.
- `synthetic_v1` chỉ được đánh giá trên dữ liệu do cùng bộ sinh tạo. Điểm và nhãn của demo không chứng minh độ chính xác trên APK thật hoặc thiết bị Android.
- `real_v2` dùng đặc trưng hành vi động 470 chiều, không tương thích vector 32 chiều của APK static_v2 hay lược đồ 35 chiều của synthetic_v1. Giữ báo cáo, model card, các lần chạy CV và model nghiên cứu để truy vết; không dùng cho inference của API demo.
- `static_v2_32_v1` trả bằng chứng `PRESENT`, `ABSENT`, `UNKNOWN` và cảnh báo quy tắc. Lỗi phân tích không được biến thành `ABSENT`; chế độ này không trả xác suất, SHAP hay kết luận an toàn.
- Các model con `LogisticRegression`, `RandomForest`, `XGBoost`, `LightGBM` dưới `models/synthetic_v1/` là kết quả so sánh. Chỉ `best_model.*` là artifact được nạp cho demo. Các artifact ở `models/real_v2/runs/` là lịch sử thí nghiệm, không thay model đang chạy.
- Một số file ở `models/` cấp cao nhất trùng SHA-256 với `models/synthetic_v1/`. Chúng được giữ vì bài kiểm thử hồi quy và script xác minh cũ còn tham chiếu đường dẫn này. Đừng xóa hoặc thay đường dẫn nếu chưa cập nhật và chạy lại toàn bộ test.

## Báo cáo nguồn

- Synthetic baseline: `models/synthetic_v1/benchmark_report.json`.
- Kết quả real-data và lược đồ: `models/real_v2/model_card.json`, `models/real_v2/benchmark_report.json`, `reports/benchmarks/`.
- Đánh giá tương thích APK: `docs/static_apk_compatibility_audit.md`.
- Readiness và provenance dữ liệu: `reports/static_v2_readiness/data_readiness_report.md`, `docs/contest/dataset_provenance.md`.
