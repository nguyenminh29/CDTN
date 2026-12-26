# P7-02 — Unable, reassign và escalation

13/11/2026, EXCEPTIONS-P7-02-20261113-v1. **P7-02 DONE, 34/51 task lõi**: 726 test hồi quy PASS, 77 focused cuối PASS, 38 browser checks, build Node pin, SQL độc lập và G3 PASS. 37 schema đã cleanup, runtime shutdown đầy đủ. Phạm vi được người dùng duyệt theo hồ sơ P7-01, gồm đúng một dòng footer Supervisor; D-24 trong file 10. Giữ ARCH-01 IN_PROGRESS, NLP-QUAL-01, ENGINE-QUAL-01 và giới hạn INV-02.

## Mapping chuẩn trước ghi

Căn cứ research 01 §3–6, 02 §10–13, 09 §5–6/9–14 và D-01/D-02. Contract-v1, schema_v1 và migration lịch sử được giữ.

| Hành động | DTO / endpoint | Quyền và hiệu lực |
| --- | --- | --- |
| Unable | UnableTicket kế thừa ReasonedCommand: expected_version, reason; POST `/api/v1/tickets/{tid}/unable` | Technician owner hiện hành; ASSIGNED/IN_PROGRESS/WAITING_REQUESTER. Mở TECHNICIAN_UNABLE blocker, không thả owner/phút/slots |
| Reassign | Reassign hiện hành: expected_version, technician_id, remaining_minutes > 0, reason, risk_acknowledged; POST `/api/v1/tickets/{tid}/reassign` | dispatch.reassign + current scope; dữ liệu được xác thực cho revision/hash/policy hiện tại. Đóng old/mở new nguyên tử; ASSIGNED, accepted_at mới NULL |
| Escalate | ReviewDecision hiện hành: action=ESCALATE, escalation_target, expected_version, reason; POST `/api/v1/tickets/{tid}/escalate` hoặc `/review-decision` | dispatch.review + current scope; hai đường dùng chung operation/key/receipt. Action/target/reason/current owner được audit; không đổi owner hoặc đóng blocker |

REQUEST_INFO tiếp tục dùng endpoint riêng có question công khai; RESUME_REOPEN/reopen thuộc P7-03, chưa triển khai. Escalation target là nội dung phối hợp trong audit, không gửi thông điệp ra hệ thống ngoài. Thay technician chỉ qua command reassign hợp lệ.

## Transaction và nguồn lực

Tái sử dụng platform.execute để kiểm account/role/resource scope hiện hành trước replay, expected_version cho mutation mới, idempotency hash/key và response cùng commit. Reassign discovery/current-read adapter lock dispatch_state → tất cả decision/workload ticket tăng dần → technician tăng dần → assignment. Clock đọc sau lock waits. Không NLP/solver trong transaction ghi.

Eligibility dùng chung manual assignment; kiểm policy binding/hash/version/taxonomy, active catalog/skill, effective fingerprint/validation/revision, current account/role, ca/nghỉ, unknown remaining, capacity phút và active slots. Reassign loại riêng reservation cũ khỏi phép tính, giữ toàn bộ công việc khác. SLA projection dùng confirmed remaining dưới dạng replacement reservation, không đổi estimate/validation fingerprint đã lưu. Deadline kiểm với policy ticket và created_at, không reset theo lúc giao lại. Critical/risk/breach vẫn đòi acknowledgement và reason.

Mọi kiểm tra hoàn tất trước khi kết thúc assignment cũ. Old ended_at/end_reason=REASSIGNED và new assignment, ticket ASSIGNED/remaining, review được xử lý, audit, notification và receipt cùng transaction. Assignment mới luôn cần accept/start, kể cả cùng người; lịch sử old accepted_at được giữ. Kiểm thất bại rollback toàn bộ, gồm receipt. Reassign replay còn kiểm assignment/technician hiện hành khớp receipt; quyết định mới thay owner làm thao tác cũ bị chặn.

Unable giữ status/remaining/accepted_at/deadline; review dedupe theo ticket/reason/revision, notification không lặp khi case còn mở. Case từng resolved được mở lại với REVIEW_REOPENED giữ resolution cũ trong audit. Escalation ghi owner tại thời điểm quyết định, chuyển người giám sát các review còn mở và giữ blocker/status/reservation.

## UI và bằng chứng nghiệm thu

Ba form dùng command slot của session hiện hành; retry giữ nguyên key/payload qua điều hướng. Form pin expected_version từ lúc bắt đầu sửa; 403/404/409 refetch và yêu cầu xem lại. Reassign cho phép chọn cùng technician dù candidate GET đang tính cả reservation cũ; backend kiểm lại confirmed remaining và nguồn lực dưới lock. INTERNAL và audit nhạy cảm tiếp tục lọc ở backend.

- [Resume verification](../../evidence/2026-11-13/P7-02/resume-verification.json): 2046 source/artifact checksum và 25 backup khớp baseline gốc. Guard lần capture thứ hai được giữ, không recapture hoặc ghi đè backup.
- [Cold backup](../../evidence/2026-11-13/P7-02/cold-backup.json): 207 file được giữ exclusive read handles và hash/copy/verify.
- [Focused attempt04](../../evidence/2026-11-13/P7-02/pytest-runtime-attempt-04.xml): 76 PASS, cleanup hai schema và DB chính READ ONLY nguyên. Attempt01 58 PASS/18 FAIL được giữ; fixture dùng sai email và projection effective fingerprint đã được sửa đúng phạm vi, không sửa guard/baseline.
- [Node pin build](../../evidence/2026-11-13/P7-02/frontend-build-attempt-01.log): PASS, giữ warning Ant Design/bundle hiện hữu.
- [Hồi quy attempt06](../../evidence/2026-11-13/P7-02/pytest-runtime-attempt-06.xml): 726 PASS, gồm P7-01/P6/P5/P4, worker/crash/recovery, engine và health. Sau lượt này bổ sung filter receipt hết hạn và một test retention; [focused attempt07](../../evidence/2026-11-13/P7-02/pytest-runtime-attempt-07.xml) 77 PASS trên source cuối. Không gọi đây là một lượt full 727 test.
- [Browser 38 checks](../../evidence/2026-11-13/P7-02/browser-checks.json): unable/escalation/reassign giữ key và payload khi mất phản hồi rồi điều hướng; same-tech thay 30 phút/một slot; vượt 31 phút trả 422 và giữ old; owner mới accept/start; private projection, stale form 409/refetch/xem lại, API 403/404, mobile, thu hồi role/account và session. Có UI hồi quy P7-01 VALIDATE từng information reason và manual assign; resource fixture bổ sung dùng API P4 thật sau các ca biên P7-02, không giảm workload hoặc đổi policy.
- [SQL audit độc lập](../../evidence/2026-11-13/P7-02/final-db-audit.json): tự dựng effective fingerprint từ SQL, kiểm policy/created_at/deadline, old ended_at bằng new assigned_at, unique owner, load/slots, audit/escalation owner/review/notification/receipt. Không dùng command/eligibility helper làm oracle.
- [G3 chạy lại](../../evidence/2026-11-13/P7-02/g3-demo.json): Requester UI → NLP offline/CP-SAT → AUTO COMMITTED → technician accept/start/progress/resolve → requester close; cùng assignment/run và sáu snapshot SQL. Worker warm-up đúng một lần, dừng êm trước fixture ngoại lệ. Không fixture/service/SQL transition trong demo G3.
- [Integrity](../../evidence/2026-11-13/P7-02/checks.json), [shutdown](../../evidence/2026-11-13/P7-02/shutdown.json) và [surfaces](../../evidence/2026-11-13/P7-02/surfaces-after.json): 37 schema cleanup, 12 main READ ONLY snapshots khớp, metadata 21 bảng/p4_002 nguyên; hai setup fault sau migration/seed thật cleanup PASS. 16 identity API/frontend/browser của run không còn, cổng 3307/8000/8001/5173/9223 rảnh; MySQL được shutdown êm, hai process trước phiên giữ nguyên.
- [Manifest bàn giao](../../evidence/2026-11-13/P7-02/verification-final.json) được khóa sau khi mọi log đã đóng, gồm source/tài liệu/artifact hashes và quan sát CodeGraph.

## Bảo toàn và runtime

Evidence `evidence/2026-11-13/P7-02/`; backup `.local/backups/p7-02-20261113-01`; runtime `.local/p7-02-20261113-01`. Mỗi pytest attempt có basetemp, live ownership journal, fixture journal và reference cache riêng. DB chính chỉ READ ONLY/consistent snapshot/rollback; CREATE/migrate/seed/write/drop chỉ exact schema run có ownership. Cleanup cả setup lỗi; shutdown chỉ process run sau kiểm identity hiện hành. Đóng mọi log trước manifest cuối.

Model pin offline, dữ liệu dev/reference đã duyệt; holdout vẫn khóa. Giữ nguyên fragment audit/evidence lỗi lịch sử. Chỉ quan sát CodeGraph bằng bytes/stat; không query/reindex/restore hoặc xử lý process graph. Không Git commit/push.

Giữ toàn bộ attempt lỗi và resume chain. Focused01 lỗi email fixture/fingerprint projection; full05 có 725 PASS/1 FAIL do crash subprocess thiếu backend trong PYTHONPATH, full06 sửa môi trường và PASS. Browser01 lỗi dropdown ngoài viewport, resume02 chờ mã lỗi tiếng Anh trong khi UI đã hiện thông báo 422 tiếng Việt; resume03 đối chiếu HTTP 422/SQL thật rồi hoàn tất. UI regression fixture đầu lỗi CP1252 đọc JSON UTF-8 trước mọi business write; retry mới chuẩn bị resource qua API thật và resume chỉ phần manual chưa hoàn tất. Không sửa assertion hồi quy, policy, load hoặc guard để làm PASS.

Audit mạng live API mới có fragment 5 ký tự tại `network-live/network-24520.jsonl`, dòng 1815 trên 2770, SHA256 `85c4c3aa5b76e63a203c963945794445acaaaff918e91863d04b34ab9f3e3c58`. Giữ nguyên bytes, không diễn giải nguyên nhân hoặc khẳng định audit đầy đủ. Các record hợp lệ không có non-local/holdout attempt; offline/deny-holdout guard và source review được giữ. Fragment P7-01 lịch sử tiếp tục được bảo toàn. G3/browser là nghiệm thu chức năng trên schema run, không thay chất lượng vận hành/P9; giữ warning TestClient/Ant Design/bundle và diagnostic pipeline_ready=false lịch sử. Helper CUA/Node lỗi sandbox; browser dùng Edge/CDP/profile D riêng và Node built-ins, không thêm dependency. Drift CodeGraph không có writer được xác định, không suy freshness hoặc sửa index.

## Chạy lại và khôi phục

Tại `D:\test\official project\helpdesk`, dot-source `scripts/use-project-storage.ps1` trước mỗi PowerShell build/test/runtime. Chọn run-id/attempt mới; không chạy lại capture-baseline hoặc runner ghi đè artifact đã có. Đọc fixture/write guard, cold backup/current ownership trước DB. Khôi phục source chỉ từ backup checksum tương ứng trong phạm vi được giao, không git reset/clean hoặc restore datadir đang chạy.

## Phạm vi P7-03 đề nghị — chưa triển khai

P7-03 phụ thuộc P7-02 DONE. Đề nghị Requester gửi reason từ RESOLVED qua POST `/reopen` dùng ReopenRequest hiện hành, tạo pending REOPEN_REQUEST/202 và chặn close; không tự đặt estimate hoặc giữ tải mới. Supervisor xác nhận remaining dương qua ReviewDecision RESUME_REOPEN, current owner hợp lệ thì đặt reservation và IN_PROGRESS; đổi người qua reassign hợp lệ về ASSIGNED. Kiểm thất bại giữ pending/owner/solution/attempt cũ; deadline gốc và requested_at không bị reset hoặc che thời gian chờ. Không mở SLA monitor/P7-04.

Danh sách file/thao tác đề nghị duyệt riêng:

- Sửa `backend/app/modules/tickets/{service,repository,schemas,router}.py`, `modules/reviews/{service,repository}.py` và `modules/dispatch/{reassignment,manual_assignment,repository}.py` để nối pending reopen/resume/reassign từ RESOLVED. Tái sử dụng authorization trước replay, lock/version/idempotency, eligibility và transaction; giữ contract-v1/schema/migration. Đối chiếu ReopenRequest/ReviewDecision/Reassign và endpoint trước ghi; phát sinh khác baseline trình riêng.
- Tạo `backend/tests/unit/test_reopen.py`, `backend/tests/integration/test_reopen_mysql.py`; bổ sung `test_ticket_lifecycle_mysql.py` và `test_reassignment_mysql.py` cho close-vs-reopen, resume/reassign/replay/rollback/concurrency, phút/slots, history/solution/attempt/SLA. Không đọc/tune holdout hoặc dùng SQLite thay MySQL.
- Tạo `frontend/src/features/requester/ReopenForm.tsx`, `features/supervisor/ResumeReopenForm.tsx`; sửa `features/requester/{TicketDetail.tsx,contracts.ts}`, `features/supervisor/{TicketDetail.tsx,ReassignForm.tsx,contracts.ts}` và `styles.css` nếu cần. UI hiển thị pending, reason/requested_at, remaining do Supervisor xác nhận, quyền/INTERNAL, retry qua điều hướng và 403/404/409. Không thêm quyền đóng thay hoặc reopen CLOSED.
- Tạo `docs/implementation/p7-reopen.md`; sửa runbook/file10 đúng task/log/decision; evidence/backup/runtime/journal/basetemp mới. DB chính READ ONLY, cold backup/current ownership/cleanup cả setup lỗi/shutdown riêng run; offline model/dev-reference đã duyệt, hồi quy P7-02/P7-01/P6/P5/P4, build Node pin/browser/G3. Chỉ P7-03 DONE/35 trên 51 khi đủ bằng chứng.

Chưa thực hiện các thao tác P7-03 từ đề nghị này. Git commit/push và xử lý process/index graph tiếp tục cần phê duyệt riêng.
