# Phase 11 - Mức sẵn sàng dữ liệu APK thật cho static_v2

Ngày kiểm toán: **30/11/2026, 13:51, Asia/Saigon**. Phạm vi: dữ liệu trong `preflight-ai-guard`, bao gồm tệp bị Git ignore và thư mục build fixture; không tính `.venv` là corpus nghiên cứu. Chỉ kiểm kê, xác minh quan hệ nhãn và trích xuất bằng `static_v2_32_v1`/extractor `1.0.0`.

## 1. Quyết định: NO-GO cho huấn luyện dữ liệu thật

**Chưa có corpus APK thực có nhãn được xác minh đủ để huấn luyện và kiểm định độc lập classifier static_v2.** Không được hiểu “đã có CSV dữ liệu thật” hoặc “đã có vector đầy đủ” là đã có APK-nhãn phù hợp bài toán.

Có **1 APK benign tham khảo từ bộ kiểm thử upstream**, **4 APK vô hại tự biên dịch**, nhưng **0 APK Banking và 0 APK SMS malware được nối với nhãn đáng tin cậy**. Các mẫu tham khảo/fixture đều đã được xem và dùng trong Phase 10; chúng không tạo thành một test set classifier độc lập. Không gán chúng nhãn ground truth nghiên cứu chỉ để có số lượng huấn luyện.

### Các cách đếm cần phân biệt

| Phạm vi | Tổng | Benign / vô hại | Banking | SMS | Vector đầy đủ |
|---|---:|---:|---:|---:|---:|
| Corpus APK thật có ground truth được chấp nhận cho train/test độc lập | **0** | **0** | **0** | **0** | **0** |
| APK benign tham khảo upstream, không phải benchmark ground truth | 1 | 1 mẫu tham khảo | 0 | 0 | 1 |
| APK vô hại tự tạo, chỉ dành cho test extractor | 4 | 4 fixture | 0 | 0 | 2 |
| Mock cũ, gồm XML ZIP và tệp hỏng | 4 | Không cấp nhãn phân loại thực | Không cấp nhãn | Không cấp nhãn | 0 |

“0 corpus thực được chấp nhận” không phủ nhận có mẫu benign tham khảo. Nó là quyết định về **tính hợp lệ cho nghiên cứu phân loại và tính độc lập đánh giá**, không phải khẳng định ổ đĩa không có APK. Có 5 tệp canonical có manifest/DEX nhị phân đọc được; 4 trong số đó là app do dự án tạo. Không có đủ hai lớp cho bài toán malware/benign, càng chưa đủ đánh giá riêng Banking/SMS.

Không báo F1, recall, FPR hoặc hiệu năng classifier mới. Không huấn luyện, tuning, chỉnh ngưỡng, tải thêm binary, cài/chạy APK, thay API/UI hoặc kích hoạt real_v2.

## 2. Kiểm kê toàn bộ nguồn dữ liệu

| Nguồn cục bộ | Đã có gì | Nhãn/định danh | Quan hệ với APK cục bộ | Kết luận |
|---|---|---|---|---|
| CICMalDroid dynamic 470 | 11.598 dòng, 470 trường + Class | Có mã Class; không có APK SHA/package/version từng dòng | Không có APK của bộ này trong dự án; không có khóa APK-nhãn đã xác minh | Chỉ giữ nghiên cứu động cũ; không biến thành corpus static |
| CICMalDroid syscall 139 | 11.598 dòng, 139 trường + Class | Có mã Class; thiếu định danh APK | Cùng vấn đề định danh; không thể đối chiếu binary | Không dùng để huấn luyện static_v2 |
| CICMalDroid static | 11.598 dòng, 50.621 cột kể cả cột chỉ số | Không có nhãn hoặc APK join key được xác minh | Cấm nối với Class theo vị trí dòng | Chưa đủ điều kiện supervised training |
| Android 2024-2025, Zenodo v1 | 58 dòng, 148 cột | 58 SHA-256 đúng định dạng, package/version và nhãn nhị phân do tác giả cung cấp | **0/58 SHA khớp bất kỳ APK cục bộ nào** | Chưa thể trích đủ schema32; giữ external-only |
| Synthetic baseline | 5.000 dòng tổng hợp và các bản sao bố cục | Nhãn được sinh bằng quy trình tổng hợp | Không phải 5.000 APK thực | Giữ demo synthetic; không tính vào corpus thật |
| APK tham khảo và fixture | 22 đường dẫn, 17 SHA nội dung khác nhau khi tính build | Nguồn kiểm thử upstream, mã nguồn tự tạo hoặc mock có provenance | Được kiểm tra riêng bên dưới | Chỉ kiểm chứng extractor, không có corpus malware thật |

[dataset_file_inventory.csv](dataset_file_inventory.csv) liệt kê đường dẫn/dung lượng/SHA của các bảng, NPZ và APK/archive dữ liệu, kể cả bản sao xử lý. Không cộng dòng CSV raw và processed thành mẫu độc lập. [dataset_sources.json](dataset_sources.json) ghi lại bốn nguồn chính và kiểm tra hash với kết quả inspection trước đây; tất cả khớp nguồn đã khóa.

### Nguồn chính thức và giới hạn bằng chứng

UNB công bố CICMalDroid có APK, log CopperDroid và các bảng static/dynamic. Số mẫu đã phân tích của ba nhóm mục tiêu được công bố là Benign 1.795, Banking 2.100, SMS 3.904. **Đây là số lượng phía nguồn, không phải số APK đã có trong dự án.** File CSV cục bộ có số đếm Class tương ứng, nhưng dự án chưa có codebook/manifest nhãn gắn APK hash để xác minh phép nối. Hash tệp khớp inspection cũ không thay thế checksum nguồn chính thức hoặc xác minh nhãn từng APK. [CICMalDroid 2020, UNB](https://www.unb.ca/cic/datasets/maldroid-2020.html).

Zenodo công bố CSV, không kèm 58 binary APK trong bản phát hành được kiểm tra. MD5 CSV cục bộ khớp giá trị công bố `92692cf3fbaeef184de3a5eb2ffe2006`. Đây là xác minh nguồn **CSV**, không phải xác minh nhãn hay binary đã hiện diện. [Bản ghi Zenodo](https://zenodo.org/records/18627925).

README của nguồn Zenodo nói 59 mẫu, gồm 38 malware/21 benign; file thực có 58 dòng, 38 malware/20 benign. Không tạo thêm dòng để khớp mô tả. Nhãn chỉ là benign/malware, chưa có nhãn Banking/SMS hay tiêu chí AV/family đầy đủ được xác minh. README nêu nguồn AndroZoo có API key; đợt này không truy cập API hoặc tải binary. [README của tác giả](https://zenodo.org/records/18627925/files/README.md?download=1).

## 3. Kiểm tra APK và quan hệ nhãn

[apk_path_inventory.csv](apk_path_inventory.csv) có toàn bộ 22 đường dẫn; [unique_apk_inventory.csv](unique_apk_inventory.csv) và [JSON tương ứng](unique_apk_inventory.json) có SHA đầy đủ, package/version, nguồn, độ đầy đủ và lỗi cho từng nội dung duy nhất.

### 3.1 Nhóm canonical: 9 nội dung, bỏ bản sao và build trung gian

| Nhóm/tệp | Bằng chứng nhận diện | Package; version code/name | Nhãn được chấp nhận ở mức nào? |
|---|---|---|---|
| Androguard Hello World | SHA `f427a0eb…637330b2` khớp provenance và bản sao migration | `de.rhab.helloworld`; `1` / `1.0` | Benign tham khảo upstream, không phải nhãn benchmark independently validated |
| 4 controlled_* APK | Từng SHA khớp `data/fixtures/static_v2/provenance.json`; có mã Java/XML/builder | Đều `org.preflight.fixtures`; `1` / `1.0` | App vô hại do dự án tạo, chỉ dành kiểm thử |
| benign_ai_photo mock | SHA khớp migration; manifest văn bản, không có DEX | `demo.lumina.photo`; không có version | Simulation, không cấp nhãn benign cho corpus thật từ tên file |
| fake_ai_trojan_accessibility mock | SHA khớp migration; manifest văn bản, không có DEX | `demo.fake.voice`; không có version | Simulation; **không phải mẫu Banking/SMS malware** |
| stealth_overlay_malware mock | SHA khớp migration; manifest văn bản, không có DEX | `demo.hidden.assistant`; không có version | Simulation; **không phải malware thật** |
| corrupted mock | SHA khớp migration nhưng không đọc được ZIP/manifest | Không quan sát được | Fixture lỗi, không có nhãn nghiên cứu |

Hello World được ghim ở commit `0c0af30ca6bd55d3d34aa10d7f32593cd091a483`; SHA/license/provenance đã lưu tại `data/raw/synthetic/PROVENANCE.md`. Tính benign tham khảo dựa trên nguồn test upstream đã có và ngữ cảnh mẫu, không phải suy từ tên file rồi gán binary label=0. Không có bảng nhãn benchmark độc lập cho mẫu này. [Nguồn upstream đã ghim](https://github.com/androguard/androguard/blob/0c0af30ca6bd55d3d34aa10d7f32593cd091a483/tests/data/APK/hello-world.apk).

### 3.2 Những phép nối bị từ chối

- `static row i → dynamic Class row i`: không có khóa được xác minh; số dòng bằng nhau không phải bằng chứng APK identity.
- `Class code → APK`: thiếu codebook và SHA/package mapping; đối chiếu số đếm chỉ là gợi ý nguồn, không xác minh ground truth của binary.
- `group_id` 64 ký tự trong các split CIC → SHA-256 APK: sai ngữ nghĩa. Group cũ là hash vector float32, không phải hash APK.
- `label_text=malware → Banking hoặc SMS`: nguồn không xác minh subtype; không suy từ permissions, package hoặc file_name.
- Tên file chứa malware/trojan → nhãn dương: các file demo là fixture tổng hợp, không phải bằng chứng nhãn.
- Các APK vô hại tự tạo → corpus benign độc lập: có cùng nguồn/mã mẫu và đã dùng để phát triển extractor; không đủ độc lập để đánh giá classifier.

[external_label_relationships.csv](external_label_relationships.csv) ghi đủ 58 dòng nhãn do tác giả báo cáo, SHA/package/version, định dạng SHA và kết quả match. Cả 58 đều chưa được nhận là APK-ground-truth pair cục bộ. Không dùng filename hoặc package gần giống để thay cho SHA match.

## 4. Trùng lặp, bản ký khác nhau và nguy cơ leakage

**22 đường dẫn → 17 SHA khác nhau**, tức có 5 bản sao dư. Cả năm tệp cũ đều có bản sao cùng bytes ở `data/raw_apks` và `data/raw/synthetic`; không được tính chúng như 10 mẫu độc lập.

Trong 17 nội dung, có 8 file build trung gian: 4 `unsigned.apk`, 4 `resources.apk`. Quan hệ với 4 controlled APK được xác minh bằng map entry name → SHA nội dung, không gán nguồn từ tên thư mục đơn thuần. Có **4 cặp payload giống nhau nhưng SHA toàn APK khác nhau** giữa bản unsigned và bản đã ký. Đây là quan hệ build/signing, không phải bằng chứng phát hiện repackaging độc hại.

Tất cả **12 nội dung thuộc controlled/build** dùng cùng package `org.preflight.fixtures`, version `1/1.0`, từ cùng builder. Không coi chúng là 12 ứng dụng/nhóm độc lập. Năm vector đầy đủ nếu tính cả unsigned chỉ còn **3 vector khác nhau**; hai vector dư là các bản của cùng payload. Hash vector không được dùng làm danh tính APK hoặc khóa nhãn.

Bằng chứng: [duplicate_and_leakage_assessment.json](duplicate_and_leakage_assessment.json), [complete_vector_duplicates.json](complete_vector_duplicates.json).

Không tạo split train/test mới ở Phase 11. Các fixture và Hello World đã được xem trong Phase 10, nên không được gọi là untouched classifier test. Chưa thể chứng minh không có leakage ở một corpus thực chưa có mặt. Phép so payload hiện tại chỉ nhận bản có entry giống nhau; không đủ phát hiện near-clone, obfuscation hoặc các phiên bản cùng family. Nhãn/package/hash trong bảng dynamic cũ không đủ để kiểm tra giao APK giữa nghiên cứu cũ và corpus tương lai.

## 5. Kết quả trích xuất thực tế bằng extractor hiện có

Chỉ chạy extractor trên 17 nội dung có nguồn kiểm thử/build được đối chiếu; không tải binary, không cài APK, không gọi model. Mỗi SHA được trích một lần, các đường dẫn alias không làm tăng N. Kết quả đầy đủ nằm trong [extractions/](extractions/) theo tên SHA-256. Tất cả UNKNOWN giữ `value=null`.

### 5.1 Phạm vi chính: 9 nội dung canonical

| Loại đầu vào | N | Manifest đọc được | Vector đủ 32 | Vector thiếu |
|---|---:|---:|---:|---:|
| Benign upstream tham khảo | 1 | 1 nhị phân | 1 | 0 |
| Controlled vô hại, đã ký | 4 | 4 nhị phân | 2 | 2 |
| Mock XML cũ | 3 | 3 văn bản | 0 | 3 |
| Mock ZIP hỏng | 1 | 0 | 0 | 1 |
| **Tổng** | **9** | **8, gồm 5 nhị phân + 3 XML fixture** | **3** | **6** |

Vì vậy không gọi 8 là “8 APK thực hợp lệ”. Chỉ 5 mẫu canonical có manifest/DEX nhị phân được đọc; 4 là fixture do dự án tạo. Hai controlled APK thiếu vector vì thiếu cấu hình Accessibility hoặc boolean resource có biến thể mâu thuẫn, không phải parser tự điền 0.

Có 4 nội dung canonical mang lỗi trích xuất: 3 mock thiếu DEX và 1 mock ZIP hỏng. Hai ca resource UNKNOWN không làm hỏng toàn manifest/DEX và có `errors=[]`, nhưng `vector_complete=false`; không được đồng nhất “không có exception” với “đầy đủ dữ liệu”.

### 5.2 Nếu tính thêm 8 file build trung gian

Tổng 17 SHA: 16 manifest đọc được, gồm 13 nhị phân/3 XML fixture; 1 không đọc được manifest; **5 vector đầy đủ, 12 thiếu**, 8 nội dung có extraction errors. Hai vector đầy đủ tăng thêm là unsigned copies, không làm tăng số ứng dụng độc lập. Bốn resources-only intermediates thiếu DEX nên không được xem là APK đủ dữ liệu.

### 5.3 UNKNOWN theo feature trên 9 canonical

| Nhóm feature | Số trường | Số mẫu UNKNOWN trên mỗi trường | Tỷ lệ |
|---|---:|---:|---:|
| 15 permission, 2 binding, exported count, cleartext explicit, 2 SDK | 21 | 1/9 | 11,11% |
| `accessibility_can_retrieve_content` | 1 | 5/9 | 55,56% |
| 10 method-ID DEX | 10 | 4/9 | 44,44% |

Tổng 66 ô UNKNOWN trên 288 vị trí của 9 đầu vào. [feature_unknown_frequency.csv](feature_unknown_frequency.csv) có đủ 32 trường cho hai cohort N=9 và N=17, kèm PRESENT/ABSENT/UNKNOWN và mẫu số. Đây là tỷ lệ trên fixture cố ý có lỗi, **không phải ước lượng độ thiếu trên APK ngoài thực tế**. Với corpus thực được chấp nhận N=0, chưa tính được tỷ lệ completeness theo lớp Benign/Banking/SMS.

### 5.4 Latency thực đo

| Đầu vào canonical | extract ms, một lượt |
|---|---:|
| controlled_benign | 3,37 |
| controlled_accessibility | 5,43 |
| controlled_missing_config | 4,22 |
| controlled_resource_variants | 4,71 |
| Hello World | 891,99 |
| benign_ai_photo mock | 1,07 |
| fake_ai_trojan mock | 1,25 |
| stealth_overlay mock | 1,30 |
| corrupted mock | 0,25 |

Median trên 9 canonical khoảng 3,37 ms, max 891,99 ms; không dùng median của nhiều fixture nhỏ/hỏng để quảng bá tốc độ APK thực. Thời gian đo hàm extract, không gồm đọc file/JSON/HTTP; có thể gồm khởi tạo thư viện lần đầu. Không phải p95/p99 production hoặc inference latency ML. File build có số đo riêng trong inventory.

## 6. Dữ liệu/định danh còn thiếu để có thể Go

1. **Binary APK thực của cả ba nhóm**, có quyền sử dụng cho nghiên cứu. Bảng feature/ID không thay thế binary. Không tự tải malware trong Phase 11.
2. **Manifest nhãn theo SHA-256 APK**: `sha256`, category Benign/Banking/SMS, nguồn, phiên bản nguồn, thời điểm/tiêu chí gán nhãn, bằng chứng family/AV hoặc codebook chính thức, license/quyền truy cập. Nhãn generic malware cần bằng chứng riêng trước khi tách subtype.
3. **Định danh lineage**: package/version, certificate fingerprint khi có, family/repackage/source cluster và ngày thu thập để group split. Metadata không được dùng làm feature học nhận diện nguồn/nhãn.
4. **Khóa nối chính thức cho CIC** nếu định dùng lại dữ liệu: APK hash ↔ JSON/log ↔ nhãn/category. Cần tác giả/nguồn chính thức xác minh, không dựng khóa từ thứ tự bảng hoặc hash vector.
5. **Tập đánh giá độc lập chưa bị dùng để thiết kế extractor/rules/classifier**, gồm benign AI và benign Accessibility/notification hợp lệ. Không dùng fixture để chứng minh FPR thấp hoặc chặn mọi app có Trợ năng.
6. **Kiểm kê UNKNOWN theo nguồn/lớp trên corpus mới**. Nếu loại APK thiếu dữ liệu, phải báo tỷ lệ bị loại và selection bias, không chỉ đánh giá phần dễ đọc; khi vận hành giữ ABSTAIN thay 0.

Giữ nguyên external CSV 58 dòng ở vai trò external-only. Nếu sau này được cung cấp binary theo đúng các SHA này và có đủ nhãn, dùng cùng extractor để đánh giá tương thích; không dùng chúng tune/ngưỡng rồi gọi là external validation. Không suy đoán hay bổ sung mẫu thứ 59.

## 7. Chiến lược split và đánh giá được đề nghị, chưa thực thi

Chưa tạo split từ 17 artifact hiện có. Sau khi có corpus đủ bằng chứng, khóa protocol **trước khi xem test**:

- Loại exact duplicates theo SHA, nhãn mâu thuẫn vào quarantine; nhóm theo package/phiên bản/lineage/family nguồn, kiểm tra payload và signer như bằng chứng bổ sung. Không random split theo dòng. Một signer có thể ký nhiều ứng dụng, nên không dùng signer đơn lẻ thay toàn bộ lineage.
- Ưu tiên temporal/source holdout; tỷ lệ khởi điểm khoảng **60% train, 20% calibration, 20% internal test** theo nhóm. Tỷ lệ được điều chỉnh vì số nhóm/coverage trước khi khóa, không điều chỉnh để làm đẹp điểm test. External từ nguồn độc lập để riêng hoàn toàn.
- Hyperparameter selection chỉ trong train bằng grouped CV; preprocessing đặt trong từng fold. Sau khi chọn cấu hình, fit final trên train, chọn threshold bằng calibration, rồi **giữ nguyên cả model và threshold** khi chấm test một lần. Không refit thêm calibration sau chọn threshold mà chưa có quy trình calibration mới hợp lệ.
- Có thể đối chiếu LR, RF, XGBoost và LightGBM như các candidate đã có trong dự án; chưa chọn thuật toán tốt nhất cho static32. GPU không bù được nhãn hoặc định danh thiếu; hiện không có cơ sở train bất kỳ candidate nào.
- Ưu tiên Recall/FNR theo Banking và SMS, đồng thời FPR/precision trên benign; báo PR-AUC, ROC-AUC, confusion matrix và khoảng tin cậy. Báo riêng false positives của benign AI/Accessibility và tỷ lệ UNKNOWN/ABSTAIN trên toàn cohort. Không chỉ báo metric trên phần được parser đọc dễ dàng.
- Mốc lập kế hoạch cho **test độc lập**, không phải số đã có: khoảng ≥1.000 benign và ≥300 mỗi subtype nếu muốn đánh giá FPR/recall có ý nghĩa hơn test rất nhỏ. Đây không phải cỡ mẫu tối ưu đã chứng minh hay bảo đảm chất lượng; cỡ mẫu chính thức phải gắn mục tiêu FPR/FNR, độ rộng khoảng tin cậy và số nhóm độc lập. Development/calibration cần các nhóm riêng, không lấy lại fixture hoặc test đã xem để đủ quota.

Không dùng kết quả test LightGBM dynamic 470 để chọn threshold/model static32. Các split cũ vẫn được bảo tồn, nhưng không thể đối chiếu APK identity của chúng khi thiếu APK hash.

Cơ sở minh họa cho mốc thu thập: với giả định lập kế hoạch tỷ lệ lỗi `p=0,05`, công thức xấp xỉ `n ≈ 1,96² × p × (1−p) / e²` cho khoảng 812 quan sát nếu sai số mong muốn `e=0,015`, và 292 nếu `e=0,025`. Vì vậy 1.000 benign/300 mỗi subtype là các mốc dự trù dễ diễn giải, **không phải kết quả mô hình hoặc ngưỡng sẵn sàng đã kiểm định**. Công thức giả định quan sát độc lập; các phiên bản/app cùng family làm giảm cỡ mẫu hiệu dụng. Khi có kết quả thật, dùng khoảng Wilson/exact phù hợp và đánh giá theo nhóm. [NIST: khoảng tin cậy cho tỷ lệ](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm).

## 8. Phương án thực tế cho MVP cuộc thi

**Giữ demo hiện có và trình bày phạm vi trung thực**:

1. API/UI đang hoạt động vẫn là demo synthetic_v1, không đổi model hoặc claim thành classifier APK thật. Các benchmark real_v2 là nghiên cứu trace động riêng và không nối vào scanner static32.
2. Dùng CLI/dev API static_v2 đã có để minh họa APK benign, Accessibility vô hại, cấu hình thiếu và UNKNOWN có bằng chứng. Đây là phần kỹ thuật đã chạy thật, có thể review mà không cần bổ sung malware binary.
3. Phần thuyết trình phân biệt rõ “trích xuất tĩnh/kiểm tra bằng chứng”, “chính sách cảnh báo hoặc tạm dừng khi thiếu dữ liệu” và “phân loại ML có ground truth”. Nếu cần một policy dựa trên feature thật cho MVP, phải được review riêng, minh bạch theo quy tắc và không gắn các chỉ báo đơn lẻ thành khẳng định malware. Phase 11 chưa triển khai policy đó.
4. Dùng báo cáo readiness và kế hoạch thu thập nhãn làm bằng chứng quản trị dữ liệu; không lấy fixture giả mạo tên AI hoặc CSV thiếu APK để tạo thành tích F1/FPR.

Đây là hướng có thể demo bằng các tài nguyên đã được phép sử dụng. Nó không thay thế việc cần corpus thực trước khi huấn luyện classifier hoặc tích hợp ngân hàng.

## 9. Tái lập và bảo tồn

```powershell
.\.venv\Scripts\python.exe -m scripts.audit_apk_readiness
```

Script chỉ ghi bộ báo cáo `reports/static_v2_readiness`; xác minh nguồn bằng SHA, đối chiếu metadata, trích xuất một lượt mỗi SHA được chấp nhận về nguồn, không nạp ONNX/joblib hoặc gọi train. Không sửa các tập train/test hoặc kiểm định lại benchmark. Các thống kê này là audit/extraction, không phải kết quả huấn luyện.

[readiness_summary.json](readiness_summary.json) ghi quyết định và số đếm; [preservation_evidence.json](preservation_evidence.json) lưu hash trước/sau của **588 tệp hiện có**, tất cả khớp. API/frontend, schema/extractor đã duyệt, các báo cáo Phase 9/10, dữ liệu, notebook và model cũ được giữ nguyên. Log/cache đang hoạt động và khóa ký fixture không phải nội dung của snapshot này. Năm nhóm nhãn không rõ đã bị từ chối; không download binary và không thực thi APK.

**Dừng tại báo cáo để chờ phê duyệt. NO-GO cho real-data training; không có bước huấn luyện hoặc kích hoạt tiếp theo được thực hiện.**
