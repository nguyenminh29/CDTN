# P5-05 — queue nguồn lực, rescan và notification của bản thân

Ngày 08/11/2026; **QUEUE-P5-05-20261108-v1**, D-18 trong [file 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). P5-04/P4 đã DONE và checksum evidence/source được đối chiếu trước ghi. Căn cứ 01 §5.3–5.4/6.4, 02 §10/13, 09 §6/8/10–11 và D-01. Danh sách từng file/thao tác được trình trong chat trước baseline/backup.

## Điều phối và transaction

Worker COMMIT mode (`dispatch_enabled=true`, `dispatch_commit_enabled=true`) nay tạo DispatchService với `queue_enabled=True`, nối cả BATCH và RESOURCE_RESCAN. `compute()` và mode COMPUTED-only giữ nguyên. Public service có thể chọn queue_enabled=True để dùng cùng luồng; mặc định False giữ compatibility P5-04. Không thêm config/dependency/schema hoặc đổi objective/hard constraints.

READY/QUEUED trong batch hiện hành được đọc từ DB mỗi snapshot mới, theo priority/deadline/created/id và giới hạn/policy grouping P5-03. DISPATCH_WAKEUP do API nguồn lực ghi vẫn chỉ là tín hiệu. RESOURCE_RESCAN chạy định kỳ giữa các job qua scheduler hiện có, với dispatch key riêng theo window. Một job FAILED/hết ba lần retry hoặc mất wakeup không xóa ticket khỏi queue; timer mới vẫn xét ticket từ trạng thái bền vững.

Sau revalidation P5-04 trong transaction đang giữ state→tickets tăng→technicians tăng→assignments:

- Proposal chưa giao do NO_SKILL_CANDIDATE/NO_AVAILABLE_TECH/NO_CAPACITY/NO_ACTIVE_SLOT/DEFERRED_BY_BATCH đưa ticket OPEN/QUEUED và mở review **không blocker**. SLA_RISK/SLA_BREACHED do engine trả về giữ REVIEW_REQUIRED/blocker, không tự nới policy hoặc deadline.
- Chỉ tăng row version khi dispatch status thực sự thay đổi. Review dedupe theo ticket/reason/revision; chỉ reason mới tạo event/thông báo cho Supervisor. Scan lặp và replay không tạo event/review/notification lặp cho cùng reason/revision.
- Khi AUTO_ASSIGNED, đóng đúng các resource review OPEN/IN_REVIEW, blocker=false, cùng ticket/input_revision, với resolution action AUTO_ASSIGNED và run/event ID. Review khác revision hoặc blocker thông tin/Critical/SLA được giữ. Blocker còn hiệu lực tiếp tục loại ticket khỏi auto qua gate hiện tại.
- Assignment, ticket, queue/review, event, notification, run COMMITTED/receipt và dispatch version cùng transaction; guard claim cuối vẫn nằm sau toàn bộ ghi. Lỗi queue/đóng review rollback toàn bộ. Không tự commit trong repository, không solve/inference trong transaction ghi.

Canonical snapshot_json/proposal_json/hash, parse/checksum, revalidation và receipt P5-04 giữ nguyên. AST của verify_canonical/revalidate/receipt, snapshot/compute, các hàm repository dispatch cũ, notify/ensure và model warm-up/status publisher đều khớp backup. Crash trước ACK, kể cả attempt cuối, nhận receipt cũ để ACK mà không tạo review/notification/assignment mới.

SLA_SCAN, thao tác review/correction/reopen/reassign ở chặng sau và UI chưa được triển khai trong lát cắt này. Resource rescan giữ các SLA blocker đang mở; không tự quyết định thay Supervisor cho các review thông tin/Critical/SLA. Giữ batch limit, policy grouping và chất lượng engine/NLP hiện hành.

## Notification API

- `GET /api/v1/notifications?page=1&page_size=20&unread_only=false`: chỉ user_id từ principal hiện tại, page_size tối đa100; response gồm items/page/page_size/total.
- `PATCH /api/v1/notifications` với `{"notification_ids":[1,2]}`: tối đa100 ID dương; chỉ đánh dấu đã đọc, giữ read_at đầu tiên khi replay. Toàn bộ ID phải thuộc người dùng hiện tại; thiếu/khác tài khoản trả404 và không đánh dấu một phần. Payload thêm recipient/user/message/read_at/kind bị422.

Mọi role chỉ đọc/đánh dấu inbox của bản thân; không thêm quyền Manager/Admin. Service kiểm lại account hiện hành trước truy vấn/ghi. Không trả raw stored message, recipient/event/dedupe hoặc event/comment JSON; message là thông điệp an toàn theo kind, kind lạ thành NOTICE. Nội dung INTERNAL được giữ ngoài response kể cả notification cũ/custom. Đánh dấu đã đọc không đổi tải, owner hoặc dispatch version.

## Phạm vi file

Tạo dispatch/queue.py, notifications/router.py/schemas.py và hai test `test_dispatch_queue.py`/`test_dispatch_queue_mysql.py`. Sửa dispatch/service.py/repository.py/commit.py, reviews/service.py/repository.py, notifications/service.py/repository.py, worker/main.py/handlers/dispatch_batch.py và api/routes.py. Thêm hồ sơ này; cập nhật runbook và đúng ô điều hành/dòng P5-05/nhật ký11.2/D-18 trong file10. Không move/xóa source hoặc sửa file ngoài danh sách đã trình.

## Kiểm chứng mới chạy

[Verification](../../evidence/2026-11-08/P5-05/verification.json), [lệnh](../../evidence/2026-11-08/P5-05/commands.json), [JUnit đầy đủ](../../evidence/2026-11-08/P5-05/pytest-runtime-attempt-02.xml), [DB audit](../../evidence/2026-11-08/P5-05/final-db-audit.json).

- **394 PASS /157,67 giây**, một warning TestClient hiện hữu. Gồm 24 queue unit +25 queue MySQL, 10 commit unit +53 commit MySQL, 15 dispatch unit +19 dispatch MySQL, 132 engine, 25 analysis unit +21 analysis MySQL, 27 worker unit +17 worker MySQL, 19 P4 và7 health. Unit đầu49 PASS; focused P5-05 49 PASS. Không nâng dependency hoặc sửa test cũ để đổi expected outcome.
- Bốn dạng thiếu skill/availability/phút/slots → QUEUED → scan lặp không spam → nguồn lực mới → AUTO_ASSIGNED/đóng review. API availability thật ghi wakeup, worker claim/ACK thật. Job đã hết attempt3 vẫn FAILED nhưng timer riêng sau đó giao được ticket khi cố tình mất wakeup.
- Blocker thông tin/Critical/SLA giữ nguyên; closure chỉ đúng current revision/nonblocking resource reasons. Rollback fault sau queue và sau review closure không để mutation nửa chừng; concurrent queue commit cho COMMITTED/STALE và chỉ một review/event/thông báo. P5-04 hồi quy unique owner, tổng phút/slots, stale/time-boundary, sáu rollback faults/fence/retry vẫn PASS.
- Bốn crash process thật exit17 sau commit trước ACK: queue/assignment × thường/attempt cuối; restart DONE, business rows nguyên, không spam/trùng owner. Cùng với hai crash P5-04 và hồi quy P5-02/runtime.
- GET/PATCH thật trên MySQL cho năm role, truy cập chéo và batch trộn ID trả404/rollback; unauthorized/deactivated401, payload đổi recipient/content422, page limit, unknown kind/INTERNAL projection và replay/concurrent mark-read PASS. Notification read fault rollback.
- CLI hồi quy HTTP→NLP pin offline→CP-SAT→AUTO thật; model warm-up1, RESOURCE_RESCAN thực sự được nối/gọi, worker exit0/PID removed. Model chỉ dùng cho hồi quy cần inference; không download hoặc mở holdout.
- **11 schema** đã dọn, gồm **4 setup faults** sau CREATE/migration và sau migration/seed fixture dispatch thật. DB chính READ ONLY:21 bảng/p4_002/DDL/dữ liệu logic nguyên, không drift. Instance14712→6872 shutdownêm/3307rảnh; inventory có sẵn5896/7916 giữ nguyên. Cold backup mới **201/201 file** nguyên hash sau shutdown.
- Baseline1237 file/14 backup; **1225 file bảo vệ/984 evidence lịch sử** nguyên. Candidate13/config-lock5/model11/public fingerprint giữ; OpenAPI16 chỉ thêm GET/PATCH notification,15 path/component cũ khớp. Không đổi engine/validator/DTO nền/schema/migration/quyền/deadline; không commit/push.

## Chạy và rollback

Trong PowerShell mới tại helpdesk trên D, `. ./scripts/use-project-storage.ps1 | Out-Null`. Unit: `./.venv/Scripts/python.exe -B -m pytest backend/tests/unit/test_dispatch_queue.py -q -p no:cacheprovider --basetemp=.local/tmp/<fresh-run>`. Runtime cần đọc fixture/guard và explicit schema/config/evidence mới; không chạy đè runner hoặc artifact lịch sử.

Worker dùng các flag P5-04; RESOURCE_RESCAN_SECONDS hiện hữu mặc định30 giây. Entry worker/commit vẫn chỉ cho exact run-owned `helpdesk_p5_test_<12 hex>` trên127.0.0.1:3307; DB chính chỉ đọc trong nghiệm thu. Startup chỉ sau cold backup/datadir rảnh/inventory; stop file hoặc shutdown chỉ process đã chứng minh ownership/creation/tree/config/listener/datadir. Không restore/reset/migrate/seed DB chính.

Backup `.local/backups/p5-05-20261108-01` có10 source sửa, hai tài liệu, hai runtime file chỉ đọc và cold datadir; manifest/checksum trong evidence. Khi được duyệt rollback: dừng đúng run, khôi phục10 source/runbook/file10, bỏ5 source/test mới và hồ sơ này theo manifest. Giữ evidence/backup và lỗi có chủ đích; không git reset/clean hoặc restore đè DB chính.

P5-05 DONE, **28/51**; ARCH-01 IN_PROGRESS, gate và NLP-QUAL-01/ENGINE-QUAL-01 giữ nguyên. Chưa G3/UI/P6 hoặc nghiệm thu chất lượng vận hành; chỉ trình P6-01 trong chat, chưa triển khai.
