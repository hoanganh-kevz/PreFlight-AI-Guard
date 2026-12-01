# Kịch bản video demo (2 phút 33 giây)

Video `release/preflight_demo.mp4` được quay tự động bằng `scripts/record_demo_video.py` trên bản đang chạy trực tuyến https://zuongziy-scamguard.hf.space (1280×720, H.264, phụ đề tiếng Việt). Thuyết minh bằng giọng **VieNeu V4 - Thái Duy Bình**, tốc độ 1,1: 23 câu trong `docs/contest/video_narration.json`, mỗi câu ứng với một phụ đề. Khi quay, mỗi phụ đề được giữ đủ lâu cho câu thoại của nó; mốc thời gian được ghi lại để ghép âm thanh đúng chỗ, không câu nào chồng lên câu sau.

Các mốc dưới đây là ước lượng theo bản 2 phút 23 giây trước đó; bản có thuyết minh dài hơn khoảng 10 giây.

**0:00-0:15 - Giới thiệu.** "ScamGuard AI · MoMo TechDay 2026 · Chống lừa đảo." Nêu vấn đề: ứng dụng giả mạo "công cụ AI" xin quyền Trợ năng để chiếm phiên thanh toán. Trang Tổng quan hiển thị số liệu lấy từ API (mô hình RandomForest, 3 kịch bản, 32 trường APK).

**0:15-0:45 - Kịch bản rủi ro.** Vào Quét bảo mật, điện thoại ví mô phỏng đang chờ kiểm tra. Bấm AI Voice Pro: mô hình chấm điểm trên máy chủ, BLOCK, ví bị khóa. Xem điểm rủi ro, ngưỡng ALLOW / VERIFY / BLOCK và giải thích SHAP (Trợ năng, thao tác toàn cục, định danh thiết bị làm tăng rủi ro).

**0:45-0:57 - Hướng xử lý.** Mở hướng xử lý và checklist 4 bước.

**0:57-1:15 - Kịch bản an toàn.** AI chỉnh ảnh hợp lệ: ALLOW, mở ví mô phỏng. Trojan ngân hàng (Trợ năng + lớp phủ, không dùng SMS): BLOCK.

**1:15-1:40 - Kiểm tra APK tĩnh.** Tải APK mẫu vô hại có khai báo Trợ năng: 32 trường bằng chứng, PRESENT, cảnh báo theo quy tắc, lọc trạng thái. Tải APK thiếu cấu hình: UNKNOWN / INDETERMINATE, không báo SAFE.

**1:40-1:50 - Báo cáo.** 6 đặc trưng SHAP lớn nhất, hồ sơ phân tích, xuất JSON, lịch sử quét.

**1:50-2:13 - Giới thiệu dự án.** Bảng đối chiếu đề bài (Chống lừa đảo, An ninh mạng, AI là thành phần cốt lõi) và sơ đồ AI nằm ở đâu (RandomForest ONNX chấm điểm, SHAP giải thích).

**2:13-2:23 - Kết.** Link dùng thử và mã nguồn; nhắc mô hình huấn luyện trên dữ liệu tổng hợp, ví chỉ mở trong mô phỏng.

## Quay lại video

1. Tạo 23 file thoại `01.mp3` ... `23.mp3` bằng VieNeu theo `docs/contest/video_narration.json`, đặt vào `release/video_source/narration/` cùng `durations.json` (danh sách thời lượng từng câu, tính bằng giây).
2. Quay và ghép tiếng:

```powershell
.\.venv\Scripts\python.exe -m playwright install ffmpeg
.\.venv\Scripts\python.exe scripts\record_demo_video.py --narration --ffmpeg <đường_dẫn_ffmpeg.exe>
```

Script ghi `release/video_source/preflight_demo.webm` và `timeline.json` (không commit), ghép từng câu thoại vào đúng mốc phụ đề rồi xuất `release/preflight_demo.mp4`. Không có `--narration` thì video quay theo thời lượng phụ đề mặc định, không có tiếng. Giữ tổng thời lượng dưới 3 phút; dùng fixture vô hại trong `data/fixtures/static_v2`, không dùng dữ liệu cá nhân.
