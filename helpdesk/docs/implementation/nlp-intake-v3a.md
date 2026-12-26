# NLP-v3A — hồ sơ triển khai D-45

Đã hoàn tất gói đầu dev–validation, chọn **A-local**; chưa mở test100 hoặc tích hợp. P10-04 vẫn IN_PROGRESS50/51, chất lượng vận hành/NLP-QUAL-01 chưa nghiệm thu.

[Báo cáo đầy đủ](../../experiments/nlp-intake-v3a/runs/NLP-V3A-20261126-01/report.md) · [Protocol](../../experiments/nlp-intake-v3a/config/protocol-v3a.json) · [Rubric](../../datasets/nlp-intake-v3a/rubric-v3a.md) · [Nhãn/lock](../../datasets/nlp-intake-v3a/manifest.json) · [Selection](../../experiments/nlp-intake-v3a/manifests/selection.json) · [Evidence seal](../../evidence/2026-11-26/NLP-V3A-20261126-01/seal.json).

Nguồn chuẩn research01§4–5,03§8,05§16,09§5/7 và D-00/01/02/45. D-45 cho phép semantics tiếp nhận trong experiment: chọn task bằng evidence trước category; category từ policy task, cosine/margin chỉ diagnostic. Contract artifact riêng; không đổi DTO/API/app/candidate/engine. Critical/thiếu form/OOD/quá dài/đa vấn đề độc lập/mơ hồ task/urgency conflict vẫn chặn; không yêu cầu biết nguyên nhân gốc khi task đủ rõ.

Nhãn được tạo trước A code/predictions;80adjudication,160mẫu/80nhóm, mỗi route có input quotes và lý do. Serializer không import rule/model/prediction. Người gán là cùng codex_assistant_synthetic phát triển phương pháp, không có expert/custodian độc lập; validation đã xem lịch sử, hai paraphrase tương quan. Không điều chỉnh nhãn sau kết quả.

|Validation60|v1|A-local|
|---|---|---|
|Skill precision|2/2 (100.00%)|40/40 (100.00%)|
|Skill recall|2/52 (3.85%)|40/52 (76.92%)|
|Skill exact chuyên môn|2/52 (3.85%)|40/52 (76.92%)|
|Correct NLP-eligible / toàn input|2/60 (3.33%)|31/60 (51.67%)|
|Review rate|58/60 (96.67%)|29/60 (48.33%)|
|Lỗi auto tổng hợp tiếp nhận|0/2 (0.00%)|0/31 (0.00%)|
|Category đúng theo route mới|6/60 (10.00%)|44/60 (73.33%)|
|Category đúng theo nhãn cũ|6/60 (10.00%)|44/60 (73.33%)|

A-linked có cùng mọi scored slice, chọn A-local theo tie. Normal-gold40mẫu, A đúng31/40;13/20nhóm normal đúng cảhai, từngcategory chuyên môn có≥2nhóm. Critical4/4 phát hiện/chặn;20/20goldreview giữ. Category mới/cũ cùng44/60 trên validation vì đáp án category trùng tại cohort này; nhiều route chỉ được kiểm trên dev. Dev cuối A68/100 correct eligible so v1 78/100; không che kết quả kém.

54focusedPASS/59regressionPASS, tokenizer160nhãn, leakage/provenance, oracle/replay9method-runs và selection review PASS. Giữ annotation-lock-01/focused-01/regression-01 lỗi và source/XML. Frozen lock `e88436b92f720f26e2171079c19ebafa8545dbca904ad5a52977af97cdc1c7ca`; không sửa code/config/labels sau freeze. Wrapper dot-source storage/remap cache/temp sang `.local/nlp-v3a-20261126-01` trênD/offline và ghi PID+creation/exit; actual Python child PID có thể khác Windows venv launcher, receipt lưu cả hai. Không chạy lại vào run cũ sau seal; mới phải scope/run riêng.

Baseline candidate13/model11/v2seal76khớp,47799protected; haiwrapperP9 drift đã ghi old/current và không tham gia experiment. Integrity/writers/seal thuộc run mới, không reseal lịch sử. App/worker/MySQL/assignment thực tế không chạy; nguồn lực/quyền/capacity/slots/owner chưa được nghiệm thu cho A. Đề nghị test riêng A-local đã khóa theo mục bước tiếp theo báo cáo, rồi mới xét tích hợp sau.

Đã sửa duy nhất file10 hiện có đúng control/P10-04/NLP-QUAL-01/log11/D-45; các file tạo nằm trong scope.json. Backup file10 tại `.local/backups/nlp-v3a-20261126-01/file10.before.md`, restore chỉ nếu currenthash còn bản run; giữ mọi artifact/lỗi/decision lịch sử. Không Git/reset/clean/CodeGraph/DB/API/worker/test100/B.


Phạm vi còn hạn chế qua đọc source (không phải phép đo mới): parser hữu hạn có thể tiếp tục review khi các giả thuyết nguyên nhân nhắc nhiều task, hoặc khi title/mô tả healthy nói về các chức năng khác nhau. Không diễn giải việc bỏ yêu cầu biết nguyên nhân gốc thành đã xử lý mọi cách diễn đạt chưa rõ nguyên nhân. Giữ nguyên code sau validation; cải thiện tiếp cần version/protocol và validation mới được duyệt. Các task policy hiện hành đều có một mandatory skill; cohort này chưa chứng minh chất lượng với task cần nhiều kỹ năng đồng thời.


Finalization evidence: lần trực tiếp `seal.py finalize` dừng ở `assert not forbidden` sau khi writers/integrity đã kiểm, do predicate xét đoạn `D:\test` của path ngoài datasets. Giữ nguyên source frozen/snapshot và writers.json của lượt lỗi; không gọi lần đó PASS. `finalizer-failure-01.json` tái hiện 168 false-positive audit records và bộ kiểm path tương đối dưới datasets xác nhận0content-read test. Finalizer evidence độc lập trong runtime/history hoàn tất từ protected-after đã PASS47799, tái kiểm frozen/candidate/nhãn/metric/replay và PID+creation; không sửa hash lịch sử hoặc kết quả. writers-final.json/manifest.json/seal.json là chứng cứ cuối; stdout exit1 gốc được ghi trong commands/failure receipt.
