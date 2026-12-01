# Kiểm kê, dọn dẹp và đóng gói repository

Ngày kiểm tra: 30-11-2026. Phạm vi gồm repository Git tại `C:\ScamGuard-AI-` và dự án mới `preflight-ai-guard/`. Việc thay thế dự án cũ đã được yêu cầu trước đó; commit cuối sẽ ghi nhận các file cũ bị xóa và cây dự án mới được thêm vào.

## Kiểm kê trước dọn dẹp

- Cây dự án sau Phase 12 có 700 file, tổng 706.947.812 byte khi bỏ qua `.venv`, `.release-tools`, `.git`, cache Python và thư mục test cache. Số này tính cả dữ liệu local bị ignore, APK fixture build và file dựng video.
- `reports/data_quality/repository_file_inventory_before_cleanup.csv` ghi path, nhóm, kích thước, SHA-256 cho file tối đa 50 MiB, duplicate target, trạng thái ignore và hướng xử lý. File trên 50 MiB không được hash trong lần kiểm kê để tránh đọc lặp dữ liệu lớn.
- Trong danh sách trước dọn dẹp, 355 file bị `.gitignore` loại khỏi Git. Phần lớn là corpus CICMalDroid, dữ liệu trung gian và file local không phân phối. CSV static CIC khoảng 596 MB; toàn bộ dữ liệu trong thư mục `data/` khoảng 646 MB.
- So hash các file tối đa 50 MiB tìm được 73 nhóm trùng byte, tổng 100 bản sao. Nhóm trùng chính gồm các APK mô phỏng ở hai đường dẫn, synthetic CSV ở thư mục gốc và `synthetic/`, model baseline ở `models/` và `models/synthetic_v1/`, báo cáo research được xuất vào cả `models/real_v2/runs/` và `reports/benchmarks/`, và hai bản báo cáo tối ưu có nội dung giống nhau.

## Cây thư mục trước và sau

Trước dọn dẹp, tại thời điểm Phase 12 đã hoàn tất:

```text
ScamGuard-AI-/
├── README.md
└── preflight-ai-guard/
    ├── data/{raw,raw_apks,interim,processed,metadata,fixtures}
    ├── docs/contest/
    ├── frontend/assets/vendor/
    ├── models/{synthetic_v1,real_v2}
    ├── notebooks/
    ├── reports/{benchmarks,data_quality,figures,static_compatibility,static_v2_readiness,static_v2_validation,contest_release}
    ├── scripts/
    ├── src/{api,data,extractor,explainability,inference,static_inspection,static_v2,training}
    ├── tests/
    └── release/
```

Sau dọn dẹp, bố cục module và đường dẫn ứng dụng giữ nguyên để tránh ảnh hưởng API, notebook, benchmark và test. Bổ sung danh mục model, biên bản cleanup, inventory trước cleanup. Thư mục `release/` được đưa artifact cuối vào Git; video nguồn WebM và ảnh preview vẫn bị loại khỏi Git.

```text
ScamGuard-AI-/
├── .gitattributes
├── README.md
└── preflight-ai-guard/
    ├── data/{raw,raw_apks,interim,processed,metadata,fixtures}
    ├── docs/ (tài liệu nghiên cứu lịch sử)
    │   ├── contest/model_registry.md
    │   ├── contest/repository_cleanup_audit.md
    │   └── project_tree.txt
    ├── frontend/assets/vendor/
    ├── models/{synthetic_v1,real_v2}
    ├── notebooks/
    ├── reports/{benchmarks,data_quality,figures,static_compatibility,static_v2_readiness,static_v2_validation,contest_release}
    │   └── data_quality/repository_file_inventory_before_cleanup.csv
    ├── scripts/
    ├── src/{api,data,extractor,explainability,inference,static_inspection,static_v2,training}
    ├── tests/
    └── release/{product_guide.pdf,pitch_deck.pdf,preflight_demo.mp4,preflight_ai_guard_source.zip,*_manifest.json}
```

`research` trong cây là nhóm tài liệu nghiên cứu hiện có dưới `docs/`; không tạo thư mục rỗng hoặc di chuyển file lịch sử. Chi tiết cấu trúc file ở `docs/project_tree.txt`.

## Kết quả phân loại và xử lý

| Nhóm | Xử lý |
| --- | --- |
| Mã nguồn API, extractor, inference, training, frontend và script | Giữ nguyên vị trí, không thay hành vi API |
| Model synthetic, real_v2, checkpoint, ONNX và model comparison | Không xóa hoặc train lại; trạng thái sử dụng ghi tại `model_registry.md` |
| Corpus, dữ liệu processed/interim và APK upstream | Giữ tại máy; không đưa corpus lớn hoặc APK nhạy cảm vào contest ZIP |
| Benchmark, báo cáo provenance, split, CV, SHAP và readiness | Giữ nguyên để truy vết; không gộp các bản báo cáo lịch sử |
| Screenshot/preview test, `.idsig`, log và video WebM | Không đưa vào contest ZIP; các preview, sidecar và XML test trung gian bị ignore. Hai log và file WebM nguồn được dọn khỏi workspace sau khi ZIP/MP4 đã kiểm tra |
| `.release-tools` | Bị Windows từ chối quyền xóa khi dọn cache; để nguyên local, đã ignore, không dùng khi chạy demo |
| Mô hình/CSV trùng byte | Giữ lại khi test, registry, bằng chứng bảo toàn hoặc quy trình lịch sử còn tham chiếu. Không xóa tự động |

Không có file mã nguồn hay dữ liệu gốc nào được di chuyển. Điều này tránh làm hỏng import/path hiện tại; phần lịch sử đã được nhóm theo `models/real_v2/runs/`, `reports/benchmarks/`, `reports/static_v2_*` và `docs/`.

## Model registry

- `synthetic_v1`: RandomForest 35 chiều, 5.000 mẫu synthetic, đang được API demo nạp; kết quả không phải bằng chứng hiệu năng trên APK thật.
- `real_v2`: LightGBM 470 chiều từ CICMalDroid dynamic, chỉ dùng nghiên cứu; schema không tương thích extractor APK tĩnh và không hoạt động trong API scanner.
- `static_v2_32_v1`: extractor 32 trường; chỉ xuất evidence/rule warning, chưa có classifier.
- Bản đầy đủ về dataset, feature schema, mục đích và giới hạn ở `docs/contest/model_registry.md`.

## Trùng lặp và lý do giữ

- `models/best_model.*` và một số model ở `models/` trùng SHA với `models/synthetic_v1/`; test hồi quy và validator hiện tham chiếu các đường dẫn gốc.
- Các report CSV/JSON/figure trong `models/real_v2/runs/` trùng với bản sao dưới `reports/benchmarks/` hoặc `reports/figures/`; giữ cả hai để bảo toàn cấu trúc từng lần chạy và đường dẫn báo cáo đã công bố.
- `data/processed/android_malware_dataset.csv`, metadata, split manifest và search CSV có bản sao ở `data/processed/synthetic/`. Training hiện có đường dẫn tới cả phần synthetic lẫn một số file cấp cao; giữ nguyên.
- APK và provenance ở `data/raw/synthetic/` trùng với `data/raw_apks/`; giữ local vì lịch sử test và nguồn dữ liệu, nhưng không commit raw APK.
- `docs/advanced_optimization_report.md` và `docs/real_data_report.md` trùng nội dung. Cả hai được giữ để không gãy liên kết và lịch sử.
- Bản Chart.js dưới `reports/` trùng với vendor đang dùng tại `frontend/assets/vendor/`; bản frontend là runtime asset. Bản báo cáo bị ignore và được giữ local do đã nằm trong inventory bảo toàn.

## Thay đổi cleanup

- Chuẩn hóa dấu gạch dài Unicode thành dấu `-` trong README, tài liệu, mã nguồn, script, giao diện, notebook và báo cáo Markdown. Báo cáo `text_dash_normalization.json` lưu hash và số ký tự thay đổi; trình xác minh cho phép đúng các hash đã ghi, đồng thời tiếp tục so hash nghiêm ngặt với model và artifact dữ liệu.
- Chuẩn hóa line ending của file văn bản sang LF theo `.gitattributes`; định dạng notebook JSON, cell, output và các chỉ số không được viết lại.
- Cập nhật `.gitignore`: cho phép commit các artifact release cuối, loại WebM nguồn, APK sidecar `.idsig`, ảnh preview browser và XML test trung gian khỏi Git. Corpus lớn, raw APK và môi trường local vẫn bị ignore.
- Thêm `.gitattributes` để lưu text bằng LF nhất quán; binary model, APK, PDF, ảnh, video và ZIP không bị chuyển đổi dòng.
- Tạo file inventory trước cleanup, model registry và biên bản này. Không thêm tính năng sản phẩm, không thay model hoặc API.
- Dọn hai log máy chủ và video WebM trung gian. Giữ lại model, dataset, báo cáo và toàn bộ file không chắc chắn.

## Xác minh sau cleanup

- Lint: `.venv\Scripts\ruff.exe check src scripts tests` đạt.
- Bộ test toàn dự án trên workspace có dữ liệu local: **120 passed**, một cảnh báo deprecation Starlette/httpx; lần xác minh cuối mất 41,21 giây.
- Test của source ZIP sau khi giải nén: **14 passed**, một cảnh báo deprecation.
- Browser: 1440×1000, 390×844, 320×740; không lỗi JavaScript, không overflow, XSS bị chặn, hai chế độ vẫn tách biệt.
- Artifact bảo toàn: **392/392** file model, report benchmark/readiness/validation và notebook được xác minh; 387 file giữ nguyên hash và 5 file chỉ đổi dấu gạch dài/dòng LF theo manifest, không thay kết quả hay dữ liệu.
- Release manifest ghi số trang, dung lượng, checksum và thời lượng chính xác. Số trang/kích thước PDF, CRC của ZIP và giải mã MP4 đều đạt giới hạn Phase 12.

## Chạy demo

Giải nén `release/preflight_ai_guard_source.zip`, mở PowerShell tại thư mục giải nén và chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_demo.ps1
```

Mở `http://127.0.0.1:8000`. Thiết bị di động cùng Wi-Fi có thể dùng `.\run_demo.ps1 -ListenAddress 0.0.0.0` và địa chỉ IPv4 LAN của máy chạy demo. Không đưa API không xác thực lên Internet công cộng.

## Còn cần xác minh trước khi tái phân phối nghiên cứu

Không có cleanup nào đang chờ phê duyệt. Trước khi đưa corpus CICMalDroid, APK upstream hoặc model phái sinh ra ngoài source ZIP, cần xác nhận quyền tái phân phối theo điều khoản của nguồn dữ liệu. Xem `docs/contest/dataset_provenance.md`.
