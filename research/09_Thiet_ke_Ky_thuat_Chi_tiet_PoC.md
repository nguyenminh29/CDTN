# Thiết kế kỹ thuật chi tiết cho prototype IT Helpdesk

**Ngày:** 17/10/2026 — múi giờ trình bày Asia/Barnaul.  
**Phiên bản:** TECH-POC-20261017-v1.  
**Trạng thái:** Đề xuất triển khai, chưa phải tài liệu hoàn công hoặc bộ dependency đã kiểm thử tích hợp.  
**Mục tiêu:** Chứng minh chuỗi tiếp nhận → hiểu ticket → điều phối theo năng lực và tải → xử lý ngoại lệ → đánh giá có đối chứng.

## 1. Căn cứ và ranh giới

Tài liệu cụ thể hóa [01 — Nghiệp vụ](01_Nghiep_vu_Use_Case_UI_UX.md), [02 — Kiến trúc, dữ liệu, API](02_Kien_truc_Du_lieu_API.md), [03 — NLP](03_NLP_Service.md), [04 — Assignment Engine](04_Assignment_Engine_OR_Tools.md) và [05 — Kiểm thử](05_Kiem_thu_Thuc_nghiem_Tien_do.md). Mục tiêu và timeline giữ theo file 00; phần bổ sung BA trong 01 làm rõ các tiền điều kiện còn thiếu.

Không sử dụng file 07 hoặc số đo trong thư mục thử khả thi để chốt công nghệ, ngưỡng hay thay mô hình. Bộ lab 08 là tài liệu học; constraint mới trong lab 10 ghi “CHỜ DUYỆT” không thuộc thiết kế này. Bản thư mục hiện có chưa chứa file 06 và DOCX gốc được dẫn trong 00. Chưa có mã nguồn ứng dụng Helpdesk hoặc schema thực để khẳng định một lựa chọn dưới đây đã được cài đặt.

Giữ một bộ phận IT, năm role, một owner/ticket, NLP pretrained local và CP-SAT theo batch. KB sau lõi, Vendor tùy chọn; không thêm LLM/RAG, fine-tune, vector database, lập lịch chi tiết hoặc tối ưu nhiều ca. Tổ chức code theo router, service và model vừa đủ; Clean Architecture, DDD, CQRS, microservices và hệ phân tán không phải yêu cầu nghiệm thu. Các kiểm tra quyền, transaction và constraint vẫn cần vì chúng trực tiếp chứng minh giải pháp giao việc đúng.

## 2. Bộ công nghệ đề xuất

Các lựa chọn là khuyến nghị kỹ thuật cho bài toán này. Nguồn chính thức xác nhận khả năng của thư viện, không xác nhận sẵn độ chính xác, tốc độ hoặc hiệu quả kinh doanh của dự án.

| Thành phần | Lựa chọn để bắt đầu | Lý do và mức cần dùng |
| --- | --- | --- |
| Runtime backend | Python 3.12, môi trường ảo riêng | Dùng chung ngôn ngữ cho API/NLP/solver. Lab 08 có manifest Python 3.12.14 và OR-Tools 9.15.6755; đó chỉ là bằng chứng môi trường lab, chưa phải xác nhận tương thích toàn stack |
| HTTP API | FastAPI + Uvicorn, một API process | REST, OpenAPI, validation; không chạy inference hoặc solve trong request |
| Request/config | Pydantic 2 + pydantic-settings | DTO thống nhất, kiểm tra enum/giới hạn, cấu hình môi trường; không cần framework cấu hình khác |
| DB | MySQL 8.4, InnoDB, utf8mb4 | Giữ MySQL theo phạm vi cũ; transaction, FK, row lock và unique guard. Không thay DB bằng SQLite để nghiệm thu concurrency |
| Truy cập DB | SQLAlchemy 2.x đồng bộ + PyMySQL | Một kiểu Session cho cả API/worker; dễ giữ transaction ngắn. Dialect MySQL của SQLAlchemy có hỗ trợ PyMySQL [K04] |
| Migration | Alembic | Schema có phiên bản, thử cài mới và nâng cấp bản sao DB; không cần tự xây migration framework |
| NLP | Sentence Transformers + PyTorch CPU; MiniLM đa ngôn ngữ đã nêu ở 03 | Local embedding + reference matching + rule. Bắt đầu CPU, đo máy demo rồi mới kết luận tài nguyên cần thiết [K01], [K02] |
| Tính similarity | NumPy, reference embeddings lưu file có version | Tập tham chiếu nhỏ, cosine bằng tích vô hướng khi vector chuẩn hóa; chưa cần hạ tầng tìm kiếm |
| Phân công | Google OR-Tools CP-SAT, cài package Python | Giữ biến/ràng buộc/objective trong 04; không cần build solver từ source [K03] |
| Worker | Một chương trình Python cùng repository, đọc bảng worker_jobs | Job và thay đổi nghiệp vụ cùng MySQL; không thêm Redis/Celery/RabbitMQ |
| UI | React + TypeScript + Vite + Ant Design; React Router | Giữ React/Ant Design đã chọn; TypeScript giảm sai contract. Table/Form có sẵn, ba workspace nghiệp vụ và các form quản trị tối thiểu [K08] |
| Frontend runtime | Node.js 24 LTS + npm | Lựa chọn hiện tại theo trang Node và yêu cầu Node của Vite; pin bản patch thực sau thử build [K09], [K10] |
| State và gọi API | fetch và state/hooks của React | Quy mô nhỏ, polling 5–10 giây; chưa cần Redux, WebSocket hoặc framework full-stack |
| Xác thực | PyJWT + pwdlib với Argon2 | Access token hết hạn, hash mật khẩu, role/resource check tại backend; theo hướng dẫn FastAPI [K07] |
| Kiểm thử/đánh giá | pytest + HTTPX; scikit-learn; JSON/CSV | Test nghiệp vụ và MySQL thật; metric NLP và baseline; không cần nền tảng ML tracking riêng |
| Logging | logging của Python, file/stdout | correlation_id/job_id/run_id, lỗi và thời gian; chưa cần ELK, tracing hay dashboard hạ tầng |

Sentence Transformers hiện hướng dẫn Python 3.10 trở lên; Python 3.12 là lựa chọn môi trường đề xuất, chưa phải lock tương thích đã được chạy thử [K01]. Model card MiniLM mô tả 384 chiều và max sequence 128 token; phải đọc cấu hình của revision tải thực khi triển khai [K02]. Đây là embedding model, không phải bộ phân loại Helpdesk có sẵn.

**Cách khóa phiên bản:** Tạo môi trường Python mới cho ứng dụng, thử import + inference + solve + kết nối MySQL; sau khi pass mới lưu phiên bản trực tiếp và phụ thuộc vào lockfile/requirements đã pin. Lưu `package-lock.json` và phiên bản Node cho frontend. OR-Tools 9.15.6755 là ứng viên tái sử dụng từ lab, không tự nâng hoặc khẳng định bộ runtime đầy đủ đã pass. Không khóa số phiên bản theo suy đoán, không dùng nhãn “latest” như một cấu hình tái lập.

## 3. Triển khai trên một máy

```text
Trình duyệt → React UI → FastAPI API → MySQL
                                      ↑
                         Một worker Python
                         ├─ NLP + policy + gate
                         ├─ CP-SAT + validator + commit
                         └─ SLA scan + phục hồi job
```

API và worker là hai tiến trình của cùng một ứng dụng, dùng chung code và database. NLP/engine gọi hàm Python, không giao tiếp HTTP nội bộ. Chỉ worker nạp model một lần khi khởi động; API không cần giữ thêm bản model. Một worker xử lý tuần tự giúp giảm số trường hợp tranh chấp, nhưng API vẫn có thể đổi availability hoặc giao thủ công nên transaction là bắt buộc.

Frontend chạy Vite khi phát triển. Khi demo có thể build static rồi phục vụ cùng API; route `/api/v1` và `/health` phải được khai báo trước SPA fallback. Không bắt buộc Docker. Nếu máy đã có MySQL phù hợp thì dùng trực tiếp; một cấu hình Compose local chỉ là tiện ích tùy chọn, không phải một nhánh kiến trúc khác.

Đề xuất máy thử ban đầu: CPU 64 bit, RAM 8 GB, ưu tiên 16 GB nếu chạy IDE/MySQL/trình duyệt đồng thời; đây là dự trù chưa benchmark, không phải yêu cầu đã xác nhận. Trước demo đo cold load, warm inference, solve, RAM và thời gian từ nhận ticket đến assignment trên chính máy đó. Chuẩn bị model cache và dependency đã khóa để demo không phụ thuộc tải Internet.

## 4. Tổ chức mã nguồn và trách nhiệm

```text
backend/
  app/main.py                 # API entrypoint
  app/api/                    # routers, auth/resource checks
  app/models/                 # SQLAlchemy models
  app/schemas/                # request/response, snapshot/proposal DTO
  app/services/               # ticket, policy, review, commit, reports
  app/nlp/                    # encoder, reference matching, rules, gate
  app/assignment/             # eligibility, costs, CP-SAT, validator
  app/worker/                 # entrypoint, jobs, batch timer, SLA scan
  app/core/                   # settings, DB session factory, auth, logging
  migrations/
frontend/src/                 # pages, shared ticket components, API client
configs/                      # taxonomy, references, immutable policy versions
experiments/                  # four baselines, simulator, metrics
tests/                        # policy/engine/API/MySQL cases
```

Đây là đường dẫn đích, chưa phải source đã tạo. Không yêu cầu mỗi nhóm có interface/repository/factory riêng. Các hàm quan trọng cần ranh giới rõ: `analyze(input)`, `apply_policy(input, analysis, policy)`, `propose(snapshot, config)`, `validate_proposal(snapshot, proposal)`, `commit_proposal(proposal)`. Solver không query DB; router không tự cộng workload hoặc tự quyết định đủ kỹ năng.

Eligibility dùng một định nghĩa nghiệp vụ thống nhất; validator kiểm lại kết quả bằng phép tổng hợp độc lập, không chỉ gọi lại hàm dựng model rồi coi là bằng chứng. Một lỗi trong cùng helper không được đồng thời tạo nghiệm sai và xác nhận nghiệm đúng.

## 5. Contract dữ liệu xuyên suốt

**Bổ sung D-50 — 02/12/2026:** Input `intake_answers` là câu trả lời của requester, không phải kết luận kỹ thuật. Lưu immutable theo ticket/input_revision, liên kết assessment với analysis và các hashes. Effective data có thể mang source `STRUCTURED_INTAKE`; source này đòi proof gắn đúng phiên bản và không giả cosine/manual validation. API payload cũ tương thích; tính bắt buộc hai câu hỏi nằm ở form mới/OPEN. Không thay lifecycle, quyền, priority matrix hoặc SLA. Chỉ ứng viên rehearsal đã duyệt, cutover main còn chốt riêng.

| Contract | Nội dung bắt buộc | Điều kiện chấp nhận |
| --- | --- | --- |
| CreateTicket | title, description, impact, urgency; requester từ token | Chuỗi không rỗng, enum hợp lệ, idempotency; không cho client áp đặt owner/score |
| AnalysisRequest | ticket_id, input_revision, text, version model/reference/rule/taxonomy/preprocess | Đúng revision; không dùng solution hoặc comment tương lai |
| AnalysisResult | category ranking, raw cosine, margin giữa hai category, skill evidence, flags, metadata | Skill thuộc catalog; giữ immutable; flag lỗi/thiếu không bị bỏ vì score cao |
| EffectiveTicketData | category, mandatory skills/min_level, impact/urgency, priority, estimate, deadline, policy version, source, validation | Completeness + policy validation riêng; không gọi priority/estimate là dự đoán của model |
| DispatchSnapshot | as_of, horizon_end, dispatch_version, ticket revisions, resources, policy/config hash | Snapshot nhất quán; workload cũ và assignment cũ có trong dữ liệu |
| Proposal | run/snapshot id, assignments, unassigned/reasons, solver status, U/V/objective/bound, timings | Chỉ có nghiệm dùng được ở OPTIMAL/FEASIBLE; chưa phải assignment đã lưu |
| CommitResult | COMMITTED/STALE/REJECTED, ticket/assignment ids, reasons | Chỉ COMMITTED mới được thông báo “đã giao”; thất bại không để lại owner mới |

Đơn vị: phút nguyên cho thời lượng/capacity; skill 1–5, không có skill là 0; cost solver số nguyên. Timestamp API là ISO 8601 UTC; MySQL dùng DATETIME(6) theo quy ước UTC, DB connection đặt UTC. Giao diện hiển thị timezone cấu hình của tổ chức. Đồng hồ thử nghiệm phải điều khiển được để test ca/SLA không phụ thuộc giờ thật.

Phân biệt version:

| Version | Khi tăng hoặc thay | Ngăn lỗi nào |
| --- | --- | --- |
| input_revision | Sửa title/description/impact/urgency đầu vào | NLP/validation của nội dung cũ áp cho nội dung mới |
| row_version | Command thay trạng thái hoặc dữ liệu hiệu lực của ticket | Hai màn hình ghi đè quyết định của nhau |
| dispatch_state.version | Mọi thay đổi ảnh hưởng phân bổ/tải/skill/policy | Proposal đúng từng ticket nhưng sai tổng nguồn lực hiện tại |
| policy/model/reference/rule/config version | Đổi cấu hình tạo một bản mới, lưu bản đã dùng | Không tái lập được quyết định hoặc thay lịch sử bằng cấu hình hiện hành |

Correction category/skills/estimate giữ analysis gốc, tăng row/dispatch version và vô hiệu validation cũ, trừ khi command xác thực lại đầy đủ cùng lúc. Correction impact/urgency tăng thêm input_revision. Manual validation chỉ có hiệu lực cho bộ effective data hiện tại; thay effective data phải xóa hoặc thay validation marker dù input_revision không đổi.

## 6. Trạng thái và workload

| Trạng thái nghiệp vụ | Dispatch thường gặp | Assignment hiệu lực | Giữ remaining/slots? | Thao tác tiếp theo |
| --- | --- | --- | --- | --- |
| OPEN | PENDING_ANALYSIS / ANALYZING / REVIEW_REQUIRED / READY / QUEUED | Không | Không | Phân tích, review hoặc giao |
| ASSIGNED | ASSIGNED | Có | Có | Accept rồi start; accept không tự start |
| IN_PROGRESS | ASSIGNED | Có | Có | Progress, request-info, unable, resolve |
| WAITING_REQUESTER | ASSIGNED | Có | Có theo policy v1 | Requester comment; technician xác nhận tiếp tục |
| RESOLVED | ASSIGNED | Có đến close | Không | Confirm-close hoặc yêu cầu reopen |
| RESOLVED + REOPEN_REQUEST mở | ASSIGNED, kèm review blocker | Có | Chưa giữ tải mới | UI “Chờ xử lý lại”; Supervisor xác nhận estimate và resume/reassign |
| CLOSED | FINISHED | Không | Không | Chỉ đọc; tạo ticket mới liên kết nếu có vấn đề mới |

Review status là chiều độc lập. `NO_CAPACITY` mở review giám sát không blocker; nó không ngăn worker thử lại. Thiếu thông tin, Critical và risk khi policy chặn là blocker theo 01 mục 5.4. Không gộp tất cả review OPEN thành điều kiện loại khỏi queue.

Workload chuẩn được truy vấn từ assignment `ended_at IS NULL` và ticket trong ASSIGNED/IN_PROGRESS/WAITING_REQUESTER. Không tính RESOLVED dù owner còn hiệu lực. Không lưu cột tổng tải thứ hai làm nguồn chuẩn. V1 có thể SUM trực tiếp cho 5–10 người; chỉ cache nếu có phép đo cho thấy cần thiết.

Capacity cho một snapshot:

```text
horizon_end = as_of + configured_horizon_minutes
h_j = min(configured_capacity_minutes_j,
          số phút ca còn lại trong [as_of, horizon_end])
l_j = tổng remaining của các ticket đang giữ reservation của j
c_j = max(0, h_j - l_j)
b_j = max(0, max_active_j - active_count_j)
```

Horizon tối đa thử ban đầu có thể là 240 phút; các số capacity/estimate phải được seed từ policy mẫu có nguồn. Không trừ bỏ backlog chỉ vì sang snapshot mới. Ngoài ca thì không nhận mới. Việc dài hơn residual của mọi người được queue/review, kể cả giao thủ công cũng không vượt constraint. V1 không hứa hỗ trợ tự phân bổ một công việc kéo dài nhiều ca.

Technician tăng remaining để phản ánh đúng việc thực tế có thể tạo overload hiện hữu: vẫn lưu giá trị đúng và mở warning, residual mới bằng 0. Không chặn cập nhật thực tế chỉ để báo cáo tải luôn đẹp. Đây khác với tạo assignment mới: assignment mới không được tạo overload. Cuối ca cũng có thể làm h nhỏ hơn backlog; giữ owner và không nhận thêm.

## 7. Quy trình NLP và policy

**Bổ sung D-50:** Policy intake immutable bổ sung tiếp nhận theo thiết bị/dịch vụ + hiện tượng, kiểm phủ định/đã hết lỗi/inquiry/đa vấn đề/mâu thuẫn trước khi chấp nhận. Mapping demo Wi-Fi: WIFI_CONNECTION → NETWORK, WIFI_VPN level3, 45phút; không tự nâng skill technician. NLP v1 vẫn chạy/lưu nguyên và áp dụng cho ticket policy v1. Job v1 giữ dedupe/config hash cũ; không rewrite immutable analysis hoặc job keys khi thay version intake. Proof mới được kiểm ở snapshot và dưới lock trước commit. Ticket cũ không bị tự chuyển policy hoặc reset deadline; bài kiểm dữ liệu main12 phải chạy trên bản sao trước.

1. API ghi ticket + CREATED + job NLP cùng transaction, trả 201. Nếu phát hiện Critical từ form/rule sơ bộ thì tạo notification/review ngay trong transaction; không chờ solver.
2. Worker nạp model một lần; chuẩn hóa Unicode/khoảng trắng, giữ phủ định và thuật ngữ. Tokenize template title/description với revision thực, kiểm tra giới hạn có tính special tokens; vượt giới hạn thì TEXT_TOO_LONG và review, không cắt âm thầm để auto.
3. Encode normalize; mỗi category lấy max cosine tới reference; margin là top category trừ category thứ hai. Cache reference embeddings bằng model/reference/preprocess hash.
4. Required skills từ category/task policy và rule có evidence. Không nêu mọi skill của category là bắt buộc. Urgency suggestion chỉ có khi có evidence; không suy impact từ tên phòng ban/chức danh.
5. Policy tính priority/estimate/due_at, kiểm tra completeness; information gate dùng score + margin + flags hoặc manual validation hợp lệ. P1 và Critical chưa giải quyết luôn khỏi auto thường.
6. Lưu analysis immutable và effective data nếu revision còn đúng. Dữ liệu đã correction không bị kết quả NLP đến muộn ghi đè. Lỗi inference chuyển retry hữu hạn rồi review NLP_ERROR; ticket vẫn còn.

Nếu thiếu taxonomy/policy hợp lệ hoặc chỉ còn một category để tính margin, health phải báo cấu hình lỗi; không gán score/margin giả. Model không sẵn sàng không làm mất khả năng lưu ticket nếu API/DB vẫn hoạt động: ticket ở hàng chờ, không trả 503 sau khi đã commit mà làm requester hiểu là chưa tạo.

Ngưỡng score/margin chọn trên validation như file 03. Cảnh báo Critical theo rule là yêu cầu kiểm tra, không phải xác nhận tự động về an ninh. Với rule cho urgency conflict, PoC dùng bảng rule có version, nêu evidence; khi chưa xác định được thì trả null thay vì tự suy một mức.

## 8. Batch CP-SAT và kiểm tra SLA

Giữ nguyên mô hình của file 04: x_ij cho cặp hợp lệ, u_i cho chưa giao; tổng x + u = 1; tổng phút mới ≤ residual; số ticket mới ≤ slots. Assignment cũ không nằm trong tập quyết định. Tải sau giao dùng max normalized load, không dùng tổng tải hằng số để tuyên bố cân bằng.

Objective `M × U + V`, U là weighted unassigned; V gồm skill cost, max load và risk; M lấy từ bound trong 04. Trọng số P2=9/P3=3/P4=1 không bảo đảm ưu tiên tuyệt đối theo tier. Chỉ OPTIMAL mới chứng minh tối ưu của model; FEASIBLE là nghiệm hợp lệ có thể dùng sau kiểm tra.

**SLA vẫn là risk proxy và review gate:** pairwise risk xem backlog + duration so với phút làm việc tới hạn; sau proposal chạy queue projection để phát hiện rủi ro do nhiều ticket cùng được giao. Dùng cùng thứ tự với simulator: việc đang chạy trước, các việc chờ theo priority → due_at → assigned_at → ticket_id; với ticket mới dùng proposed assignment timestamp chung đã lưu trong run. WAITING_REQUESTER được tính reservation bảo thủ, không dự báo chính xác lúc requester phản hồi.

Nếu policy bật chặn risk, ticket phát hiện risk mới được đưa review và dựng batch lại có giới hạn; không commit proposal cũ. Đề xuất tối đa hai lần dựng lại trong một wakeup; nếu còn thay đổi thì ghi reason và đợi lượt sau, không giao phần chưa được kiểm tra. Không thêm hard constraint deadline theo queue từ lab 10. Giao thủ công ticket có nguy cơ trễ đòi hỏi Supervisor ghi nhận rủi ro, nhưng vẫn phải đủ thông tin/skill/availability/phút/slots.

Điều kiện “mọi cặp khả dụng đều có risk cao” chỉ được đánh giá khi có ít nhất một cặp đủ hard constraints. Không có cặp thì ghi reason thiếu nguồn lực và QUEUED, không dùng phép `all` trên tập rỗng để tạo SLA blocker. Deadline đã quá hạn vẫn là lý do review riêng theo policy, kể cả khi đồng thời thiếu nguồn lực.

Sau commit, SLA_SCAN chỉ tạo warning/review, không tự đổi người hoặc deadline. Đã quá hạn không có nghĩa phải ngừng xử lý: route qua Supervisor để quyết định hợp lệ. Các đường đi này phải áp dụng đồng đều trong thử nghiệm end-to-end; engine-only báo rõ input/gate nào đã được cố định.

## 9. Thiết kế lưu trữ vừa đủ

Tái sử dụng các entity ở file 02, không đổi schema chỉ để khớp tên đề xuất. Chưa có DB thì tạo migration mới; có DB thì audit và migrate bản sao trước.

| Nhóm | Bảng/dữ liệu tối thiểu | Điểm cần chốt |
| --- | --- | --- |
| Danh tính/quyền | users, roles, user_roles, technicians | Năm role; technician là hồ sơ liên kết user; deactivate giữ history |
| Chuyên môn/nguồn lực | categories, skills, technician_skills; availability/shift đơn giản | Unique cặp skill; verified_by/at; lịch ca có timezone |
| Policy | policy_versions.config_json | Immutable bản đã dùng; chứa ma trận priority, estimate, requirement, SLA, horizon, weights/gates |
| Ticket | tickets + ticket_required_skills | input_revision, row_version, effective fields, policy id, validated_revision/by/at, due_at |
| NLP | nlp_analyses.raw_result_json + metadata | Unique ticket/revision/config hash; giữ gốc dù correction |
| Ownership | ticket_assignments | ended_at NULL là còn hiệu lực; unique generated active_ticket_id như SQL file 02 |
| Trace | assignment_runs, ticket_events, ticket_comments | Snapshot/config hash, solver/run status tách nhau; event giữ before/after và resolution attempts |
| Ngoại lệ | review_cases | blocker phân loại rõ; dedupe_key NOT NULL unique; reason/action/owner_supervisor/requested_at |
| Công việc nền | worker_jobs | type, dedupe_key, status, available_at, attempts, lease owner/until, last_error |
| Thông báo/gọi lặp | notifications, idempotency_records, dispatch_state | Dedupe; response lưu cùng command; một state row/bộ phận |

Resolution attempt có thể lưu bằng event JSON có schema ổn định gồm attempt_no, started_at, resolved_at, solution, reopen_requested_at; v1 chưa bắt buộc thêm bảng riêng. Trước resume/reassign sau RESOLVED, bảo đảm attempt trước đã lưu; ticket chuyển attempt mới, resolved_at/solution hiện tại được xóa trong cùng transaction, giữ toàn bộ giá trị cũ trong event. Mỗi lần resolve lại bắt buộc solution mới. Trong khi chỉ pending reopen, giữ dữ liệu lần resolve trước để tra cứu nhưng không xem đó là trạng thái hoàn tất hiện tại.

Index ưu tiên: queue theo status/dispatch_status/priority_rank/due_at/id; jobs theo status/available_at/id; assignments theo technician_id/ended_at; events theo ticket_id/created_at/id; review theo status/blocker/ticket_id. priority_rank là số rõ ràng, không sort tên priority theo alphabet. Không dùng UNIQUE(ticket_id, ended_at) để chặn hai assignment active: NULL không tạo guard mong muốn.

## 10. Transaction và phục hồi

Mọi command đổi nguồn lực dùng thứ tự lock chung: dispatch_state → ticket ids tăng → technician ids tăng → assignment rows. MySQL locking read phải ở trong transaction [K05]; SQLAlchemy Session riêng cho từng request/job [K06]. Không giữ transaction khi encode hoặc solve.

```text
1. Đọc snapshot nhất quán với dispatch_version; kết thúc transaction đọc.
2. Filter, solve, validate và SLA projection ngoài transaction ghi.
3. Mở Session/transaction mới, lock dispatch_state FOR UPDATE.
4. So version; lock và đọc lại trạng thái hiện tại.
5. Kiểm tra input/effective data/owner/blocker/policy và tính lại ca, capacity, SLA.
6. Kiểm tra tổng tải và slots của cả batch; nếu một phần sai thì rollback cả proposal.
7. Ghi assignment, ticket, event, notification, run COMMITTED, tăng state version; commit.
8. Sau commit mới kết thúc job. Nếu dừng trước ack, job lặp phải nhận ra kết quả đã có.
```

Thời gian trôi không đổi version nên bước 5 vẫn phải kiểm tra lại khi ca vừa kết thúc hoặc deadline vừa tới. Model status và commit status là hai trường: solver OPTIMAL + run STALE không phải giao thành công. Reassign đóng old và tạo new cùng transaction; kiểm tra người mới thất bại thì giữ old. Giao lại cùng người phải trừ reservation cũ trước khi tính lại, không đếm hai lần.

Worker claim job bằng transaction ngắn; dùng lease cấu hình và claim lại khi hết lease. Dedupe không thay idempotency: cùng job chạy lại vẫn không tạo assignment hoặc notification thứ hai. `Idempotency-Key` scope user + operation + resource; cùng key/cùng payload trả response cũ, khác payload trả 409. Authorization hiện hành vẫn phải được kiểm tra trước khi trả response cache.

## 11. Vòng worker và cấu hình khởi đầu

Một vòng điều phối kiểm tra timer trước khi claim job tiếp theo để NLP backlog không làm SLA scan hoặc batch bị bỏ mãi. Khôi phục lease lúc khởi động, quét READY/QUEUED định kỳ; wakeup job là tín hiệu tối ưu, không phải nguồn duy nhất quyết định ticket tồn tại.

| Tham số | Mẫu khởi đầu, cần đo | Ý nghĩa |
| --- | --- | --- |
| JOB_POLL_SECONDS | 1 | Kiểm tra job tới hạn, không bận chờ liên tục |
| BATCH_WINDOW_SECONDS | 5 | Gom ticket có cùng đợt; không có nghĩa cam kết giao trong 5 giây |
| MAX_BATCH_SIZE | 20 | Lấy priority → deadline → created_at → id |
| SOLVER_TIME_LIMIT_SECONDS | 2 | Giới hạn thử ban đầu; ghi status/bound, không hứa luôn OPTIMAL |
| SOLVER_SEARCH_WORKERS | 1 | Giảm biến động thử nghiệm |
| SLA_SCAN_SECONDS | 60 | Cảnh báo trong app theo lượt quét; API tạo Critical alert lúc phát hiện |
| RESOURCE_RESCAN_SECONDS | 30 | Thử lại queue đủ thông tin và đánh giá lại blocker risk có thể hết |
| JOB_MAX_ATTEMPTS / RETRY_BACKOFF | 3 / 5,15,45 giây | Lỗi tạm thời; dữ liệu/model invalid chuyển review sớm |
| JOB_LEASE_SECONDS | 120 | Mẫu cho job ngắn sau warm-up; đo rồi điều chỉnh, heartbeat nếu cần |
| DISPATCH_HORIZON_MINUTES | 240 | Cửa sổ lượng việc cam kết, chặn cuối ca |
| UI_POLL_SECONDS | 5–10 | Chỉ poll màn hình đang hoạt động |

Các số trên là cấu hình phát triển, không phải SLA kỹ thuật đã được benchmark. Nếu vượt số lần thử trong một job, đánh dấu FAILED có reason và tuyến xử lý. Ticket thiếu người vẫn ở QUEUED và được lượt quét sau xét lại; không lặp thông báo cho mỗi lần chưa có capacity.

FastAPI BackgroundTasks hỗ trợ việc sau response, còn tài liệu cũng nêu công việc nặng có các nhu cầu triển khai khác [K11]. Quyết định dùng job MySQL là lựa chọn của dự án để có persistence với hạ tầng hiện tại; nguồn FastAPI không bắt buộc dùng Celery và cũng không tự cung cấp queue bền vững cho thiết kế này.

## 12. Các command cần đặc tả trước khi code

Giữ danh sách endpoint ở file 02, bổ sung hợp đồng các điểm BA còn thiếu:

| Command | Input và quyền | Hành vi quan trọng |
| --- | --- | --- |
| POST tickets | Requester; title/description/impact/urgency; Idempotency-Key | 201 sau khi ticket/job/event commit; không đợi NLP |
| POST review-decision: CORRECT | Supervisor; expected_version, changes, reason | Sửa dữ liệu; vô hiệu validation cũ, không tự cho auto nếu còn blocker |
| POST review-decision: CORRECT_AND_VALIDATE | Supervisor; toàn bộ effective data đã xác minh | Tính policy, xử lý từng reason và validate; không nâng score hoặc cho P1 vào auto |
| POST request-info | Technician đang phụ trách hoặc Supervisor | Chưa giao giữ OPEN/REVIEW_REQUIRED; đang xử lý dùng WAITING_REQUESTER |
| POST reopen | Own requester; expected_version, reason | Từ RESOLVED, tạo REOPEN_REQUEST; trả 202 với review_id/trạng thái theo dõi; key lặp không tạo case thứ hai |
| POST review-decision: RESUME_REOPEN | Supervisor; expected_version, remaining_minutes > 0, reason | Chỉ pending reopen, cùng owner còn hợp lệ; resource check, đặt tải và chuyển IN_PROGRESS; thất bại 409/422, giữ pending |
| POST reassign | Supervisor; expected_version, technician_id, remaining_minutes > 0, reason | Cho ticket đang xử lý hoặc pending reopen đã xác minh; khác owner thì ASSIGNED; lưu attempt cũ nếu từ RESOLVED |
| POST manual-assign | Supervisor; dữ liệu đã xác minh, selected tech, reason | P1/risk qua quyết định ngoại lệ có audit; hard constraints vẫn bắt buộc |
| POST confirm-close | Own requester hoặc permission đóng thay | RESOLVED và không có pending reopen; đóng assignment cùng event |
| POST assignment-runs | dispatch.trigger | 202 kèm run/job id; xem kết quả qua GET; chưa báo đã giao |

Đề xuất response pending reopen:

```json
{
  "ticket_id": 101,
  "ticket_status": "RESOLVED",
  "display_status": "PENDING_REOPEN",
  "review_case_id": 55,
  "review_reason": "REOPEN_REQUEST",
  "row_version": 14,
  "can_confirm_close": false
}
```

`display_status` là giá trị suy ra để UI không gọi ticket hoàn tất, không thêm một trạng thái persistence trái danh sách ở 01. Tên enum/action bổ sung phải có trong OpenAPI và frontend; không để endpoint chỉ chấp nhận enum cũ nhưng tài liệu dùng RESUME_REOPEN. Error response giữ envelope/code/reasons/correlation_id ở 02. Manual assign/reassign phải kiểm tra trực tiếp hiện trạng, không tin candidate list đã tải vài giây trước.

## 13. UI và bảo vệ dữ liệu trong phạm vi demo

Tái sử dụng TicketTable/TicketDetail/CommentPanel/EventTimeline. Requester xem ticket của mình và trao đổi công khai; technician xem ticket đang phụ trách; Supervisor xem effective data cạnh analysis gốc, reason và ứng viên; Manager xem tổng hợp/policy; Admin quản trị tối thiểu. Không cần năm dashboard độc lập.

Backend lọc INTERNAL comments, audit nhạy cảm và candidate detail theo quyền; không chỉ ẩn tab. JWT giữ user id/exp tối thiểu, kiểm tra tài khoản/permission hiện hành mỗi request; không tin role từ UI. Access token có thể giữ trong memory và đăng nhập lại khi reload/hết hạn ở PoC; chưa bắt buộc refresh flow. CORS chỉ origin cấu hình, secret không commit. Theo hướng dẫn FastAPI về PyJWT/pwdlib, pin thư viện đã thử tương thích [K07].

UI thể hiện được: job đang chờ, review cần bổ sung, queue chờ nguồn lực, assigned chưa accept, risk và breach, pending reopen, lỗi xung đột 409. Hiển thị đơn vị phút và timezone, không gọi cosine là phần trăm tin cậy, không gắn nhãn “người tốt nhất chắc chắn” cho kết quả solver.

## 14. SLA và báo cáo không che ngoại lệ

Deadline tính từ created_at theo policy ticket; đổi người, retry hoặc reopen không reset. Priority đổi dùng hạn sớm hơn theo 01; gia hạn chỉ qua quyền và event riêng, không cần xây màn hình workflow gia hạn phức tạp trong lõi.

Resolution attempt dừng ở resolved_at của lượt đó; requester confirm không phải mốc resolution SLA. Pending reopen giữ mốc yêu cầu và hạn gốc. Báo cáo hiện tại phải coi pending reopen là còn nhu cầu xử lý; không đếm vừa hoàn tất vừa tồn đọng. Khi đánh giá cuối cửa sổ, ticket đến hạn còn chờ/review/pending reopen là chưa hoàn tất, không tính đúng hạn chỉ vì có resolved_at của lượt trước. Có thể báo riêng SLA lần xử lý đầu và kết quả hiện tại, nhưng phải ghi đúng định nghĩa, không sửa lịch sử lần resolve đầu.

Metric tối thiểu: NLP coverage/error/skill F1, assigned và weighted coverage, hard violations, max/std utilization, queue waiting, runtime và SLA breach đúng nguồn. Denominator bao gồm ticket review/unassigned theo file 05; nếu không có mẫu đủ điều kiện thì N/A. Dashboard demo không phải bằng chứng cải thiện tại doanh nghiệp.

## 15. Lộ trình triển khai và bằng chứng nghiệm thu

Thứ tự dưới đây nằm trong timeline 12 tuần đang có, không đặt thêm hạn lịch hoặc thay mốc tuần 9.

| Lát cắt | Kết quả phải nhìn thấy | Bằng chứng |
| --- | --- | --- |
| 1. Runtime và hai module khó | Model thật encode tiếng Việt; CP-SAT giải batch kỹ năng hiếm | Environment/lock, revision, input/output, validator; không dùng JSON hardcode |
| 2. Luồng thường | Tạo → NLP → gate → batch → commit → accept/start/resolve/close | API/UI và DB history; không cần Supervisor duyệt thường |
| 3. Ngoại lệ thông tin/nguồn lực | Low score/Critical/no capacity/ngoài ca → đúng review/queue; queue thử lại được | Reason/blocker, notification dedupe, audit và test retry |
| 4. Đổi người và xử lý lại | Unable/reassign và pending reopen/estimate/resume | Old/new atomic; failure giữ owner/tải; close không che pending reopen |
| 5. Tính nhất quán | Gọi lặp, hai command, ca kết thúc, restart | MySQL integration tests; không trùng owner hoặc vượt tổng capacity |
| 6. Chứng minh phương pháp | Ba tầng đánh giá, đủ bốn baseline, cùng policy, split theo nhóm | Manifest/split/config, raw outcomes, count/denominator, phân tích trường hợp kém/tương đương |
| 7. Bàn giao | Cài mới, migration bản sao nếu có DB cũ, seed, model cache, backup/restore | Hướng dẫn chạy thực đã thử và tag/source; chưa có code thì chưa đánh dấu pass |

Test trọng tâm giữ AT-01–23 của 05 và bổ sung AT-24–29 cho các quy tắc BA. Không viết thêm test UI tĩnh chỉ để tăng số lượng. Một test MySQL cho hai assignment cạnh tranh capacity hữu ích hơn nhiều test chỉ xác nhận getter trả đúng field.

Chưa có kết quả cho các lát cắt này trong lần biên soạn tài liệu. Có lab solver độc lập không đồng nghĩa đã tích hợp API/DB; có nguồn tài liệu chính thức không đồng nghĩa stack trên máy demo đã chạy. Các ngưỡng, estimate, capacity, time limit, lease và tài nguyên máy vẫn cần PoC/validation trước khi chốt.

## 16. Nguồn công nghệ chính thức

Kiểm tra nguồn ngày 17/10/2026. Nội dung lựa chọn/kiến trúc trong tài liệu là đề xuất của dự án; không phải chỉ dẫn bắt buộc từ nhà cung cấp.

- [K01 — Sentence Transformers: Installation](https://www.sbert.net/docs/installation.html): runtime và lựa chọn backend.
- [K02 — MiniLM multilingual model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2): 384 chiều, max sequence và license.
- [K03 — Google OR-Tools for Python](https://developers.google.com/optimization/install/python): cài qua package Python.
- [K04 — SQLAlchemy MySQL dialect](https://docs.sqlalchemy.org/en/20/dialects/mysql.html#module-sqlalchemy.dialects.mysql.pymysql): driver MySQL.
- [K05 — MySQL 8.4 Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html): FOR UPDATE trong transaction.
- [K06 — SQLAlchemy Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html): Session và phạm vi concurrency.
- [K07 — FastAPI OAuth2, password hashing and JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/): PyJWT/pwdlib và xác thực.
- [K08 — Ant Design Usage with Vite](https://ant.design/docs/react/use-with-vite/): tích hợp React/TypeScript/Vite.
- [K09 — Node.js Releases](https://nodejs.org/en/about/previous-releases): nhánh Node LTS.
- [K10 — Vite Getting Started](https://vite.dev/guide/): runtime Node và template React/TypeScript.
- [K11 — FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/): cơ chế và giới hạn task sau response.

[K01]: https://www.sbert.net/docs/installation.html
[K02]: https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
[K03]: https://developers.google.com/optimization/install/python
[K04]: https://docs.sqlalchemy.org/en/20/dialects/mysql.html#module-sqlalchemy.dialects.mysql.pymysql
[K05]: https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html
[K06]: https://docs.sqlalchemy.org/en/20/orm/session_basics.html
[K07]: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
[K08]: https://ant.design/docs/react/use-with-vite/
[K09]: https://nodejs.org/en/about/previous-releases
[K10]: https://vite.dev/guide/
[K11]: https://fastapi.tiangolo.com/tutorial/background-tasks/
