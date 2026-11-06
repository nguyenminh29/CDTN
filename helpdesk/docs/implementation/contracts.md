# Contract triển khai — P0-04

**Version:** contract-v1, 05/11/2026. Baseline: 01 mục 3–5, 02 mục 11/13, 03 mục 8.2/8.6, 09 mục 5–6/10/12. Trạng thái/evidence tại [kế hoạch 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md).

Source chính: `backend/app/schemas/enums.py`, `contracts.py`, `configuration.py`, `dataset.py`. Bundle [contracts-v1.schema.json](../../configs/contracts-v1.schema.json) có schema Pydantic cho từng DTO và toàn bộ enum. Mỗi schema có `$defs` riêng; đây là schema bundle để tích hợp sau, chưa phải OpenAPI của endpoint nghiệp vụ đã hoạt động. API hiện tại vẫn chỉ là health của P0-03.

## Ranh giới dữ liệu

| DTO | Trường và trách nhiệm |
| --- | --- |
| CreateTicket | title ≤255, description ≤20.000 ký tự, impact/urgency; không nhận requester_id, technician_id, priority hoặc score. Requester lấy từ token; idempotency ở header/context |
| AnalysisRequest | ticket_id/input_revision, title/description, impact/urgency_reported có thể thiếu, locale; version model/reference/rule/taxonomy/preprocess/template. Chỉ input tại thời điểm tạo/bổ sung, không comment/solution |
| AnalysisResult | Immutable DTO: ranking các category khác nhau, raw cosine có thể âm, margin top hai category, required skill/evidence, urgency suggestion hoặc null, flags/review, metadata/time. Không có priority/estimate/SLA hoặc technician |
| EffectiveTicketData | Output policy **đầy đủ**: category chuyên môn, skills, impact/urgency, priority, estimate dương, due_at, policy version, input/row version, source/hash/validation. Ticket chưa đủ dữ liệu hoặc OTHER vẫn ở review; không dùng DTO đầy đủ này để che trường thiếu |
| DispatchSnapshot | as_of/horizon_end, department, dispatch_version, policy/config hash; ticket OPEN, tài nguyên có skill đã xác nhận, account/role/ca/availability, assignment cũ. Assignment cũ không được đồng thời là ticket quyết định |
| Proposal | Algorithm, solver_status, run_status=COMPUTED, assignments/unassigned/reasons, U/V/M/objective/bound/timing. Không có persisted assignment ID; FEASIBLE không được đổi tên OPTIMAL |
| CommitResult | COMMITTED/STALE/REJECTED tách solver status; chỉ COMMITTED có ID assignment đã lưu. Commit thất bại không trả owner mới |
| CommandContext | Actor từ auth, operation, resource, idempotency key và payload hash; không nhận actor tin cậy từ body requester |
| ReviewCase | Reason/status/blocker độc lập; dedupe key bắt buộc; các reason thiếu nguồn lực không được đặt blocker=true |
| TicketInput / Annotation | Sample ID và incident_group_id cho dữ liệu nghiên cứu; tách input khỏi gold labels. Không dùng sample ID thay ticket DB ID |

DTO từ chối field lạ, NaN/Infinity trong score/cost, timestamp naive hoặc không ở UTC, skill level ngoài 1–5 và phút/ID không phải số nguyên đúng miền. Không có skill tương đương level 0; không tạo assessment level 0. Timestamp serialize dạng ISO 8601 UTC; DB tương lai dùng DATETIME(6) theo UTC. Skill/category dùng code ổn định kèm seed ID trong taxonomy; loader kiểm tra cặp ID/code. Đây là seed ID cho DB mới, không phải ID được đo từ DB cũ.

`AnalysisResult.margin=null` và review khi chưa có hai category; không gán margin=1. Raw cosine giữ [-1,1], không biến thành xác suất. Hai reference thuộc cùng category không được tính thành hai category. `OTHER` là fallback route; ranking vẫn giữ các specialist score để audit. Schema kiểm tra cấu trúc và toán margin; rule/gate được triển khai ở P2-02/03, chưa có ở chặng này.

## Version và xác thực thủ công

| Giá trị | Quy tắc phía service/persistence cần thực hiện sau |
| --- | --- |
| input_revision | Tăng khi title/description/impact/urgency đầu vào thay đổi; NLP cũ và validation cũ hết hiệu lực |
| row_version / expected_version | Command so phiên bản dòng; correction category/skills/estimate tăng row version, giữ analysis gốc |
| dispatch_state.version | Tăng khi thay đổi ảnh hưởng quyết định nguồn lực/tải/policy; so lại lúc commit |
| Immutable config versions | Đổi policy/model/reference/rule tạo version mới và lưu hash; không sửa lịch sử run |

`effective_data_hash` là SHA-256 của JSON UTF-8 canonical (sort key, separators `,`/`:`, giữ Unicode), gồm category, required_skills theo thứ tự đã chuẩn hóa, impact, urgency, priority, estimated_minutes, due_at UTC, policy_version và input_revision. Helper `effective_fingerprint` nhận JSON đã chuẩn hóa; service sắp xếp requirements theo skill_id trước khi tạo dữ liệu mới. Không gồm row_version/source/validation để tránh hash đệ quy. DTO kiểm lại hash từ chính fields, validation marker phải khớp cả hash và revision. Điều này bắt được sửa effective data mà quên vô hiệu validation dù input_revision không đổi.

Schema không cập nhật version hoặc lưu audit thay service. Cần một service dùng chung cho correction/validation và revalidation ở P4/P5; auth và transaction vẫn phải kiểm tại thời điểm thực thi.

## Command và tiền điều kiện

`VersionedCommand` là body tối thiểu cho accept/start/confirm-close. `ReasonedCommand` dùng cho unable/request-info/escalate khi chưa cần payload riêng. ProgressCommand nhận remaining ≥0; ResolveCommand cần solution. CommentCommand có visibility PUBLIC_TO_REQUESTER/INTERNAL; backend tương lai kiểm role và lọc nội dung trả ra.

| Command | Hình dạng DTO | Điều kiện service phải kiểm, chưa thực thi trong P0 |
| --- | --- | --- |
| CORRECT | ReviewDecision: changes khác rỗng, reason, expected_version | Tăng version đúng loại; giữ analysis; vô hiệu validation; không tự cho auto |
| VALIDATE | ReviewDecision, resolved_reasons | Toàn bộ effective data hiện hành đầy đủ; xử lý từng blocker; marker hash/revision đúng |
| CORRECT_AND_VALIDATE | ReviewDecision + changes | Hợp current data với changes, chạy policy và xác nhận toàn bộ trong một command; không nâng score |
| REQUEST_INFO | ReviewDecision hoặc ReasonedCommand | Trước giao OPEN/REVIEW_REQUIRED, không giữ tải; sau start WAITING_REQUESTER giữ tải; comment không tự resume |
| ESCALATE | ReviewDecision cần escalation_target | Ghi action/target/reason, giữ owner đến command đổi người hợp lệ |
| RESUME_REOPEN | ReviewDecision cần remaining_minutes >0 | Pending REOPEN_REQUEST, cùng owner còn hợp lệ; reserve một lần, IN_PROGRESS, giữ hạn/attempt; fail giữ pending/old owner |
| Requester reopen | ReopenRequest chỉ reason + expected_version | Từ RESOLVED, trả 202; requester không được khai remaining; chặn close khi pending |
| Manual assign | ManualAssign: technician_id/reason/expected_version/risk_acknowledged | Dữ liệu đã xác minh; Critical/risk có quyết định ngoại lệ; vẫn đủ skill/ca/phút/slots |
| Reassign | Reassign thêm remaining_minutes >0 | Old/new atomic; người mới accept/start; fail giữ old. Không đếm reservation cũ hai lần |

CORRECT thay input impact/urgency phải tăng thêm input_revision; sửa category/skill/estimate không thay input gốc. CAV không được đưa P1/Critical chưa xử lý vào normal auto. Reopen CLOSED không được hỗ trợ; tạo ticket mới liên kết nếu cần.

Reason bổ sung `NO_ACTIVE_SLOT` tách lý do chẩn đoán thiếu slots; cùng nhóm resource review không blocker như NO_CAPACITY. Các reason SLA_RISK/SLA_BREACHED cần context: ticket chưa giao có thể blocker theo policy; warning sau giao không tự đổi owner. Trạng thái review OPEN tự nó không phải blocker.

## Quyền và transaction giữ theo baseline

Năm role REQUESTER/TECHNICIAN/SUPERVISOR/IT_MANAGER/SYSTEM_ADMINISTRATOR; một người có thể kiêm role. Role là hợp quyền nhưng vẫn kiểm resource Own/Assigned/Dept; Admin không tự có quyền Supervisor. `SUPERVISOR` là code cho actor Helpdesk/Supervisor, không phải gộp bỏ Manager.

Command quan trọng dùng Idempotency-Key scope user + operation + resource; cùng key/payload trả kết quả cũ sau kiểm auth hiện hành, khác payload trả 409. Lock order: dispatch state → ticket IDs tăng → technician IDs tăng → assignments. Encode/solve ngoài transaction ghi. Kiểm lại ca/SLA ngay lúc commit dù version không đổi. Các yêu cầu này mới là contract, chưa phải bằng chứng MySQL locking đúng.

HTTP/error envelope theo 02: 201 tạo sau commit, 202 pending/job, 409 version/state/key conflict, 422 payload/technician không hợp lệ, 401/403/404 theo quyền; ErrorEnvelope gồm code/message/reasons/correlation_id. Chưa thêm endpoint nghiệp vụ hoặc generated frontend client trong task này.
