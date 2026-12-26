# P7-03 — Pending reopen, resume và giao lại sau resolve

13/11/2026, REOPEN-P7-03-20261113-v1. **P7-03 DONE, 35/51 task lõi**: 813 hồi quy source cuối, 29 browser checks, build Node pin, G3 và SQL độc lập PASS; 24 schema cleanup, 8 main READ ONLY snapshots nguyên, shutdown đầy đủ. Phạm vi người dùng duyệt là danh sách P7-03 trong hồ sơ P7-02, bổ sung riêng `tickets/queries.py` cho projection Own; D-25 file 10. Không mở P7-04, Git commit/push hoặc xử lý graph.

## Contract và phạm vi đã đối chiếu

Căn cứ research 01 §3–6/14, 02 §10.6/13, 09 §5–6/9–14; D-01/D-02 và phê duyệt P7-03 ghi tại D-25 file 10. Giữ contract-v1, schema_v1, metadata/migration, policy/solver/NLP/candidate và quyền hiện hành.

| Thao tác | DTO / API | Điều kiện và kết quả |
| --- | --- | --- |
| Requester yêu cầu xử lý lại | ReopenRequest: expected_version, reason; POST `/api/v1/tickets/{tid}/reopen` | Own + permission hiện hành; chỉ RESOLVED có assignment. Trả 202 với REOPEN_REQUEST, review_case_id/requested_at, display_status=PENDING_REOPEN và can_confirm_close=false. Persistence vẫn RESOLVED, remaining/solution/resolved_at/owner/attempt cũ giữ nguyên; chưa đặt tải mới |
| Tiếp tục cùng owner | ReviewDecision action=RESUME_REOPEN, expected_version, remaining_minutes dương, reason; POST `/review-decision` | dispatch.review + scope hiện hành; pending còn mở, assignment đã accept. Kiểm lại dữ liệu và nguồn lực dưới lock; đặt reservation và IN_PROGRESS cùng transaction. Action/reason ghi nhận quyết định ngoại lệ Critical/SLA theo DTO hiện hành, không thêm risk_acknowledged vào ReviewDecision |
| Giao lại từ pending | Reassign hiện hành; POST `/reassign` | dispatch.reassign, confirmed remaining dương, reason và risk_acknowledged khi cần. Kiểm trước mọi ghi; đóng old/mở new nguyên tử, ASSIGNED và accepted_at mới NULL. Người nhận accept rồi start, kể cả chọn lại cùng technician |

Reopen CLOSED hoặc trạng thái khác RESOLVED trả 409. Close bị chặn khi có pending reopen, cả nhánh retry UI. Key/payload lặp trả receipt cũ sau authorization; key reuse khác payload hoặc stale version trả 409. Yêu cầu mới khi đã pending không thay reason/requested_at hoặc tạo reservation.

## Transaction, nguồn lực và lịch sử

Tái sử dụng platform.execute: current account/role/resource scope kiểm trước replay, singleton lock trước ticket/technician/assignment, expected_version và receipt/mutation cùng commit. Resume/reassign dùng current-read adapter của dispatch: discovery toàn workload, lock ticket tăng dần → technician tăng dần → assignment; đọc clock sau lock waits. Không gọi NLP/solver trong transaction ghi.

Eligibility kiểm policy binding/hash/version/taxonomy, effective fingerprint/validation/revision, catalog/skill, owner account/role, available/ca/nghỉ, unknown remaining, phút và active slots hiện hành. Reservation mới dùng confirmed remaining, không dùng 0 của lần resolve; công việc khác được giữ trong phép tổng hợp. Lỗi kiểm tra hoặc bất kỳ write nào rollback toàn bộ pending/owner/attempt/history/receipt. Hai ticket tranh phút/slots và resume-vs-reassign được kiểm trên MySQL thật.

Case reopen có dedupe theo ticket + attempt, requested_at được ghi một lần lúc nhận. Mỗi chu kỳ dùng case riêng để bảo toàn các mốc chờ. Trước tiếp tục thành công, event RESOLUTION_ATTEMPT_ARCHIVED lưu attempt_no, started_at nếu có event nguồn, solution, resolved_at, reopen_requested_at và review_case_id. Sau đó tăng attempt đúng một lần, xóa solution/resolved_at hiện tại trong cùng transaction. Resolve tiếp theo bắt buộc solution mới. Deadline từ policy/created_at được giữ, không reset theo request/resume/reassign/retry. Lịch sử fixture đầu có started_at=null khi không có STARTED event; không dựng mốc giả. Event lịch sử được giữ trong API audit theo quyền, UI audit hiện hành vẫn là danh sách event/reason.

## Projection và UI

`requester_progress.reopen_request` là null hoặc `{review_case_id, reason, requested_at}`. Backend chỉ công bố cho principal có ticket.read_own và đúng requester của ticket. Repository chọn REOPEN_REQUEST đang OPEN/IN_REVIEW, cùng ticket/case và event REOPEN_REQUESTED do chính requester gửi; không lấy staff reason, resolution_json, INTERNAL hoặc event của case khác. Ticket/assignment/job/review allowlist cũ được giữ; allowlist test bổ sung đúng field đã được người dùng duyệt.

Requester có form reason, trạng thái “Chờ xử lý lại”, mốc yêu cầu và chặn confirm-close. Reason/mốc còn sau reload và đăng nhập lại. Supervisor có form remaining/reason cho resume và reassign từ pending. Pin version lúc bắt đầu soạn; pending command giữ key/payload qua điều hướng khi mất phản hồi, 403/404/409 yêu cầu tải lại/xem lại. Một người kiêm Requester và Technician vẫn có quyền INTERNAL theo hợp role; Requester thuần được kiểm riêng và không thấy INTERNAL.

## Bằng chứng thực chạy

- [Baseline](../../evidence/2026-11-13/P7-03/baseline.json): 2.245 file, 20 backup, checksum bàn giao P7-02 khớp trước sửa. Không recapture hoặc ghi đè backup.
- [Focused attempt03](../../evidence/2026-11-13/P7-03/pytest-runtime-attempt-03.xml): 278 PASS trước phần bổ sung cuối. [Hồi quy source cuối attempt02](../../evidence/2026-11-13/P7-03/pytest-runtime-attempt-02.xml): **813 PASS**, gồm P7/P6/P5/P4, worker/crash/recovery, engine và health. Không mô tả focused278 là lượt cuối sau mọi bổ sung.
- [Browser](../../evidence/2026-11-13/P7-03/browser-checks.json): 29 checks tổng hợp G3, reopen/resume/reassign, navigation retry, reload, 422 giữ pending, stale409/refetch/xem lại, API403/404/409, accept/start người mới, mobile, current authority và privacy Requester thuần. [Ảnh Requester pending](../../evidence/2026-11-13/P7-03/browser-09-pure-requester-pending.png), [ảnh mobile](../../evidence/2026-11-13/P7-03/browser-08-mobile-resume.png) đã được xem kiểm bố cục.
- [SQL oracle](../../evidence/2026-11-13/P7-03/final-db-audit.json): tự tính fingerprint JSON, policy/created_at/deadline, history trước decision, attempt 3/2, từng requested_at, old ended_at=new assigned_at, unique owner, receipt/notice và tải 25/20 phút, mỗi người một slot. Ticket Requester thuần vẫn pending/RESOLVED, không đặt tải mới. Không dùng eligibility/command helper làm oracle.
- [G3 chạy lại](../../evidence/2026-11-13/P7-03/g3-demo.json): Requester UI → NLP pin offline/CP-SAT → AUTO COMMITTED → technician accept/start/progress/resolve → requester close; cùng assignment/run, sáu SQL snapshots. Không fixture/service/SQL lifecycle transition trong G3. Worker warm-up đúng một lần và dừng êm trước fixture ngoại lệ.
- [Build Node24.22.2/npm11.19.1](../../evidence/2026-11-13/P7-03/frontend-build-attempt-01.log): PASS, giữ warning Ant Design/bundle/TestClient hiện hữu.
- [Cold backup](../../evidence/2026-11-13/P7-03/cold-backup.json): 208/208 file được copy/hash/verify khi giữ exclusive read handles. [Setup faults](../../evidence/2026-11-13/P7-03/setup-faults-final.json): cleanup sau migration/seed thật bị lỗi PASS. [Live cleanup](../../evidence/2026-11-13/P7-03/browser-runtime.json), [shutdown](../../evidence/2026-11-13/P7-03/shutdown.json), [surfaces](../../evidence/2026-11-13/P7-03/surfaces-after.json): schema run được cleanup, 16 identity API/frontend/browser hết, cổng3307/8000/8001/5173/9223 rảnh; MySQL9296→13536 shutdown êm, protected6084/7952 giữ nguyên.
- [Integrity](../../evidence/2026-11-13/P7-03/checks.json): 2.225 protected files/20 backup nguyên, candidate13/config5/model11/analysis hash/schema/migration/dependency/OpenAPI cũ giữ; chỉ thêm POST reopen. 2.944 Python network audit records hợp lệ, không có non-local/holdout attempt được ghi nhận, không có fragment trong network JSONL; browser HTTP journal có fragment riêng như dưới. [Manifest cuối](../../evidence/2026-11-13/P7-03/verification-final.json) khóa sau khi log writers đã đóng; checksum source/tài liệu/artifact và CodeGraph observation được ghi riêng.

## Evidence lỗi, JSONL và giới hạn

Giữ nguyên attempt01: 271 PASS/7 FAIL do so sánh Z với +00:00, nhầm Technician owner là ngoài scope và allowlist cũ chưa có field vừa duyệt. Sửa expectation theo contract/quyền hiện hành, không nới policy/guard hoặc hard constraints. Assertion lỗi có in JWT tổng hợp của schema test trong log; giữ evidence nguyên bản, không có credential DB chính, schema/runtime đó đã bị hủy.

Giữ browser attempt01 dừng vì kỳ vọng sai INTERNAL cho dual role; resume02 hoàn tất mười nhóm trước khi wait chữ thường “quyền” không khớp thông báo “Quyền…”. Authority-only resume kiểm đúng trạng thái thu hồi, không lặp nghiệp vụ. Pure Requester fixture lần đầu lỗi CP1252 đọc JSON UTF-8 trước mọi business write; retry chỉ sửa encoding trong harness mới. Không đổi source ứng dụng để làm các ca này PASS.

Shutdown attempt đầu bị guard từ chối ghi đè file kiểm SQL đã tồn tại từ startup. File cũ giữ nguyên; retry dùng file mới và kiểm lại current ownership/SQL trước shutdown. Capture-surfaces đầu dừng vì fragment journal; retry chỉ dùng hai stop_owned record còn nguyên (api/frontend), kết hợp identity Edge và kiểm CIM/port hiện hành, không sửa journal.

[Browser journal fragment](../../evidence/2026-11-13/P7-03/browser-journal-fragments.json): dòng295/424, 25 ký tự, SHA256 `c5e8f754a83fbe13dd95c4eb5a7108bb05b1b56b643cb8ffa51b8469abd60287`. Giữ nguyên bytes, không suy nguyên nhân hoặc khẳng định HTTP journal đầy đủ. SQL/receipt/stage snapshots và các browser checks là bằng chứng chức năng riêng. Fragment audit lịch sử P7-01/P7-02 được đối chiếu và bảo toàn; JSONL của run được kiểm sau khi writers dừng, chi tiết trong checks. Python audit không thay bằng chứng audit mạng toàn cục.

CUA/Node helper không khởi tạo được do sandbox; browser dùng Edge/CDP/headless/profile D riêng và Node built-ins, không cài dependency. Model pin offline, chỉ dev/reference đã duyệt; holdout khóa. CodeGraph chỉ bytes/stat/backup, không query/SQLite/reindex/restore hoặc xử lý process; drift/writer/freshness chưa được quy kết. Giữ ARCH-01 IN_PROGRESS, NLP-QUAL-01/ENGINE-QUAL-01 OPEN, INV-02 và diagnostic pipeline_ready=false lịch sử; G3 là chức năng trên schema run, không đóng G4/P9/chất lượng vận hành.

## Chạy lại và khôi phục

Tại `D:\test\official project\helpdesk`, mỗi PowerShell runtime/build/test dot-source `scripts/use-project-storage.ps1`. Evidence `evidence/2026-11-13/P7-03`, backup `.local/backups/p7-03-20261113-01`, runtime `.local/p7-03-20261113-01`; journal/basetemp/cache/log riêng từng attempt. Main DB chỉ READ ONLY/consistent snapshot/rollback; CREATE/migrate/seed/write/drop chỉ exact schema run có ownership. Cleanup cả setup lỗi, stop chỉ process run sau current identity check. Không chạy đè capture/runner/artifact lịch sử, không git reset/clean hoặc restore datadir đang chạy; khôi phục source chỉ từ backup checksum trong phạm vi được giao.

## Phạm vi P7-04 đề nghị duyệt — chưa triển khai

Dependency theo file 10: P5-05 và P7-03 phải DONE trước khi mở. Căn cứ research02 §12–13, 09 §14 và file05 về denominator. Mục tiêu là SLA scan bền vững, warning/breach dedupe theo deadline/mức, không tự đổi owner/reset hạn; pending reopen vẫn là nhu cầu xử lý, report không che review/unassigned. Timer SLA_SCAN/config interval đã có, chưa có handler nghiệp vụ; không cần sửa scheduler chung chỉ để thêm tên.

Danh sách file/thao tác đề nghị:

- Tạo `backend/app/modules/tickets/sla.py`, `worker/handlers/scan_sla.py`, `modules/dispatch/reports.py`; sửa `modules/tickets/repository.py`, `modules/reviews/{service,repository}.py`, `modules/notifications/{service,repository}.py`, `worker/{main,config,job_repository}.py` cho scan/claim/retry/dedupe và notification đúng transaction. Giữ boundary service/repository/worker, dispatch version/lock và ownership; không đổi solver hoặc migration.
- Sửa `modules/dispatch/{repository,schemas,router}.py` và `api/routes.py` để thêm GET `/reports/dispatch` và `/reports/sla` theo report.read/scope hiện hành, projection tổng hợp không lộ INTERNAL. Report.read không tự cấp thêm cho Supervisor. Màn hình/form Manager/Admin vẫn thuộc P7-05; cảnh báo trên workspace hiện hành qua review/notification API sẵn có.
- Tạo `backend/tests/unit/{test_sla,test_dispatch_reports}.py`, `backend/tests/integration/{test_sla_mysql,test_reports_mysql}.py`, `backend/tests/worker/test_sla_jobs_mysql.py`; bổ sung `backend/tests/worker/test_runtime.py` và `backend/tests/integration/test_dispatch_queue_mysql.py` cho timer giữa backlog, restart/crash/retry/dedupe/deadline/pending và denominator. MySQL thật, SQL oracle độc lập, test quyền/clock boundary; không SQLite/holdout/P9.
- Tạo `docs/implementation/p7-sla.md`; sửa runbook/file10 đúng task/log/decision; evidence/backup/runtime riêng, cold backup/current ownership/main READ ONLY/cleanup setup lỗi/shutdown, journal/basetemp/log riêng, JSONL và manifest sau đóng log. Hồi quy P7/P6/P5/P4, browser cảnh báo/notification hiện hành, build Node pin/G3 nếu phạm vi chạm luồng. Chỉ P7-04 DONE/36 trên51 khi đủ bằng chứng.

Chưa tạo/sửa các file P7-04 từ đề nghị này. Theo AGENTS §3, triển khai chặng mới ngoài phạm vi P7-03 cần người dùng duyệt danh sách trên; Git commit/push và xử lý index/process graph vẫn xin riêng.
