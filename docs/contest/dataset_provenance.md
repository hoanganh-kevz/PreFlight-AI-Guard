# Nguồn dữ liệu, provenance và giấy phép

## CICMalDroid 2020

Trang chính thức của Canadian Institute for Cybersecurity/UNB mô tả 17.341 APK thu thập từ nhiều nguồn, năm nhóm nhãn gồm Banking, SMS, Riskware, Adware, Benign; bộ phân tích có 470 đặc trưng động và một CSV 50.621 đặc trưng tĩnh. Dữ liệu nghiên cứu được công bố cho nhà nghiên cứu và yêu cầu trích dẫn bài báo. Trang nguồn không nêu một giấy phép mở cụ thể cho phép tái phân phối toàn bộ APK hoặc model phái sinh; vì vậy gói demo không phân phối corpus hay malware binaries. Xem [nguồn chính thức CICMalDroid](https://www.unb.ca/cic/datasets/maldroid-2020.html) và `data/metadata/cic_provenance.json`.

Thông tin paper được CIC nêu: S. Mahdavifar, A. F. A. Kadir, R. Fatemi, D. Alhadidi, A. A. Ghorbani, “Dynamic Android Malware Category Classification using Semi-Supervised Deep Learning”, IEEE DASC 2020; và S. Mahdavifar, D. Alhadidi, A. A. Ghorbani, “Effective and Efficient Hybrid Android Malware Classification Using Pseudo-Label Stacked Auto-Encoder”, Journal of Network and Systems Management, 2022.

## Android malware dataset 2024-2025 trên Zenodo

Record 18627925 v1 công bố ngày 13-02-2026 ghi CC BY 4.0 và mô tả 38 malware + 21 benign APK. CSV cục bộ có 58 dòng với nhãn 38/20, không khớp số benign trong mô tả; kiểm toán còn cho thấy 0 trong 58 SHA-256 nối được với APK cục bộ. Chỉ lưu vai trò external-only; không dùng train, chọn mô hình, threshold hay đánh giá ngoài khi chưa tương thích schema. Nếu tái sử dụng nội dung phù hợp, cần ghi nguồn và điều kiện CC BY 4.0. Xem [record Zenodo](https://zenodo.org/records/18627925) và `data/metadata/external_provenance.json`.

## Dữ liệu tổng hợp và APK fixture

- `synthetic_v1` được tạo bởi `src/dataset_generator.py`; benchmark của nó không phải kiểm định thực tế.
- Bốn APK Phase 10 được biên dịch từ mã Java/XML fixture, vô hại, ký bằng khóa test; không phải malware và không có nhãn nghiên cứu. `data/fixtures/static_v2/provenance.json` ghi SHA-256, nguồn và đặc tính.
- Tài liệu này không phân phối raw malware, corpus lớn, APK upstream, credentials hay private signing keys.

## Quy tắc trích dẫn và sử dụng

Giữ nguyên citations và provenance khi dùng corpus trong nghiên cứu. Tự kiểm tra giấy phép/điều khoản của từng nguồn trước khi tái phân phối APK, trace, model hoặc dữ liệu biến đổi. ZIP contest chỉ có model synthetic nhỏ và mã ứng dụng; model nghiên cứu real_v2 và corpus CIC được loại khỏi ZIP để tránh tái phân phối ngoài phạm vi đã xác nhận.
