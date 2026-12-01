# Hướng dẫn triển khai demo cục bộ

## Windows

1. Giải nén ZIP vào thư mục ngắn, ví dụ `C:\PreFlightDemo`.
2. Cài Python 3.14 64-bit nếu máy chưa có.
3. Mở PowerShell trong thư mục project, chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_demo.ps1
```

Lần khởi động đầu cài thư viện runtime. Máy cần Internet cho bước này; lần sau dùng lại `.venv`. Script kiểm tra model `synthetic_v1`, schema và checksum, sau đó mở FastAPI cùng giao diện ở cổng 8000. Truy cập `http://127.0.0.1:8000`; Swagger ở `http://127.0.0.1:8000/docs`.

## Thử từ điện thoại cùng Wi-Fi

Chạy `run_demo.ps1 -ListenAddress 0.0.0.0`. Tìm địa chỉ IPv4 LAN của máy tính bằng `ipconfig`, rồi trên điện thoại mở `http://<IPv4-máy-tính>:8000`. Chỉ mở cổng cho mạng riêng/tin cậy nếu Windows Firewall hỏi. Không đưa API không xác thực này lên Internet công cộng; demo không có quản lý người dùng, lưu trữ an toàn hoặc bảo vệ upload ở mức production.

## Dừng, dọn và khởi động lại

- Dừng bằng `Ctrl+C`.
- Khởi động lại bằng cùng lệnh. Không tự chạy training.
- Không xóa `.venv` nếu muốn tránh cài lại dependencies. Muốn tạo môi trường mới, hãy đổi tên/xóa riêng `.venv` rồi chạy lại script.
- Nếu thiếu model hoặc checksum không khớp, phục hồi file từ ZIP phát hành; không bỏ qua kiểm tra.

## Docker

Docker không bắt buộc cho demo cục bộ và hiện không phải đường chạy được xác minh trong Phase 12. Dùng script Python phía trên để tránh tạo thêm một môi trường không được kiểm thử.
