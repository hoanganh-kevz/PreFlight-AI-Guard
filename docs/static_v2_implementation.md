# static_v2 - Bộ trích xuất 32 trường từ APK

Phiên bản schema: `static_v2_32_v1`, `1.0.0`. Phiên bản extractor: `1.0.0`.
Phạm vi Phase 10: triển khai và kiểm chứng trích xuất, không huấn luyện hay triển khai classifier mới.

## Kiến trúc và trạng thái hiện tại

```text
APK bytes
  → ZIP có giới hạn dung lượng/số entry và chống tên entry mơ hồ
  → Manifest AXML qua Androguard
      → 15 cờ uses-permission / uses-permission-sdk-23
      → 2 service binding + cấu hình Accessibility liên kết đúng service
      → 2 cờ/số đếm application/service + 2 SDK
  → resources.arsc giải giá trị và biến thể resource
  → xác minh DEX header/checksum/map/method-ID + Androguard
      → 10 cờ method-ID theo owner và method chính xác
  → 32 quan sát có trạng thái, giá trị và bằng chứng
      → đủ: có thể xuất vector float32 [1,32]
      → thiếu: giữ null và từ chối xuất vector
```

Không có bước ONNX, SHAP hoặc risk score trong package mới. `vector_complete=true` chỉ nói 32 giá trị đã xác định theo schema; không nói ứng dụng an toàn, APK cài được hoặc đã xác thực chữ ký.

| Tệp | Trách nhiệm |
|---|---|
| `src/static_v2/schema.json` | Hợp đồng có phiên bản, giữ nguyên tên/thứ tự 32 trường của bản đề xuất |
| `schema.py` | Pydantic, kiểm tra trạng thái, thứ tự, hash thứ tự; vector không đệm thiếu |
| `archive.py` | ZIP chỉ đọc, giới hạn tài nguyên, từ chối entry trùng/không hỗ trợ |
| `resources.py` | AXML, ARSC, resource thực sự được service tham chiếu |
| `manifest.py` | Permission declaration, service binding, SDK, component và app metadata |
| `dex.py` | Kiểm tra cấu trúc DEX và đối chiếu method-ID |
| `extractor.py` | Điều phối các nguồn độc lập; lỗi manifest không xóa bằng chứng DEX đã đọc được |
| `__main__.py` | CLI không phụ thuộc server/mô hình |
| `dev_api.py` | FastAPI phát triển riêng, không import scanner hoặc engine đang hoạt động |

## Ngữ nghĩa trạng thái

| Trạng thái feature | Giá trị | Điều kiện |
|---|---|---|
| PRESENT | 1 hoặc số nguyên dương | Có bằng chứng đúng định nghĩa của trường |
| ABSENT | 0 | Đã đọc đầy đủ nguồn cần thiết và xác nhận giá trị bằng 0 |
| UNKNOWN | null | Thiếu nguồn, lỗi parser, resource mâu thuẫn hoặc vượt giới hạn |

`Observation` không cho phép `UNKNOWN` mang giá trị 0. `StaticExtraction.vector()` ném `ValueError` nếu còn UNKNOWN. JSON luôn có đủ 32 vị trí, giữ null ở đúng vị trí thiếu; đây không phải một vector đã impute. Dữ liệu JSON đọc lại phải giữ nguyên giá trị suy ra từ bằng chứng, không được ghi đè `ordered_values` hoặc `vector_complete`.

Trạng thái trong `metadata` có nghĩa là thuộc tính được khai báo hay không; một thuộc tính đã khai báo `false` vẫn có metadata state PRESENT. Với feature binary, giá trị false tương ứng ABSENT. Sự khác biệt này được thể hiện qua kiểu dữ liệu riêng và tài liệu, không suy ra trạng thái runtime.

Các trường `runtime_permission_granted`, `runtime_accessibility_enabled`, `actual_api_execution` luôn UNKNOWN. `model_inference_performed` luôn false. `android:enabled` được lưu với tên `enabled_declared`; không xem nó là bằng chứng người dùng đang bật dịch vụ.

## Quy tắc trích xuất cụ thể

**Permission:** so khớp đầy đủ namespace `android.permission.*` trong hai loại tag được schema quy định. Không so hậu tố, không trộn service binding. Nếu một tên quyền không đọc được thì những quyền chưa quan sát không bị kết luận ABSENT; quyền đã quan sát chính xác vẫn PRESENT. Không tính `maxSdkVersion` hoặc quyền đã được cấp: feature đo sự khai báo trong tệp, không đo hiệu lực trên một phiên bản thiết bị cụ thể.

**Accessibility:** chỉ ghi service binding từ `service android:permission`. Chỉ đọc resource của metadata `android.accessibilityservice` thuộc chính service đó. Token trong uses-permission, tên class hoặc một XML không liên kết không thay thế được bằng chứng này. Thiếu metadata/config, config sai root hoặc resource không giải được → UNKNOWN. Có service được xác minh dùng config true → PRESENT; biến thể của một config mâu thuẫn mà không có bằng chứng true độc lập đáng tin từ service khác → UNKNOWN. Không có service Trợ năng sau khi manifest đã được đọc đầy đủ → ABSENT. [Tài liệu Android về Accessibility service](https://developer.android.com/guide/topics/ui/accessibility/service).

**Resource:** dùng ARSC để giải ID và biến thể; không đoán `@xml/name` bằng cách ghép tên file. Nếu scalar boolean/SDK/string có các giá trị khác nhau giữa các biến thể thì không tự chọn cấu hình thiết bị. Chuỗi label đa ngôn ngữ có thể UNKNOWN ở metadata nhưng không ngăn vector nếu cả 32 feature đã biết. Resource thuộc framework ngoài APK, reference không giải được hoặc cycle/lỗi parser không được thay bằng 0.

**Exported:** feature duy nhất về số lượng là `exported_service_count_explicit`, đếm service có explicit=true. Receiver/activity/provider được liệt kê riêng trong component metadata; không cộng vào feature service. Có intent-filter mà thiếu exported vẫn đóng góp 0 cho **số explicit=true**, không kết luận component thật sự không được export. Android có quy tắc hiệu lực khác nhau, nằm ngoài định nghĩa feature này. [Tài liệu Android về service/exported](https://developer.android.com/guide/topics/manifest/service-element).

**Cleartext:** đo explicit usesCleartextTraffic=true. Cờ vắng/false là 0 theo định nghĩa explicit; không khẳng định mọi kết nối đã mã hóa, không tổng hợp Network Security Config hoặc hành vi thư viện mạng.

**SDK:** minSdk không khai báo → mặc định Android 1; targetSdk không khai báo → minSdk. Chỉ áp dụng sau khi manifest được đọc đầy đủ. Codename preview, resource lỗi, số không hợp lệ hoặc nhiều uses-sdk → UNKNOWN; không ép thành 1 hoặc chặn ở 100. [Tài liệu Android uses-sdk](https://developer.android.com/guide/topics/manifest/uses-sdk-element).

**DEX:** kiểm tra magic/version, độ dài, endian, Adler-32, SHA-1 nội bộ, giới hạn các bảng, chỉ số method-ID và sự khớp giữa map/header; kiểm tra số method-ID Androguard đọc được. So khớp owner+method chính xác như JSON schema, không dùng substring hoặc asset. Method-ID là tham chiếu/định nghĩa, không phải số lệnh invoke, lần chạy hoặc bằng chứng API đã được gọi. Nếu một DEX hỏng, chỉ giữ PRESENT đã chứng minh từ DEX hợp lệ khác; các trường chưa quan sát là UNKNOWN. [Đặc tả DEX của AOSP](https://source.android.com/docs/core/runtime/dex-format).

## Giao diện thử nghiệm độc lập

Từ thư mục `preflight-ai-guard`, dùng môi trường `.venv` hiện có. Không cần cài SDK để chạy extractor hoặc các test nếu fixture đã có.

```powershell
.\.venv\Scripts\python.exe -m src.static_v2 data/fixtures/static_v2/controlled_accessibility.apk --output reports/static_v2_validation/manual_example.json
```

Trong Python:

```python
from pathlib import Path
from src.static_v2 import extract_static_apk

result = extract_static_apk(Path("data/fixtures/static_v2/controlled_benign.apk").read_bytes())
print(result.by_name()["perm_requested_camera"])
if result.vector_complete:
    print(result.vector())
```

API riêng:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.static_v2.dev_api:app --host 127.0.0.1 --port 8001
```

- `GET /dev/static-v2/schema`: schema, phiên bản và hash thứ tự.
- `POST /dev/static-v2/extract`: multipart field `file`, trả 32 quan sát và metadata.
- `http://127.0.0.1:8001/docs`: giao diện OpenAPI có sẵn để tải fixture kiểm tra.

API này không có `/api/scan-apk` và không gắn router vào API hiện tại. 200 với tệp hỏng nghĩa là lần phân tích đã trả kết quả UNKNOWN, không nghĩa APK hợp lệ. Tệp trống/sai phần mở rộng trả 422; vượt giới hạn upload trả 413. Không cấp CORS rộng hoặc đổi UI. Máy chủ kiểm chứng tự đóng sau khi kiểm tra HTTP xong; lệnh trên là cách mở lại để review.

## Giới hạn và những gì chưa hỗ trợ

| Trường hợp | Cách xử lý/giới hạn |
|---|---|
| Trạng thái quyền/Trợ năng, overlay đang hoạt động, thực thi API, C2/exfiltration | Không thể quan sát bằng tệp APK; luôn không kết luận runtime |
| Reflection, native libraries, tải mã sau, code được giải mã lúc chạy | Không nằm trong các cờ method-ID chính; ABSENT không chứng minh không có khả năng nguy hiểm |
| APK native-only hoặc thiếu classes*.dex | 10 cờ method-ID UNKNOWN theo chính sách bảo thủ |
| Compact DEX, DEX 041/container, reverse-endian DEX | Chưa hỗ trợ; UNKNOWN, không coi là không có API |
| Split APK/AAB và nhiều gói cài đặt | Chưa hợp nhất installation set; chỉ phân tích tệp được cung cấp |
| Resource framework ngoài APK hoặc biến thể mâu thuẫn | UNKNOWN nếu cần cho feature; không đoán theo thiết bị |
| Xác thực publisher, installer/sideload, kiểm tra chữ ký APK đầy đủ | Không phải feature của 32 trường; extractor không xác nhận danh tính nhà phát hành hoặc APK cài được |
| Exported/cleartext hiệu lực | Chỉ explicit flags, không mô phỏng toàn bộ quy tắc Android |
| Giới hạn | Upload 25 MiB, tổng giải nén 64 MiB, entry 16 MiB, XML 1 MiB, tối đa 1.000 entry và 32 DEX chính |
| Nguồn bị giới hạn hoặc parser lỗi | Không kết luận ABSENT; các trường không có đủ bằng chứng giữ UNKNOWN |
| Tính cách ly parser | Dev API giới hạn hai lần trích xuất đồng thời; chưa có worker sandbox với hard timeout/OS memory quota cho môi trường production |

Không tải, cài hoặc chạy mã độc để khắc phục các giới hạn này. Cần đánh giá thêm parser trên corpus APK lành tính đa dạng trước khi cân nhắc vận hành thực tế.

## Fixture và tái lập kiểm chứng

Bốn APK mới được biên dịch bằng Android SDK đang có trên máy, gồm Activity hiển thị thông báo và Accessibility Service có callback cố ý không xử lý nội dung. Hai helper API không được component gọi, chỉ chứa `WebView.loadUrl("about:blank")` và đọc request method của đối tượng đã được truyền vào; không tạo kết nối mạng. Fixture không xin SMS/INTERNET, không được cài/chạy. Khóa ký/mật khẩu chỉ dùng kiểm thử; build output được bỏ qua trong Git.

Mẫu Hello World gốc từ Androguard giữ nguyên SHA và license tại `data/raw/synthetic/PROVENANCE.md`. Đây là nguồn benign đã có, không phải APK được tải ngẫu nhiên. Các ZIP/DEX lỗi được tạo trong bộ nhớ cho test, không phải malware thật. APK bị repack để tạo lỗi không được quảng bá là còn chữ ký gốc hợp lệ.

Nếu cần biên dịch lại fixture, cài JDK và Android SDK có build-tools/platform, rồi chạy:

```powershell
.\.venv\Scripts\python.exe -m scripts.build_static_v2_fixtures
```

Có thể truyền `--sdk DUONG_DAN_SDK`. Builder không gọi adb/install/emulator, chỉ javac, D8, aapt2 và apksigner; ghi provenance/SHA cho từng APK. Không yêu cầu binary giống byte qua mọi lần build/key ký; hợp đồng quan sát và test mới là kiểm tra hồi quy. Một số phiên bản ARSC mới phát cảnh báo từ Androguard 4.x; fixture resource được đối chiếu thêm bằng aapt2, không dùng warning làm căn cứ kết luận an toàn.

Chạy toàn bộ kiểm chứng có chặn fit:

```powershell
.\.venv\Scripts\python.exe -m scripts.validate_static_v2
.\.venv\Scripts\python.exe -m ruff check src scripts tests
```

Runner dùng `reports/static_v2_validation/preserved_before.json` làm mốc bảo tồn trước Phase 10, chặn `.fit()` của bốn thuật toán, chạy toàn bộ pytest, tạo ví dụ và kiểm tra HTTP thật trên một cổng loopback tạm thời. Không chạy lại search hoặc chỉnh ngưỡng. [Báo cáo](../reports/static_v2_validation/validation_report.md), [JSON kết quả](../reports/static_v2_validation/validation_results.json).

## Roadmap cập nhật

| Công việc | Trạng thái |
|---|---|
| Phase 9: kiểm toán 35 static vs 470 dynamic | Hoàn tất, bảo tồn báo cáo |
| Phase 10: schema 32 có phiên bản, extractor, missing-data states | Đã triển khai |
| Phase 10: fixture lành tính, unit/integration/HTTP và bảo tồn artifact | Kết quả thực tế ghi trong báo cáo; không suy ra chất lượng classifier |
| Chuẩn bị corpus static có APK SHA/label/package/version/time và provenance | Chờ review/phê duyệt tiếp theo; chưa dùng bảng static thiếu khóa nối để train |
| Batch extraction bằng cùng version, kiểm tra UNKNOWN và group leakage | Chưa triển khai; cần schema/protocol và dữ liệu được duyệt |
| Benchmark classifier static, calibration, test độc lập, ONNX/SHAP | Chưa thực hiện; phải có phê duyệt huấn luyện riêng |
| Thay scanner hiện hành hoặc rollout production | Chưa thực hiện; cần cổng chất lượng, hardening parser và review riêng |

Phase 10 dừng tại review extractor. Không kích hoạt `real_v2`, không thay `synthetic_v1`, không thay luồng hoặc giao diện đang hoạt động.
