# P5-04 — revalidate và commit proposal nguyên tử

Ngày thực hiện 08/11/2026; **COMMIT-P5-04-20261108-v1**, D-17 trong [file 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). Dependency P5-03/P4-03 DONE đã đối chiếu source/evidence. Căn cứ 01 §5.3–5.4/6.4, 02 §10.3–10.7, 09 §6/8/10 và D-01/báo cáo kiến trúc §7–9. Giữ ARCH-01 IN_PROGRESS, các gate và NLP-QUAL-01/ENGINE-QUAL-01.

## Luồng commit

`DispatchService.compute()` vẫn là COMPUTED-only để hồi quy P5-03. `dispatch()` điều phối compute → commit với tối đa `dispatch_max_retries + 1` snapshot, mặc định 3, giới hạn cấu hình retries 0–3. Mỗi snapshot read-only được đóng trước CP-SAT/validator hiện tại; không solve/inference trong transaction ghi. Claim mới có compute key riêng theo attempt; receipt theo dispatch key chung nhận ra commit ở attempt trước, kể cả khi retry đã hết ở attempt cuối.

`commit.py` kiểm SHA256 trên UTF-8 của **snapshot_json/proposal_json đã lưu**, rồi parse DTO và đối chiếu run ID, snapshot/version, solver status, input hash, policy ID/version/hash/config, taxonomy và metadata. Validator độc lập kiểm proposal gốc. `input_json`/metadata.proposal là bản cấu trúc tiện tra cứu; số double qua MySQL không được dùng để dựng lại canonical text/hash. Khi lưu COMMITTED hoặc lỗi, canonical strings/hashes được giữ nguyên. Snapshot UTF-8 canonical dùng cùng `ensure_ascii=False` với engine fingerprint, kể cả evidence tiếng Việt.

Transaction mới READ COMMITTED dùng thứ tự:

1. Lock dispatch_state, xác định cả ticket đang giữ tải của technician trong batch.
2. Lock toàn bộ ticket ID tăng, technician ID tăng, assignment ID tăng; đọc hiện trạng mới dưới các khóa này. Adapter repository có ranh giới query liên miền rõ, không tự mở/commit connection.
3. Lock run và kiểm lại canonical/binding; fence job owner/lease/attempt/cancellation khi được gọi từ worker.
4. Kiểm dispatch/resource/row/input versions, policy/hash/config, analysis/effective data/validation/catalog, current gate/Critical/blocker, owner và nguồn lực hiện hành. Đọc tải từ active assignment + ticket status + remaining; không tạo tổng tải thứ hai.
5. Lấy clock **sau khi chờ khóa**, tính lại ca/leave/capacity/horizon/SLA và queue projection. Validator độc lập kiểm skill/account/role/availability, **tổng phút và slots cả batch**, kể cả khi dispatch version không đổi.
6. Insert AUTO assignments, đổi ticket sang ASSIGNED và remaining=estimate, tăng row version; append AUTO_ASSIGNED event và thông báo generic cho requester/technician; lưu run COMMITTED/receipt và tăng dispatch version. Kiểm fence lần cuối trước khi transaction kết thúc.

Một ticket/cặp không hợp lệ làm bỏ toàn bộ proposal; transaction rollback trước khi ghi run STALE/REJECTED bằng transaction riêng có fence. Lỗi bất ngờ giữa các bước ghi giữ run COMPUTED và không để assignment/ticket/event/notification/version nửa chừng. Không tự đổi technician, cắt batch hoặc kéo dài deadline. Không đổi assignment cũ, quyền hay hard constraints hiện hành.

Replay kiểm canonical và durable receipt/assignment IDs, trả kết quả đã COMMITTED mà không tính lại để giao lần nữa. Worker terminal recovery nhận ra COMMITTED sau crash trước ACK ở attempt cuối, đổi job FAILED do hết lease về DONE; không thêm assignment/event/notification. COMPUTED-only không dùng receipt để giả ACK nghiệp vụ.

## File và giới hạn

Tạo `modules/dispatch/commit.py`, `backend/tests/unit/test_dispatch_commit.py`, `backend/tests/integration/test_dispatch_commit_mysql.py`. Sửa dispatch `repository.py`, `service.py`; worker `config.py`, `main.py`, `handlers/dispatch_batch.py`. Thêm hồ sơ này, mục 0.14 runbook và đúng ô điều hành/dòng P5-04/nhật ký 11.2/D-17 trong file 10. Không move/xóa source.

Entry commit/service và cấu hình worker chỉ cho `127.0.0.1:3307/helpdesk_p5_test_<12 hex>` của run; không bật ghi DB chính. Giữ engine/validator/DTO/schema/metadata registry/migration/candidate/config-lock/dependency. SLA_SCAN/RESOURCE_RESCAN nghiệp vụ, queue/reason/review nguồn lực và tự kết thúc resource review thuộc P5-05, chưa triển khai. Ticket chưa được giao giữ hiện trạng; không nhận run COMPUTED là owner thật.

## Kiểm chứng mới chạy

[Verification](../../evidence/2026-11-07/P5-04/verification.json), [lệnh](../../evidence/2026-11-07/P5-04/commands.json), [hồi quy](../../evidence/2026-11-07/P5-04/pytest-runtime-attempt-03.xml), [bổ sung concurrency](../../evidence/2026-11-07/P5-04/pytest-runtime-attempt-04.xml), [audit DB cuối](../../evidence/2026-11-07/P5-04/final-db-audit-attempt-02.json).

- Unit đầu 25 PASS; focused lần hai **96 PASS**. Hồi quy **344 PASS / 164,99 giây**: 10 commit unit + 52 commit MySQL, 15 dispatch unit + 19 dispatch MySQL, 132 engine, 25 analysis unit + 21 analysis MySQL, 27 worker unit + 17 worker MySQL, 19 P4 và 7 health. Bổ sung **1 PASS** cho hai batch không trùng ticket cùng tranh 40 phút/1 slot; 53 commit MySQL trong bộ test cuối. Đây là 344 hồi quy + 1 ca bổ sung, không tuyên bố một lượt 345 test.
- Lock order/ID tăng, clock sau lock wait; checksum/binding hỏng; stale revision/effective/validation/policy/gate/owner/resource; ca/deadline/projection thay đổi không tăng version; tải mới khiến từng cặp vừa nhưng tổng phút/slots không vừa; unique owner; same/different run concurrency; finite retry và claim mới lấy snapshot mới.
- Sáu rollback faults sau assignment/ticket/event/notification/run/state; lease/owner/attempt/cancel fence và fence cuối transaction. Hai process crash thật exit17 sau assignment commit trước ACK, gồm attempt cuối; khôi phục DONE và không nhân đôi dữ liệu.
- CLI worker thật nhận ticket qua HTTP, warm-up model pin offline một lần, NLP thật → CP-SAT thật → AUTO COMMITTED; một assignment/event và hai thông báo đã giao. Worker exit0, PID file được xóa, RESOURCE_RESCAN/SLA_SCAN chưa có handler nghiệp vụ. CLI và crash child chỉ dùng schema run.
- **14 schema** đã dọn, gồm **4 setup faults** (sau CREATE, migration; và fixture dispatch lỗi sau migration/seed thật). DB chính chỉ audit READ ONLY: 21 bảng/p4_002, DDL/dữ liệu logic nguyên, không drift. Instance run 8204→20800 shutdown êm; 3307 rảnh; instance có sẵn 5896/7916 nguyên. Cold backup mới **200/200 file** đối chiếu hash sau shutdown; datadir vật lý thay đổi hợp lệ không được nhận là byte-equal DB chính.
- Baseline 1133 file, 9 backup; 1126 file bảo vệ/884 evidence lịch sử nguyên. Candidate13/config-lock5/model11, public fingerprint/alias và OpenAPI15 khớp. Không mở holdout, tải dependency/model, đổi baseline hoặc commit/push.

Lượt lỗi giữ nguyên evidence: CLI đầu timeout60 giây ở cold warm-up (93 PASS/1 FAIL); probe offline PASS khoảng30 giây, timeout harness nâng120, CLI/focused/full sau PASS. Checker đầu nhận nhầm string.encode băm UTF-8 là inference; bản checker mới PASS. Start guard ban đầu chặn PID lịch sử 6004/7780 trước start; helper run mới bảo vệ đúng toàn bộ inventory cold backup 5896/7916 bằng PID/creation/parent, không nới kiểm ownership/datadir. File10 đã khác checksum evidence P5-03 từ trước phiên, được ghi nhận và backup bản hiện tại; không khôi phục đè.

## Chạy và khôi phục

Trong PowerShell mới tại helpdesk trên D, dot-source `./scripts/use-project-storage.ps1`. Unit: `./.venv/Scripts/python.exe -B -m pytest backend/tests/unit/test_dispatch_commit.py -q -p no:cacheprovider --basetemp=.local/tmp/<fresh-run>`. MySQL phải đọc fixture/guard, có explicit admin/evidence env, cold backup mới và exact schema ownership; không chạy đè runner/evidence của lượt này.

Cấu hình worker mới dưới `.local/<fresh-run>/`: `analysis_enabled=true`, `dispatch_enabled=true`, `dispatch_commit_enabled=true`, `dispatch_max_retries=2`; bắt buộc db_config_file/schema_name/runtime_dir riêng. Muốn giữ COMPUTED-only đặt `dispatch_commit_enabled=false` (mặc định); `dispatch_enabled` vẫn mặc định false. Chạy `./scripts/start-worker.ps1 -ConfigFile .local/<fresh-run>/worker.json`. Không dùng DB chính hoặc coi config mẫu là quyền start runtime mới.

Backup `.local/backups/p5-04-20261107-01` giữ 5 source sửa, runbook/file10, hai runtime file chỉ đọc và cold datadir. Khi được duyệt khôi phục: dừng đúng process run, đối chiếu checksum rồi phục hồi 5 source và hai tài liệu; bỏ ba source/test mới và hồ sơ này theo đúng phạm vi. Giữ evidence/backup, không git reset/clean hoặc restore đè DB chính.

P5-04 DONE, **27/51**. G3/UI/lifecycle/P5-05 chưa nghiệm thu; ARCH-01 IN_PROGRESS và các quality blocker/gate giữ nguyên. Các fixture synthetic chức năng và reference cố ý confidence cao không chứng minh chất lượng NLP/engine vận hành.
