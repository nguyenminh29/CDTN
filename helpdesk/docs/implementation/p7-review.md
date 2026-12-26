# P7-01 — Review, correction, validation và manual assign

12/11/2026, REVIEW-P7-01-20261112-v1. Phạm vi được người dùng duyệt từ mục “Phạm vi P7-01 đề nghị” trong hồ sơ P6-04; decision D-23 trong file 10. P7-01 DONE, 33/51 task lõi: 650 test hồi quy, 47 browser checks, build Node pin, SQL độc lập và G3 chạy lại PASS;67 schema đã cleanup, runtime shutdown đầy đủ. ARCH-01 IN_PROGRESS; giữ NLP-QUAL-01, ENGINE-QUAL-01 và giới hạn INV-02. Không triển khai P7-02 hoặc đóng G4/G5/G6.

## Mapping research / contract / endpoint

Research 01 §3–6, 02 §10–13, 09 §5–14 và D-01/D-02 là căn cứ. Dùng contract-v1 đã bàn giao ở P0-04; JSON minh họa phẳng trong research 02 §13.3 được ánh xạ sang DTO hiện hành, không sửa research để khớp source.

| Hành động | DTO và mapping | Endpoint / quyền |
| --- | --- | --- |
| CORRECT | ReviewDecision: expected_version, action, changes, reason, resolved_reasons. changes dùng category code; required_skills có skill_id/code/min_level/mandatory/importance/source/evidence | POST `/api/v1/tickets/{tid}/review-decision`; dispatch.review + scope hiện hành |
| VALIDATE | Không changes; xác thực toàn bộ effective data hiện tại; resolved_reasons chọn riêng từng reason | Cùng endpoint review-decision |
| CORRECT_AND_VALIDATE | Correction và marker mới chốt trong một transaction; không sửa score NLP | Cùng endpoint review-decision |
| Request-info | RequestInformation P6-01: expected_version, question công khai và reason audit riêng. Không thêm question vào ReviewDecision hoặc chuyển reason thành câu hỏi | POST `/api/v1/tickets/{tid}/request-info`; Supervisor hoặc current technician owner, theo trạng thái P6-01 |
| Manual assign | ManualAssign hiện hành: expected_version, technician_id, reason, risk_acknowledged. Không nhận force/priority/owner/status từ client | POST `/api/v1/tickets/{tid}/manual-assign`; dispatch.override + scope hiện hành |

REQUEST_INFO trong enum ReviewDecision trả 422 với chỉ dẫn dùng request-info; ESCALATE/RESUME_REOPEN chưa được hiện thực tại endpoint này. Reassign/unable/escalate/reopen thuộc P7-02/P7-03. Hai HTTP adapter mới nhận framework factories từ api/routes.py; service/repository giữ ranh giới không FastAPI. Chỉ bổ sung form_options catalog active vào candidates và skill_id/importance cho requirement options; không mở rộng quyền hoặc lộ resolution_json.

## Correction, validation và các blocker

Derived correction tăng row_version/dispatch version, giữ input_revision và analysis gốc; đặt source MANUAL, xóa validated_revision/by/at. Impact/urgency thay đổi tăng input_revision và vô hiệu current_analysis_id; lịch sử nlp_analyses vẫn bất biến. CORRECT chưa validate tạo job NLP revision mới khi cần, nhưng kết quả đến muộn không được ghi đè MANUAL/MANUAL_VALIDATED. Title/description tiếp tục thuộc input supplement hiện hành, không tự thêm vào Correction DTO.

Policy gắn trên ticket, kể cả RETIRED, được kiểm version/config hash/taxonomy và dùng để tính priority. Deadline tính từ created_at, lấy hạn sớm hơn với hạn đã có. Không áp ACTIVE policy khác, không kéo hạn theo lúc review/giao/retry. Requirements được chuẩn hóa theo skill_id trước fingerprint, khớp thứ tự SQL đọc lại; client thêm các dòng skill theo thứ tự khác vẫn có validation hợp lệ sau persistence.

Validation chỉ có khi category xác định, active catalog và mandatory skills hợp lệ, estimate dương, policy/priority/deadline đầy đủ. Marker gắn revision/effective hash/actor/time; effective hash chứa policy version. Các reason được chọn được đóng riêng, resolution giữ reason_code/actor/event/revision/hash/policy id/version/hash. Reason không chọn tiếp tục mở; không tự đóng mọi blocker vì đã manual validate. Resource reasons không đóng bằng validation; Critical P1 và SLA risk/breach cần quyết định ngoại lệ. Critical bị bác bỏ chỉ khi priority sau correction không còn P1 và có reason rõ.

Request-info mới có thể mở lại INCOMPLETE_INFO đã RESOLVED trong cùng revision. Resolution cũ được chuyển vào event REVIEW_REOPENED trước khi cập nhật case; notification dedupe và replay vẫn hoạt động. Sau giao, correction giữ assignment/accepted_at/status/remaining/reservation và mở DATA_CHANGED_AFTER_ASSIGNMENT; chưa tự resume/reassign hoặc giải quyết ngoại lệ P7-02.

## Manual assign và transaction

Chỉ OPEN/chưa có assignment hiệu lực, dữ liệu MANUAL_VALIDATED cho revision/hash/policy hiện tại, không còn blocker thông tin. P1/Critical/risk không trở thành auto-ready chỉ nhờ validation. Manual command tính lại policy, thời gian/ca/nghỉ, account/role/verified skill, horizon, remaining workload, unknown remaining, phút và slots sau khi giữ lock. Không dùng candidate GET làm authority, không force vượt hard constraints và không dùng manual assign để reassign.

Giữ lock dispatch_state → mọi workload/decision ticket tăng dần → technician tăng dần → assignment. Reuse current-read adapter của auto commit; clock đọc sau lock waits. SLA queue projection dùng thư viện hiện hành, không chạy solver/NLP trong HTTP/write transaction. Critical, quá hạn hoặc risk đòi risk_acknowledged và reason; quyết định, policy/hash/resource version/risk projection được audit.

Assignment/ticket/review/event/notification/dispatch version/idempotency response chốt cùng transaction. Current account/permission/resource scope được kiểm trước replay; expected_version chỉ kiểm mutation mới. Cùng key/payload trả receipt; key khác payload hoặc state/version sai bị từ chối. Rollback không để owner, review, notification hoặc response nửa chừng. Unique active owner của schema v1 giữ nguyên.

## API/UI và bằng chứng

Hai form Supervisor dùng một pending command slot mỗi ticket trong session memory. Retry giữ key/payload qua điều hướng; 403/404/409 refetch quyền và hiện trạng, khóa command cũ và yêu cầu xem lại. Phiên bản được pin từ lúc bắt đầu sửa form; polling không âm thầm nâng expected_version của dữ liệu đang sửa. Form chọn từng information reason, catalog/skill/min level/estimate; nguồn lực/SLA/P1 không bị coi như một nút approve chung. Manual form chỉ cho chọn candidate đủ hard constraints tại lúc đọc; backend luôn kiểm lại.

- [Hồi quy MySQL/API/engine](../../evidence/2026-11-12/P7-01/pytest-runtime-attempt-06.xml), [runtime test/cleanup](../../evidence/2026-11-12/P7-01/runtime-tests-attempt-06.json): từng reason, invalidation/revision/hash/policy/deadline, correction sau giao, NLP thật đến muộn/proposal cũ, quyền trước replay, rollback các bước ghi, hai manual command, manual cạnh tranh auto và hai ticket tranh phút/slots.
- [Browser checks tổng hợp](../../evidence/2026-11-12/P7-01/browser-checks.json): ba action review, request-info riêng question/reason, retry mất phản hồi, 409 màn hình cũ, Critical/ack/manual assign, role/INTERNAL/401/403/404, mobile và luồng thường. [SQL audit độc lập](../../evidence/2026-11-12/P7-01/final-db-audit.json) tự dựng fingerprint từ SQL và kiểm NLP/owner/tải/event/notification.
- [G3 chạy lại](../../evidence/2026-11-12/P7-01/browser-attempt-02/g3-demo.json): Requester UI → NLP offline/CP-SAT → AUTO COMMITTED → accept/start/progress/resolve → requester close; sáu snapshot SQL, cùng assignment/run. Hai ticket review/Critical được tạo riêng qua UI/NLP thật sau demo; worker dừng trước quyết định thủ công, không dùng chúng làm metric chất lượng.
- [Build cuối](../../evidence/2026-11-12/P7-01/frontend-build-final-options.log), Node24.22.2/npm11.19.1. [Verification](../../evidence/2026-11-12/P7-01/verification-final.json) khóa source/artifact hashes và giới hạn nghiệm thu.

Manifest bàn giao cuối là `verification-final.json`, được khóa sau khi mọi log đã đóng. Bản `verification.json` đầu được giữ nguyên để bảo toàn lịch sử; nó đã chụp checksum `finalize.log` trước khi log ghi xong. Bản cuối đối chiếu lại toàn bộ artifact và source/tài liệu hiện tại.

## Runtime, bảo toàn và giới hạn

Evidence `evidence/2026-11-12/P7-01/`; backup `.local/backups/p7-01-20261112-01`; runtime `.local/p7-01-20261112-01`. Cold backup mới sau khi chứng minh datadir rảnh, 206 file được giữ exclusive read handle và đối chiếu hash. Chỉ schema test có exact-name ownership journal được CREATE/migrate/seed/ghi/drop; main helpdesk_dev chỉ READ ONLY/consistent snapshot/rollback. Giữ migration p4_002, 21 bảng và metadata/DDL/data fingerprint. Cleanup finally kể cả setup lỗi; shutdown kiểm current PID/tree/executable/defaults/port/datadir, không dùng PID lịch sử làm authority.

Model revision pin offline, 11 model files/candidate13/config-lock5 được kiểm, chỉ dev/reference đã duyệt; không mở/predict/tune holdout. G3 và 47 browser checks là nghiệm thu chức năng trên schema run, không phải chất lượng vận hành/P9. Giữ warning TestClient/Ant Design/bundle, pipeline_ready=false diagnostic cũ và các quality blocker. CUA/Node helper lỗi sandbox; browser dùng Edge/CDP, profile D riêng và Node built-ins, không thêm dependency.

Giữ toàn bộ attempt FAIL và resume chain: lỗi fixture key/receipt scope, giả định default NETWORK có hai skill, Unicode control runner, selector/React batching/refresh/CORS preflight và expectation nguồn lực cũ sau khi slots đã được manual assignments giữ. Không sửa policy, giảm load, nới test cũ hoặc giả response để làm PASS. Setup-fault đầu bị nhiễu bởi hồi quy đồng thời; lần final chạy tuần tự sau migration và seed đều cleanup PASS. Một mutable journal P7 đầu bị harness tái sử dụng và attempt03 dùng lại basetemp02; frozen JUnit/final schema ownership của các attempt được giữ, các attempt04–06 dùng basetemp mới. Python network audit của live API có một fragment 5 ký tự tại dòng991; giữ nguyên bytes và ghi hash/vị trí/tổng dòng trong checks, không sửa log, đoán nguyên nhân hoặc khẳng định log đầy đủ. Các record hợp lệ không có non-local/holdout attempt; guard offline/deny-holdout và source review vẫn được giữ. Đây là giới hạn harness lịch sử, không dùng các attempt lỗi thay bằng chứng final.

Workspace.tsx ngoài danh sách P7-01 vẫn có footer “Hiện trạng phục vụ giám sát · Chỉ đọc”; đã trình xin riêng một dòng, chưa có phê duyệt nên giữ nguyên. UI phân tích chỉ hiển thị analysis hiện hành; lịch sử analysis của revision cũ/late protected output được bảo toàn trong DB/audit, chưa có màn hình duyệt toàn bộ lịch sử. Không tự bổ sung contract đọc lịch sử.

CodeGraph chỉ đọc bytes/stat và lưu bản quan sát tại backup; không query SQLite/tool graph, reindex, restore hoặc dừng process graph. Hash index được ghi đầu/cuối, drift chưa xác định writer; không tuyên bố index nguyên byte/fresh. Git HEAD/index, evidence trước P7, source ngoài danh sách, contract-v1/schema/migration/NLP/solver/config/dependency được đối chiếu checksum; không commit/push.

## Chạy lại và khôi phục

Tại `D:\test\official project\helpdesk`, trước build/test/runtime luôn `. ./scripts/use-project-storage.ps1 | Out-Null`. Dùng evidence/backup/runtime/basetemp mới, đọc fixture/SQL guard và ownership trước chạy; không chạy đè các runner lịch sử. API qua scripts/start-api.ps1 với HELPDESK_DB_CONFIG_FILE exact schema run; worker config explicit test schema, model offline; frontend Node/npm portable đã pin. Không trỏ UI write vào DB chính.

Khôi phục source từ đúng backup SHA256 trong phạm vi được giao; không git reset/clean, restore datadir đang chạy, sửa evidence cũ/hash guard/migration hoặc xử lý graph. Cleanup các schema exact-name đã journal cả khi setup thất bại; chỉ dừng process được run tạo sau current identity checks.

## Phạm vi P7-02 đề nghị — chưa triển khai

P7-02 chỉ đủ dependency sau P7-01 DONE. Đề nghị Technician unable, reassign/override và escalation, giữ owner/reservation khi unable/thất bại; reassign đóng old/mở new atomic, người mới accept, không vượt hard constraints; escalation có action/target/reason và không tự đổi owner. Không mở reopen/RESUME_REOPEN/P7-03 hoặc SLA monitor/P7-04.

Danh sách file/thao tác đề nghị duyệt riêng:

- Tạo `backend/app/modules/dispatch/reassignment.py`, `modules/reviews/escalation.py`; sửa `modules/tickets/{service,repository,schemas,router}.py` cho unable và `modules/dispatch/{manual_assignment,service,repository,schemas,router}.py`, `modules/reviews/{service,repository,schemas,router}.py`, `api/routes.py`. Tái sử dụng public eligibility/transaction/authorization/lock/idempotency/version/audit/notify, không copy engine hoặc nới hard constraints. Đối chiếu Reassign/ReviewDecision và endpoint trước ghi; nếu thiếu contract/baseline, trình riêng phần đó.
- Tạo `backend/tests/unit/{test_reassignment,test_escalation}.py`, `backend/tests/integration/{test_reassignment_mysql,test_escalation_mysql}.py`; chỉ bổ sung `test_ticket_lifecycle_mysql.py`/`test_manual_assignment_mysql.py` khi cần hồi quy unable/eligibility dùng chung. Kiểm old/new rollback, same-tech reservation không cộng hai lần, ownership đổi trước replay, concurrency manual/auto và tổng phút/slots.
- Tạo `frontend/src/features/technician/UnableForm.tsx`, `features/supervisor/{ReassignForm,EscalationForm}.tsx`; sửa `features/technician/{TicketDetail.tsx,contracts.ts}`, `features/supervisor/{TicketDetail.tsx,contracts.ts}`, `frontend/src/api.ts`, `styles.css` nếu cần; đề nghị thêm đúng một dòng footer trong `features/supervisor/Workspace.tsx`. Giữ session/retry/403-404-409 và INTERNAL; không giả success hoặc tự đóng ownership.
- Tạo `docs/implementation/p7-exceptions.md`; sửa runbook/file10 đúng P7-02/nhật ký/decision, evidence/backup/runtime/basetemp mới. Main READ ONLY/cold backup/current ownership/cleanup setup lỗi/shutdown riêng run/model pin offline/dev-reference; hồi quy P7-01/P6/P5/P4, Node pin build/browser và G3.

Không schema/migration/dependency/NLP/solver/candidate/config-lock/holdout changes; Git commit/push và xử lý process/index graph cần phê duyệt riêng. Chỉ P7-02 DONE/34 trên51 khi đủ bằng chứng; chưa triển khai từ đề nghị này.
