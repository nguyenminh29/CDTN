# P6-01 — Lifecycle API

D-19 (08/11/2026), research01 §5–6 và research02 §13.2 là căn cứ. P6-01 DONE — LIFECYCLE-P6-01-20261108-v1; core29/51. ARCH-01 IN_PROGRESS; G3, NLP-QUAL-01, ENGINE-QUAL-01 và giới hạn INV-02 giữ nguyên. Chỉ triển khai API trên schema test thuộc run, chưa có UI P6-02–04 hoặc reopen/reassign P7.

## Quyền và transition

Mọi POST dưới `/api/v1/tickets/{id}` bắt buộc Bearer hiện hành, `Idempotency-Key` và `expected_version` dương. Không cấp thêm quyền xử lý thay cho Supervisor/Manager/Admin hoặc quyền đóng thay requester. Role union hiện hành vẫn áp dụng; technician phải đang sở hữu assignment hiệu lực.

| POST | Actor và nguồn | Kết quả của mutation mới |
| --- | --- | --- |
| accept | Technician owner; ASSIGNED chưa accept | Lưu accepted_at; vẫn ASSIGNED; owner/tải không đổi |
| start | Technician owner; ASSIGNED đã accept | IN_PROGRESS; thời điểm nằm trong event; không thêm cột |
| progress | Technician owner đã accept; IN_PROGRESS hoặc WAITING_REQUESTER | Lưu remaining_minutes≥0; có thể tăng thực tế; OVERLOAD khi cần, không tự đổi owner |
| request-info | Technician owner hoặc Supervisor có dispatch.review; IN_PROGRESS đã accept | reason/question không rỗng; public question; WAITING_REQUESTER giữ owner/accepted_at/remaining/reservation |
| request-info | Supervisor có dispatch.review; OPEN chưa owner | OPEN/REVIEW_REQUIRED, public question và INCOMPLETE_INFO blocker; không assignment |
| confirm-information | Chỉ technician owner; WAITING_REQUESTER đã accept | reason không rỗng; IN_PROGRESS; giữ nguyên assignment, accepted_at, remaining, reservation, deadline |
| resolve | Technician owner; IN_PROGRESS đã accept | solution không rỗng; resolved_at, remaining=0; thả phút/slots, assignment vẫn hiệu lực |
| confirm-close | Đúng requester với quyền Own hiện hành; RESOLVED, không pending REOPEN_REQUEST | CLOSED/FINISHED, closed_at và ended_at/end_reason=CLOSED cùng transaction |

Technician đọc bổ sung của requester, sau đó chủ động gọi confirm-information với version mới và reason đã kiểm đủ thông tin. Comment requester không tự đổi trạng thái. start chỉ dùng sau accept ở ASSIGNED; progress không mang cờ confirm-information. WAITING_REQUESTER không pause/reset SLA; due_at không bị lifecycle ghi lại. Không chặn báo cáo thực tế của owner chỉ vì đang hết ca/capacity; progress tăng vẫn được lưu và cảnh báo overload. Resolve lưu attempt_no/solution/resolved_at trong lịch sử event; không triển khai reopen trong lát cắt này.

## Command và tính nguyên tử

Router → tickets/service → repository, cùng một connection do platform.execute quản lý. Pre-read owner chỉ làm hint; trong transaction lock dispatch_state → ticket ID tăng → technician ID tăng → assignments. Nếu owner đổi giữa hint và lock, trả409 OWNER_CHANGED để lấy lại hiện trạng; không khóa technician mới sau assignments.

execute nạp principal/account/role và kiểm quyền/ownership hiện hành trước cached response. Replay cùng actor/operation/key/payload trả đúng response cũ, kể cả trạng thái đã thay đổi; key đổi payload trả409. Chỉ mutation mới kiểm expected_version và trạng thái nguồn. Mutation, row_version/dispatch version, audit, notification, wakeup nếu có và response idempotency cùng transaction. Fault ở assignment/ticket/event/notification/response rollback toàn bộ. Resolve hoặc progress giảm phát DISPATCH_WAKEUP bền vững; wakeup vẫn chỉ là tín hiệu theo P5-05.

Notification dùng event/recipient/kind dedupe hiện hữu. Requester nhận câu hỏi công khai hoặc thông báo trạng thái chung; progress note/reason và audit nội bộ không được nối vào inbox hoặc requester event projection. DTO response lifecycle chỉ chứa trạng thái/version/timestamp/remaining/assignment ID/warnings/comment ID. OpenAPI thêm7 POST, giữ nguyên16 path và toàn bộ component cũ; contract start/progress và canonical/protocol P5 không đổi.

## Bằng chứng

57 unit PASS; lần tập trung đầu98 PASS; lần đầy đủ513 PASS =119 lifecycle (57 unit +62 MySQL) +394 hồi quy P5/P4/engine/health. Kiểm MySQL: transition hợp lệ/sai, account/role/owner đổi trước replay, missing fields/header/blank reason, stale version, key reuse/replay, lock order, rollback16 trường hợp, same/different-key concurrency, subprocess crash sau commit trước ACK (exit91), một event/notification và load/slots giữ nguyên. Luồng CP-SAT AUTO→accept/start→request-info/comment/confirm→progress/resolve/close và giải phóng nguồn lực cho QUEUED được kiểm qua các ca liên quan.

- [Lệnh và kết quả](../../evidence/2026-11-08/P6-01/commands.json), [JUnit513](../../evidence/2026-11-08/P6-01/pytest-runtime-attempt-02.xml), [runtime](../../evidence/2026-11-08/P6-01/runtime-tests-attempt-02.json).
- [Lifecycle journal](../../evidence/2026-11-08/P6-01/lifecycle-events.jsonl), [DB audit](../../evidence/2026-11-08/P6-01/final-db-audit.json), [integrity](../../evidence/2026-11-08/P6-01/checks.json), [OpenAPI](../../evidence/2026-11-08/P6-01/openapi-current.json).
- [Backup baseline](../../evidence/2026-11-08/P6-01/baseline.json), [cold backup](../../evidence/2026-11-08/P6-01/cold-backup.json), [shutdown](../../evidence/2026-11-08/P6-01/shutdown.json), [verification](../../evidence/2026-11-08/P6-01/verification.json).

## Runtime, rollback và giới hạn

Runtime/temp chỉ trên D; backup mới `.local/backups/p6-01-20261108-01`, runtime `.local/p6-01-20261108-01`, evidence riêng P6-01. Lifecycle service và worker giữ guard exact test-schema prefix `helpdesk_p5_test_<12hex>` để dùng protocol hiện hành; không đổi P5 prefix/guard. SQL observer chỉ cho ghi vào exact schema đã journal CREATE trong run, ngoài ra read-only. DB chính helpdesk_dev giữ21 bảng/p4_002/DDL/dữ liệu qua consistent READ ONLY snapshot trước–sau toàn lượt; không migrate/seed/restore DB chính.

12 schema đã cleanup, gồm4 setup-fault thực; cold 202/202 file còn nguyên. Inventory MySQL có trước (5896,7916) được xác minh PID/creation/parent; chỉ process run16072→8088 được shutdown êm sau tái kiểm PID/tree/listener/defaults/datadir/SQL version. 3307 rảnh; không force-kill process lạ. InnoDB/system/redo/binlog được phép đổi bytes trong start/test/shutdown; không tuyên bố datadir byte-identical.

1309 file bảo vệ/1055 evidence lịch sử không đổi; candidate13/config5/model11 và analysis fingerprint nguyên. Model pin offline chỉ dùng hồi quy, không mở holdout. Giữ warning TestClient hiện hữu, không nâng dependency. Source/test chỉ5 file tạo và2 sửa đã duyệt; research02 chỉ thêm1 dòng endpoint §13.2. Không thêm cột/migration/candidate/permission hoặc sửa protocol P5.

Rollback source theo baseline.json: giữ nguyên mọi evidence lỗi; đối chiếu SHA256 backup7 trước khi khôi phục đúng file sửa được duyệt và loại bỏ đúng5 source/test mới cùng hồ sơ mới của lát cắt nếu phải hủy thay đổi. Không reset/clean Git, không restore datadir đang chạy hoặc ghi DB chính. Cold backup giữ riêng cho phục hồi được duyệt sau này. HEAD/index giữ nguyên; chưa commit/push.

Đọc lại guard/fixture trước rerun; tạo run-id/artifact/basetemp mới và cold backup mới, không chạy đè runner lịch sử. Trong PowerShell tại helpdesk, luôn `. ./scripts/use-project-storage.ps1 | Out-Null`; unit không cần DB, MySQL cần exact run-owned schema và unconditional cleanup. API OpenAPI tự sinh ở `/openapi.json`; snapshot kèm evidence là bản nghiệm thu.

## Phạm vi P6-02 đề nghị, chưa triển khai

Requester workspace theo P6-02 (dependency P6-01/P0-03 DONE): login/session, tạo ticket, danh sách/chi tiết Own, trạng thái phân tích/review/assignment thực, trao đổi công khai/bổ sung theo contract, thông báo Own và confirm-close khi RESOLVED; loading/error/empty, stale409 và retry cùng key/payload. Không UI xử lý technician/Supervisor hoặc reopen/reassign.

Đề nghị sửa frontend/src/{App.tsx,api.ts,styles.css}; tạo app/RequesterApp.tsx, shared/api/client.ts, features/auth/session.tsx, features/requester/{Workspace,TicketForm,TicketDetail}.tsx và features/requester/contracts.ts. Backend cần bổ sung projection trạng thái worker/review/accepted_at trong GET ticket Own (hiện detail chỉ có assignment id/technician_id/assigned_at, chưa job/review): đề nghị sửa backend/app/modules/tickets/{queries,repository,schemas}.py, services/tickets.py và test integration/test_ticket_lifecycle_mysql.py. Chỉ additive read projection đã lọc INTERNAL, không endpoint/schema/quyền mới; chi tiết diff phải được duyệt trước ghi. Hồ sơ p6-requester.md/runbook/giới hạn file10/evidence/backup/runtime mới; kiểm API Own/INTERNAL bằng MySQL, build Node pin, trình duyệt gọi API thật trên schema test riêng. Không tự cài test dependency mới. Chỉ DONE30/51 nếu nghiệm thu đủ; G3 còn cần P6-03–04. Dừng trước P6-02 đến khi người dùng duyệt phạm vi.
