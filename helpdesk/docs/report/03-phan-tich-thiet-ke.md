# Chương 3. Phân tích và thiết kế hệ thống

## 3.1. Căn cứ thiết kế và cách đọc sơ đồ

Thiết kế nghiệp vụ theo [research 01](../../../research/01_Nghiep_vu_Use_Case_UI_UX.md), persistence/API theo [research 02](../../../research/02_Kien_truc_Du_lieu_API.md), NLP/engine theo research03/04 và kỹ thuật theo [research 09](../../../research/09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md). D-01 tiếp nhận mục7–9 [báo cáo kiến trúc](../../../outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md) làm chuẩn tổ chức đích. Source và metadata được đọc lại trong P10-01; [source survey](../../evidence/2026-11-20/P10-01/source-survey.json) ghi hash/definition/route và [schema survey](../../evidence/2026-11-20/P10-01/schema-survey.json) ghi phép đối chiếu migration.

Mười sơ đồ dưới có nguồn Mermaid và SVG cùng tên. Flowchart/ERD dùng Graphviz WASM có sẵn để bố trí; sequence dùng renderer SVG riêng từ các participant/message/alt/note của nguồn. Không tuyên bố SVG được Mermaid.js xuất trực tiếp. Nguồn, semantic crosswalk, render receipt và visual QA được khóa trong evidence P10-01. Tên API/enum/field giữ nguyên để đối chiếu source; các nhóm chức năng không ngụ ý một nhóm là một service triển khai độc lập.

## 3.2. Phân rã chức năng và actor

![Hình 3.1. Phân rã chức năng lõi](diagrams/functional-decomposition.svg)

**Hình 3.1. Phân rã chức năng lõi.** Nguồn: research01 FR-01–12; source `api/`, `modules/`, `worker/`, `experiments/p9-evaluation-v1`. [Mermaid](diagrams/functional-decomposition.mmd). KB/Vendor chưa là chức năng lõi đã triển khai.

![Hình 3.2. Use Case và năm actor](diagrams/use-case.svg)

**Hình 3.2. Use Case trong ranh giới IT Helpdesk.** Nguồn: research01§3/6 và `modules/identity/authorization.py`. [Mermaid](diagrams/use-case.mmd). Ellipse là nhóm use case; đường actor là liên kết sử dụng, không phải luồng thời gian. NLP/policy/gate/auto batch nằm bên trong hệ thống. Đường đứt từ tiếp nhận tới auto là hành vi hỗ trợ, không phải bước Supervisor approve.

**Bảng 3.1. Quyền và phạm vi thực có.** Nguồn: `PERMISSIONS`, `tickets/access.py`, lifecycle/review/dispatch service, source hash trong survey. Các điều kiện tài nguyên được kiểm ở backend và đọc lại trước replay.

| Actor | Capability và điều kiện chính | Giới hạn cần giữ |
| --- | --- | --- |
| Requester | Create/read/supplement Own; public comment; confirm-close/reopen đúng requester | Không xem ticket người khác, INTERNAL, candidates hoặc tự đặt owner/score |
| Technician | Read Assigned; accept/start/progress/resolve/unable đúng current owner; availability/read own | Lifecycle kiểm ownership hiện tại, không chỉ role; mất owner sau reassign thì không xử lý ticket đó |
| Supervisor | `dispatch.review/override/reassign/trigger/read`, ticket Dept, resource.read/manage, policy.read | Không tự có quyền process/close thay Requester/Technician; không có `report.read` mặc định |
| IT Manager | Resource.read/manage, policy.read/manage, report.read | Tổng hợp theo quyền; không mặc định đọc nội dung ticket/INTERNAL hoặc can thiệp owner |
| System Administrator | Resource.manage/availability, user.manage, taxonomy.manage | Quản trị kỹ thuật; không mặc định có quyền business ticket/review/report |

Ma trận thiết kế cho phép xem tổng hợp theo quyền được cấp; triển khai hiện tại gắn hai endpoint `/reports/*` với `report.read`, capability này mặc định ở IT Manager. Supervisor có dispatch/workload reads riêng nhưng không được vẽ như mặc nhiên truy cập hai endpoint đó. Role union áp dụng khi một tài khoản kiêm vai trò. UI chọn workspace theo capability; việc ẩn nút không thay kiểm quyền backend.

## 3.3. Lifecycle, workload và ngoại lệ

`ticket_status` là vòng đời công việc, `dispatch_status` là tiến trình điều phối, còn review có trạng thái riêng. Không ép SLA warning của một ticket IN_PROGRESS làm ticket quay lại OPEN. `accepted_at` thể hiện accept nhưng chưa start; assignment hiệu lực có thể còn tồn tại ở RESOLVED trong khi không còn giữ tải.

**Bảng 3.2. Ownership và reservation theo trạng thái.** Nguồn: research01§5, research09§6; `tickets/service.py`, resource workload query.

| Trạng thái | Assignment hiệu lực | Giữ remaining/slots | Hành vi tiếp theo |
| --- | --- | --- | --- |
| OPEN / PENDING_ANALYSIS, REVIEW_REQUIRED, READY, QUEUED | Chưa có | Không | Analysis, review, retry hoặc giao hợp lệ |
| ASSIGNED, kể cả đã accept | Có | Có | Accept rồi start riêng |
| IN_PROGRESS | Có | Có | Progress/request-info/unable/resolve |
| WAITING_REQUESTER | Có | Có theo v1 | Requester comment; technician confirm-information mới resume |
| RESOLVED bình thường | Có đến close | Không; remaining=0 | Own confirm-close hoặc reopen request |
| RESOLVED với pending REOPEN_REQUEST | Giữ owner cũ | Chưa thêm reservation | Supervisor xác nhận remaining dương rồi resource check/resume/reassign |
| CLOSED / FINISHED | Assignment đã ended | Không | Chỉ đọc; không reopen CLOSED |

![Hình 3.3. Activity luồng thường](diagrams/activity-normal.svg)

**Hình 3.3. Activity luồng thường và request-info sau start.** Nguồn: create/analysis/dispatch/lifecycle service; [Mermaid](diagrams/activity-normal.mmd). Không có bước duyệt thường. `COMPUTED` hoặc job đã tạo chưa là assignment; chỉ transaction commit mới tạo trạng thái đã giao.

![Hình 3.4. Activity ngoại lệ](diagrams/activity-exception.svg)

**Hình 3.4. Activity các tuyến ngoại lệ.** Nguồn: research01§5.4–5.5/6.7, review/reassignment/lifecycle/queue service; [Mermaid](diagrams/activity-exception.mmd). Nhánh Critical manual còn phải đủ dữ liệu, skill/availability/phút/slots. Resource review không blocker khi information vẫn hợp lệ. Warning SLA trên ticket có owner giữ owner, được mô tả tại§3.7.

Correction category/requirements/estimate giữ analysis gốc, tăng row/dispatch version và vô hiệu validation cũ, trừ command xác thực lại toàn bộ. Sửa title/description/impact/urgency tăng thêm input revision. Kết quả NLP đến muộn không được ghi đè effective correction. Supervisor xử lý từng blocker; validation không đặt score=1 và không biến Critical/P1 thành normal auto.

Unable giữ owner/reservation đến quyết định hợp lệ. Reassign kiểm người mới trước khi kết thúc assignment cũ; cùng technician thì trừ reservation cũ khi tính mới. Pending reopen giữ RESOLVED và requested_at/hạn, chặn close, không tính hoàn tất hiện tại. `RESUME_REOPEN` chỉ cùng owner hợp lệ; reassign sang người khác đưa về ASSIGNED để accept/start mới. Archive attempt cũ và mở attempt mới cùng transaction, giữ solution/event lịch sử.

## 3.4. Sequence tiếp nhận, auto và reassign

![Hình 3.5. Sequence tạo ticket](diagrams/sequence-create.svg)

**Hình 3.5. Sequence tạo ticket bền vững.** Nguồn: `api/tickets.py`, `services/tickets.py:create_ticket`, `platform/transactions.py:execute`; [Mermaid](diagrams/sequence-create.mmd). Requester lấy từ current principal, không tin client ID. Hint Critical là rule sơ bộ; inference thực thuộc worker. Cùng key/payload replay sau kiểm quyền hiện hành; khác payload trả409.

![Hình 3.6. Sequence auto analysis và batch commit](diagrams/sequence-auto.svg)

**Hình 3.6. Sequence analysis, snapshot/solve và commit.** Nguồn: `analysis/service.py`, `dispatch/service.py`, `dispatch/commit.py`, worker handlers; [Mermaid](diagrams/sequence-auto.mmd). Read snapshot đóng trước solve; transaction lưu run COMPUTED tách transaction commit nghiệp vụ. Canonical snapshot/proposal text+hash tránh mất tính toàn vẹn do biểu diễn float JSON DB. Stale bỏ toàn proposal, retry snapshot mới hữu hạn; ACK sau commit.

![Hình 3.7. Sequence reassign nguyên tử](diagrams/sequence-reassign.svg)

**Hình 3.7. Sequence reassign, kể cả pending reopen.** Nguồn: `dispatch/reassignment.py`, `manual_assignment.py:eligible`, repository và `platform/transactions.py`; [Mermaid](diagrams/sequence-reassign.mmd). Fresh authorization/owner binding trước cached response, fresh clock sau lock. Nếu không hợp lệ, old owner/tải/pending/attempt giữ nguyên; deadline không được reset.

Ba sequence thể hiện cùng invariant nhưng có boundary khác nhau. API nhận command tạo ticket và trả201 sau commit; job analysis là nguồn công việc bền vững. Worker nạp model một lần, claim/heartbeat/ACK theo owner/attempt/lease fence. Solver chạy ngoài transaction ghi; commit tái kiểm cả batch. Reassign là command thủ công dùng nguồn lực hiện tại, không commit một candidate list cũ từ màn hình.

## 3.5. Kiến trúc hiện trạng và đích D-01

![Hình 3.8. Kiến trúc source hiện trạng](diagrams/architecture-current.svg)

**Hình 3.8. Kiến trúc hiện trạng tại source được pin P10-01.** Nguồn: `main.py`, API composition, module imports và worker entrypoint; [Mermaid](diagrams/architecture-current.mmd). Đây là quan hệ phụ thuộc/gọi, không phải toàn bộ call graph. Các đường đứt từ experiment là việc công cụ đánh giá gọi module; app không import experiment. Worker và API là hai entrypoint cùng ứng dụng, một MySQL. Guard test schema còn hiệu lực.

![Hình 3.9. Kiến trúc đích D-01](diagrams/architecture-target-d01.svg)

**Hình 3.9. Đích tổ chức mã theo D-01, chưa là migration hoàn tất.** Nguồn: báo cáo kiến trúc mục7–9 và file10/ARCH-01; [Mermaid](diagrams/architecture-target-d01.mmd). Engine thuần không query DB; orchestration/snapshot/commit nằm ngoài engine. Không thêm microservices/broker/framework chỉ để đủ folder.

**Bảng 3.3. Độ lệch tổ chức còn phải theo dõi.** Nguồn: source survey và ARCH-01; bảng là mô tả, không tự cấp quyền refactor.

| Thành phần | Hiện trạng | Đích D-01 / phần chưa hoàn tất |
| --- | --- | --- |
| Wiring/API | main.py + api/routes.py; router/module đã tách dần | bootstrap.py và API composition chung theo chức năng thực |
| Hạ tầng | platform/config,database,transactions; shared/hashing,errors | Ranh giới public/contract/clock/logging tiếp tục theo lát cắt được duyệt |
| Business | Nhiều module service/repository/queries; core/services còn compatibility | Hoàn tất mapping module và tránh import private chéo theo D-01 |
| NLP/engine | `nlp/`, `assignment/`; analysis/dispatch orchestration đã có | Chuyển analysis implementation và dispatch/engine chỉ sau kế hoạch candidate/hash/revalidation được duyệt |
| Models/contracts | Một `models/__init__.py` metadata; schemas chung | Models theo module, một registry; DTO công khai/chung đúng ranh giới |
| Frontend/tests/scripts | app/features/shared đã có; legacy test/scripts còn | pages/test/unit-contract-integration-worker/script groups theo nhu cầu thực |

`ARCH-01 IN_PROGRESS` được giữ. Việc P5–P8 có chức năng mới theo module không tự đóng mọi phần chuyển code cũ. Candidate NLP khóa13 runtime/config hashes; đổi import/format/move cũng có thể làm guard không hợp lệ. Báo cáo không tạo version/hash mới hoặc tắt guard để làm cấu trúc trông hoàn tất.

## 3.6. Contract và API thực có

Create DTO không cho client gán owner/score. AnalysisResult giữ ranking/raw cosine/margin, skill evidence, flags và phiên bản. Effective data giữ policy/source/validation, không gọi estimate/priority là output học máy. Snapshot chứa dispatch version, ticket revisions, resources và existing workload; proposal chứa status/hash/objective/outcomes nhưng chưa là assignment. Commit receipt mới xác nhận COMMITTED.

**Bảng 3.4. Nhóm endpoint đã đọc ở source.** Prefix là `/api/v1`; tham số `{tid}` trong router là ticket ID. [Survey](../../evidence/2026-11-20/P10-01/source-survey.json) lưu44 route declarations với file/line; bảng không bổ sung endpoint thiết kế chưa hiện thực.

| Nhóm | Endpoint tiêu biểu | Ràng buộc |
| --- | --- | --- |
| Danh tính | POST `/auth/token`, GET `/users/me` | Account/role hiện hành; token không thay authority trong DB |
| Tiếp nhận/đọc | POST/GET `/tickets`, GET `/tickets/{tid}`, supplements/comments/events | Own/Assigned/Dept; pagination và INTERNAL filtering tại backend |
| Lifecycle | POST accept/start/progress/request-info/confirm-information/resolve/unable/confirm-close/reopen | expected_version, key, state/current owner hoặc Own; reopen202 |
| Ngoại lệ | GET review-cases/candidates; POST review-decision/manual-assign/reassign/escalate | Capability, từng blocker, reason và fresh hard constraints |
| Điều phối/nguồn lực | POST assignment-runs; GET run; workload; PUT availability/skills/capacity | POST chỉ wakeup202; version và transaction nguồn lực |
| Quản lý | Admin user/taxonomy; policies/version activate; GET reports/dispatch và reports/sla | State hash/row version theo đối tượng, capability riêng; không generic CRUD vô hạn |
| Notification | GET inbox, PATCH read | Own-only, không đổi recipient |

API error envelope có code/message/reasons/correlation_id. 401/403/404/409/422 không được đổi thành thông báo đã thành công. UI dùng session memory, polling có hủy, giữ key/payload cho retry cùng thao tác, refetch/review sau409. Source còn test-schema guards ở các service nghiệp vụ; không suy các endpoint đã sẵn sàng trên DB chính.

## 3.7. Persistence, SLA và ERD vật lý

![Hình 3.10. ERD vật lý theo metadata và migration](diagrams/erd-physical.svg)

**Hình 3.10. ERD20 bảng nghiệp vụ/32 FK; đầy đủ cột theo metadata.** Nguồn: `models/__init__.py`, `migrations/schema_v1.py`, `p4_001.py`, `p4_002.py`; [Mermaid](diagrams/erd-physical.mmd), [schema survey](../../evidence/2026-11-20/P10-01/schema-survey.json). SVG có thể mở riêng/phóng to. Mũi tên đi từ FK tới cột được tham chiếu; `?` là nullable, PK/FK/UQ/GEN là khóa chính/ngoại/unique đơn/generated. Composite unique và CHECK/index xem schema survey. `alembic_version` là bảng kỹ thuật của Alembic, không tính vào20 bảng business. `department_id` là scalar, không bịa bảng departments hoặc FK chưa có. JSON availability/policy không được vẽ thành bảng shift/rule chưa tồn tại.

Phép kiểm P10-01 import metadata, nạp schema_v1 riêng và áp dụng hai loại operation của p4_002 trên metadata trong bộ nhớ rồi so semantic DDL. Không kết nối DB, không chạy migration lên DB và không nghiệm thu DB cũ. Thứ tự cột có thể khác do add_column nhưng tập cột/type/null/FK/unique/CHECK/index phải tương đương. Evidence P8-04 còn lưu kiểm MySQL thật21 bảng kể cả Alembic ở version p4_002; đó là evidence lịch sử.

Ownership chỉ lấy từ assignment `ended_at IS NULL`; generated nullable active_ticket_id và UNIQUE bảo vệ một owner. Workload SUM remaining của assignments hiệu lực ở ASSIGNED/IN_PROGRESS/WAITING_REQUESTER; RESOLVED không chiếm tải dù owner còn. Các bảng job, idempotency, review, notification có dedupe/unique riêng. NLP analyses là lịch sử immutable; ticket trỏ current_analysis_id, còn correction giữ effective fields và event.

SLA dùng UTC/DATETIME(6), identity deadline canonical microsecond; scan bền vững theo deadline/state, warning mẫu60phút, dedupe ticket+deadline+mức. Normal RESOLVED dừng resolution warning; pending reopen còn nhu cầu trên hạn gốc. Report window `(start,end]`, server snapshot/as_of và cohort rõ; completed và demand rời nhau. Review/queued/unassigned/pending đến hạn đều nằm trong mẫu số, missing deadline tách riêng. Risk proxy trong run khác outcome SLA. Những quy tắc này được mô tả từ `tickets/sla.py` và `dispatch/reports.py` cùng evidence P7/P8, không từ màu cảnh báo UI.

Giới hạn **INV-02** giữ nguyên: chưa có audit schema/dữ liệu Helpdesk DB cũ. **NLP-QUAL-01** và **ENGINE-QUAL-01** thuộc chất lượng phương pháp, không bị đóng bằng ERD đúng hoặc zero hard violations. Các kết quả đo và giới hạn tương ứng được trình bày ở chương tiếp theo.
