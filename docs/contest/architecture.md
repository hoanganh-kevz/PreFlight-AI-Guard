# Kiến trúc hệ thống

```mermaid
flowchart LR
  U[Người thử demo] --> UI[Giao diện web responsive]
  UI -->|POST /api/simulate-scan| SIM[API mô phỏng]
  SIM --> FE35[Đặc trưng synthetic_v1: 35]
  FE35 --> ONNX[Mô hình ONNX RandomForest]
  ONNX --> SHAP[SHAP từ mô hình gốc]
  SHAP --> UI
  UI -->|POST /api/static/inspect| API[API static riêng]
  API --> W[Tiến trình Androguard có timeout]
  W --> S32[static_v2: 32 bằng chứng]
  S32 --> RULE[Cảnh báo quy tắc, PRESENT/ABSENT/UNKNOWN]
  RULE --> UI
  R[real_v2 LightGBM: 470 trace động] -. nghiên cứu, không kết nối scanner .-> X[Không dùng trong inference APK]
```

## Hợp đồng inference

- `synthetic_v1`: feature schema 35 chiều; ONNX Runtime CPU; SHA-256 và schema được kiểm tra khi khởi tạo; SHAP sử dụng mô hình native và background mẫu đã lưu.
- `static_v2_32_v1`: Androguard trích xuất bằng chứng trong subprocess riêng, giới hạn upload 25 MiB, timeout 20 giây và giới hạn đồng thời. API không gọi GuardEngine, không tạo `risk_score` hoặc `wallet_allowed`.
- `real_v2`: 470 thuộc tính hành vi động CICMalDroid. Không lấy được các trace này từ APK tĩnh trong luồng hiện tại; Health API báo research-only và `activation_allowed=false`.

## Endpoint

| Method | Route | Chức năng |
|---|---|---|
| GET | `/` | Demo web |
| GET | `/api/health` | Phiên bản model đang hoạt động, benchmark, tình trạng artifact |
| POST | `/api/simulate-scan` | Chấm điểm kịch bản tổng hợp, SHAP, hành động giả lập |
| POST | `/api/scan-apk` | Scanner tương thích schema 35 chiều hiện có |
| GET | `/api/static/schema` | Schema có version của static extractor |
| POST | `/api/static/inspect` | Trích xuất bằng chứng tĩnh độc lập |
| GET | `/docs` | OpenAPI/Swagger |

Các endpoint cũ vẫn giữ hợp đồng của chúng. API static là một route riêng, không đổi cách inference baseline.

## Ranh giới tin cậy

APK không được cài hoặc thực thi. Tên ứng dụng và dữ liệu đầu vào được render bằng text, không tạo HTML tin cậy. Lỗi parser, tệp hỏng, thiếu manifest và trường không giải mã được không được biến thành `ABSENT` hay `SAFE`. Giao diện hiển thị cảnh báo rõ đây chỉ là kiểm tra tĩnh.
