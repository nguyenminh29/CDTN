# Kiến trúc, worker, dữ liệu, transaction và API

**Bộ tài liệu:** IT Helpdesk — Nghiệp vụ và thiết kế kỹ thuật  
**Đề tài:** Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc  
**Sinh viên:** Nguyễn Quang Minh — A44189  
**Giảng viên hướng dẫn:** Nguyễn Trung Thực  
**Phiên bản:** 1.0 — DOCSET-20261014-v1  
**Ngày, giờ tạo nội dung file:** 14/10/2026, 21:14:12 (UTC+07:00; Asia/Barnaul)  
**Timestamp ISO 8601:** `2026-10-14T21:14:12+07:00`  
**Trạng thái:** Thiết kế để triển khai, chưa phải kết quả đã cài đặt/thực nghiệm.  
**Căn cứ:** BM02 bản cập nhật 14/10/2026, version 1; kế hoạch đã chuẩn bị và các điều chỉnh mới nhất.

[Mục lục và nguồn nghiên cứu](00_Muc_luc_va_Doi_chieu_BM02.md) · [BM02 nguyên văn đối chiếu](06_BM02_Nguyen_van_Doi_chieu.md)

**Bổ sung ngày 17/10/2026 — BA-20261017-v1:** Đồng bộ blocker/queue, correction và reopen với file 01 mục 2A, 5.4–5.5. Đây là đề xuất hoàn thiện thiết kế, chưa phải hành vi đã cài đặt. [09 — Thiết kế kỹ thuật PoC](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) cụ thể hóa stack, contract, worker và nghiệm thu; không đổi kiến trúc một ứng dụng, một worker, MySQL.

## 7. Kiến trúc logic và tổ chức triển khai

### 7.1. Thành phần và trách nhiệm

```mermaid
flowchart TB
    UI["React và Ant Design"] --> API["FastAPI và RBAC"]
    API --> DOMAIN["Ticket và Policy Services"]
    DOMAIN --> DB["MySQL: dữ liệu, job, audit"]
    WORKER["Một worker nghiệp vụ"] --> DB
    WORKER --> NLP["NLP Service"]
    WORKER --> ENGINE["Assignment Engine"]
    ENGINE --> SOLVER["OR-Tools CP-SAT"]
    WORKER --> SLA["SLA monitor"]
```

Sơ đồ biểu diễn phụ thuộc logic, không yêu cầu mỗi ô là một máy chủ. Đề xuất deployment v1: frontend, một tiến trình FastAPI API, một tiến trình worker cùng repository, một MySQL. Worker dùng chung package service với API; NLP và engine có interface riêng để kiểm thử độc lập. Nếu PoC dùng chung process thì chỉ bật một scheduler, không để từng Uvicorn worker tự khởi tạo vòng điều phối.

| Module | Input/Output | Trách nhiệm |
| --- | --- | --- |
| Auth/RBAC | JWT → user/permissions | Xác thực, kiểm tra quyền và tài nguyên |
| Ticket Service | Command → ticket/event | Vòng đời, input revision, ownership, solution |
| Policy Service | Impact/urgency/category → priority, skill, estimate, SLA | Quy tắc version hóa, kiểm tra cấu hình |
| NLP Service | AnalysisRequest → AnalysisResult | Embedding, ranking, skill/urgency evidence, score/flags |
| Assignment Engine | DispatchSnapshot → AssignmentProposal | Lọc ứng viên, cost, CP-SAT, status và lý do |
| Dispatch Persistence | Proposal + snapshot version → commit/retry | Revalidation, transaction, idempotency, audit |
| Worker | Job → analysis/run/monitor outcome | Claim/lease/retry, gom batch, không mất công việc |
| SLA Service | Deadline/state → review/notification | Warning dedupe; không âm thầm đổi deadline |
| Notification Service | Event → in-app notification | Người nhận theo role/ownership; cùng transaction nghiệp vụ |
| Reporting/Evaluation | Snapshot/dataset → metrics/artifacts | Số đo vận hành tách kết quả thí nghiệm |

### 7.2. Giao tiếp và luồng dữ liệu

Frontend gọi REST API; API ghi MySQL và trả nhanh. Worker gọi Python interface của NLP/engine trong cùng codebase; không cần HTTP giữa các module v1. Một diagnostic endpoint NLP bảo vệ riêng có thể thêm khi cần kiểm tra, nhưng không cho requester ghi output NLP tùy ý.

```mermaid
sequenceDiagram
    participant R as Requester
    participant API as FastAPI
    participant DB as MySQL
    participant W as Worker
    participant E as NLP và Engine
    R->>API: Tạo ticket và Idempotency-Key
    API->>DB: Transaction: ticket, event, job
    API-->>R: 201: ticket và trạng thái chờ
    W->>DB: Claim job, đọc revision
    W->>E: Phân tích và kiểm tra gate
    E-->>W: Structured data và reasons
    W->>DB: Lưu analysis, READY hoặc REVIEW_REQUIRED
    W->>DB: Chụp batch và dispatch version
    W->>E: Giải CP-SAT ngoài transaction lưu
    E-->>W: Proposal và solver status
    W->>DB: Lock, revalidate, commit hoặc retry
    R->>API: Poll chi tiết ticket
    API-->>R: Assignment hoặc reason cần review
```

V1 có thể poll UI mỗi 5–10 giây tại màn hình đang mở, dừng khi không cần; chưa yêu cầu WebSocket. Critical alert được tạo từ lúc phát hiện, không đợi solver thường; notification trong app được lưu bền vững ngay cả khi UI chưa mở.

### 7.3. Cấu trúc repository đề xuất

```text
backend/
  app/api/                  # Router và permission dependencies
  app/schemas/              # Pydantic request/response
  app/models/               # SQLAlchemy models
  app/services/             # Ticket, policy, dispatch persistence, SLA
  app/nlp/                  # Encoder, reference matcher, rules, gate
  app/assignment/           # Snapshot DTO, eligibility, costs, CP-SAT
  app/worker/               # Entrypoint, job claim, retry và heartbeat
  app/core/                 # Config, auth, logging, DB factory
  migrations/               # Alembic
frontend/src/               # Pages, shared ticket UI, API client
configs/                    # Taxonomy, references, policy mẫu có version
experiments/                # Baselines, simulation, metric scripts
datasets/                   # Manifest, split và dữ liệu được phép dùng
tests/                      # Logic điều phối, tích hợp MySQL, API quyền
docs/                       # Bộ Markdown này, UML/ERD/ADR cập nhật
```

Cấu trúc là đề xuất, không xác nhận repository đã tồn tại. Chọn một phong cách SQLAlchemy đồng bộ cho v1 để giảm phức tạp; dùng Session ngắn theo request/job. Tính toán NLP/solver chạy trong worker, không chạy trực tiếp trên event loop của API.

## 10. Worker, transaction, concurrency và idempotency

### 10.1. Job bền vững

V1 dùng một worker xử lý job MySQL, loại NLP_ANALYZE, DISPATCH_WAKEUP, SLA_SCAN. Các thao tác ghi ticket và tạo job phải cùng transaction; nếu process dừng sau commit thì job vẫn còn. Không chỉ dùng queue in-memory hoặc `BackgroundTasks` làm nguồn công việc.

| Trường job | Vai trò |
| --- | --- |
| id/type/entity_id/input_revision | Xác định việc và dữ liệu đích |
| dedupe_key | UNIQUE cho loại việc + ticket + revision, hoặc wakeup window |
| status | PENDING, RUNNING, DONE, RETRY, FAILED |
| available_at/attempt_count | Lịch chạy lại và số lần thử |
| lease_owner/lease_until | Phát hiện worker chết và claim lại |
| last_error/created_at/finished_at | Theo dõi lỗi và audit kỹ thuật |

Claim trong transaction ngắn bằng locking read; `SKIP LOCKED` có thể dùng cho queue nếu cần [T12]. V1 vẫn chỉ chạy một worker. Lease có thời lượng cấu hình đủ cho inference/solver; heartbeat dùng Session riêng nếu job lâu. Job hết lease được claim lại, không mặc định thành công. Model warm-up thực hiện trước readiness để tránh tải model làm hết lease bất ngờ.

Retry mẫu tối đa 3 lần, backoff 5/15/45 giây, cấu hình được. Lỗi dữ liệu hoặc MODEL_INVALID không retry liên tục; mở review/alert kỹ thuật. Snapshot stale là xung đột tạm thời, lên lịch lượt mới với dedupe; không tạo notification mỗi lần. Chạy SLA scan định kỳ, ví dụ 60 giây, và batch nhỏ, ví dụ tối đa 20 ticket, cửa sổ gom 5 giây. Đây là cấu hình PoC cần đo, không yêu cầu hiệu suất sản xuất.

READY/QUEUED phải được quét lại định kỳ và khi nguồn lực thay đổi; wakeup job chỉ là tín hiệu. Review thiếu skill/availability/capacity là giám sát không blocker, không làm ticket mất điều kiện retry nếu thông tin vẫn hợp lệ. Retry hữu hạn của một job không đồng nghĩa ngừng xét ticket chờ nguồn lực vĩnh viễn. Worker kiểm tra timer scan/batch giữa các job để backlog NLP không làm hai hoạt động này bị bỏ qua mãi.

### 10.2. Một nguồn workload, không lưu các tổng độc lập tùy tiện

Nguồn chuẩn là ticket status + remaining minutes + assignment đang hiệu lực. Workload/active count được tính từ nguồn đó, hoặc cache có cơ chế cập nhật và kiểm tra lại. Không để mỗi API tự cộng một biến workload mà không đồng bộ resolve, reassign và cập nhật estimate.

Khi accept chưa start vẫn giữ reservation. WAITING_REQUESTER vẫn giữ reservation theo policy v1. RESOLVED không giữ tải; assignment vẫn hiệu lực để theo dõi người phụ trách. Technician báo không thể xử lý giữ owner và reservation đến khi Supervisor xử lý. Chuyển người làm giảm tải người cũ và tăng tải người mới trong một transaction.

### 10.3. Dispatch state/version cho quy mô nhỏ

Đề xuất bảng `dispatch_state` có một row cho bộ phận thử nghiệm: `id=1`, `version`, `updated_at`. Mọi transaction ảnh hưởng dữ liệu điều phối phải lock row này **trước khi đọc/sửa tài nguyên** và tăng version trong cùng commit:

- Tạo/sửa structured ticket data, trạng thái giữ nguồn lực, remaining minutes, resolve/close/reopen/reassign.
- Skill level, availability/leave/shift, capacity và active-ticket limit.
- Kích hoạt policy hoặc thay dữ liệu taxonomy dùng cho điều phối.

API comment không ảnh hưởng cấu trúc điều phối, read-only reporting và job heartbeat không cần tăng dispatch version. Đây là tradeoff hiệu suất đã chủ động chọn: tuần tự hóa ghi nguồn lực để dễ bảo đảm tính đúng, phù hợp mục tiêu không yêu cầu hiệu suất cao.

Snapshot đọc trong transaction consistent read ngắn, lấy dispatch version trước rồi các dữ liệu liên quan từ cùng snapshot. Đóng transaction trước inference/solver. Nếu có ghi nguồn lực trong lúc giải, version sẽ khác khi commit. Thời gian trôi qua không tăng version, nên availability theo ca, capacity còn lại và SLA phải được tính lại ở thời điểm commit dù version bằng nhau.

### 10.4. Quy trình lưu một batch

```text
Đọc snapshot S và version v; đóng transaction đọc
Giải ngoài transaction; lưu metadata run COMPUTED
Nếu không có nghiệm dùng được: ghi status/reason, kết thúc hoặc retry
Bắt đầu transaction ghi mới, dùng Session mới
  Lock dispatch_state(id=1) FOR UPDATE
  Nếu current.version != v: không lưu assignment, đánh dấu stale
  Lock các ticket theo id tăng dần
  Lock các technician liên quan theo id tăng dần
  Đọc hiện trạng mới bằng locking read theo cùng protocol
  Kiểm tra revision, status, owner, manual validation và policy
  Tính lại availability, capacity, load, active count, deadline/risk
  Kiểm tra tổng new load của cả batch, không chỉ từng assignment
  Insert assignments; update tickets; insert events và notifications
  Update run COMMITTED; tăng dispatch version
Commit
```

Nếu bất kỳ ticket/cặp nào không hợp lệ, v1 bỏ toàn bộ proposal của batch và chạy lại trên snapshot mới. Không tự thay technician hoặc giảm batch rồi ghi kết quả chưa được kiểm tra. Có giới hạn retry để tránh vòng lặp nguồn lực đổi liên tục. Run metadata có thể được ghi ở transaction khác sau rollback; không để event “đã giao” tồn tại nếu assignment chưa commit.

Lock order áp dụng cho **mọi** command ảnh hưởng nguồn lực: dispatch state → tickets tăng dần → technicians tăng dần → assignment rows. Kết hợp unique guard ở DB để chặn assignment trùng. Chỉ khóa ticket không đủ tránh vượt capacity do hai ticket khác nhau cùng giao một technician.

SQLAlchemy Session không chia sẻ giữa request và worker [T10]. Dùng transaction mới cho revalidation; không dùng entity cache từ snapshot cũ mà không refresh/locking read. Theo MySQL isolation đã chọn, kiểm tra rõ consistent read và locking read [T13]. Tất cả code path sửa nguồn lực phải đi qua cùng service; cập nhật DB trực tiếp ngoài protocol chưa được bảo đảm bởi cơ chế v1.

### 10.5. Idempotency

| Tầng | Cơ chế |
| --- | --- |
| Tạo ticket/command quan trọng | Header `Idempotency-Key`, key scope user + operation; lưu request hash và response |
| Job NLP | UNIQUE dedupe key theo ticket + input revision + analysis config |
| Wakeup điều phối | Dedupe theo window; READY queue là nguồn chuẩn, wakeup chỉ tín hiệu |
| Assignment | UNIQUE active ticket guard; transaction kiểm tra owner và run |
| Notification/review | Dedupe theo event hoặc ticket/reason family/revision |

Key giống nhau và payload giống nhau trả kết quả trước; key giống nhưng payload khác trả 409 `IDEMPOTENCY_KEY_REUSED`. Row idempotency và mutation/response phải được chốt nhất quán trong cùng transaction. Nếu key đang RUNNING, trả 409/202 theo hợp đồng, không thực hiện mutation thứ hai. Cần retention cấu hình, không lưu vô hạn theo mặc định.

### 10.6. Reassign, resolve và reopen

Reassign lock state/ticket, xác nhận old assignment còn hiệu lực, kiểm tra ứng viên mới. Với cùng technician, trừ reservation cũ rồi tính reservation mới, tránh tính hai lần. Nếu kiểm tra thất bại giữ toàn bộ trạng thái cũ. Khi thành công: old.ended_at, end_reason=REASSIGNED; new assignment; status ASSIGNED; remaining estimate được Supervisor xác nhận theo phần việc còn lại, không tự reset toàn bộ estimate.

Resolve phải ghi solution, attempt, resolved_at và remaining=0 trong transaction ảnh hưởng dispatch state. Close chỉ kết thúc assignment và ghi confirmed actor/time. Yêu cầu reopen từ RESOLVED:

- Requester gửi lý do; tạo `REOPEN_REQUEST` và lưu requested_at, giữ owner và trạng thái lưu trữ RESOLVED trong lúc chờ xác minh. Trả 202 kèm review id; UI hiển thị “Chờ xử lý lại”, chặn confirm-close, không tính hoàn tất hiện tại.
- Supervisor xác nhận remaining_minutes dương, không dùng giá trị 0 từ lần resolve. Nếu owner cũ còn hợp lệ, command `RESUME_REOPEN` kiểm tra nguồn lực, đặt reservation và chuyển IN_PROGRESS trong cùng transaction. Nếu cần người mới, reassign hợp lệ chuyển ASSIGNED để accept/start.
- Nếu chưa đủ dữ liệu/nguồn lực, giữ pending review và owner cũ, chưa tăng tải. Trước khi mở attempt mới phải lưu solution/resolved_at của attempt trước vào event, rồi xóa resolved_at/solution hiện tại; không xóa lịch sử. Hạn gốc giữ nguyên và mốc request không bị che bởi thời gian chờ.

Review-decision `RESUME_REOPEN` yêu cầu permission dispatch.review, expected_version, remaining_minutes > 0 và reason; chỉ dùng cho pending reopen và cùng owner. Reassign sang người khác dùng command reassign hiện có. Các chi tiết này đồng bộ file 01 mục 5.5, không thêm trạng thái persistence hoặc workflow phê duyệt mới.

### 10.7. Recovery và các lỗi phải kiểm tra

| Điểm process dừng | Kết quả mong đợi |
| --- | --- |
| Trước commit tạo ticket | Không có ticket/job nửa chừng |
| Sau commit tạo ticket, trước inference | Job còn và worker chạy lại được |
| Sau inference, trước ghi analysis | Job chạy lại; dedupe/revision chặn ghi trùng/stale |
| Sau solver, trước lưu assignment | Run COMPUTED hoặc job retry; chưa có owner mới |
| Sau commit assignment, trước worker ack | Retry thấy assignment đã có; không giao lần nữa |
| Giữa reassign | DB rollback hoặc toàn bộ old/new commit; không có hai owner |
| Notification UI chưa đọc | Notification còn trong DB |

SLA_SCAN khởi động lại dựa trên ticket deadline/state, không dựa duy nhất timer RAM. Không cần email/SMS để nghiệm thu v1.

## 11. Mô hình dữ liệu mục tiêu và migration

### 11.1. Cách áp dụng vào DB đang có

Schema dưới đây là **đề xuất vNext**, không khẳng định đã rà soát DB thực tế hoặc cần thay mọi bảng. Trước khi cài đặt: lấy `SHOW CREATE TABLE`, danh sách FK/index/enum và dữ liệu mẫu được phép dùng; lập mapping bảng cũ → trường cần giữ/thêm. Dùng migration Alembic [T17], backup và test trên bản sao. Không xóa bảng cũ chỉ vì tên khác tài liệu.

Danh sách là logical entities; có thể tái sử dụng hoặc gộp cấu hình đơn giản trong policy JSON. Không chốt số bảng như mục tiêu đánh giá. Các quan hệ audit quan trọng và unique ownership không được bỏ chỉ để giảm số bảng.

### 11.2. Dữ liệu và quan hệ lõi

| Entity đề xuất | Trường chính | Quan hệ/quy tắc |
| --- | --- | --- |
| users | id, email, display_name, password_hash, is_active, created_at | UNIQUE email; soft deactivate để giữ audit |
| roles / user_roles | role code; user_id, role_id | M:N; UNIQUE user_id/role_id |
| technicians | id, user_id, department_id, available, max_active, capacity_minutes, resource_version | UNIQUE user_id; không nhân đôi danh tính user |
| technician_availability | technician_id, weekday/shift_start/shift_end, timezone, leave_from/leave_to | Ca đơn giản và nghỉ; có thể tách shift/leave hoặc config JSON v1 |
| skills | id, code, name, is_active | Code ổn định; không xóa skill đang được lịch sử tham chiếu |
| technician_skills | technician_id, skill_id, level, verified_by, verified_at | UNIQUE pair; level 1–5 |
| categories | id, code, name, is_active | OTHER có route review |
| category_skill_rules | category/task code, skill_id, min_level, mandatory, importance, policy_version | Required skill theo công việc; có thể nằm trong policy JSON v1 |
| policy_versions | id/code, version, config_json, status, activated_by/at, created_at | Version đã active dùng trong run là immutable; sửa tạo version mới |
| tickets | id/code, requester_id, title, description, input_revision, row_version, status/dispatch_status, effective fields | Chi tiết ở mục 11.3; revision và row version khác nhau |
| nlp_analyses | id, ticket_id, input_revision, category scores, flags, model/reference/rule/taxonomy versions, analyzed_at, raw_result_json | Lưu lịch sử immutable; ticket trỏ current_analysis_id |
| ticket_required_skills | ticket_id, input_revision, skill_id, min_level, mandatory, importance, source/evidence | Snapshot requirement hiệu lực; giữ lịch sử trong analysis/event |
| assignment_runs | id, snapshot_id/version, input_hash/json, solver_status, run_status, objective/bound/components, timings, policy/engine/package/config | Solver status khác run commit status |
| ticket_assignments | id, ticket_id, technician_id, source, actor, reason, run_id, assigned/accepted/ended_at, versions | UNIQUE assignment hiệu lực trên ticket; lịch sử không bị overwrite |
| ticket_events | id, ticket_id, type, actor/source, before_after_json, reason, correlation_id, created_at | Audit append-only qua ứng dụng |
| ticket_comments | id, ticket_id, author_id, body, visibility, created_at | PUBLIC_TO_REQUESTER hoặc INTERNAL; backend filter |
| review_cases | id, ticket_id, revision, reason_code, blocker, status, owner_supervisor_id, resolution/action, timestamps | Có thể mở khi ticket đã được giao |
| worker_jobs | id, type, entity/revision, dedupe_key, state, lease/retry, error | Job bền vững, claim trong transaction |
| notifications | id, user_id, ticket_id, event_id, kind, message, read_at, dedupe_key | Không chứa toàn bộ nội dung nội bộ trong notification requester |
| dispatch_state | id, version, updated_at | Row lock thống nhất cho bộ phận v1 |
| idempotency_records | user_id, operation, key, payload_hash, state, response_code/json, expires_at | UNIQUE user/operation/key |

KB mở rộng: `kb_articles`, `kb_article_versions` nếu có nhu cầu version, `ticket_kb_links`, `kb_review_events`. Vendor tùy chọn: `vendor_contacts` hoặc cấu hình danh bạ; không đưa thành dependency của ticket/engine.

### 11.3. Data dictionary ticket

| Trường | Kiểu đề xuất | Ý nghĩa/quy tắc |
| --- | --- | --- |
| id / code | BIGINT UNSIGNED / VARCHAR | PK; code UNIQUE, không dùng code để xác thực quyền |
| requester_id | BIGINT UNSIGNED FK | Lấy từ token, không tin requester_id do client tự truyền |
| title / description | VARCHAR(255) / TEXT | Giới hạn payload ở API; title có thể ngắn hơn theo UX |
| input_revision | INT | Tăng khi dữ liệu đầu vào phân tích thay đổi |
| row_version | INT | Tăng khi command thay trạng thái/structured data; optimistic conflict |
| ticket_status / dispatch_status | VARCHAR với enum validation | Giá trị ở mục 5 |
| current_analysis_id | BIGINT nullable FK | Trỏ analysis của revision tương ứng |
| category_id | BIGINT nullable FK | Effective category; output NLP gốc vẫn ở analysis |
| impact / urgency / priority | VARCHAR nullable trước chuẩn hóa | Policy quyết định priority; có manual source/reason |
| information_source | VARCHAR | NLP_POLICY hoặc MANUAL_VALIDATED |
| validated_revision/by/at | INT/FK/DATETIME nullable | Không xác thực nhầm revision cũ |
| estimated_minutes / remaining_minutes | INT nullable trước chuẩn hóa | Dương khi ready; remaining không âm |
| policy_version_id | FK | Version đã dùng cho effective data/deadline |
| due_at | DATETIME(6) nullable | UTC; không reset theo assignment |
| solution | TEXT nullable | Bắt buộc khi resolve; event giữ lượt xử lý |
| created_at / updated_at / resolved_at / closed_at | DATETIME(6) | UTC; resolved khác confirmed close |

Không bắt buộc thêm `current_technician_id` nếu query assignment hiệu lực đáp ứng v1; nếu denormalize field này, phải cập nhật cùng transaction và kiểm tra đối chiếu. Tránh có hai nguồn chuẩn ownership.

Sửa đầu vào title/description/impact/urgency tăng input_revision và vô hiệu analysis/validation đang áp dụng. Correction category/skills/estimate giữ analysis gốc, tăng row_version và xóa validation marker cũ trừ khi xác thực lại toàn bộ trong cùng command. Vì vậy validated_revision trùng input_revision chưa đủ nếu code đã đổi effective data mà quên vô hiệu marker. Mọi đường correction đi qua cùng service và tăng dispatch version.

review_cases.blocker phân loại theo file 01 mục 5.4: review nguồn lực không blocker; blocker thông tin/Critical/risk được xử lý theo từng reason. Dedupe key phải không NULL và có unique index. Khi tự giao thành công, kết thúc resource review tương ứng với action AUTO_ASSIGNED trong transaction commit.

### 11.4. ERD rút gọn cho ownership và analysis

```mermaid
erDiagram
    USERS ||--o{ TICKETS : requests
    TICKETS ||--o{ NLP_ANALYSES : analyzed
    TICKETS ||--o{ TICKET_ASSIGNMENTS : assigned_history
    TECHNICIANS ||--o{ TICKET_ASSIGNMENTS : handles
    ASSIGNMENT_RUNS o|--o{ TICKET_ASSIGNMENTS : produces
    TICKETS ||--o{ TICKET_EVENTS : audit
    TICKETS ||--o{ REVIEW_CASES : exceptions
```

Đây là ERD quan hệ trọng tâm, không thay sơ đồ vật lý đầy đủ. Required skills, technician skills, role, policy và jobs theo data dictionary phía trên; cần cập nhật ERD cuối cùng theo migration thật.

### 11.5. DB guard cho một assignment hiệu lực

Đề xuất MySQL generated nullable key: assignment active khi `ended_at IS NULL`. Khi ended_at có giá trị, generated key là NULL, nên giữ nhiều dòng lịch sử nhưng chặn hai dòng active cùng ticket [T14], [T15].

```sql
-- Fragment cho schema mục tiêu; kiểm tra bảng/kiểu FK thực trước migration.
CREATE TABLE ticket_assignments (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  ticket_id BIGINT UNSIGNED NOT NULL,
  technician_id BIGINT UNSIGNED NOT NULL,
  source VARCHAR(16) NOT NULL,
  assigned_by BIGINT UNSIGNED NULL,
  reason TEXT NULL,
  run_id VARCHAR(36) NULL,
  policy_version_id BIGINT UNSIGNED NOT NULL,
  assigned_at DATETIME(6) NOT NULL,
  accepted_at DATETIME(6) NULL,
  ended_at DATETIME(6) NULL,
  end_reason VARCHAR(32) NULL,
  active_ticket_id BIGINT UNSIGNED
    GENERATED ALWAYS AS (
      CASE WHEN ended_at IS NULL THEN ticket_id ELSE NULL END
    ) STORED,
  PRIMARY KEY (id),
  UNIQUE KEY uq_active_assignment_ticket (active_ticket_id),
  KEY ix_assignment_tech_active (technician_id, ended_at),
  KEY ix_assignment_ticket_history (ticket_id, assigned_at),
  CONSTRAINT fk_assignment_ticket FOREIGN KEY (ticket_id) REFERENCES tickets(id),
  CONSTRAINT fk_assignment_tech FOREIGN KEY (technician_id) REFERENCES technicians(id),
  CONSTRAINT fk_assignment_actor FOREIGN KEY (assigned_by) REFERENCES users(id),
  CONSTRAINT ck_assignment_source CHECK (source IN ('AUTO', 'MANUAL'))
) ENGINE=InnoDB;
```

Migration đầy đủ phải thêm FK policy/run nếu schema đã có, trường model/input version hoặc snapshot liên quan, và kiểm tra source MANUAL có actor/reason. Không dùng `UNIQUE(ticket_id, ended_at)` để thay guard: NULL trong UNIQUE không chặn được nhiều assignment active. Không xóa record assignment khi reassign.

### 11.6. Index, consistency và lưu dữ liệu

- Ticket queue: index `(ticket_status, dispatch_status, priority, due_at, id)` hoặc priority rank riêng nếu sort enum/string chưa đúng; EXPLAIN trên dữ liệu thử trước khi tối ưu thêm.
- NLP: index/unique theo ticket + input revision + config hash; current analysis lựa chọn rõ, không tùy tiện lấy id lớn nhất.
- Review: `(status, blocker, ticket_id)` và dedupe key; tránh unique chứa NULL làm hỏng dedupe.
- Jobs: `(status, available_at, id)`, UNIQUE dedupe_key.
- Events: `(ticket_id, created_at, id)`; notifications `(user_id, read_at, created_at)`.
- Skill và required skill có FK/level validation; không tạo tên skill tự do.
- Snapshot JSON của run lưu thông tin đủ tái lập đã được phép dùng; không lưu password hash/token/secret trong audit hoặc experiment.
- UTC ở DB/API; timezone tổ chức cho hiển thị/ca; không trộn thời gian naive với aware trong Python.
- `created_at` cho history giữ nguyên khi migrate; không giả định lịch sử có model/version nếu chưa có. Dòng cũ đánh dấu `LEGACY_IMPORT` trong event/metadata, không bịa output NLP.

### 11.7. Checklist migration

**Bổ sung D-50 — 02/12/2026:** Migration additive `p4_003_intake` thêm `ticket_intake_inputs` (unique ticket/revision, answers và input hash) và `intake_assessments` (proof liên kết analysis/input/policy/config/candidate/effective hashes); không sửa p4_001/p4_002/schema_v1. Thử trước trên bản sao của schema main12 ticket, giữ dữ liệu/DDL cũ ngoài Alembic marker. Không seed lại hoặc chép DB trial80 ticket lên main. Ticket cũ giữ policy/owner/revision/deadline. Migration không có destructive downgrade; rollback phải đồng bộ source/config/DB và không xóa write phát sinh.

1. Đọc schema thực và dữ liệu demo; mapping các entity hiện có; xác định các assignment trùng trước khi tạo guard.
2. Backup và clone DB; ghi phiên bản MySQL/driver/SQLAlchemy thực.
3. Thêm bảng/cột nullable tương thích; backfill theo dữ liệu có thật.
4. Thêm FK/index/unique sau khi dữ liệu hợp lệ; không tự chọn một owner cũ nếu trùng mà không có rule đã thống nhất.
5. Kiểm tra create/analysis/auto/resolve/reassign trên DB clone và query kiểm tra một owner/capacity.
6. Chạy clean install và migration từ schema cũ; lưu kết quả. Không coi SQLite test là bằng chứng MySQL locking đúng.

## 12. SLA, notification và báo cáo tối thiểu

### 12.1. SLA monitor

SLA scan chọn ticket chưa hoàn tất xử lý hoặc có pending reopen request, có deadline hợp lệ. Dedupe warning theo ticket + deadline version + mức cảnh báo. Ví dụ ngưỡng gần hạn 60 phút là config mẫu; dùng cùng cấu hình khi thực nghiệm.

| Trạng thái | Hành vi |
| --- | --- |
| Chưa giao, đủ thông tin, gần hạn/risk cao | Review hoặc queue ưu tiên theo gate; alert Supervisor |
| Đang có technician, risk cao | Giữ owner; notification cho technician/Supervisor |
| Đã quá hạn chưa resolve | SLA_BREACHED; không tự đổi priority hay kéo hạn |
| RESOLVED, không có yêu cầu xử lý lại | Dừng resolution warning; chờ requester confirm |
| Pending reopen request | Theo dõi thời điểm request và hạn gốc; báo đang chờ xử lý lại |

Không gửi email/SMS thật trong lõi. Notification in-app đủ để demo và kiểm tra. V1 không tự giao lại chỉ vì SLA nguy cơ cao; Supervisor quyết định ngoại lệ có audit.

### 12.2. Báo cáo

| Báo cáo | Người xem | Trường tối thiểu |
| --- | --- | --- |
| Queue ngoại lệ | Supervisor | Ticket, status, reason, priority, deadline, owner, tuổi chờ |
| Workload | Supervisor/Manager | Technician, remaining phút, capacity, utilization, active count, available |
| Lượt phân công | Supervisor/Manager | Run id, thời điểm, solver/run status, số giao/chưa giao, lý do, thời gian |
| SLA | Supervisor/Manager | Gần hạn, quá hạn, resolved đúng/trễ; định nghĩa denominator |
| Can thiệp | Supervisor/Manager | Số override/reassign và reason; không diễn giải thấp luôn là tốt |
| Thực nghiệm | Manager/báo cáo chuyên đề | Dataset/config/algorithm/seed, metric, giới hạn mô phỏng |

Dashboard vận hành demo và bảng thực nghiệm phải được phân biệt. Dữ liệu tự tạo để demo không được ghi là hiệu suất đo tại doanh nghiệp.

## 13. REST API và hợp đồng thao tác

### 13.1. Quy ước

**Bổ sung D-50:** CreateTicket và bổ sung đầu vào có thể nhận `intake_answers={service,symptom}`; không nhận owner, task kết luận hay score do client áp đặt. Hai câu trả lời bắt buộc ở form web mới/OPEN; không biến chúng thành breaking requirement cho payload API v1 cũ. Sau giao vẫn theo public comment/review, giữ owner. Projection intake chỉ theo quyền ticket hiện hành, không lộ INTERNAL hoặc credential. Phạm vi hiện tại là rehearsal, chưa cutover main.

Prefix `/api/v1`. ID định danh tài nguyên; thời gian ISO 8601 UTC; enum và field thống nhất với data dictionary. Pagination dạng page/page_size hoặc cursor, chọn một trong code và OpenAPI; mẫu v1 page/page_size, max 100. Không trả toàn bộ comment nội bộ hoặc thông tin technician không cần thiết cho requester.

Commands quan trọng dùng `Idempotency-Key`; mutation ticket gửi `expected_version` tương ứng `row_version` để chặn giao diện cũ. `input_revision` dành cho analysis, không thay optimistic row version. Không mở endpoint patch tùy ý owner/status/priority cho mọi role.

| HTTP | Ý nghĩa |
| --- | --- |
| 200 / 201 | Đọc/cập nhật thành công / tạo tài nguyên |
| 202 | Đã nhận job/yêu cầu chưa hoàn tất; phải trả job hoặc trạng thái theo dõi |
| 401 / 403 | Chưa xác thực / thiếu quyền |
| 404 | Không tìm thấy trong phạm vi được phép; tránh lộ ID ngoài quyền |
| 409 | Version conflict, trạng thái không cho phép, key reuse hoặc owner thay đổi |
| 422 | Payload hoặc lựa chọn technician không hợp lệ |
| 503 | Thành phần chưa sẵn sàng; ticket đã lưu vẫn không bị mất |

Error envelope:

```json
{
  "error": {
    "code": "TECHNICIAN_INELIGIBLE",
    "message": "Nhân viên được chọn không đủ điều kiện nhận ticket.",
    "reasons": ["NO_CAPACITY"],
    "correlation_id": "req-demo-01"
  }
}
```

### 13.2. Endpoint đề xuất

| Method và path | Quyền | Chức năng và điều kiện |
| --- | --- | --- |
| POST `/auth/token` | Public login | Xác thực, hash verify, access token có exp |
| GET `/users/me` | Đã đăng nhập | Roles/permissions hiện hành; không chỉ tin role client |
| POST `/tickets` | ticket.create | Tạo Own ticket và job cùng transaction |
| GET `/tickets` | Theo resource scope | Lọc status/priority/mine/assigned/review; pagination |
| GET `/tickets/{id}` | Own/Assigned/Dept | Response theo quyền, không lộ INTERNAL comments |
| POST `/tickets/{id}/supplements` | Own hoặc Supervisor | Bổ sung; xử lý revision theo trước/sau giao |
| POST `/tickets/{id}/comments` | Own/Assigned/Dept | Visibility PUBLIC_TO_REQUESTER/INTERNAL theo quyền |
| GET `/tickets/{id}/events` | Theo scope | Audit phù hợp quyền; không có secrets |
| POST `/tickets/{id}/accept` | Assigned | Lưu accepted_at, idempotent |
| POST `/tickets/{id}/start` | Assigned | Chuyển IN_PROGRESS từ ASSIGNED đã accept |
| POST `/tickets/{id}/progress` | Assigned | remaining_minutes, note; state/capacity protocol |
| POST `/tickets/{id}/request-info` | Assigned hoặc Supervisor | WAITING_REQUESTER nếu đang xử lý; review nếu chưa giao |
| POST `/tickets/{id}/confirm-information` | Assigned | Chỉ technician đang owner; WAITING_REQUESTER → IN_PROGRESS; expected_version, reason không rỗng và Idempotency-Key; giữ assignment/accepted_at/remaining/reservation/deadline; kiểm account/quyền/ownership hiện hành trước replay; mutation mới kiểm trạng thái nguồn |
| POST `/tickets/{id}/unable` | Assigned | Lý do không thể xử lý; tạo review, giữ owner |
| POST `/tickets/{id}/resolve` | Assigned | Solution bắt buộc; release load |
| POST `/tickets/{id}/confirm-close` | Own, hoặc quyền đóng thay | Chỉ từ RESOLVED; close event |
| POST `/tickets/{id}/reopen` | Own | Từ RESOLVED; reason; tạo pending REOPEN_REQUEST và trả 202, phía IT xác nhận estimate trước khi resume |
| GET `/supervisor/review-cases` | dispatch.review | Queue reason/blocker/SLA; pagination |
| POST `/tickets/{id}/review-decision` | dispatch.review | CORRECT, VALIDATE, CORRECT_AND_VALIDATE, REQUEST_INFO, ESCALATE, RESUME_REOPEN; reason và tiền điều kiện theo action |
| GET `/tickets/{id}/candidates` | dispatch.review | Current candidates và exclusion reasons; chỉ tham khảo trước commit |
| POST `/tickets/{id}/manual-assign` | dispatch.override | Ticket chưa owner, selected technician, reason; hard validation |
| POST `/tickets/{id}/reassign` | dispatch.reassign | Ticket đang owner, người mới, remaining estimate, reason |
| POST `/tickets/{id}/escalate` | dispatch.review | Target/action/reason; giữ hoặc thay owner qua command riêng |
| POST `/assignment-runs` | dispatch.trigger | Tạo job điều phối, trả 202; không chạy solver trên HTTP request |
| GET `/assignment-runs/{run_id}` | dispatch.read | Snapshot summary, solver/run status, outcomes |
| GET `/technicians/workload` | Supervisor/Manager | Load/capacity/availability hiện tại |
| PUT `/technicians/{id}/availability` | Own technician hoặc quyền nguồn lực | Manual availability/leave; version/audit |
| PUT `/technicians/{id}/skills` | resource.manage | Level/rubric/verification; không cho technician tự xác nhận level |
| PUT `/technicians/{id}/capacity` | resource.manage | Capacity/max active, audit và overload warning |
| GET/POST `/policies` và POST `/policies/{id}/activate` | policy.manage | Tạo version và activate; validation trước kích hoạt |
| GET `/reports/dispatch` và `/reports/sla` | report.read | Tổng hợp với phạm vi bộ phận |
| GET/PATCH `/notifications` | Bản thân | Đọc và đánh dấu đã đọc; không đổi người nhận |
| CRUD `/admin/users`, `/admin/roles`, `/admin/categories`, `/admin/skills` | Config permissions | Tối giản; deactivate thay xóa dữ liệu có lịch sử |
| GET `/health/live`, `/health/ready` | Theo deployment | API/DB/worker/model state; không trả credentials |

KB endpoints bổ trợ: GET `/kb/articles`, GET `/kb/articles/{id}`, POST `/kb/articles/drafts`, POST `/kb/articles/{id}/submit`, POST `/kb/articles/{id}/publication-decision`, POST `/tickets/{id}/kb-links`. Phê duyệt bài KB không gọi endpoint review-decision ticket.

### 13.3. Payload mẫu

```json
{
  "title": "Không truy cập được server nội bộ",
  "description": "Máy tính của tôi ở phòng kế toán không mở được thư mục dùng chung.",
  "impact": "LOW",
  "urgency": "HIGH"
}
```

Backend nhận impact/urgency nhưng có thể đưa vào review nếu mô tả mâu thuẫn. Client không được truyền category score, requester_id hoặc technician_id để ép assignment qua POST ticket.

```json
{
  "expected_version": 8,
  "action": "CORRECT_AND_VALIDATE",
  "category_id": 3,
  "impact": "LOW",
  "urgency": "HIGH",
  "required_skills": [{"skill_id": 11, "min_level": 3,
                       "mandatory": true, "importance": 1.0}],
  "estimated_minutes": 60,
  "reason": "Đã xác minh chỉ một máy gặp lỗi kết nối; đủ dữ liệu để điều phối."
}
```

`CORRECT_AND_VALIDATE` là action kết hợp hai bước trong một command; OpenAPI enum phải có action này nếu dùng. Backend tính priority/deadline theo policy; không tin priority client tự gửi nếu không qua quyền sửa riêng.

Enum review-decision đầy đủ v1 sau bổ sung BA: CORRECT, VALIDATE, CORRECT_AND_VALIDATE, REQUEST_INFO, ESCALATE, RESUME_REOPEN. RESUME_REOPEN chỉ áp dụng REOPEN_REQUEST còn mở, cần remaining_minutes > 0 và kiểm tra lại owner/nguồn lực. Manual assign/reassign chỉ nhận structured data đã được Supervisor xác nhận đủ dùng cho revision hiện tại, không tự bỏ qua blocker dữ liệu. Với Critical hoặc risk, Supervisor ghi quyết định xử lý ngoại lệ và giao thủ công; hard constraints vẫn bắt buộc, không dùng command đó để bật auto thường cho P1.

```json
{
  "expected_version": 10,
  "technician_id": 7,
  "remaining_minutes": 45,
  "reason": "Người đang phụ trách báo không thể xử lý; người mới đủ kỹ năng và còn capacity."
}
```

Reassign response trả assignment cũ đã kết thúc, assignment mới và ticket version mới. Người mới phải accept; history cũ được giữ. Không trả success nếu transaction không commit.

### 13.4. Security phù hợp phạm vi

Theo hướng JWT/password hashing của FastAPI [T16], dùng thư viện hash được duy trì, secret trong environment, token hết hạn và verify chữ ký/issuer/audience nếu có. JWT chứa user id tối thiểu; permission hiện hành kiểm tra ở backend để account deactivate có hiệu lực. Không log token/password hash.

RBAC kết hợp object authorization: requester không đọc ticket của người khác; technician không resolve ticket đã reassign; admin chỉ có quyền cấu hình nếu không kiêm Supervisor. UI filter không đủ bảo vệ API. CORS chỉ origin demo được cấu hình. Form length/enum/minutes/skill_id validation ở backend; không tin output NLP như dữ liệu đã được kiểm tra.

V1 ưu tiên access token ngắn hạn và đăng nhập lại khi hết hạn; refresh flow thêm nếu cần, phải ghi rõ storage và chống CSRF/XSS theo cách triển khai đã chọn. Không bịa một flow bảo mật đã cài khi chưa có code. Nếu KB có rich text, sanitize hoặc dùng Markdown giới hạn; không render HTML nội dung tùy ý.

## Các mục được tham chiếu ở file khác

- Mục 5: [01_Nghiep_vu_Use_Case_UI_UX.md](01_Nghiep_vu_Use_Case_UI_UX.md)

## Ghi nhận xuất bản tài liệu

- Phiên bản nội dung: `DOCSET-20261014-v1`.
- Ngày/giờ tạo file được ghi ở đầu tài liệu theo UTC+07:00.
- Chưa có số đo thực nghiệm hoặc bằng chứng phần mềm đã chạy trong lần nghiên cứu tài liệu này.

[T01]: https://developers.google.com/optimization/cp/cp_solver "Google OR-Tools — CP-SAT Solver"
[T02]: https://developers.google.com/optimization/assignment/assignment_cp "Google OR-Tools — Assignment with Task Sizes"
[T03]: https://developers.google.com/optimization/cp/cp_tasks "Google OR-Tools — Setting solver limits"
[T04]: https://aclanthology.org/D19-1410/ "Reimers & Gurevych, Sentence-BERT, EMNLP-IJCNLP 2019"
[T05]: https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 "Sentence Transformers — MiniLM multilingual model card"
[T06]: https://www.sbert.net/docs/sentence_transformer/pretrained_models.html "Sentence Transformers — Pretrained Models"
[T07]: https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html "Sentence Transformers — Semantic Textual Similarity"
[T08]: https://fastapi.tiangolo.com/advanced/events/ "FastAPI — Lifespan Events"
[T09]: https://fastapi.tiangolo.com/tutorial/background-tasks/ "FastAPI — Background Tasks"
[T10]: https://docs.sqlalchemy.org/en/20/orm/session_basics.html "SQLAlchemy 2.0 — Session Basics"
[T11]: https://docs.sqlalchemy.org/en/20/orm/session_transaction.html "SQLAlchemy 2.0 — Transactions and Connection Management"
[T12]: https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html "MySQL 8.4 — Locking Reads"
[T13]: https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html "MySQL 8.4 — Transaction Isolation Levels"
[T14]: https://dev.mysql.com/doc/refman/8.4/en/create-table-generated-columns.html "MySQL 8.4 — CREATE TABLE and Generated Columns"
[T15]: https://dev.mysql.com/doc/refman/8.4/en/create-index.html "MySQL 8.4 — CREATE INDEX"
[T16]: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/ "FastAPI — OAuth2, password hashing and JWT"
[T17]: https://alembic.sqlalchemy.org/en/latest/tutorial.html "Alembic — Tutorial"
[T18]: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html "scikit-learn — GroupShuffleSplit"
[T19]: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html "scikit-learn — f1_score"
[T20]: https://ant.design/components/table/ "Ant Design — Table"
[T21]: https://ant.design/components/form/ "Ant Design — Form"
[T22]: https://www.manageengine.com/products/service-desk/itsm/itsm-software.html "ManageEngine — ITSM platform"
[T23]: https://www.manageengine.com/products/service-desk/self-service/it-knowledge-base-software.html "ManageEngine — IT knowledge base software"
[T24]: https://help.servicedeskplus.com/requests/submit-for-approval.html "ManageEngine — Submit for Approval"
