# Hướng dẫn người dùng demo

## Mở ứng dụng

Khởi động API trước (xem README), rồi mở `http://127.0.0.1:8000`. Trang đầu tiên là **Tổng quan**. Dùng menu bên trái để chuyển giữa 7 trang. Trên điện thoại hoặc cửa sổ hẹp, bấm nút ☰ ở góc trên để mở menu; bấm ra ngoài menu hoặc nhấn Esc để đóng. Nút **Hướng dẫn** ở góc trên mở trang Hướng dẫn xử lý (trên màn hình rất hẹp, dùng menu).

Nhãn trạng thái ở góc trên cho biết kết nối: **Hệ thống sẵn sàng** khi API trả lời, **Chưa kết nối được API** khi máy chủ chưa chạy. Khi đang chờ API trả kết quả, menu tạm khóa để kết quả không bị đưa sang trang khác.

Trang Quét bảo mật và trang Phân tích ứng dụng có thanh chọn chế độ **A · Mô phỏng AI** / **B · Kiểm tra APK thật**. Chuyển giữa hai chế độ sẽ đưa màn hình phân tích về bước đầu và khóa lại ví mô phỏng; kết quả gần nhất vẫn xem lại được ở trang Báo cáo. Chuyển sang các trang khác thì kết quả được giữ nguyên.

## Tổng quan

- Ô số liệu: số kịch bản mô phỏng, mô hình đang chạy và số trường bằng chứng APK tĩnh (hai ô sau lấy từ API), cùng số lượt quét đã lưu trên trình duyệt này.
- **Bắt đầu quét thử**: mở trang Quét bảo mật.
- **Xem luồng hoạt động**: hộp thoại tóm tắt 4 bước; đóng bằng nút ×, phím Esc hoặc bấm ra ngoài hộp thoại.
- **Thử AI Voice Pro**: mở trang Quét bảo mật và chạy ngay kịch bản AI Voice Pro.
- **Kiểm tra APK tĩnh**: mở trang Phân tích ứng dụng.

## Quét bảo mật (Mô phỏng AI)

Trang này có điện thoại mô phỏng ví "Pre-Flight Wallet" và ba thẻ kịch bản. Bấm một thẻ để gửi kịch bản tới API ngay:

- AI chỉnh ảnh · mô phỏng lành tính (mẫu benign tổng hợp).
- AI Voice Pro · mô phỏng nghi ngờ (mẫu rủi ro tổng hợp dùng Trợ năng, lớp phủ và SMS).
- Trojan ngân hàng · mô phỏng (mẫu rủi ro tổng hợp dùng Trợ năng và lớp phủ, không dùng SMS).

Vòng tiến trình chạy theo phản hồi thật của máy chủ: trong lúc chờ, giữa vòng hiển thị số giây đã chờ; khi có kết quả, vòng đầy 100% kèm thời gian toàn yêu cầu. Nếu API báo lỗi, vòng hiện **CHƯA HOÀN TẤT** và ví vẫn khóa.

- **Quét lại**: gửi lại kịch bản đang chọn. Nút chỉ bật khi đã chọn một thẻ kịch bản.
- **Làm mới**: xóa kết quả, bỏ chọn kịch bản và đưa điện thoại về trạng thái chờ.

Kết quả gồm điểm rủi ro và mức đánh giá từ `synthetic_v1`, thời gian suy luận ONNX, tổng thời gian xử lý trên máy chủ, thời gian toàn yêu cầu trên trình duyệt, biểu đồ SHAP và 3 lý do chính. Nút **Mở ví mô phỏng** trên điện thoại chỉ bật khi kết quả là ALLOW; bấm vào sẽ hiện số dư giả lập. VERIFY và BLOCK giữ ví khóa. Không có giao dịch tài chính thật.

- **Xem hướng xử lý**: mở trang Hướng dẫn xử lý.
- **Xem báo cáo**: mở trang Báo cáo & giải thích.

Mục thu gọn **Mô phỏng tùy chỉnh & tương thích cũ** cho phép quét một cấu hình JSON tự viết, hoặc một APK qua scanner cũ 35 chiều. Cả hai chỉ dùng mô hình tổng hợp `synthetic_v1` để tương thích. Muốn xem bằng chứng tĩnh từ APK, hãy dùng trang Phân tích ứng dụng.

## Phân tích ứng dụng (Kiểm tra APK tĩnh)

Bấm ô **Chọn hoặc kéo thả APK**, hoặc kéo thả tệp vào ô, để gửi một tệp `.apk` tối đa 25 MiB. Có thể thử bằng các APK mẫu vô hại trong thư mục `data/fixtures/static_v2`. APK chỉ được đọc tĩnh trong tiến trình parser riêng, không cài hay chạy. Kết quả trình bày metadata, cảnh báo theo quy tắc, 32 trường và nguồn bằng chứng.

- `PRESENT`: quan sát thấy tín hiệu theo định nghĩa trường.
- `ABSENT`: parser có đủ ngữ cảnh để xác nhận không có khai báo/tín hiệu đó.
- `UNKNOWN`: không đọc hoặc không xác định được; không được hiểu thành 0.
- `ANALYSIS_INCOMPLETE / INDETERMINATE`: không đủ bằng chứng để kết luận.

Lọc danh sách bằng nút **Tất cả / Có / Không có / Chưa biết**. Cảnh báo trong chế độ này là RULE_BASED, không phải SHAP hay phân loại malware. Nút **Xem hướng xử lý** và **Xem báo cáo** hoạt động như ở trang Quét bảo mật.

## Báo cáo & giải thích

- Hai nút **Mô phỏng AI** / **Kiểm tra APK tĩnh** chọn loại kết quả gần nhất cần xem. Sau mỗi lượt quét, trang tự chọn loại vừa quét.
- Với mô phỏng AI: 6 đặc trưng có giá trị SHAP lớn nhất (thanh đỏ làm tăng rủi ro, thanh xanh làm giảm rủi ro) và hồ sơ gồm điểm, mức đánh giá, trạng thái ví, mô hình và các thời gian đo.
- Với APK tĩnh: số trường PRESENT / ABSENT / UNKNOWN, các cảnh báo theo quy tắc và hồ sơ gồm trạng thái, kết luận bảo mật, thời gian xử lý và SHA-256 rút gọn.
- **Xuất báo cáo JSON**: tải tệp `scamguard-report-<mã>.json` chứa toàn bộ kết quả API kèm ghi chú giới hạn.
- **Sao chép tóm tắt**: chép một dòng tóm tắt vào bộ nhớ tạm. Nếu trình duyệt chặn quyền sao chép, hộp thoại hiện đoạn văn để chép thủ công.
- **Đối chiếu mô hình**: chỉ số benchmark của các mô hình trên dữ liệu tổng hợp; dòng tô đậm là mô hình đang chạy.
- **Lịch sử quét tại trình duyệt**: tối đa 30 lượt gần nhất. **Xóa lịch sử** hỏi xác nhận trước khi xóa.

Nút xuất và sao chép bị tắt khi chưa có kết quả cho loại đang xem.

## Giới thiệu dự án

Trang này tóm tắt vấn đề và giải pháp, đối chiếu sản phẩm với từng yêu cầu của đề bài MoMo TechDay 2026, vẽ luồng 5 bước cho biết AI nằm ở bước nào (kèm đường dẫn mã nguồn), và liệt kê công nghệ, công cụ AI đã dùng. Nút **AI nằm ở đâu?** ở trang Tổng quan cũng mở trang này.

## Hướng dẫn xử lý

- Phần **Xác minh trước khi tiếp tục** nêu 3 bước an toàn; đoạn giải thích thay đổi theo chế độ đang dùng. **Quay lại kết quả** đưa về trang Quét bảo mật hoặc Phân tích ứng dụng, tùy chế độ.
- **Checklist 4 bước**: đánh dấu từng bước. **Xác nhận đã hoàn thành** chỉ bật khi đủ 4 bước; **Làm lại checklist** bỏ toàn bộ dấu. Checklist không được lưu khi tải lại trang.
- **Quét thử lại**: mở trang Quét bảo mật.

Trang web không thay đổi quyền Android, không gỡ ứng dụng và không khóa tài khoản thật.

## Cài đặt demo

- **Tự mở báo cáo sau quét**: bật công tắc rồi bấm **Lưu tùy chọn**; từ đó trang Báo cáo tự mở khoảng nửa giây sau mỗi kết quả mới.
- **Xóa dữ liệu demo cục bộ**: hỏi xác nhận, rồi xóa lịch sử và đưa tùy chọn về mặc định. Kết quả đang hiển thị không bị ảnh hưởng.
- **Về nguyên mẫu**: mô hình đang chạy, runtime, schema kiểm tra tĩnh và trạng thái `real_v2`, lấy từ API.

## Dữ liệu lưu trên trình duyệt

Lịch sử quét (thời điểm, chế độ, tên ứng dụng, package, điểm hoặc trạng thái) và tùy chọn được lưu trong `localStorage` của trình duyệt đang dùng, không gửi lên máy chủ. Trên máy dùng chung, hãy xóa bằng **Xóa lịch sử** hoặc **Xóa dữ liệu demo cục bộ** sau khi demo.

## Lỗi đầu vào

Tệp rỗng, phần mở rộng sai hoặc quá lớn sẽ bị từ chối. APK hỏng, thiếu manifest, DEX không hỗ trợ, timeout hoặc cấu hình tài nguyên không giải được sẽ cho kết quả chưa xác định. JSON tùy chỉnh sai cú pháp hoặc sai trường sẽ hiện thông báo lỗi; giao diện không bị khóa và có thể quét lại ngay. Không dùng tệp APK cá nhân/nhạy cảm trong demo công cộng.
