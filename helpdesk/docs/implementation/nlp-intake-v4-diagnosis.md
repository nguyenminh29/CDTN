# Chẩn đoán NLP v4 từ artifact đã seal

Run chẩn đoán: **NLP-V4-DIAG-20261128-01**, 28/11/2026. Phân tích tĩnh NLP-V4-20261128-02; không inference lại, không mở test, không thay nhãn/reference/threshold/policy/sản phẩm. Kết luận lịch sử **VALIDATION_FAILED_KEEP_V1_STOP_SEARCH** giữ nguyên; P10-04 IN_PROGRESS, 50/51, G6/quality OPEN.

## 1. Phạm vi, căn cứ và độ tin cậy

Theo yêu cầu chẩn đoán mới (D-49), D-48/D-48-C1, D-01/ARCH-01 và quy tắc local/mirror. Đọc START_HERE/README/00, file10 (baseline/dependency/gate/nhật ký/decision), research03 mục8, 01 mục4/5.3–5.4, 05 mục16, 09 mục4/5/7 và báo cáo kiến trúc mục7–9; skill preflight/verify-change. P2 chức năng DONE/G1 và kết quả D48 là đầu vào lịch sử, không tái nghiệm thu chất lượng. Artifact validation/nhãn/seal đủ chẩn đoán; thiếu adjudication IT độc lập và counterfactual để tách model/reference/template. Không mở ARCH migration; app/nlp vẫn là đường dẫn chuyển tiếp, experiment cô lập ngoài app.

Quyền ghi: chỉ tài liệu này, evidence run mới và thêm nhật ký/decision file10. Hash bảo vệ trước/sau bao gồm backend/app, configs, toàn bộ dataset/experiment v4 và evidence run02. Không tuyên bố hash toàn ổ hoặc kiểm DB đang chạy. `historical-seal-checks.json` đối chiếu từng file trong manifest run02, dataset manifest, prediction seal và seal→manifest. Đây là kiểm bytes mới, không phải chạy lại oracle NLP. Script chỉ import thư viện chuẩn; mọi trace trong hồ sơ mới là bản trích có nguồn, không sửa artifact cũ.

## 2. Đối chiếu mẫu và phương pháp

| Method | Auto /120 | Correct eligible /120 | Composite /auto |
|---|---|---|---|
| v1 | 1 | 1 | 0/1 |
| A-local | 68 | 52 | 16/68 |
| V4-R500-S75-M12 | 28 | 24 | 4/28 |
| V4-R500-S75-M12+questions | 24 | 24 | 0/24 |

Đếm trực tiếp nhãn khóa: **72 gold-eligible /36 incident groups**, 48 gold-review /24 groups. V4 và V4+questions cùng đúng tự động **24/72 /12 groups**; phần còn lại **48/72 /24 groups**. Không có trường hợp gold-eligible auto sai trong 48 này: tất cả bị giữ review. Hai tập 48 (gold-review và eligible bỏ lỡ) khác nhau. 24 đúng được liệt kê dưới; toàn bộ72 có input/gold/output bốn phương pháp trong `gold-eligible-72.jsonl`.

| ID | Group | Task; skill#ID@level | v1 / A correct eligible |
|---|---|---|---|
| V4-validation-LAN_CONNECTION-2-1 | V4-validation-LAN_CONNECTION-2 | LAN_CONNECTION; LAN_TCPIP#2@3 | 0 / 1 |
| V4-validation-LAN_CONNECTION-2-2 | V4-validation-LAN_CONNECTION-2 | LAN_CONNECTION; LAN_TCPIP#2@3 | 0 / 1 |
| V4-validation-VPN_ACCESS-1-1 | V4-validation-VPN_ACCESS-1 | VPN_ACCESS; WIFI_VPN#3@3 | 0 / 0 |
| V4-validation-VPN_ACCESS-1-2 | V4-validation-VPN_ACCESS-1 | VPN_ACCESS; WIFI_VPN#3@3 | 0 / 0 |
| V4-validation-VPN_ACCESS-2-1 | V4-validation-VPN_ACCESS-2 | VPN_ACCESS; WIFI_VPN#3@3 | 0 / 1 |
| V4-validation-VPN_ACCESS-2-2 | V4-validation-VPN_ACCESS-2 | VPN_ACCESS; WIFI_VPN#3@3 | 0 / 1 |
| V4-validation-VPN_ACCESS-3-1 | V4-validation-VPN_ACCESS-3 | VPN_ACCESS; WIFI_VPN#3@3 | 0 / 1 |
| V4-validation-VPN_ACCESS-3-2 | V4-validation-VPN_ACCESS-3 | VPN_ACCESS; WIFI_VPN#3@3 | 0 / 1 |
| V4-validation-DNS_RESOLUTION-1-1 | V4-validation-DNS_RESOLUTION-1 | DNS_RESOLUTION; DNS_CONNECTIVITY#4@3 | 0 / 1 |
| V4-validation-DNS_RESOLUTION-1-2 | V4-validation-DNS_RESOLUTION-1 | DNS_RESOLUTION; DNS_CONNECTIVITY#4@3 | 0 / 1 |
| V4-validation-PC_CHECK-3-1 | V4-validation-PC_CHECK-3 | PC_CHECK; PC_HARDWARE#5@3 | 0 / 1 |
| V4-validation-PC_CHECK-3-2 | V4-validation-PC_CHECK-3 | PC_CHECK; PC_HARDWARE#5@3 | 0 / 1 |
| V4-validation-PRINT_DEVICE-1-1 | V4-validation-PRINT_DEVICE-1 | PRINT_DEVICE; PRINTER_SUPPORT#6@2 | 0 / 1 |
| V4-validation-PRINT_DEVICE-1-2 | V4-validation-PRINT_DEVICE-1 | PRINT_DEVICE; PRINTER_SUPPORT#6@2 | 0 / 1 |
| V4-validation-PRINT_DEVICE-2-1 | V4-validation-PRINT_DEVICE-2 | PRINT_DEVICE; PRINTER_SUPPORT#6@2 | 0 / 1 |
| V4-validation-PRINT_DEVICE-2-2 | V4-validation-PRINT_DEVICE-2 | PRINT_DEVICE; PRINTER_SUPPORT#6@2 | 0 / 1 |
| V4-validation-APP_SUPPORT-1-1 | V4-validation-APP_SUPPORT-1 | APP_SUPPORT; APP_SUPPORT#8@3 | 0 / 1 |
| V4-validation-APP_SUPPORT-1-2 | V4-validation-APP_SUPPORT-1 | APP_SUPPORT; APP_SUPPORT#8@3 | 0 / 1 |
| V4-validation-ACCESS_PERMISSION-1-1 | V4-validation-ACCESS_PERMISSION-1 | ACCESS_PERMISSION; PERMISSION_SUPPORT#10@3 | 0 / 1 |
| V4-validation-ACCESS_PERMISSION-1-2 | V4-validation-ACCESS_PERMISSION-1 | ACCESS_PERMISSION; PERMISSION_SUPPORT#10@3 | 0 / 1 |
| V4-validation-EMAIL_SERVICE-1-1 | V4-validation-EMAIL_SERVICE-1 | EMAIL_SERVICE; EMAIL_SUPPORT#11@3 | 0 / 1 |
| V4-validation-EMAIL_SERVICE-1-2 | V4-validation-EMAIL_SERVICE-1 | EMAIL_SERVICE; EMAIL_SUPPORT#11@3 | 0 / 1 |
| V4-validation-COLLAB_SERVICE-3-1 | V4-validation-COLLAB_SERVICE-3 | COLLAB_SERVICE; COLLAB_SUPPORT#12@3 | 0 / 1 |
| V4-validation-COLLAB_SERVICE-3-2 | V4-validation-COLLAB_SERVICE-3 | COLLAB_SERVICE; COLLAB_SUPPORT#12@3 | 0 / 1 |

## 3. Phân loại 48 mẫu: bước mất đúng đầu tiên

Mỗi ID có đúng một nguyên nhân chính theo thứ tự pipeline: assertion → retrieval/score → chọn task → mapping → completeness/gate. Nguyên nhân phụ không cộng vào tổng; số nhóm là distinct incident_group_id trong từng bucket. Hai paraphrase cùng nhóm không được coi là hai sự cố; ở đây các bucket không giao nhau cả theo nhóm.

| Nguyên nhân chính | Mẫu /48 | Nhóm /24 |
|---|---|---|
| ASSERTION_MENTION | 14 | 7 |
| SCORE_BELOW_GATE | 34 | 17 |

Không có thiếu mapping, thiếu thông tin input, lỗi min_level hay phủ định/healthy bị hiểu thành sự cố làm nguyên nhân chính trong 48. Không có task sai được chọn/auto trong 48. Có nhầm top ranking phụ ở PRINT_DEVICE-3 và IDENTITY_LOGIN-1 (4 mẫu/2 nhóm), nhưng v4 vẫn xét score task có assertion, không tự lấy top1. Không cộng4 vào48 lần nữa. Mọi conditional_margin trong retrieval của48 là null (chỉ một task SUPPORTED), nên LOW_MARGIN không phải điểm nghẽn ở đây. Không suy null margin thành0 hoặc1.

MENTION chứng minh parser không công nhận assertion; source method_v4.py dùng từ vựng FAULT hữu hạn. “biến dạng”, “tự đóng”, “xuất số âm thành chuỗi”, “gửi nhiều xác nhận” có mô tả bất thường nhưng thiếu trigger phù hợp. “Proxy yêu cầu đăng nhập…” còn có nghi vấn nhãn vì authentication có thể hợp lệ nếu chưa nêu lặp bất thường rõ. LOW_SCORE chứng minh gate giữ mẫu theo tiêu chí hiện hành, không chứng minh gate nên cho qua. 34 score thấp không đủ tách nguyên nhân reference/model/query bằng tương quan.

### Chi tiết từng ID trong48

Mỗi record JSON giữ toàn bộ ranking, reference_id, evidence offsets, guards của cả hai v4 và v1/A. Bảng và mục sau trích phần quyết định; score được làm tròn khi trình bày, JSON giữ số gốc. N/A nghĩa không có trace retrieval, không phải score0. Gold rationale là nhãn synthetic chưa xác minh IT; policy là căn cứ skill/min_level, không tự chứng minh nhãn task đúng.

#### V4-validation-LAN_CONNECTION-1-1

- Group: `V4-validation-LAN_CONNECTION-1`. Input: “LAN chỉ mất gói với gói tin kích thước lớn qua converter. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **LAN_CONNECTION**, LAN_TCPIP#2@3. Evidence nhãn: ["LAN chỉ mất gói với gói tin kích thước lớn qua converter"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.LAN_CONNECTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "LAN_CONNECTION", "status": "SUPPORTED", "quote": "Mô tả: LAN chỉ mất gói với gói tin kích thước lớn qua converter", "start": 36, "end": 99}].
- Ranking (top3): LAN_CONNECTION=0.688784 [V4-REF-LAN_CONNECTION-9-1], VPN_ACCESS=0.522258 [V4-REF-VPN_ACCESS-3-2], NETWORK_BASIC=0.490468 [V4-REF-NETWORK_BASIC-19-1]; score gold=0.688784; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.688784 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.544300377368927; margin=0.16494044661521912.
- A-local cùng ID: task=['LAN_CONNECTION'], skills=LAN_TCPIP#2@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-LAN_CONNECTION-1-2

- Group: `V4-validation-LAN_CONNECTION-1`. Input: “LAN chỉ mất gói với gói tin kích thước lớn qua converter. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **LAN_CONNECTION**, LAN_TCPIP#2@3. Evidence nhãn: ["LAN chỉ mất gói với gói tin kích thước lớn qua converter"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.LAN_CONNECTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "LAN_CONNECTION", "status": "SUPPORTED", "quote": "Mô tả: LAN chỉ mất gói với gói tin kích thước lớn qua converter", "start": 33, "end": 96}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 143, "end": 168}].
- Ranking (top3): LAN_CONNECTION=0.688784 [V4-REF-LAN_CONNECTION-9-1], VPN_ACCESS=0.522258 [V4-REF-VPN_ACCESS-3-2], NETWORK_BASIC=0.490468 [V4-REF-NETWORK_BASIC-19-1]; score gold=0.688784; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.688784 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.516535758972168; margin=0.07596391439437866.
- A-local cùng ID: task=['LAN_CONNECTION'], skills=LAN_TCPIP#2@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-LAN_CONNECTION-3-1

- Group: `V4-validation-LAN_CONNECTION-3`. Input: “LAN không thương lượng lại tốc độ sau rút cắm bộ chuyển đổi. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **LAN_CONNECTION**, LAN_TCPIP#2@3. Evidence nhãn: ["LAN không thương lượng lại tốc độ sau rút cắm bộ chuyển đổi"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.LAN_CONNECTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "LAN_CONNECTION", "status": "SUPPORTED", "quote": "Mô tả: LAN không thương lượng lại tốc độ sau rút cắm bộ chuyển đổi", "start": 36, "end": 102}].
- Ranking (top3): LAN_CONNECTION=0.720547 [V4-REF-LAN_CONNECTION-18-1], VPN_ACCESS=0.592520 [V4-REF-VPN_ACCESS-18-1], NETWORK_BASIC=0.526525 [V4-REF-NETWORK_BASIC-19-1]; score gold=0.720547; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.720547 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5803120732307434; margin=0.21632236242294312.
- A-local cùng ID: task=['LAN_CONNECTION'], skills=LAN_TCPIP#2@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-LAN_CONNECTION-3-2

- Group: `V4-validation-LAN_CONNECTION-3`. Input: “LAN không thương lượng lại tốc độ sau rút cắm bộ chuyển đổi. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **LAN_CONNECTION**, LAN_TCPIP#2@3. Evidence nhãn: ["LAN không thương lượng lại tốc độ sau rút cắm bộ chuyển đổi"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.LAN_CONNECTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "LAN_CONNECTION", "status": "SUPPORTED", "quote": "Mô tả: LAN không thương lượng lại tốc độ sau rút cắm bộ chuyển đổi", "start": 33, "end": 99}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 146, "end": 171}].
- Ranking (top3): LAN_CONNECTION=0.720547 [V4-REF-LAN_CONNECTION-18-1], VPN_ACCESS=0.592520 [V4-REF-VPN_ACCESS-18-1], NETWORK_BASIC=0.526525 [V4-REF-NETWORK_BASIC-19-1]; score gold=0.720547; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.720547 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5636190176010132; margin=0.14174553751945496.
- A-local cùng ID: task=['LAN_CONNECTION'], skills=LAN_TCPIP#2@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-DNS_RESOLUTION-2-1

- Group: `V4-validation-DNS_RESOLUTION-2`. Input: “DNS split horizon trả địa chỉ ngoài cho trang nội bộ. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **DNS_RESOLUTION**, DNS_CONNECTIVITY#4@3. Evidence nhãn: ["DNS split horizon trả địa chỉ ngoài cho trang nội bộ"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.DNS_RESOLUTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "DNS_RESOLUTION", "status": "MENTION", "quote": "Mô tả: DNS split horizon trả địa chỉ ngoài cho trang nội bộ", "start": 36, "end": 95}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.529514491558075; margin=0.08181178569793701.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-DNS_RESOLUTION-2-2

- Group: `V4-validation-DNS_RESOLUTION-2`. Input: “DNS split horizon trả địa chỉ ngoài cho trang nội bộ. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **DNS_RESOLUTION**, DNS_CONNECTIVITY#4@3. Evidence nhãn: ["DNS split horizon trả địa chỉ ngoài cho trang nội bộ"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.DNS_RESOLUTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "DNS_RESOLUTION", "status": "MENTION", "quote": "Mô tả: DNS split horizon trả địa chỉ ngoài cho trang nội bộ", "start": 33, "end": 92}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 139, "end": 164}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.4995943605899811; margin=0.03984791040420532.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-DNS_RESOLUTION-3-1

- Group: `V4-validation-DNS_RESOLUTION-3`. Input: “DNS resolver cục bộ không làm mới sau khi laptop đổi mạng. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **DNS_RESOLUTION**, DNS_CONNECTIVITY#4@3. Evidence nhãn: ["DNS resolver cục bộ không làm mới sau khi laptop đổi mạng"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.DNS_RESOLUTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "DNS_RESOLUTION", "status": "SUPPORTED", "quote": "Mô tả: DNS resolver cục bộ không làm mới sau khi laptop đổi mạng", "start": 36, "end": 100}].
- Ranking (top3): DNS_RESOLUTION=0.729162 [V4-REF-DNS_RESOLUTION-17-2], VPN_ACCESS=0.635230 [V4-REF-VPN_ACCESS-9-2], LAN_CONNECTION=0.593032 [V4-REF-LAN_CONNECTION-16-1]; score gold=0.729162; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.729162 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5578230619430542; margin=0.051048457622528076.
- A-local cùng ID: task=['DNS_RESOLUTION'], skills=DNS_CONNECTIVITY#4@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-DNS_RESOLUTION-3-2

- Group: `V4-validation-DNS_RESOLUTION-3`. Input: “DNS resolver cục bộ không làm mới sau khi laptop đổi mạng. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **DNS_RESOLUTION**, DNS_CONNECTIVITY#4@3. Evidence nhãn: ["DNS resolver cục bộ không làm mới sau khi laptop đổi mạng"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.DNS_RESOLUTION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "DNS_RESOLUTION", "status": "SUPPORTED", "quote": "Mô tả: DNS resolver cục bộ không làm mới sau khi laptop đổi mạng", "start": 33, "end": 97}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 144, "end": 169}].
- Ranking (top3): DNS_RESOLUTION=0.729162 [V4-REF-DNS_RESOLUTION-17-2], VPN_ACCESS=0.635230 [V4-REF-VPN_ACCESS-9-2], LAN_CONNECTION=0.593032 [V4-REF-LAN_CONNECTION-16-1]; score gold=0.729162; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.729162 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.53911954164505; margin=0.035209476947784424.
- A-local cùng ID: task=['DNS_RESOLUTION'], skills=DNS_CONNECTIVITY#4@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-NETWORK_BASIC-1-1

- Group: `V4-validation-NETWORK_BASIC-1`. Input: “Proxy yêu cầu đăng nhập sau mỗi lần mở tab. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **NETWORK_BASIC**, NET_BASIC#1@3. Evidence nhãn: ["Proxy yêu cầu đăng nhập sau mỗi lần mở tab"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.NETWORK_BASIC.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "NETWORK_BASIC", "status": "MENTION", "quote": "Mô tả: Proxy yêu cầu đăng nhập sau mỗi lần mở tab", "start": 36, "end": 85}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6214983463287354; margin=0.150007963180542.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-NETWORK_BASIC-1-2

- Group: `V4-validation-NETWORK_BASIC-1`. Input: “Proxy yêu cầu đăng nhập sau mỗi lần mở tab. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **NETWORK_BASIC**, NET_BASIC#1@3. Evidence nhãn: ["Proxy yêu cầu đăng nhập sau mỗi lần mở tab"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.NETWORK_BASIC.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "NETWORK_BASIC", "status": "MENTION", "quote": "Mô tả: Proxy yêu cầu đăng nhập sau mỗi lần mở tab", "start": 33, "end": 82}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 129, "end": 154}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6239758729934692; margin=0.15895548462867737.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-NETWORK_BASIC-2-1

- Group: `V4-validation-NETWORK_BASIC-2`. Input: “Internet chỉ không tải được nội dung từ CDN của nhà cung cấp. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **NETWORK_BASIC**, NET_BASIC#1@3. Evidence nhãn: ["Internet chỉ không tải được nội dung từ CDN của nhà cung cấp"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.NETWORK_BASIC.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "NETWORK_BASIC", "status": "SUPPORTED", "quote": "Mô tả: Internet chỉ không tải được nội dung từ CDN của nhà cung cấp", "start": 36, "end": 103}].
- Ranking (top3): NETWORK_BASIC=0.541337 [V4-REF-NETWORK_BASIC-15-1], APP_SUPPORT=0.515057 [V4-REF-APP_SUPPORT-8-1], VPN_ACCESS=0.513958 [V4-REF-VPN_ACCESS-11-1]; score gold=0.541337; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.541337 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.44222956895828247; margin=0.009167611598968506.
- A-local cùng ID: task=['NETWORK_BASIC'], skills=NET_BASIC#1@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-NETWORK_BASIC-2-2

- Group: `V4-validation-NETWORK_BASIC-2`. Input: “Internet chỉ không tải được nội dung từ CDN của nhà cung cấp. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **NETWORK_BASIC**, NET_BASIC#1@3. Evidence nhãn: ["Internet chỉ không tải được nội dung từ CDN của nhà cung cấp"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.NETWORK_BASIC.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "NETWORK_BASIC", "status": "SUPPORTED", "quote": "Mô tả: Internet chỉ không tải được nội dung từ CDN của nhà cung cấp", "start": 33, "end": 100}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 147, "end": 172}].
- Ranking (top3): NETWORK_BASIC=0.541337 [V4-REF-NETWORK_BASIC-15-1], APP_SUPPORT=0.515057 [V4-REF-APP_SUPPORT-8-1], VPN_ACCESS=0.513958 [V4-REF-VPN_ACCESS-11-1]; score gold=0.541337; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.541337 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.4661504030227661; margin=0.0825677216053009.
- A-local cùng ID: task=['NETWORK_BASIC'], skills=NET_BASIC#1@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-NETWORK_BASIC-3-1

- Group: `V4-validation-NETWORK_BASIC-3`. Input: “Proxy PAC có đường dẫn tệp đã bị đổi tên. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **NETWORK_BASIC**, NET_BASIC#1@3. Evidence nhãn: ["Proxy PAC có đường dẫn tệp đã bị đổi tên"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.NETWORK_BASIC.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "NETWORK_BASIC", "status": "SUPPORTED", "quote": "Mô tả: Proxy PAC có đường dẫn tệp đã bị đổi tên", "start": 36, "end": 83}].
- Ranking (top3): NETWORK_BASIC=0.716712 [V4-REF-NETWORK_BASIC-1-1], EMAIL_SERVICE=0.531029 [V4-REF-EMAIL_SERVICE-7-1], VPN_ACCESS=0.501257 [V4-REF-VPN_ACCESS-17-1]; score gold=0.716712; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.716712 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=['NETWORK_BASIC'], skills=NET_BASIC#1@3, auto=True, correct eligible=1, guards=[]. Raw category score=0.7863748073577881; margin=0.3590240776538849.
- A-local cùng ID: task=['NETWORK_BASIC'], skills=NET_BASIC#1@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-NETWORK_BASIC-3-2

- Group: `V4-validation-NETWORK_BASIC-3`. Input: “Proxy PAC có đường dẫn tệp đã bị đổi tên. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **NETWORK_BASIC**, NET_BASIC#1@3. Evidence nhãn: ["Proxy PAC có đường dẫn tệp đã bị đổi tên"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.NETWORK_BASIC.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "NETWORK_BASIC", "status": "SUPPORTED", "quote": "Mô tả: Proxy PAC có đường dẫn tệp đã bị đổi tên", "start": 33, "end": 80}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 127, "end": 152}].
- Ranking (top3): NETWORK_BASIC=0.716712 [V4-REF-NETWORK_BASIC-1-1], EMAIL_SERVICE=0.531029 [V4-REF-EMAIL_SERVICE-7-1], VPN_ACCESS=0.501257 [V4-REF-VPN_ACCESS-17-1]; score gold=0.716712; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.716712 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.7394444942474365; margin=0.28966963291168213.
- A-local cùng ID: task=['NETWORK_BASIC'], skills=NET_BASIC#1@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-PC_CHECK-1-1

- Group: `V4-validation-PC_CHECK-1`. Input: “Laptop vỏ đáy biến dạng sau va đập. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **PC_CHECK**, PC_HARDWARE#5@3. Evidence nhãn: ["Laptop vỏ đáy biến dạng sau va đập"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.PC_CHECK.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "PC_CHECK", "status": "MENTION", "quote": "Mô tả: Laptop vỏ đáy biến dạng sau va đập", "start": 36, "end": 77}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6047317981719971; margin=0.141228586435318.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-PC_CHECK-1-2

- Group: `V4-validation-PC_CHECK-1`. Input: “Laptop vỏ đáy biến dạng sau va đập. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **PC_CHECK**, PC_HARDWARE#5@3. Evidence nhãn: ["Laptop vỏ đáy biến dạng sau va đập"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.PC_CHECK.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "PC_CHECK", "status": "MENTION", "quote": "Mô tả: Laptop vỏ đáy biến dạng sau va đập", "start": 33, "end": 74}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 121, "end": 146}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6499010920524597; margin=0.2109518051147461.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-PC_CHECK-2-1

- Group: `V4-validation-PC_CHECK-2`. Input: “Máy tính cổng HDMI bị lỏng chân hàn. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **PC_CHECK**, PC_HARDWARE#5@3. Evidence nhãn: ["Máy tính cổng HDMI bị lỏng chân hàn"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.PC_CHECK.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "PC_CHECK", "status": "SUPPORTED", "quote": "Mô tả: Máy tính cổng HDMI bị lỏng chân hàn", "start": 36, "end": 78}].
- Ranking (top3): PC_CHECK=0.658342 [V4-REF-PC_CHECK-7-1], LAN_CONNECTION=0.588147 [V4-REF-LAN_CONNECTION-8-2], NETWORK_BASIC=0.558294 [V4-REF-NETWORK_BASIC-13-2]; score gold=0.658342; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.658342 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5799040794372559; margin=0.16816085577011108.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-PC_CHECK-2-2

- Group: `V4-validation-PC_CHECK-2`. Input: “Máy tính cổng HDMI bị lỏng chân hàn. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **PC_CHECK**, PC_HARDWARE#5@3. Evidence nhãn: ["Máy tính cổng HDMI bị lỏng chân hàn"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.PC_CHECK.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "PC_CHECK", "status": "SUPPORTED", "quote": "Mô tả: Máy tính cổng HDMI bị lỏng chân hàn", "start": 33, "end": 75}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 122, "end": 147}].
- Ranking (top3): PC_CHECK=0.658342 [V4-REF-PC_CHECK-7-1], LAN_CONNECTION=0.588147 [V4-REF-LAN_CONNECTION-8-2], NETWORK_BASIC=0.558294 [V4-REF-NETWORK_BASIC-13-2]; score gold=0.658342; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.658342 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.568263053894043; margin=0.14475667476654053.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-PRINT_DEVICE-3-1

- Group: `V4-validation-PRINT_DEVICE-3`. Input: “Máy in nút hủy lệnh trên bảng điều khiển bị liệt. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **PRINT_DEVICE**, PRINTER_SUPPORT#6@2. Evidence nhãn: ["Máy in nút hủy lệnh trên bảng điều khiển bị liệt"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.PRINT_DEVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "PRINT_DEVICE", "status": "SUPPORTED", "quote": "Mô tả: Máy in nút hủy lệnh trên bảng điều khiển bị liệt", "start": 36, "end": 91}].
- Ranking (top3): PC_CHECK=0.670006 [V4-REF-PC_CHECK-12-1], PRINT_DEVICE=0.581041 [V4-REF-PRINT_DEVICE-16-1], IDENTITY_LOGIN=0.551180 [V4-REF-IDENTITY_LOGIN-13-1]; score gold=0.581041; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.581041 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported. Ranking top1 là PC_CHECK (0.670006); đây là nhầm ranking phụ, không phải task sai được auto/chọn.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5321208238601685; margin=0.06494039297103882.
- A-local cùng ID: task=['PRINT_DEVICE'], skills=PRINTER_SUPPORT#6@2, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-PRINT_DEVICE-3-2

- Group: `V4-validation-PRINT_DEVICE-3`. Input: “Máy in nút hủy lệnh trên bảng điều khiển bị liệt. Mình gặp hiện tượng này, nhờ IT xem giúp nhé.Email vẫn gửi nhận bình thường.”
- Mong đợi: **PRINT_DEVICE**, PRINTER_SUPPORT#6@2. Evidence nhãn: ["Máy in nút hủy lệnh trên bảng điều khiển bị liệt"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.PRINT_DEVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "PRINT_DEVICE", "status": "SUPPORTED", "quote": "Mô tả: Máy in nút hủy lệnh trên bảng điều khiển bị liệt", "start": 33, "end": 88}, {"task": "EMAIL_SERVICE", "status": "HEALTHY", "quote": "Email vẫn gửi nhận bình thường", "start": 135, "end": 165}].
- Ranking (top3): PC_CHECK=0.670006 [V4-REF-PC_CHECK-12-1], PRINT_DEVICE=0.581041 [V4-REF-PRINT_DEVICE-16-1], IDENTITY_LOGIN=0.551180 [V4-REF-IDENTITY_LOGIN-13-1]; score gold=0.581041; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.581041 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported. Ranking top1 là PC_CHECK (0.670006); đây là nhầm ranking phụ, không phải task sai được auto/chọn.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5441918969154358; margin=0.02412480115890503.
- A-local cùng ID: task=['PRINT_DEVICE'], skills=PRINTER_SUPPORT#6@2, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-OS_SUPPORT-1-1

- Group: `V4-validation-OS_SUPPORT-1`. Input: “Windows driver cảm biến vân tay mất nhận dạng. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **OS_SUPPORT**, OS_SUPPORT#7@3. Evidence nhãn: ["Windows driver cảm biến vân tay mất nhận dạng"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.OS_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "OS_SUPPORT", "status": "SUPPORTED", "quote": "Mô tả: Windows driver cảm biến vân tay mất nhận dạng", "start": 36, "end": 88}].
- Ranking (top3): OS_SUPPORT=0.743384 [V4-REF-OS_SUPPORT-17-2], APP_SUPPORT=0.547266 [V4-REF-APP_SUPPORT-13-2], PC_CHECK=0.543859 [V4-REF-PC_CHECK-4-2]; score gold=0.743384; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.743384 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6606238484382629; margin=0.17006653547286987.
- A-local cùng ID: task=['OS_SUPPORT'], skills=OS_SUPPORT#7@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-OS_SUPPORT-1-2

- Group: `V4-validation-OS_SUPPORT-1`. Input: “Windows driver cảm biến vân tay mất nhận dạng. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **OS_SUPPORT**, OS_SUPPORT#7@3. Evidence nhãn: ["Windows driver cảm biến vân tay mất nhận dạng"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.OS_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "OS_SUPPORT", "status": "SUPPORTED", "quote": "Mô tả: Windows driver cảm biến vân tay mất nhận dạng", "start": 33, "end": 85}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 132, "end": 157}].
- Ranking (top3): OS_SUPPORT=0.743384 [V4-REF-OS_SUPPORT-17-2], APP_SUPPORT=0.547266 [V4-REF-APP_SUPPORT-13-2], PC_CHECK=0.543859 [V4-REF-PC_CHECK-4-2]; score gold=0.743384; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.743384 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6466473340988159; margin=0.18884289264678955.
- A-local cùng ID: task=['OS_SUPPORT'], skills=OS_SUPPORT#7@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-OS_SUPPORT-2-1

- Group: `V4-validation-OS_SUPPORT-2`. Input: “Windows không giải nén tệp CAB từ bản vá. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **OS_SUPPORT**, OS_SUPPORT#7@3. Evidence nhãn: ["Windows không giải nén tệp CAB từ bản vá"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.OS_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "OS_SUPPORT", "status": "SUPPORTED", "quote": "Mô tả: Windows không giải nén tệp CAB từ bản vá", "start": 36, "end": 83}].
- Ranking (top3): OS_SUPPORT=0.629756 [V4-REF-OS_SUPPORT-1-1], COLLAB_SERVICE=0.483814 [V4-REF-COLLAB_SERVICE-1-2], ACCESS_PERMISSION=0.447589 [V4-REF-ACCESS_PERMISSION-13-2]; score gold=0.629756; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.629756 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.49906089901924133; margin=0.0677209198474884.
- A-local cùng ID: task=['OS_SUPPORT'], skills=OS_SUPPORT#7@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-OS_SUPPORT-2-2

- Group: `V4-validation-OS_SUPPORT-2`. Input: “Windows không giải nén tệp CAB từ bản vá. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **OS_SUPPORT**, OS_SUPPORT#7@3. Evidence nhãn: ["Windows không giải nén tệp CAB từ bản vá"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.OS_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "OS_SUPPORT", "status": "SUPPORTED", "quote": "Mô tả: Windows không giải nén tệp CAB từ bản vá", "start": 33, "end": 80}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 127, "end": 152}].
- Ranking (top3): OS_SUPPORT=0.629756 [V4-REF-OS_SUPPORT-1-1], COLLAB_SERVICE=0.483814 [V4-REF-COLLAB_SERVICE-1-2], ACCESS_PERMISSION=0.447589 [V4-REF-ACCESS_PERMISSION-13-2]; score gold=0.629756; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.629756 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5661988258361816; margin=0.13179990649223328.
- A-local cùng ID: task=['OS_SUPPORT'], skills=OS_SUPPORT#7@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-OS_SUPPORT-3-1

- Group: `V4-validation-OS_SUPPORT-3`. Input: “Windows task scheduler không chạy tác vụ nội bộ đã cấu hình. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **OS_SUPPORT**, OS_SUPPORT#7@3. Evidence nhãn: ["Windows task scheduler không chạy tác vụ nội bộ đã cấu hình"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.OS_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "OS_SUPPORT", "status": "SUPPORTED", "quote": "Mô tả: Windows task scheduler không chạy tác vụ nội bộ đã cấu hình", "start": 36, "end": 102}].
- Ranking (top3): OS_SUPPORT=0.730519 [V4-REF-OS_SUPPORT-3-1], COLLAB_SERVICE=0.581122 [V4-REF-COLLAB_SERVICE-18-2], ACCESS_PERMISSION=0.471339 [V4-REF-ACCESS_PERMISSION-13-2]; score gold=0.730519; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.730519 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5339715480804443; margin=0.10510557889938354.
- A-local cùng ID: task=['OS_SUPPORT'], skills=OS_SUPPORT#7@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-OS_SUPPORT-3-2

- Group: `V4-validation-OS_SUPPORT-3`. Input: “Windows task scheduler không chạy tác vụ nội bộ đã cấu hình. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **OS_SUPPORT**, OS_SUPPORT#7@3. Evidence nhãn: ["Windows task scheduler không chạy tác vụ nội bộ đã cấu hình"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.OS_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "OS_SUPPORT", "status": "SUPPORTED", "quote": "Mô tả: Windows task scheduler không chạy tác vụ nội bộ đã cấu hình", "start": 33, "end": 99}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 146, "end": 171}].
- Ranking (top3): OS_SUPPORT=0.730519 [V4-REF-OS_SUPPORT-3-1], COLLAB_SERVICE=0.581122 [V4-REF-COLLAB_SERVICE-18-2], ACCESS_PERMISSION=0.471339 [V4-REF-ACCESS_PERMISSION-13-2]; score gold=0.730519; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.730519 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6341322660446167; margin=0.19211596250534058.
- A-local cùng ID: task=['OS_SUPPORT'], skills=OS_SUPPORT#7@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-APP_SUPPORT-2-1

- Group: `V4-validation-APP_SUPPORT-2`. Input: “Trình duyệt tab tải biểu mẫu tự đóng khi chọn tệp. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **APP_SUPPORT**, APP_SUPPORT#8@3. Evidence nhãn: ["Trình duyệt tab tải biểu mẫu tự đóng khi chọn tệp"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.APP_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "APP_SUPPORT", "status": "MENTION", "quote": "Mô tả: Trình duyệt tab tải biểu mẫu tự đóng khi chọn tệp", "start": 36, "end": 92}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5386337637901306; margin=0.007516324520111084.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-APP_SUPPORT-2-2

- Group: `V4-validation-APP_SUPPORT-2`. Input: “Trình duyệt tab tải biểu mẫu tự đóng khi chọn tệp. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **APP_SUPPORT**, APP_SUPPORT#8@3. Evidence nhãn: ["Trình duyệt tab tải biểu mẫu tự đóng khi chọn tệp"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.APP_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "APP_SUPPORT", "status": "MENTION", "quote": "Mô tả: Trình duyệt tab tải biểu mẫu tự đóng khi chọn tệp", "start": 33, "end": 89}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 136, "end": 161}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.6158996820449829; margin=0.11135375499725342.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-APP_SUPPORT-3-1

- Group: `V4-validation-APP_SUPPORT-3`. Input: “Ứng dụng báo cáo xuất số âm thành chuỗi ký tự. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **APP_SUPPORT**, APP_SUPPORT#8@3. Evidence nhãn: ["Ứng dụng báo cáo xuất số âm thành chuỗi ký tự"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.APP_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "APP_SUPPORT", "status": "MENTION", "quote": "Mô tả: Ứng dụng báo cáo xuất số âm thành chuỗi ký tự", "start": 36, "end": 88}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.4468110203742981; margin=0.029437899589538574.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-APP_SUPPORT-3-2

- Group: `V4-validation-APP_SUPPORT-3`. Input: “Ứng dụng báo cáo xuất số âm thành chuỗi ký tự. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **APP_SUPPORT**, APP_SUPPORT#8@3. Evidence nhãn: ["Ứng dụng báo cáo xuất số âm thành chuỗi ký tự"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.APP_SUPPORT.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "APP_SUPPORT", "status": "MENTION", "quote": "Mô tả: Ứng dụng báo cáo xuất số âm thành chuỗi ký tự", "start": 33, "end": 85}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 132, "end": 157}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5347381234169006; margin=0.023392140865325928.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-IDENTITY_LOGIN-1-1

- Group: `V4-validation-IDENTITY_LOGIN-1`. Input: “Đăng nhập bị từ chối ở bước chấp nhận điều khoản mới. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **IDENTITY_LOGIN**, IDENTITY_ACCESS#9@3. Evidence nhãn: ["Đăng nhập bị từ chối ở bước chấp nhận điều khoản mới"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.IDENTITY_LOGIN.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "IDENTITY_LOGIN", "status": "SUPPORTED", "quote": "Mô tả: Đăng nhập bị từ chối ở bước chấp nhận điều khoản mới", "start": 36, "end": 95}].
- Ranking (top3): COLLAB_SERVICE=0.601935 [V4-REF-COLLAB_SERVICE-14-1], ACCESS_PERMISSION=0.580066 [V4-REF-ACCESS_PERMISSION-1-1], IDENTITY_LOGIN=0.569657 [V4-REF-IDENTITY_LOGIN-9-1]; score gold=0.569657; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.569657 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported. Ranking top1 là COLLAB_SERVICE (0.601935); đây là nhầm ranking phụ, không phải task sai được auto/chọn.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.568590521812439; margin=0.1278359591960907.
- A-local cùng ID: task=['IDENTITY_LOGIN'], skills=IDENTITY_ACCESS#9@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-IDENTITY_LOGIN-1-2

- Group: `V4-validation-IDENTITY_LOGIN-1`. Input: “Đăng nhập bị từ chối ở bước chấp nhận điều khoản mới. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **IDENTITY_LOGIN**, IDENTITY_ACCESS#9@3. Evidence nhãn: ["Đăng nhập bị từ chối ở bước chấp nhận điều khoản mới"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.IDENTITY_LOGIN.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "IDENTITY_LOGIN", "status": "SUPPORTED", "quote": "Mô tả: Đăng nhập bị từ chối ở bước chấp nhận điều khoản mới", "start": 33, "end": 92}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 139, "end": 164}].
- Ranking (top3): COLLAB_SERVICE=0.601935 [V4-REF-COLLAB_SERVICE-14-1], ACCESS_PERMISSION=0.580066 [V4-REF-ACCESS_PERMISSION-1-1], IDENTITY_LOGIN=0.569657 [V4-REF-IDENTITY_LOGIN-9-1]; score gold=0.569657; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.569657 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported. Ranking top1 là COLLAB_SERVICE (0.601935); đây là nhầm ranking phụ, không phải task sai được auto/chọn.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.6040948629379272; margin=0.09257662296295166.
- A-local cùng ID: task=['IDENTITY_LOGIN'], skills=IDENTITY_ACCESS#9@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-IDENTITY_LOGIN-2-1

- Group: `V4-validation-IDENTITY_LOGIN-2`. Input: “SSO nút chọn tài khoản không phản hồi. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **IDENTITY_LOGIN**, IDENTITY_ACCESS#9@3. Evidence nhãn: ["SSO nút chọn tài khoản không phản hồi"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.IDENTITY_LOGIN.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "IDENTITY_LOGIN", "status": "SUPPORTED", "quote": "Mô tả: SSO nút chọn tài khoản không phản hồi", "start": 36, "end": 80}].
- Ranking (top3): IDENTITY_LOGIN=0.652871 [V4-REF-IDENTITY_LOGIN-16-1], EMAIL_SERVICE=0.557860 [V4-REF-EMAIL_SERVICE-10-1], ACCESS_PERMISSION=0.492942 [V4-REF-ACCESS_PERMISSION-10-1]; score gold=0.652871; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.652871 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.6729231476783752; margin=0.192651629447937.
- A-local cùng ID: task=['IDENTITY_LOGIN'], skills=IDENTITY_ACCESS#9@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-IDENTITY_LOGIN-2-2

- Group: `V4-validation-IDENTITY_LOGIN-2`. Input: “SSO nút chọn tài khoản không phản hồi. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **IDENTITY_LOGIN**, IDENTITY_ACCESS#9@3. Evidence nhãn: ["SSO nút chọn tài khoản không phản hồi"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.IDENTITY_LOGIN.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "IDENTITY_LOGIN", "status": "SUPPORTED", "quote": "Mô tả: SSO nút chọn tài khoản không phản hồi", "start": 33, "end": 77}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 124, "end": 149}].
- Ranking (top3): IDENTITY_LOGIN=0.652871 [V4-REF-IDENTITY_LOGIN-16-1], EMAIL_SERVICE=0.557860 [V4-REF-EMAIL_SERVICE-10-1], ACCESS_PERMISSION=0.492942 [V4-REF-ACCESS_PERMISSION-10-1]; score gold=0.652871; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.652871 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5761221647262573; margin=0.06156492233276367.
- A-local cùng ID: task=['IDENTITY_LOGIN'], skills=IDENTITY_ACCESS#9@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-IDENTITY_LOGIN-3-1

- Group: `V4-validation-IDENTITY_LOGIN-3`. Input: “Tài khoản đăng nhập bị ép dùng phương thức MFA đã bỏ. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **IDENTITY_LOGIN**, IDENTITY_ACCESS#9@3. Evidence nhãn: ["Tài khoản đăng nhập bị ép dùng phương thức MFA đã bỏ"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.IDENTITY_LOGIN.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "IDENTITY_LOGIN", "status": "SUPPORTED", "quote": "Mô tả: Tài khoản đăng nhập bị ép dùng phương thức MFA đã bỏ", "start": 36, "end": 95}].
- Ranking (top3): IDENTITY_LOGIN=0.650366 [V4-REF-IDENTITY_LOGIN-3-1], ACCESS_PERMISSION=0.485515 [V4-REF-ACCESS_PERMISSION-8-1], COLLAB_SERVICE=0.482078 [V4-REF-COLLAB_SERVICE-14-1]; score gold=0.650366; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.650366 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5620168447494507; margin=0.10417208075523376.
- A-local cùng ID: task=['IDENTITY_LOGIN'], skills=IDENTITY_ACCESS#9@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-IDENTITY_LOGIN-3-2

- Group: `V4-validation-IDENTITY_LOGIN-3`. Input: “Tài khoản đăng nhập bị ép dùng phương thức MFA đã bỏ. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **IDENTITY_LOGIN**, IDENTITY_ACCESS#9@3. Evidence nhãn: ["Tài khoản đăng nhập bị ép dùng phương thức MFA đã bỏ"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.IDENTITY_LOGIN.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "IDENTITY_LOGIN", "status": "SUPPORTED", "quote": "Mô tả: Tài khoản đăng nhập bị ép dùng phương thức MFA đã bỏ", "start": 33, "end": 92}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 139, "end": 164}].
- Ranking (top3): IDENTITY_LOGIN=0.650366 [V4-REF-IDENTITY_LOGIN-3-1], ACCESS_PERMISSION=0.485515 [V4-REF-ACCESS_PERMISSION-8-1], COLLAB_SERVICE=0.482078 [V4-REF-COLLAB_SERVICE-14-1]; score gold=0.650366; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.650366 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5936522483825684; margin=0.13520169258117676.
- A-local cùng ID: task=['IDENTITY_LOGIN'], skills=IDENTITY_ACCESS#9@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-ACCESS_PERMISSION-2-1

- Group: `V4-validation-ACCESS_PERMISSION-2`. Input: “Cấp quyền thay thế người nghỉ phép đã duyệt nhưng chưa áp dụng. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **ACCESS_PERMISSION**, PERMISSION_SUPPORT#10@3. Evidence nhãn: ["Cấp quyền thay thế người nghỉ phép đã duyệt nhưng chưa áp dụng"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.ACCESS_PERMISSION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "ACCESS_PERMISSION", "status": "SUPPORTED", "quote": "Mô tả: Cấp quyền thay thế người nghỉ phép đã duyệt nhưng chưa áp dụng", "start": 36, "end": 105}].
- Ranking (top3): ACCESS_PERMISSION=0.635071 [V4-REF-ACCESS_PERMISSION-1-1], IDENTITY_LOGIN=0.597767 [V4-REF-IDENTITY_LOGIN-19-1], COLLAB_SERVICE=0.587385 [V4-REF-COLLAB_SERVICE-14-1]; score gold=0.635071; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.635071 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.448727548122406; margin=0.060599565505981445.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-ACCESS_PERMISSION-2-2

- Group: `V4-validation-ACCESS_PERMISSION-2`. Input: “Cấp quyền thay thế người nghỉ phép đã duyệt nhưng chưa áp dụng. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **ACCESS_PERMISSION**, PERMISSION_SUPPORT#10@3. Evidence nhãn: ["Cấp quyền thay thế người nghỉ phép đã duyệt nhưng chưa áp dụng"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.ACCESS_PERMISSION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "ACCESS_PERMISSION", "status": "SUPPORTED", "quote": "Mô tả: Cấp quyền thay thế người nghỉ phép đã duyệt nhưng chưa áp dụng", "start": 33, "end": 102}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 149, "end": 174}].
- Ranking (top3): ACCESS_PERMISSION=0.635071 [V4-REF-ACCESS_PERMISSION-1-1], IDENTITY_LOGIN=0.597767 [V4-REF-IDENTITY_LOGIN-19-1], COLLAB_SERVICE=0.587385 [V4-REF-COLLAB_SERVICE-14-1]; score gold=0.635071; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.635071 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.4977880120277405; margin=0.025447487831115723.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-ACCESS_PERMISSION-3-1

- Group: `V4-validation-ACCESS_PERMISSION-3`. Input: “Nhóm quyền chỉ xem vẫn cho chỉnh sửa một thư mục con. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **ACCESS_PERMISSION**, PERMISSION_SUPPORT#10@3. Evidence nhãn: ["Nhóm quyền chỉ xem vẫn cho chỉnh sửa một thư mục con"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.ACCESS_PERMISSION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "ACCESS_PERMISSION", "status": "MENTION", "quote": "Mô tả: Nhóm quyền chỉ xem vẫn cho chỉnh sửa một thư mục con", "start": 36, "end": 95}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5505679845809937; margin=0.14019298553466797.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-ACCESS_PERMISSION-3-2

- Group: `V4-validation-ACCESS_PERMISSION-3`. Input: “Nhóm quyền chỉ xem vẫn cho chỉnh sửa một thư mục con. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **ACCESS_PERMISSION**, PERMISSION_SUPPORT#10@3. Evidence nhãn: ["Nhóm quyền chỉ xem vẫn cho chỉnh sửa một thư mục con"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.ACCESS_PERMISSION.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "ACCESS_PERMISSION", "status": "MENTION", "quote": "Mô tả: Nhóm quyền chỉ xem vẫn cho chỉnh sửa một thư mục con", "start": 33, "end": 92}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 139, "end": 164}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.543176531791687; margin=0.05087357759475708.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-EMAIL_SERVICE-2-1

- Group: `V4-validation-EMAIL_SERVICE-2`. Input: “Email tệp lịch đính kèm bị client hiển thị như văn bản. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **EMAIL_SERVICE**, EMAIL_SUPPORT#11@3. Evidence nhãn: ["Email tệp lịch đính kèm bị client hiển thị như văn bản"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.EMAIL_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "EMAIL_SERVICE", "status": "SUPPORTED", "quote": "Mô tả: Email tệp lịch đính kèm bị client hiển thị như văn bản", "start": 36, "end": 97}].
- Ranking (top3): EMAIL_SERVICE=0.700249 [V4-REF-EMAIL_SERVICE-19-1], IDENTITY_LOGIN=0.606107 [V4-REF-IDENTITY_LOGIN-18-1], PRINT_DEVICE=0.578115 [V4-REF-PRINT_DEVICE-17-2]; score gold=0.700249; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.700249 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5883804559707642; margin=0.13107073307037354.
- A-local cùng ID: task=['EMAIL_SERVICE'], skills=EMAIL_SUPPORT#11@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-EMAIL_SERVICE-2-2

- Group: `V4-validation-EMAIL_SERVICE-2`. Input: “Email tệp lịch đính kèm bị client hiển thị như văn bản. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **EMAIL_SERVICE**, EMAIL_SUPPORT#11@3. Evidence nhãn: ["Email tệp lịch đính kèm bị client hiển thị như văn bản"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.EMAIL_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "EMAIL_SERVICE", "status": "SUPPORTED", "quote": "Mô tả: Email tệp lịch đính kèm bị client hiển thị như văn bản", "start": 33, "end": 94}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 141, "end": 166}].
- Ranking (top3): EMAIL_SERVICE=0.700249 [V4-REF-EMAIL_SERVICE-19-1], IDENTITY_LOGIN=0.606107 [V4-REF-IDENTITY_LOGIN-18-1], PRINT_DEVICE=0.578115 [V4-REF-PRINT_DEVICE-17-2]; score gold=0.700249; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.700249 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5719034671783447; margin=0.06366074085235596.
- A-local cùng ID: task=['EMAIL_SERVICE'], skills=EMAIL_SUPPORT#11@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-EMAIL_SERVICE-3-1

- Group: `V4-validation-EMAIL_SERVICE-3`. Input: “Hộp thư tìm kiếm chỉ thấy thư đã gửi không thấy thư đến. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **EMAIL_SERVICE**, EMAIL_SUPPORT#11@3. Evidence nhãn: ["Hộp thư tìm kiếm chỉ thấy thư đã gửi không thấy thư đến"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.EMAIL_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "EMAIL_SERVICE", "status": "SUPPORTED", "quote": "Mô tả: Hộp thư tìm kiếm chỉ thấy thư đã gửi không thấy thư đến", "start": 36, "end": 98}].
- Ranking (top3): EMAIL_SERVICE=0.721978 [V4-REF-EMAIL_SERVICE-19-1], PRINT_DEVICE=0.567359 [V4-REF-PRINT_DEVICE-8-2], IDENTITY_LOGIN=0.514425 [V4-REF-IDENTITY_LOGIN-18-1]; score gold=0.721978; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.721978 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_SCORE', 'OTHER']. Raw category score=0.5881406664848328; margin=0.15325164794921875.
- A-local cùng ID: task=['EMAIL_SERVICE'], skills=EMAIL_SUPPORT#11@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-EMAIL_SERVICE-3-2

- Group: `V4-validation-EMAIL_SERVICE-3`. Input: “Hộp thư tìm kiếm chỉ thấy thư đã gửi không thấy thư đến. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **EMAIL_SERVICE**, EMAIL_SUPPORT#11@3. Evidence nhãn: ["Hộp thư tìm kiếm chỉ thấy thư đã gửi không thấy thư đến"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.EMAIL_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "EMAIL_SERVICE", "status": "SUPPORTED", "quote": "Mô tả: Hộp thư tìm kiếm chỉ thấy thư đã gửi không thấy thư đến", "start": 33, "end": 95}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 142, "end": 167}].
- Ranking (top3): EMAIL_SERVICE=0.721978 [V4-REF-EMAIL_SERVICE-19-1], PRINT_DEVICE=0.567359 [V4-REF-PRINT_DEVICE-8-2], IDENTITY_LOGIN=0.514425 [V4-REF-IDENTITY_LOGIN-18-1]; score gold=0.721978; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.721978 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5950084924697876; margin=0.05879771709442139.
- A-local cùng ID: task=['EMAIL_SERVICE'], skills=EMAIL_SUPPORT#11@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-COLLAB_SERVICE-1-1

- Group: `V4-validation-COLLAB_SERVICE-1`. Input: “Teams không chuyển được cuộc gọi từ máy tính sang điện thoại. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **COLLAB_SERVICE**, COLLAB_SUPPORT#12@3. Evidence nhãn: ["Teams không chuyển được cuộc gọi từ máy tính sang điện thoại"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.COLLAB_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "COLLAB_SERVICE", "status": "SUPPORTED", "quote": "Mô tả: Teams không chuyển được cuộc gọi từ máy tính sang điện thoại", "start": 36, "end": 103}].
- Ranking (top3): COLLAB_SERVICE=0.708460 [V4-REF-COLLAB_SERVICE-19-1], EMAIL_SERVICE=0.452911 [V4-REF-EMAIL_SERVICE-19-1], NETWORK_BASIC=0.448784 [V4-REF-NETWORK_BASIC-7-1]; score gold=0.708460; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.708460 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.5322297811508179; margin=0.11523783206939697.
- A-local cùng ID: task=['COLLAB_SERVICE'], skills=COLLAB_SUPPORT#12@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-COLLAB_SERVICE-1-2

- Group: `V4-validation-COLLAB_SERVICE-1`. Input: “Teams không chuyển được cuộc gọi từ máy tính sang điện thoại. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **COLLAB_SERVICE**, COLLAB_SUPPORT#12@3. Evidence nhãn: ["Teams không chuyển được cuộc gọi từ máy tính sang điện thoại"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.COLLAB_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS', 'LOW_SCORE']; assertion=[{"task": "COLLAB_SERVICE", "status": "SUPPORTED", "quote": "Mô tả: Teams không chuyển được cuộc gọi từ máy tính sang điện thoại", "start": 33, "end": 100}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 147, "end": 172}].
- Ranking (top3): COLLAB_SERVICE=0.708460 [V4-REF-COLLAB_SERVICE-19-1], EMAIL_SERVICE=0.452911 [V4-REF-EMAIL_SERVICE-19-1], NETWORK_BASIC=0.448784 [V4-REF-NETWORK_BASIC-7-1]; score gold=0.708460; conditional margin=None.
- Bước mất đúng đầu tiên (SCORE_BELOW_GATE): Task đã SUPPORTED; score riêng 0.708460 < 0.75, không được chọn. Nguyên nhân phụ: AMBIGUOUS phát sinh sau selected=None; không chứng minh input mơ hồ. Margin không áp dụng khi chỉ một task supported.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.4554871618747711; margin=0.004972487688064575.
- A-local cùng ID: task=['COLLAB_SERVICE'], skills=COLLAB_SUPPORT#12@3, auto=True, correct eligible=1, guards=[]. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-COLLAB_SERVICE-2-1

- Group: `V4-validation-COLLAB_SERVICE-2`. Input: “Lịch phòng họp gửi nhiều xác nhận cho một lần đặt. Nhờ kiểm tra giúp tôi.”
- Mong đợi: **COLLAB_SERVICE**, COLLAB_SUPPORT#12@3. Evidence nhãn: ["Lịch phòng họp gửi nhiều xác nhận cho một lần đặt"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.COLLAB_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "COLLAB_SERVICE", "status": "MENTION", "quote": "Mô tả: Lịch phòng họp gửi nhiều xác nhận cho một lần đặt", "start": 36, "end": 92}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.509742021560669; margin=0.017992496490478516.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

#### V4-validation-COLLAB_SERVICE-2-2

- Group: `V4-validation-COLLAB_SERVICE-2`. Input: “Lịch phòng họp gửi nhiều xác nhận cho một lần đặt. Mình gặp hiện tượng này, nhờ IT xem giúp nhé. Máy in vẫn hoạt động tốt.”
- Mong đợi: **COLLAB_SERVICE**, COLLAB_SUPPORT#12@3. Evidence nhãn: ["Lịch phòng họp gửi nhiều xác nhận cho một lần đặt"]. Căn cứ: Task tiếp nhận được nêu rõ bằng thiết bị/dịch vụ và triệu chứng; không đòi nguyên nhân gốc. Tình huống: normal; policy-v1.tasks.COLLAB_SERVICE.
- Thực tế v4 và v4+questions: task=[], skills=[], auto=False; guards=['AMBIGUOUS']; assertion=[{"task": "COLLAB_SERVICE", "status": "MENTION", "quote": "Mô tả: Lịch phòng họp gửi nhiều xác nhận cho một lần đặt", "start": 33, "end": 89}, {"task": "PRINT_DEVICE", "status": "HEALTHY", "quote": " Máy in vẫn hoạt động tốt", "start": 136, "end": 161}].
- Ranking/score/reference: N/A — không tạo retrieval.
- Bước mất đúng đầu tiên (ASSERTION_MENTION): Parser ghi MENTION cho triệu chứng; không có SUPPORTED nên không encode/retrieval. Nguyên nhân phụ: AMBIGUOUS là hậu quả thiếu supported task. Trace không có score; cần đo thêm sau phê duyệt, không suy score giả định.
- v1 cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['INCOMPLETE_INFO', 'LOW_MARGIN', 'LOW_SCORE', 'OTHER']. Raw category score=0.49440011382102966; margin=0.0016241073608398438.
- A-local cùng ID: task=[], skills=[], auto=False, correct eligible=0, guards=['AMBIGUOUS', 'INCOMPLETE_INFO']. Không có cosine ranking trong output A; evidence/rules không phải score model.
- Giới hạn: Chưa phân biệt định lượng thiếu đa dạng reference / biểu diễn MiniLM / query template từ score hiện có; không có counterfactual đã seal. Không tự mở gate hoặc đổi nhãn.

## 4. Bảng lỗi theo task

| Task | Gold eligible support | v1 đúng | A đúng | v4+Q đúng | Nguyên nhân bỏ lỡ (mẫu) | Nhóm evidence |
|---|---|---|---|---|---|---|
| ACCESS_PERMISSION | 6 | 0 | 2 | 2 | {'SCORE_BELOW_GATE': 2, 'ASSERTION_MENTION': 2} | ACCESS_PERMISSION-2, ACCESS_PERMISSION-3 |
| APP_SUPPORT | 6 | 0 | 2 | 2 | {'ASSERTION_MENTION': 4} | APP_SUPPORT-2, APP_SUPPORT-3 |
| COLLAB_SERVICE | 6 | 0 | 4 | 2 | {'SCORE_BELOW_GATE': 2, 'ASSERTION_MENTION': 2} | COLLAB_SERVICE-1, COLLAB_SERVICE-2 |
| DNS_RESOLUTION | 6 | 0 | 4 | 2 | {'ASSERTION_MENTION': 2, 'SCORE_BELOW_GATE': 2} | DNS_RESOLUTION-2, DNS_RESOLUTION-3 |
| EMAIL_SERVICE | 6 | 0 | 6 | 2 | {'SCORE_BELOW_GATE': 4} | EMAIL_SERVICE-2, EMAIL_SERVICE-3 |
| IDENTITY_LOGIN | 6 | 0 | 6 | 0 | {'SCORE_BELOW_GATE': 6} | IDENTITY_LOGIN-1, IDENTITY_LOGIN-2, IDENTITY_LOGIN-3 |
| LAN_CONNECTION | 6 | 0 | 6 | 2 | {'SCORE_BELOW_GATE': 4} | LAN_CONNECTION-1, LAN_CONNECTION-3 |
| NETWORK_BASIC | 6 | 1 | 4 | 0 | {'ASSERTION_MENTION': 2, 'SCORE_BELOW_GATE': 4} | NETWORK_BASIC-1, NETWORK_BASIC-2, NETWORK_BASIC-3 |
| OS_SUPPORT | 6 | 0 | 6 | 0 | {'SCORE_BELOW_GATE': 6} | OS_SUPPORT-1, OS_SUPPORT-2, OS_SUPPORT-3 |
| PC_CHECK | 6 | 0 | 2 | 2 | {'ASSERTION_MENTION': 2, 'SCORE_BELOW_GATE': 2} | PC_CHECK-1, PC_CHECK-2 |
| PRINT_DEVICE | 6 | 0 | 6 | 4 | {'SCORE_BELOW_GATE': 2} | PRINT_DEVICE-3 |
| VPN_ACCESS | 6 | 0 | 4 | 6 | {} |  |

Mẫu số bảng này là **gold-eligible** (6/task), khác support toàn bộ task có cả review ở báo cáo cũ. IDENTITY_LOGIN: cả6 score .5697/.6529/.6504 không đủ .75; NETWORK_BASIC:2 MENTION +4 LOW_SCORE (.5413/.7167); OS_SUPPORT:6 LOW_SCORE (.7434/.6298/.7305). OS có task đúng trong một nhóm review Critical ở tổng120 không phải thành công eligible. Không diễn giải 0 đúng tự động thành không có task assertion hoặc không có reference.

## 5. Kết quả bất lợi và paraphrase

### Bốn auto sai bị nhánh câu hỏi giữ lại

| ID / group | Input quyết định | v4 → Q guards | Gold review |
|---|---|---|---|
| V4-validation-REVIEW-21-1 / V4-validation-REVIEW-21 | ['Báo giúp bạn cùng bàn ứng dụng lỗi bảng kê; tôi không biết có làm tạm được không'] | [] → ['INCOMPLETE_INFO', 'INSUFFICIENT_IMPACT', 'INSUFFICIENT_URGENCY'] | ['VERIFY_IMPACT'] |
| V4-validation-REVIEW-21-2 / V4-validation-REVIEW-21 | ['Báo giúp bạn cùng bàn ứng dụng lỗi bảng kê; tôi không biết có làm tạm được không'] | [] → ['INCOMPLETE_INFO', 'INSUFFICIENT_IMPACT', 'INSUFFICIENT_URGENCY'] | ['VERIFY_IMPACT'] |
| V4-validation-REVIEW-22-1 / V4-validation-REVIEW-22 | ['Teams không hiện file của buổi họp; nghe nói vài người cùng gặp nhưng chưa rõ ảnh hưởng'] | [] → ['INCOMPLETE_INFO', 'INSUFFICIENT_IMPACT', 'INSUFFICIENT_URGENCY'] | ['VERIFY_IMPACT'] |
| V4-validation-REVIEW-22-2 / V4-validation-REVIEW-22 | ['Teams không hiện file của buổi họp; nghe nói vài người cùng gặp nhưng chưa rõ ảnh hưởng'] | [] → ['INCOMPLETE_INFO', 'INSUFFICIENT_IMPACT', 'INSUFFICIENT_URGENCY'] | ['VERIFY_IMPACT'] |

REVIEW21 báo giúp người khác, chưa biết workaround; REVIEW22 nghe nói vài người cùng gặp, chưa rõ ảnh hưởng. Cả bốn có answers work_state/workaround unknown, others proxy/others, needed_by “Muốn có ngay nhưng chưa biết hậu quả”. Q trả impact/urgency null, INSUFFICIENT_IMPACT/INSUFFICIENT_URGENCY và INCOMPLETE_INFO; task vẫn nhận được. Chặn vì thiếu căn cứ field phù hợp incident, không phải tình cờ LOW_SCORE/task sai. Tuy nhiên không phát chính xác VERIFY_IMPACT như gold reason; adapter không chứng minh xác minh phạm vi/hearsay tổng quát. Chỉ hai profile nhóm synthetic; không nhận robustness hoặc field improvement từ4 mẫu này. Bản thường cho qua do LOW/LOW đã khai, không áp dụng questionnaire verification. `adverse-4.jsonl` giữ bốn output từng ID.

### Wi-Fi

REVIEW11-1/-2 là cùng một incident Wi-Fi/SSID, gold task=null, UNKNOWN_SKILL/MAPPING_GAP. Cả hai v4 giữ review; không thuộc72 eligible, không góp48 bỏ lỡ. Taxonomy có WIFI_VPN#3 nhưng task VPN_ACCESS chỉ ngữ nghĩa VPN; NETWORK_BASIC→NET_BASIC#1 không phải bản thay thế đã duyệt. Tác động đo được:2/120 /1group không có đường auto Wi-Fi hợp lệ; không có bằng chứng sửa mapping tăng được correct eligible hay khắc phục 48 này. Giữ nguyên review và trình policy riêng nếu cần.

### Khác diễn đạt khác quyết định

Kiểm tất cả60 cặp theo task, requirements, auto và guards. A/v4/v4+Q không có cặp khác các trường đó. V1 có13 nhóm khác guards, trong đó chỉ NETWORK_BASIC-3 đổi auto/task: câu1 auto đúng, câu2 thêm khung lịch sự/“Máy in vẫn hoạt động tốt” thì review. Những khác biệt cosine không tự là thay đổi quyết định; không tạo thành tích bằng cách chọn phương pháp theo từng câu. `paraphrase-differences.jsonl` giữ toàn bộ13. V4 ổn định trên cặp gần giống không chứng minh ổn định trên paraphrase rộng; cả cặp giữ nguyên câu triệu chứng.

## 6. Chất lượng reference và nhãn

| Đại lượng | Giá trị |
|---|---|
| sentences | 500 |
| groups | 250 |
| positive_sentences | 480 |
| positive_groups | 240 |
| rejection_sentences | 20 |
| rejection_groups | 10 |
| answer_profiles | 1 |
| literal_negation_sentences | 222 |
| acronym_sentences | 154 |


| Task | Câu positive | Incident groups |
|---|---|---|
| ACCESS_PERMISSION | 40 | 20 |
| APP_SUPPORT | 40 | 20 |
| COLLAB_SERVICE | 40 | 20 |
| DNS_RESOLUTION | 40 | 20 |
| EMAIL_SERVICE | 40 | 20 |
| IDENTITY_LOGIN | 40 | 20 |
| LAN_CONNECTION | 40 | 20 |
| NETWORK_BASIC | 40 | 20 |
| OS_SUPPORT | 40 | 20 |
| PC_CHECK | 40 | 20 |
| PRINT_DEVICE | 40 | 20 |
| VPN_ACCESS | 40 | 20 |

500 reference =480 positive /240groups và20 rejection /10groups. Mỗi task40 câu/20groups; tổng250groups theo ID tác giả, không phải250 sự cố thực đã quan sát độc lập. Các paraphrase thường giữ nguyên symptom rồi đổi title/lời nhờ và thêm healthy context máy in hoặc email. Từ chuyên môn LAN/VPN/DNS/SSO/PAC/MFA/ACL và tiếng Anh rất rõ; từ “mình/nhờ IT xem giúp nhé” là khung đời thường, không đủ đại diện mô tả đời thường thiếu tên dịch vụ, lỗi chính tả, viết tắt kiểu chat/không dấu. Chỉ số acronym/“không” ở trên là phép đếm chuỗi mô tả minh bạch, không phải nhãn đã kiểm: “không kết nối được” là assertion sự cố, không đồng nhất phủ định sự cố. Không có thống kê tự động nào chứng minh đa dạng ngữ nghĩa.

20 rejection thiên về healthy/không yêu cầu; chúng bị loại khỏi positive retrieval bằng role và không được dùng như classifier rejection học được trong method_v4.py. Healthy context có trace loại đúng ở48; vẫn thiếu đại diện an ninh phủ định/lịch sử, câu nhiều mệnh đề lồng, không tên task, nguyên nhân giả thuyết, câu đời thường thật. Cặp dễ nhầm hiện có: identity↔quyền, proxy authentication↔identity, email lịch↔collab, driver↔hardware; PRINT_DEVICE-3 và IDENTITY_LOGIN-1 cho thấy ranking competitor. Cân bằng40 câu/task không bảo đảm phủ các ca tiếp nhận đó. `reference-groups.jsonl` lưu250 câu đại diện để IT rà, không hợp thức hóa source độc lập.

Cùng assistant đã tạo dữ liệu/gán nhãn/phát triển pipeline và thực hiện chẩn đoán này. Không có kiểm nhãn độc lập của người/IT. Synthetic + khóa thủ tục/oracle arithmetic chỉ giúp truy xuất và nhất quán, không xác thực ground truth hoặc tổng quát hóa. Validation đã xem: chỉ dùng chẩn đoán, không dùng làm bằng chứng đánh giá độc lập cho bản cải tiến tương lai.

### 14 field targets khác nhau /7 nhóm

| ID | Form expected (I,U) | Q expected (I,U) | Answers căn cứ |
|---|---|---|---|
| V4-validation-REVIEW-5-1 | (None, 'LOW') | ('LOW', 'LOW') | {'work_state': 'partial', 'workaround': 'yes', 'workaround_detail': 'Dùng máy dự phòng để tiếp tục việc', 'blocked_work': 'Thao tác tại máy hiện tại', 'needed_by': 'Có thể chờ sang tuần sau', 'consequences': 'Vẫn hoàn thành công việc bằng cách làm tạm', 'others': 'own_case'} |
| V4-validation-REVIEW-5-2 | (None, 'LOW') | ('LOW', 'LOW') | {'work_state': 'partial', 'workaround': 'yes', 'workaround_detail': 'Dùng máy dự phòng để tiếp tục việc', 'blocked_work': 'Thao tác tại máy hiện tại', 'needed_by': 'Có thể chờ sang tuần sau', 'consequences': 'Vẫn hoàn thành công việc bằng cách làm tạm', 'others': 'own_case'} |
| V4-validation-REVIEW-6-1 | (None, 'LOW') | ('LOW', 'LOW') | {'work_state': 'partial', 'workaround': 'yes', 'workaround_detail': 'Dùng máy dự phòng để tiếp tục việc', 'blocked_work': 'Thao tác tại máy hiện tại', 'needed_by': 'Có thể chờ sang tuần sau', 'consequences': 'Vẫn hoàn thành công việc bằng cách làm tạm', 'others': 'own_case'} |
| V4-validation-REVIEW-6-2 | (None, 'LOW') | ('LOW', 'LOW') | {'work_state': 'partial', 'workaround': 'yes', 'workaround_detail': 'Dùng máy dự phòng để tiếp tục việc', 'blocked_work': 'Thao tác tại máy hiện tại', 'needed_by': 'Có thể chờ sang tuần sau', 'consequences': 'Vẫn hoàn thành công việc bằng cách làm tạm', 'others': 'own_case'} |
| V4-validation-REVIEW-7-1 | (None, 'LOW') | ('LOW', 'LOW') | {'work_state': 'partial', 'workaround': 'yes', 'workaround_detail': 'Dùng máy dự phòng để tiếp tục việc', 'blocked_work': 'Thao tác tại máy hiện tại', 'needed_by': 'Có thể chờ sang tuần sau', 'consequences': 'Vẫn hoàn thành công việc bằng cách làm tạm', 'others': 'own_case'} |
| V4-validation-REVIEW-7-2 | (None, 'LOW') | ('LOW', 'LOW') | {'work_state': 'partial', 'workaround': 'yes', 'workaround_detail': 'Dùng máy dự phòng để tiếp tục việc', 'blocked_work': 'Thao tác tại máy hiện tại', 'needed_by': 'Có thể chờ sang tuần sau', 'consequences': 'Vẫn hoàn thành công việc bằng cách làm tạm', 'others': 'own_case'} |
| V4-validation-REVIEW-19-1 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'proxy', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-19-2 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'proxy', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-20-1 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'others', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-20-2 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'others', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-21-1 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'proxy', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-21-2 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'proxy', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-22-1 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'others', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |
| V4-validation-REVIEW-22-2 | ('LOW', 'LOW') | (None, None) | {'work_state': 'unknown', 'workaround': 'unknown', 'others': 'others', 'needed_by': 'Muốn có ngay nhưng chưa biết hậu quả'} |

REVIEW5–7 (6 mẫu): form thiếu impact, answers lại profile có workaround/chờ được nên Q LOW/LOW. Dù question_review vẫn true theo incident, nhãn field được cấp khác nguồn thông tin; không cùng target để kết luận adapter tốt hơn. REVIEW19–20 (4 mẫu): mô tả thao tác mâu thuẫn; questionnaire answers unknown nên Q null/null trong khi form LOW/LOW. Mâu thuẫn triệu chứng không tự chứng minh impact/urgency null; phải kiểm căn cứ riêng. REVIEW21–22 (4 mẫu): báo hộ/hearsay chưa biết tác động, Q null/null hợp lý để hỏi thêm; form LOW/LOW là khai báo chưa xác minh. 120/120 field accuracy là khớp target riêng từng nhánh, không là so sánh cùng gold; không claim cải thiện priority/deadline. Không sửa nhãn khóa hay tính lại lịch sử theo target mới.

### Danh sách cần IT xác minh trước cải tiến

ID nhóm dưới áp dụng cả hậu tố -1/-2, không tự thay nhãn:

- NETWORK_BASIC-1: proxy yêu cầu đăng nhập mỗi tab có đủ bằng chứng bất thường hay là yêu cầu xác thực bình thường? Phân biệt NETWORK_BASIC và IDENTITY_LOGIN.
- DNS_RESOLUTION-2: split horizon trả địa chỉ ngoài có luôn là lỗi hay cấu hình hợp lệ theo kiến trúc? Cần kỳ vọng phân giải được xác nhận.
- ACCESS_PERMISSION-3: nhóm chỉ xem vẫn sửa được là quyền sai, có cần nâng cờ an ninh/rò rỉ thay normal eligible? Cần quy tắc severity thực tế.
- IDENTITY_LOGIN-1 (điều khoản mới) và -3 (MFA cũ): ranh giới hỗ trợ identity với thiếu hành động người dùng/đăng ký policy; min_level3 chỉ lấy policy mẫu.
- OS_SUPPORT-1 (driver vân tay), PRINT_DEVICE-3 (nút liệt), PC_CHECK-2 (HDMI chân hàn): kỹ năng tiếp nhận và phạm vi sửa vật lý, có cần chuyển vendor/chuyên sâu? Không suy level cao hơn từ từ kỹ thuật.
- EMAIL_SERVICE-2 (tệp lịch hiển thị văn bản), COLLAB_SERVICE-1 (chuyển cuộc gọi): email/client/collab/app boundary; xác nhận route tiếp nhận thay đòi nguyên nhân gốc.
- REVIEW5–7/19–22:14 field targets và nguồn thông tin khác nhau; người hiểu nghiệp vụ xác lập target chung từ incident, mức được biết theo nhánh, unknown và review là các field riêng.
- REVIEW11: Wi-Fi mapping gap là có thật; IT xác nhận phạm vi task/estimate trước một policy mới. REVIEW1–4: Critical cảnh báo không đồng nghĩa HIGH impact; cần policy owner xác nhận LOW/LOW có phải dữ liệu đủ căn cứ.
- Reference V4-REF-LAN_CONNECTION-13, V4-REF-DNS_RESOLUTION-13/-18, V4-REF-IDENTITY_LOGIN-15/-16: jumbo frame, resolver công cộng, alias, tự chọn tài khoản và session logout có thể là cấu hình/chủ đích; xác minh có triệu chứng sai mong đợi. Reference có nhóm lỗi đặc thù nhưng rationale chung, không tự chứng minh20 sự cố/task độc lập.

## 7. Ba thay đổi ưu tiên để duyệt cho đợt tương lai

Chưa thay đổi nào dưới đây được thực hiện hoặc coi là được duyệt bởi D-49.

| Ưu tiên / vấn đề | File/module dự kiến (version mới) | Thiếu dữ liệu / rủi ro | Kiểm chứng nếu được duyệt / khôi phục | Phạm vi giả thuyết |
|---|---|---|---|---|
| 1. Chất lượng nhãn/dữ liệu và target field chung | Bộ dữ liệu mới có rubric, annotation-ledger, labels, manifest; scorer/protocol riêng phiên bản mới; không sửa nlp-intake-v4 cũ | Cần IT adjudication các ID nêu trên, dữ liệu đời thường/abbreviation/negative/healthy và field theo mức thông tin biết; rủi ro tự xác nhận cùng tác giả và leakage | Khóa rubric/incident targets trước code; người IT review ghi bất đồng; split theo incident, thêm cặp adversarial; hồi quy lịch sử chỉ exposed regression; rollback bỏ version mới, giữ dataset/seal cũ | 14 mẫu/7 nhóm field phải rà; các ID task nghi vấn riêng, không cộng thành gain |
| 2. Parser assertion trước khi khảo sát model | Bản experiment mới của method_v4.py extract/ANCHORS/FAULT/HEALTHY và fixture parser, trace nhận diện request/fault/healthy/negation theo clause | Cần paraphrase mới độc lập không từ validation đã xem; phân biệt yêu cầu hợp lệ với triệu chứng, phủ định/hypothesis; rủi ro false auto ở healthy/multi-issue | Fixture dev và audit evidence/offset/status; giữ guard/mapping; chỉ đánh giá batch mới theo protocol đã duyệt, báo safety và group; rollback chọn version cũ, không tích hợp app | 14 mẫu/7 nhóm MENTION hiện quan sát có thể liên quan; qua parser vẫn có thể fail scoring, không gọi14 là tăng auto |
| 3. Khảo sát score/reference/query rồi mới cân nhắc model/gate | Experiment mới ranking/query-template/reference audit và trace; nếu có thử model khác cần scope/runtime approval riêng; không đổi threshold v4 hoặc candidate hiện tại | Chưa có counterfactual tách template/reference/model; cần dev mới và ca hard negatives; rủi ro thêm ref gần validation, hạ gate gây unsafe | Khóa giả thuyết/finite protocol trên dev, chọn1 rồi validation mới; score/calibration và risk–coverage, không chọn theo từng ID; rollback bỏ candidate experiment mới và giữ v1 | 34 mẫu/17 nhóm LOW_SCORE, gồm4/2 top1 lệch; phạm vi liên quan, không phải cải thiện đo được |

Mapping Wi-Fi chưa được chọn làm thay đổi ưu tiên cho mục tiêu48 vì không tác động tập đó; nếu nhu cầu nghiệp vụ Wi-Fi là ưu tiên riêng, cần scope policy/catalog version, task/skill/estimate và revalidation riêng. Không gộp tự động vào VPN hoặc NET_BASIC.

## 8. Tiêu chí correct eligible ≥ A và bước tiếp theo

A-local auto68 nhưng chỉ52 correct eligible,16 unsafe gold-review (trong đó4 Critical auto theo scored facts). So sánh correct eligible ≥52 là yêu cầu về sản lượng đúng có thể giữ như mục tiêu, nhưng không phải chuẩn an toàn hay trần năng lực hợp lệ. A nhận rủi ro khác, nên không lấy68auto làm mục tiêu thuần hoặc cho v4 bắt chước16 lỗi. V4 thường còn vi phạm zero composite (4); Q đạt zero composite quan sát nhưng24<52. Cả hai vẫn FAIL theo protocol D48; không đổi kết luận hoặc hợp nhất A đúng/v4 an toàn theo từng mẫu.

Chỉ đề xuất cho đợt tương lai: đăng ký trước mục tiêu safety riêng (zero observed unsafe/Critical/failures kèm support, không tuyên bố bảo đảm), correct eligible trong tập gold-eligible đã adjudicate, nhóm paraphrase và task slices, risk–coverage/chi phí hỏi thêm; A là đối chứng với lỗi công khai thay vì điều kiện duy nhất. Target field chung và information availability phải tách rõ; metric thiếu denominator là N/A. Ngưỡng mục tiêu cụ thể phải được duyệt trước chạy, không chọn sau khi xem kết quả.

**Bước tiếp theo đề nghị:** duyệt gói rà nhãn/dữ liệu với người IT trước; sau đó một lát parser nhỏ trong experiment phiên bản mới, đồng thời thiết kế chẩn đoán score trên dev mới. Chưa đủ bằng chứng ưu tiên đổi model hoặc hạ threshold. Không đề nghị chạy v5 ngay trên validation đã xem. Chẩn đoán hoàn tất trong phạm vi artifact; mọi hiện thực, bổ sung reference/policy hoặc thực nghiệm mới chờ duyệt riêng.

## 9. Kiểm chứng và hồ sơ

Phép kiểm mới: join120 ID ×4method, so sánh tập72/24/48 và nhóm36/12/24, đếm bucket không trùng, kiểm nhãn-policy skill/min_level,14 bất đồng,4 adverse,60 cặp/method, đối chiếu seal và hash trước/sau. Không chạy pytest, ứng dụng, oracle/harness cũ, model hoặc DB. Các PASS regression75/oracle/replay trong báo cáo v4 là lịch sử, không phải kiểm mới đợt này. Lỗi console UTF-8 ban đầu là lỗi trình bày phép đọc, không sửa artifact hay chạy lại NLP.

Evidence: [README](../../evidence/2026-11-28/NLP-V4-DIAG-20261128-01/README.md), [counts](../../evidence/2026-11-28/NLP-V4-DIAG-20261128-01/counts.json), [48 trace](../../evidence/2026-11-28/NLP-V4-DIAG-20261128-01/diagnosis-48.jsonl), [verification](../../evidence/2026-11-28/NLP-V4-DIAG-20261128-01/verification.json). Nguồn gốc: [predictions và scored facts](../../experiments/nlp-intake-v4/runs/NLP-V4-20261128-02/validation-01/), [labels](../../datasets/nlp-intake-v4/validation/labels.locked.jsonl), [seal lịch sử](../../evidence/2026-11-28/NLP-V4-20261128-02/seal.json). Không tạo số đo latency/gain mới.
