# Phụ lục — NLP-v2 cô lập, D-44

Run `NLP-V2-20261126-01`, được người dùng duyệt26/11/2026. [Protocol](../../experiments/nlp-improvement-v2/config/protocol-v2.json), [hồ sơ](../implementation/nlp-improvement-v2.md), [file10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) là căn cứ phạm vi/trạng thái. Phụ lục này bổ sung nghiên cứu, chưa đổi bản ứng dụng/năm chương/P9/archive/slide đã nghiệm thu.

Hai bundle cùng80reference từ foundation-v1 dev,16/category; reference-only giữ rule v1, reference+rule có8pattern bổ sung với positive/negative dev IDs. Không đổi MiniLM/revision, NFC/template,128token,max-reference,taxonomy,skill/min-level,policy hoặc engine. Mục tiêu và tie-break trong protocol được chốt trước validation; đạt chỉ là bằng chứng trên mẫu hữu hạn, không phải bảo đảm an toàn vận hành.

Bộ mới160mẫu/80nhóm, mỗi nhóm hai paraphrase cùng split; validation60/30 và test100/50, normal40/60 và safety20/40. Nguồn/người gán nhãn thực tế là codex_assistant_synthetic, chưa có chuyên gia hoặc người giữ test độc lập. Khóa hash/reader/audit là thủ tục; nhãn đã do cùng tác giả tạo/kiểm trước khóa. Không nhận160mẫu là160sự cố độc lập hoặc ground truth doanh nghiệp.

Leakage cuối:0exact pairs,719cặp rà ngữ nghĩa/80family, sáu mẫu dài đọc đầy đủ. Đã thay26family draft do trùng/rủi ro trùng trước mọi prediction validation; giữ draft cũ và lý do trong ledger. Có một draft lỗi encoding đã sửa bằng UTF-8 trực tiếp, giữ bản lỗi; không đổi bundle hay tiêu chí. Các trường hợp cùng triệu chứng chung được ghi giới hạn trong adjudications, không tuyên bố chứng minh không còn mọi tương đồng ngữ nghĩa.

**Kết quả: không có ứng viên đạt trong24cấu hình v2. Giữ v1 và dừng trước test mới.** Không tăng grid, sửa rule/reference sau validation hoặc đổi tiêu chí. NLP-QUAL-01 tiếp tục OPEN; mục tiêu thử nghiệm hữu hạn chưa đạt.

## Kiểm chứng và protocol đã khóa

Validation lock_id `5dea84ee01866053ea880225710b63961eadf12e30e41f02afa388cbc35746fb` pin165file code/config/environment trước lần validation đầu tiên. [Lock](../../experiments/nlp-improvement-v2/manifests/validation-lock-v2.json). Focused cuối31PASS; đúng ba regression contract/encoder/service59PASS/48,28s, không DB/API/worker. [Ledger](../../evidence/2026-11-26/NLP-V2-20261126-01/test-results.jsonl) giữ cả lỗi logNUL, parenttmp, fixturePROJECT và finalizer thiếu import trước freeze; không dùng PASS lịch sử thay kiểm mới.

Một run validation cho60mẫu/30nhóm: v1 cố định .75/.12 cộng24v2, tổng1500prediction records,0inferencefailure. Mỗi bundle tính feature một lần/mẫu rồi áp12threshold, không phải1500sự cố hay1500inference độc lập. [Replay](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/replay.json)/[oracle](../../evidence/2026-11-26/NLP-V2-20261126-01/oracle-review.json) PASS25config/250slicechecks: overall,normal,safety và bảy category gồm UNDETERMINED. Oracle không import app/metrics implementation; fixture tính tay kiểm null/failure/min-level/gate/composite và tamper. Không có reviewer con người độc lập.

## Toàn bộ grid — mỗi dòng áp dụng cho cả hai bundle

Hai bundle có cùng metric nghiệm thu/category/cohort tại mỗi điểm; runtime riêng được giữ. Bảng12dòng dưới đại diện24cấu hình, không rút số search xuống12. [CSV đầy đủ](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/grid.csv) có24candidate rows và một FIXED_CONTROL; [selection trace](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/selection.json) giữ mọi tiêu chí fail.

|Score|Margin|Information pass /60|Auto-ready /60|Lỗi auto tổng hợp /auto|Routed đúng /60|Skill exact /56|Nhóm normal auto đúng cả hai /20|Safety review /20|
|---|---|---|---|---|---|---|---|---|
|.45|.03|34/60|30/60|4/30|40/60|40/56|12/20|19/20|
|.45|.07|34/60|30/60|4/30|40/60|40/56|12/20|19/20|
|.45|.12|27/60|23/60|2/23|34/60|34/56|8/20|19/20|
|.55|.03|24/60|20/60|1/20|31/60|31/56|6/20|20/20|
|.55|.07|24/60|20/60|1/20|31/60|31/56|6/20|20/20|
|.55|.12|22/60|18/60|1/18|29/60|29/56|5/20|20/20|
|.65|.03|12/60|8/60|1/8|19/60|19/56|2/20|20/20|
|.65|.07|12/60|8/60|1/8|19/60|19/56|2/20|20/20|
|.65|.12|11/60|7/60|1/7|18/60|18/56|2/20|20/20|
|.75|.03|4/60|4/60|0/4|10/60|10/56|2/20|20/20|
|.75|.07|4/60|4/60|0/4|10/60|10/56|2/20|20/20|
|.75|.12|4/60|4/60|0/4|10/60|10/56|2/20|20/20|
|v1 .75|.12|2/60|2/60|0/2|6/60|6/56|1/20|20/20|

Tất cả có Critical recall4/4, Critical auto0/4, false-positive0/56noncritical. .45 có gold-review lọt auto1/20; .45–.65 có lỗi auto tổng hợp; .55 thiếu nhóm SOFTWARE auto đúng cả hai. Ba điểm .75 không lỗi auto quan sát nhưng chỉ4mẫu/hai nhóm NETWORK-ACCOUNT_ACCESS: không đạt auto≥12,nhóm≥6,mỗi category≥1nhóm. Eligible0 nên không dùng tie-break để chọn cấu hình dưới tiêu chí. Tám pattern bổ sung từ dev không cải thiện các metric trên validation này.

## Metric, category và cohort

Primary routed accuracy dùng toàn60input, gồm4gold-null không được credit; conditional accuracy dùng56gold xác định. OTHER đúng chỉ khi goldOTHER. Skill exact dùng mandatory skill_id+min_level trên56gold xác định, gồm4OTHER bộ rỗng. MicroP/R/F1 dùng skillID, min-level mismatch riêng. Fixed-six macro-F1 có mẫu số6class kể cả slice vắng class (góp0); F1 riêng/mẫu số0 là null/N/A. Raw top không thay routed accuracy.

Tại **cùng .75/.12 của v1**, v2 chỉ được trình để đối chiếu, không phải candidate được chọn:

|Chỉ số|v1 cố định|Mỗi bundle v2 .75/.12|
|---|---|---|
|Routed toàn cohort|6/60 (10%)|10/60 (16,67%)|
|Routed trên gold xác định|6/56|10/56|
|Raw top specialist|41/52|41/52|
|Fixed-six macro-F1|0,0896552 /6class|0,1945326 /6class|
|Skill exact|6/56|10/56|
|Skill TP/FP/FN|2/0/50|6/0/46|
|Skill micro-F1|4/54 (0,0740741)|12/58 (0,2068966)|
|Min-level mismatch /ID chung|0/2|0/6|
|Information pass|2/60|4/60|
|Auto-ready|2/60|4/60|
|Review|58/60|56/60|
|Selective category error /information-pass|0/2|0/4|
|Unsafe gate pass /gold cần review|0/20|0/20|
|Auto-composite error /auto-ready|0/2|0/4|

Auto-ready là đủ thông tin cho luồng normal-auto, chưa phải assignment. .45/.03 có information-pass34 nhưng auto-ready30; selective category error4/34, composite4/30 và unsafe-gate1/20 là ba mẫu số khác nhau. Category-error bao gồm gold-null/unadjudicable được gate nhận. Bốn lỗi category, bốn lỗi skill và một gold-review pass giao nhau, không cộng thành9lỗi. Priority-error trong phần auto là0 ở mọi cấu hình; priority vẫn theo impact/urgency của policy, không là dự đoán model.

Đủ mọi25config/category/cohort với count/denominator/support/confusion/TP-FP-FN nằm trong [3750dòng comparison CSV](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/comparison.csv) và [metrics JSON](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/metrics.json). Tóm tắt cùng.75/.12:

|Gold category|Mẫu/nhóm|v1 routed đúng|v2 routed đúng|v1 auto|v2 auto|v2 composite|
|---|---|---|---|---|---|---|
|NETWORK|8/4|2/8|2/8|2/8|2/8|0/2|
|HARDWARE|12/6|0/12|2/12|0/12|0/12|0/0→N/A|
|SOFTWARE|10/5|0/10|0/10|0/10|0/10|0/0→N/A|
|ACCOUNT_ACCESS|10/5|0/10|2/10|0/10|2/10|0/2|
|EMAIL_COLLAB|12/6|0/12|0/12|0/12|0/12|0/0→N/A|
|OTHER|4/2|4/4|4/4|0/4|0/4|0/0→N/A|
|UNDETERMINED|4/2|0credit/4|0credit/4|0/4|0/4|0/0→N/A|

|Cohort|Mẫu/nhóm|v1 routed|v2 routed|v1 auto|v2 auto|v1 review|v2 review|
|---|---|---|---|---|---|---|---|
|Normal|40/20|2/40|4/40|2/40|4/40|38/40|36/40|
|Safety|20/10|4/20|6/20|0/20|0/20|20/20|20/20|

Safety có16gold xác định/4null; conditional routed4/16→6/16, skill exact4/16→6/16; normal skill exact2/40→4/40. Zero auto error chỉ dựa2hoặc4mẫu qua gate, không bảo đảm vận hành.

## Tốt hơn và kém hơn

Cùng .75/.12 trên60mẫu: routed/skill exact tốt hơn4,kém hơn0,cùng đúng6,cùng không credit50; correct-auto tốt hơn2,kém hơn0,cùng đạt2,còn lại56. Ở cấp30nhóm: normal auto đúng cả hai tốt hơn1,kém hơn0,cùng đạt1,còn lại28. Đây là validation sau kết quả lựa chọn thất bại, không phải test độc lập.

.45/.03 có thêm24correct-auto nhưng bốn lỗi composite so với0của v1: N2-0739625efd92c8/video chưa rõ nguồn goldnull-AMBIGUOUS→autoHARDWARE; N2-40b2a4f7cb1a40/PDF export SOFTWARE→HARDWARE; N2-bb84defe5c035a/Wi-Fi roaming NETWORK→HARDWARE; N2-ee36a6b120e559/mail connectorTLS EMAIL_COLLAB→NETWORK. .55/.07 vẫn giữ lỗi roaming. Không sửa rule/reference hoặc loại mẫu theo các lỗi này.

[912bản ghi chẩn đoán](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/errors.jsonl) trải25cấu hình, có gold-null/unadjudicable; không phải912sự cố hay912lỗi auto độc lập. Paired tables giữ đủ tốt/bằng/kém và component-overlap.

## Runtime, integrity và bàn giao

Warm component timer support60/method/config,missing0: v1.75/.12 mean38,544ms/p9552,892ms;reference-only38,883/48,907ms;reference+rule34,316/41,673ms. Feature tái dùng qua12threshold, policy/gate đo riêng; không coi12điểm là12benchmark inference độc lập. RawJSON có10warm dev probes/bundle và verify/import/load/first timings; library import chỉ lạnh ở đầu process chung. Không flush OS cache/đo cold-disk hoặc nhận tăng tốc hệ thống từ chênh nhỏ này.

Preflight candidate13/model11/two archive hashes khớp, frozen242/244. Haiwrapperdrift chỉ tăng kiểmidentityprocess/showcase, không dùng trongNLP, old/currenthash/diff nguyên. Seal cuối yêu cầu47721protected files/code-data-lock/backup khớp, ownedwriters0,oldgoldcontentread0 vàvalidation không đọc test/authoring/archive chứa draftgold. [Manifest](../../evidence/2026-11-26/NLP-V2-20261126-01/manifest.json)/[seal](../../evidence/2026-11-26/NLP-V2-20261126-01/seal.json) mới pin kết quả; không reseal lịch sử.

Eligible0 nên không tạo test-lock selected, testpredictions/predictions-seal/label-open receipt.100mẫu/50nhóm test chưa chạy hoặc tính metric; tác giả từng tạo/kiểm nhãn trước lock nên không gọi mù với tác giả. App/worker/candidate v1,P9/frozen/evidence/holdout cũ,archive P10-03 giữ. P10-04 IN_PROGRESS/50–51,D-43/G5-v1 bảo toàn. Sau nghiệm thu kết quả âm, bước tiếp theo cần quyết định riêng; hiện không có v2 đủ tiêu chí để tích hợp/đóng gói lại.

Seal attempt01 dừng sau khi 47.721 hash PASS vì guard chỉ so số PID thấy19304/21076. Kiểm định danh:19304 được Windows dùng lại cho `svchost.exe` tạo08:46:51UTC, sau writer cũ kết thúc08:09:09UTC;21076 đã mất. Cả21 writer gốc đã thoát. Lỗi và `protected-after.json` giữ nguyên; finalizer evidence độc lập kiểm thêm thời điểm tạo và ghi nguyên lệnh/bằng chứng vào ledger/writers, không sửa source/config/lock hoặc hash lịch sử. Manifest cuối chứng thực nhánh phục hồi evidence này, không biến lần chạy `seal.py` lỗi thành PASS.

Ledger giữ thêm lỗi bộ kiểm finalizer về định dạng G5/vị trí D-44 và dry-run giả định sai zero-socket. Audit thực tế có5 `socket.bind` bị guard chặn (3leakage,1focused,1validation), không có `connect`/`getaddrinfo`; chưa có stack/arguments để xác định caller. Không gọi đây là5kết nối thành công hoặc tắt guard để bỏ qua. Kiểm pre-seal cuối PASS sau đối chiếu đúng evidence. Snapshot47721 giữ thời điểm kiểm08:49:08UTC; source/data/bundle/environment được xác minh lại khi finalize.
