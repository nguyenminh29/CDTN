# NLP độc lập — P2-02 đến P2-04

**Version:** NLP-P2-20261105-v1, 05/11/2026, Asia/Barnaul. **Kết quả:** đủ G1 về chức năng tích hợp; chất lượng validation còn hạn chế rõ rệt.

Đã đọc lại START_HERE/kế hoạch 10, 01/03/09 và kiểm source/evidence FOUNDATION-20261105-v1. Giữ G0 và các DONE trước, không dùng kết luận thiếu phụ thuộc ở buổi P2-01. Config lock, dataset manifest và encoder source khớp hash. Không sửa contract-v1, policy/taxonomy/reference đã bàn giao hoặc dependency lock. DB kiểm lại READ ONLY/ROLLBACK: MySQL 8.4.13:3307, `helpdesk_dev`, app account/datadir đúng dự án, tables/FK/index `[]`; không migration/seed. DB cũ vẫn chưa audit.

## Luồng thực thi

`NLPService.analyze(AnalysisRequest)` trả `AnalysisResult` contract-v1. `NLPService.run(request, created_at=..., row_version=...)` trả `PipelineResult`: analysis gốc, `policy_result`, gate, token count, signal evidence, thresholds thực dùng và `truncation_applied=false`. Chưa có persistence/worker/API nghiệp vụ; bên gọi tương lai phải kiểm revision/transaction trước lưu.

1. Chuẩn hóa NFC và khoảng trắng, giữ dấu/phủ định/mã lỗi. Template cố định `Tiêu đề: ...\nMô tả: ...`; chỉ title/description của revision hiện hành, không comment/solution. Metadata `nfc-whitespace-v1`, `title-description-v1`.
2. Tokenizer thật từ encoder P2-01 đếm cả special tokens, giới hạn 128. Vượt giới hạn → `TEXT_TOO_LONG`, không encode/cắt/chunk; ranking rỗng, margin null, review. Rule vẫn kiểm Critical trên toàn nội dung. Inference lỗi → `NLP_ERROR`, giữ ticket_id/revision để caller retry/review.
3. 50 reference giữ nguyên, 10/category, dev-only. Embedding normalize `(50,384)` lưu NPZ; cache key gồm model/revision/file lock, reference version/hash, preprocess và template. Cache có metadata/vector checksum và kiểm norm/shape; thiếu cache thì encode, sai cache thì báo lỗi. Validation đã tái dùng cache của dev.
4. Score mỗi category = **max cosine** của reference thuộc category đó; margin là chênh top hai category khác nhau. Giữ cosine âm, chỉ chặn overshoot float vượt ±1. Không dùng mean/top-k/centroid. Tie category theo code, reference tie theo thứ tự file; supporting reference ID luôn lưu. Một category không đủ margin → lỗi cấu hình trước analyze.
5. Rule `nlp-rule-v1` xây từ dev và baseline; chọn task trong category đã được embedding xếp hạng, rồi lấy bộ skill nhỏ/min_level/estimate từ policy. RULE có evidence nguyên văn clause; không có task evidence thì dùng category default với source CATEGORY_POLICY. Nhiều task khác nhau mở AMBIGUOUS, không normal auto. OTHER không có bộ skill suy diễn.
6. Skill ID/code phải thuộc catalog. Cấu hình rule/task không hợp lệ bị từ chối khi nạp; gate còn kiểm ID/code hiệu lực. Rule dùng clause và các mẫu phủ định/healthy cụ thể; “VPN không kết nối” vẫn là evidence lỗi, “không dùng VPN”/“VPN vẫn hoạt động bình thường” không tự thêm VPN skill. Đây là dictionary hữu hạn, không phải hiểu phủ định tổng quát.
7. Urgency suggestion chỉ khi có evidence, source RULE, thiếu thì null. LOW↔HIGH conflict mở review; không ghi đè mức requester. Priority = impact×urgency_reported; estimate từ task policy, nhiều task dùng max estimate và review. SLA = created_at + phút liên tục theo policy; nếu đã có hạn thì lấy min để không tự gia hạn. Analysis không có priority/estimate/SLA/technician.
8. Gate cộng flags/reasons, không bỏ blocker vì cosine cao. Missing/OTHER/ambiguous/multi/too-long/conflict/unknown skill/lỗi inference/độ tin cậy thấp không normal auto. P1 hoặc Critical chưa xử lý luôn bị chặn. Resource review NO_CAPACITY/NO_ACTIVE_SLOT... không biến thành information blocker. `READY` chỉ là đủ thông tin cho bước nguồn lực, chưa phải đã giao.

Manual marker chỉ được dùng ở helper thuần khi khớp revision và effective hash; nó thay đánh giá độ tin cậy sau khi các information reason đã được service có thẩm quyền xử lý. Không tự bỏ Critical/P1 hoặc resource constraints. P2 không triển khai command Supervisor, quyền, audit hay assignment; không coi unit test helper là AT-10 end-to-end đã xong.

## Dev, validation và lựa chọn ứng viên

Trước validation đã ghi [protocol](../../evidence/2026-11-05/P2-02-04/dev-v2/selection-protocol.json): grid từ policy gồm score 0,45/0,55/0,65/0,75 × margin 0,03/0,07/0,12. Trong các cấu hình không có unsafe auto/Critical auto quan sát được, chọn coverage lớn nhất; tie chọn margin rồi score cao hơn. Unsafe = gold yêu cầu review, hoặc sai routed category, mandatory skill/min_level hoặc priority trong phần auto. Không tự đặt tiêu chí sau khi xem kết quả.

Dev-v1 phát hiện “nghi” khớp bên trong “nghiệp” trước “mã hóa Unicode”, gây một Critical false positive. Đã sửa ranh giới từ, thêm regression và chạy dev-v2. Giữ dev-v1 với snapshot source/config cũ. Dev-v2 và validation-v1 có cùng source/rule/reference hash; không sửa rule hoặc reference sau khi xem validation. Mỗi run có snapshot runtime để tái lập, predictions cho đủ 12 cấu hình và raw metrics. Nhãn test/authoring không được import; runner có audit hook chặn đọc test và Python socket.

Chọn **nlp-candidate-v1**, score ≥ **0,75**, margin ≥ **0,12**. Đây là ứng viên validation, chưa khóa protocol P9. Policy-v1 vẫn giữ `selected_nlp_thresholds=null` và NOT_VALIDATED; không sửa lock nền hoặc tuyên bố đã validation estimate/SLA. Candidate riêng ghi threshold, metadata, source/config hashes và evidence; `NLPService` mặc định từ chối dùng candidate nếu metadata/hash không khớp. Khi phát triển không dùng candidate phải truyền threshold rõ ràng.

| Chỉ số tại cùng ngưỡng ứng viên | Dev | Validation |
| --- | --- | --- |
| Mẫu / nhóm | 100 / 50 | 40 / 20 |
| Qua normal-auto information gate | 80/100 (80%), 40 nhóm | 4/40 (10%), 2 nhóm |
| Review | 20/100 | 36/40 |
| Unsafe trong phần qua gate | 0/80 | 0/4 |
| Critical phát hiện / cho auto | 2/2; 0 auto | 2/2; 0 auto |
| Gold yêu cầu review được giữ review | 20/20 | 10/10 |
| Routed category đúng trên gold không null | 88/94 | 6/36 |
| Raw top specialist đúng trên gold specialist | 87/88 | 23/34 |
| Skill set/min_level đúng trên gold specialist | 82/88 | 4/34 |
| Skill TP / FP / FN | 82 / 0 / 6 | 4 / 0 / 30 |

Các mẫu gold category=null (dev 6, validation 4) vẫn thuộc denominator coverage/review, chỉ loại khỏi category accuracy. OTHER fallback vẫn tính là category dự đoán; không che việc abstain bằng loại mẫu sai khỏi accuracy. Raw top metric tính các mẫu text dài không có ranking là không đúng; không âm thầm bỏ chúng khỏi denominator. Dev chứa reference nên metric dev không phải ước lượng khái quát hóa. Validation gồm cặp paraphrase trong 20 nhóm, nhãn synthetic một tác giả, chưa có expert review độc lập.

**Hạn chế chính:** validation chỉ nhận 4 mẫu; zero error trên 4 mẫu không chứng minh an toàn vận hành. 26/30 mẫu gold không yêu cầu review vẫn phải review ở ngưỡng chọn. Tại score=0,65/margin=0,12: nhận 7/40 nhưng có 1 lỗi skill. Tại 0,45/0,03: nhận 27/40 nhưng có 13 unsafe (8 sai category, 13 sai skill; các loại lỗi có thể giao nhau). Không chọn ngưỡng thấp để làm coverage đẹp. Các dictionary/task defaults còn thiếu cách diễn đạt, và reference chưa khái quát hóa tốt sang nhóm mới; cần nghiên cứu thêm trên dev ở version mới nếu muốn cải thiện, tiếp tục không tune theo test.

`errors.json` là danh sách đối chiếu chẩn đoán, có cả gold=null được cố ý route OTHER; số dòng đó không đồng nghĩa số unsafe auto. Tất cả count/denominator, macro-F1, precision/recall và reason counts có trong JSON. Đánh giá này là P2, không phải ba tầng thực nghiệm P9 hoặc nghiệm thu notification/Supervisor/worker tích hợp.

## Kiểm tra, bằng chứng và sử dụng lại

**66 tests PASS, 22,59 s, không warning**: 45 kiểm tra nền/health/encoder giữ nguyên + 21 kiểm tra NLP service. Có encode MiniLM thật, cache invalidation/corruption, category margin/negative score, token boundary, missing input, Critical, phủ định, unknown rule/task, deadline, inference error, version/marker cũ và candidate hash. [Log hồi quy](../../evidence/2026-11-05/P2-02-04/pytest-final.log).

- [Audit đầu vào](../../evidence/2026-11-05/P2-02-04/input-audit.json), [dev-v2](../../evidence/2026-11-05/P2-02-04/dev-v2/summary.json), [validation-v1](../../evidence/2026-11-05/P2-02-04/validation-v1/summary.json), [grid CSV](../../evidence/2026-11-05/P2-02-04/validation-v1/threshold-grid.csv).
- [Candidate](../../configs/nlp-candidate-v1.json), [rule](../../configs/nlp-rules-v1.json), [reference embeddings](../../evidence/2026-11-05/P2-02-04/reference-embeddings.npz), [predictions](../../evidence/2026-11-05/P2-02-04/validation-v1/predictions.jsonl), [diagnostics](../../evidence/2026-11-05/P2-02-04/validation-v1/errors.json).
- [Artifact checks](../../evidence/2026-11-05/P2-02-04/artifact-check.json), [verification/hash](../../evidence/2026-11-05/P2-02-04/verification.json), [DB chỉ đọc](../../evidence/2026-11-05/P2-02-04/db-audit.json).

Ví dụ chạy từ `helpdesk/`, giữ model cache và environment P0-02/P2-01:

```python
from datetime import datetime, timezone
from app.nlp.service import NLPService
from app.schemas.contracts import AnalysisRequest

service = NLPService()  # future worker holds one instance; API does not load this
request = AnalysisRequest(ticket_id=101, input_revision=1,
    title="VPN lỗi kết nối", description="Máy trạm không kết nối được VPN.",
    impact="LOW", urgency_reported="MEDIUM", versions=service.versions)
result = service.run(request, created_at=datetime.now(timezone.utc))
```

Tái lập benchmark dev/validation bằng `scripts/run-nlp-validation.py` với `--split dev|validation`, `--output` thư mục evidence mới; validation bắt buộc `--dev-freeze <dev-run>/freeze.json`. Script không ghi đè run hoặc tự sửa rule/candidate hiện hành. Bản `candidate.json` trong run được đối chiếu rồi đưa vào config; khi source/config đổi, phải tạo phiên bản và validation lại. `scripts/verify-nlp-stage.py` kiểm lại 24 aggregate độc lập, contract/catalog/evidence/policy, config/test hashes; chạy lại cần output mới nếu muốn giữ lần audit trước.

**G1 đạt theo điều kiện chức năng của kế hoạch:** encode thật; analyze/ranking/skill/policy/gate có version; các exception quan trọng được review; xem và tái lập lỗi/validation được. Không có mức accuracy/coverage tối thiểu được chốt cho G1; coverage 10% là NLP-QUAL-01 còn mở, cần mang theo khi tích hợp/viết báo cáo. Chưa làm P3 trở đi, chưa có assignment hoặc công bố chất lượng cuối cùng.
