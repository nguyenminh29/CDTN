# P6-02 — Requester workspace

08/11/2026, REQUESTER-P6-02-20261108-v1, theo D-20. P6-02 DONE; 30/51 task lõi. Dependency P6-01/P0-03 đã có evidence và được kiểm lại; ARCH-01 vẫn IN_PROGRESS. G3 còn cần P6-03–04; NLP-QUAL-01, ENGINE-QUAL-01 và giới hạn INV-02 giữ nguyên.

## Hành vi đã triển khai

Requester đăng nhập bằng API, xem danh sách/chi tiết Own, tạo yêu cầu, trao đổi công khai, bổ sung theo contract AUTO/INPUT, đọc/đánh dấu notification Own và confirm-close từ RESOLVED hợp lệ. Impact/urgency có giải thích; thời lượng ghi phút, thời gian hiển thị Asia/Barnaul, UTC+07:00. Backend vẫn quyết định quyền và transition.

Token, principal, dữ liệu trang và snapshot hành động chỉ ở memory. Reload cần đăng nhập lại. Logout/401/hết hạn xóa session, hủy request và unmount workspace. Poll 5 giây, một lượt đọc đang chạy; hủy khi đổi màn hình hoặc trang bị ẩn. Có loading/error/empty và phân trang ticket/comment/notification. Dữ liệu chưa tải lại thành công thì tạm chặn thao tác dựa trên hiện trạng.

Mỗi mutation giữ snapshot key/path/method/payload trong client của session. Lỗi mạng/5xx giữ snapshot, khóa chỉnh sửa và retry đúng lần gửi cũ, kể cả đã rời màn hình. Thành công hoặc lỗi 4xx xác định kết thúc snapshot; 409 giữ trạng thái conflict, refetch và bắt buộc bấm “Tôi đã xem lại” trước hành động mới. Không tự retry payload mới hoặc đổi expected_version của lần cũ. PATCH mark-read dùng tính idempotent hiện có của inbox.

Pending reopen hiển thị “Chờ xử lý lại” và chặn confirm-close. Comment requester không tự resume; technician xác nhận đủ thông tin theo P6-01. P6-02 không triển khai Technician/Supervisor workspace, reopen/reassign hoặc endpoint mới.

## Projection và tương thích

GET list/detail thêm `requester_progress` cho đúng requester có `ticket.read_own`; scope backend được kiểm trước. Projection gồm:

- `analysis_job`: chỉ trạng thái của NLP_ANALYZE mới nhất đúng ticket/input_revision, revision và timestamp. Không lease, attempt, dedupe, last_error hoặc payload.
- `reviews`: chỉ review OPEN/IN_REVIEW được allowlist, cùng revision; reason được đổi sang nhóm/thông báo công khai cố định. Không resolution JSON, supervisor account hoặc reason kỹ thuật thô. REOPEN_REQUEST mở của revision cũ vẫn chặn close theo đúng guard lifecycle.
- `pending_reopen` và `can_confirm_close` suy ra từ hiện trạng/quyền/assignment; backend command kiểm lại trong transaction.
- `assignment` hiện có thêm `accepted_at`; chỉ đọc assignment đã lưu còn hiệu lực. Không đọc proposal/input JSON hoặc coi run COMPUTED là đã giao. Khi CLOSED, assignment hiệu lực kết thúc.

Giữ toàn bộ field cũ, quyền role union/staff hiện hành, API paths/OpenAPI components, command/lock/version/idempotency và protocol P5. Không trả INTERNAL cho Requester thuần; không nối analysis nội bộ hoặc dữ liệu tài khoản khác vào projection mới. Không sửa schema, migration, candidate/config-lock, solver, model hoặc dependency.

## Bằng chứng nghiệm thu

- [520 test PASS](../../evidence/2026-11-08/P6-02/pytest-runtime-attempt-02.xml): 7 ca projection mới +513 hồi quy lifecycle/P5/P4/engine/health; MySQL thật cho Own/cross-account/INTERNAL/revision/reopen và protocol hiện có. [Kết quả runtime](../../evidence/2026-11-08/P6-02/runtime-tests-attempt-02.json).
- [33 kiểm tra browser PASS](../../evidence/2026-11-08/P6-02/browser-checks.json) trên Edge riêng + Node đã pin, API thật và worker MiniLM offline/CP-SAT thật. Gồm create→auto commit→accepted_at→public request-info/comment/supplement→resolve→409/refetch/review→confirm-close; notification/queue/review/pagination, memory session, 401/logout, hủy polling và retry qua điều hướng.
- [Kiểm toàn vẹn và bốn cặp retry](../../evidence/2026-11-08/P6-02/checks.json): mỗi create/comment bị mất phản hồi sau commit được gửi hai lần với cùng key và SHA256 payload, chỉ một mutation; AST luồng ghi/test cũ và OpenAPI23 paths nguyên. 1.381 file bảo vệ/1.126 evidence lịch sử nguyên; candidate13/config5/model11 và analysis fingerprint khớp.
- [Build cuối](../../evidence/2026-11-08/P6-02/frontend-build-final.log): TypeScript/Vite PASS với Node24.22.2/npm11.19.1 đã pin. Giữ warning Ant Design `use client` và bundle lớn, không cài dependency.
- [Audit DB](../../evidence/2026-11-08/P6-02/final-db-audit.json): 13 schema run đã cleanup, gồm hai setup-fault sau migration/seed thật; DB chính 21 bảng/p4_002/DDL/dữ liệu nguyên qua sáu snapshot READ ONLY. [Runtime browser cleanup](../../evidence/2026-11-08/P6-02/browser-runtime.json).
- [Cold backup](../../evidence/2026-11-08/P6-02/cold-backup.json), [shutdown](../../evidence/2026-11-08/P6-02/shutdown.json), [kiểm sau shutdown](../../evidence/2026-11-08/P6-02/runtime-after.json), [verification](../../evidence/2026-11-08/P6-02/verification.json).
- Ảnh: [đã giao](../../evidence/2026-11-08/P6-02/browser-05-auto-assigned.png), [409](../../evidence/2026-11-08/P6-02/browser-07-conflict-refetch-review.png), [đã đóng](../../evidence/2026-11-08/P6-02/browser-08-closed.png), [mobile cuối](../../evidence/2026-11-08/P6-02/browser-19-mobile-final.png).

## Giới hạn và lỗi đã xử lý

Functional NLP dùng một reference dev đã công khai, không phải phép đo tổng quát hóa/P9. Mất phản hồi và503 được inject ở proxy loopback; create/comment vẫn được API thật commit trước khi mất phản hồi. 401 và409 từ backend thật. Pending reopen và availability được dựng fixture trong schema run để kiểm UI; không tuyên bố luồng reopen P7 đã tồn tại. Technician trong kịch bản được điều khiển qua lifecycle service thật; workspace Technician chưa triển khai.

Giữ evidence các lần FAIL: lỗi kiểu TypeScript và chuyển timestamp projection đã sửa; launcher worker giữ pipe làm timeout, đã dừng đúng worker và dùng runtime worker2 riêng; CDP freeze giữ tab hidden, đã khởi động lại đúng Edge; sửa tràn chiều rộng mobile rồi đo lại390px; checker đọc log UTF16 và helper shutdown trùng tên/thụt dòng được sửa. Không hạ guard hoặc ghi đè evidence cũ để PASS. CUA không khởi tạo được vì sandbox; fallback dùng Edge đã có, profile riêng trên D và CDP từ Node built-ins, không cài công cụ mới.

## Chạy lại và khôi phục

Trong PowerShell ở `D:\test\official project\helpdesk`, luôn `. ./scripts/use-project-storage.ps1 | Out-Null`. Dùng run-id/evidence/backup/runtime/basetemp mới, đọc fixture và guard trước chạy; không chạy đè runner của evidence này. Cold backup chỉ sau chứng minh datadir rảnh. Chỉ migrate/seed/ghi trên exact schema đã journal CREATE của run; DB chính chỉ đọc. Worker buộc schema `helpdesk_p5_test_<12hex>` và model pin offline. API chạy bằng `scripts/start-api.ps1` với `HELPDESK_DB_CONFIG_FILE` trỏ config schema run; frontend gọi `VITE_API_BASE_URL` hoặc mặc định `http://127.0.0.1:8000`, CORS cần origin cụ thể. Proxy Vite cũ chỉ có health, không proxy `/api`.

Backup source/tài liệu ở `.local/backups/p6-02-20261108-01`; runtime ở `.local/p6-02-20261108-01`. [Baseline](../../evidence/2026-11-08/P6-02/baseline.json) liệt kê đúng8 source/test sửa,7 source tạo,2 tài liệu sửa và1 hồ sơ tạo. Rollback chỉ khôi phục file sửa từ bản backup khớp SHA256 và loại bỏ đúng file mới của lát cắt khi được giao; giữ evidence lỗi. Không Git reset/clean, restore datadir đang chạy, sửa DB chính hoặc migration cũ. Cold backup giữ cho phục hồi được duyệt riêng. Chưa Git commit/push.

## Phạm vi P6-03 đề nghị — chưa triển khai

P6-03 đủ dependency P6-01 DONE. Đề nghị Technician workspace: danh sách Assigned, chi tiết đúng current owner, accept/start riêng, remaining phút, solution/resolve, quyền hiện hành và owner thay đổi chặn thao tác cũ; loading/error/empty/pagination, timezone, memory session, retry/409 và polling dùng lại nền P6-02.

Đề nghị tạo `frontend/src/app/TechnicianApp.tsx` và `features/technician/{Workspace,TicketDetail,contracts}` (TSX cho hai component, TS cho contracts); sửa `frontend/src/{App.tsx,api.ts,styles.css}` và `features/auth/session.tsx` để chọn workspace theo permissions hiện hành, hỗ trợ tài khoản kiêm role. Dùng API lifecycle/GET Assigned hiện có; chưa đề nghị sửa backend contract/source. Đề nghị bổ sung kiểm trong `backend/tests/integration/test_ticket_lifecycle_mysql.py`; tạo hồ sơ `docs/implementation/p6-technician.md`, sửa runbook/file10 đúng task/nhật ký/decision; evidence/backup/runtime mới và nghiệm thu MySQL/browser/API/worker trên exact schema run, mainREADONLY/ownership/cleanup/cold backup như P6-02. Không dependency mới, P6-04/P7/G3/commit/push. Danh sách này chờ người dùng duyệt trước mọi ghi P6-03; phát hiện cần file/contract khác sẽ trình riêng.
