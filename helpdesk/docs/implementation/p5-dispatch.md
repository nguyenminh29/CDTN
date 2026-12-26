# P5-03 — dispatch snapshot và run COMPUTED

Ngày 07/11/2026. Phạm vi D-16 trong [kế hoạch](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md), dựa trên 01 §5.3–5.4, 02 §10, 04 §9 và 09 §6/8/10. Giữ D-01/D-02, ARCH-01 IN_PROGRESS và các quality blocker.

## Luồng và giới hạn ghi

Worker có opt-in dispatch_enabled, batch tối đa 20. analysis_enabled mặc định true giữ P5-02; cấu hình dispatch-only có thể đặt false để không nạp model. DISPATCH_WAKEUP và timer BATCH dùng cùng public DispatchService. Timer vẫn chạy giữa các job; wakeup là tín hiệu, chưa có assignment commit trong lát cắt này. SLA_SCAN/RESOURCE_RESCAN chưa có handler nghiệp vụ.

DispatchService mở transaction READ ONLY, REPEATABLE READ, WITH CONSISTENT SNAPSHOT; lấy dispatch version trước các dữ liệu liên quan. Snapshot gồm OPEN/READY hoặc QUEUED chưa active owner, current revision/effective fields/validation, policy immutable gắn ticket, nguồn lực/role/skills/availability/resource version và assignment cũ. Workload lấy ASSIGNED/IN_PROGRESS/WAITING_REQUESTER; RESOLVED vẫn có owner nhưng không giữ tải.

Gate kiểm lại current analysis/revision/config fingerprint/candidate score-margin hoặc manual marker đúng revision/effective hash, mandatory skill/catalog, P1/Critical và open blocker. Review nguồn lực không blocker không loại ticket đủ thông tin. Không dùng nhãn READY đơn độc thay chứng cứ gate. Thứ tự priority → due_at → created_at → id; áp batch limit sau gate. Một batch dùng một policy; policy retired của ticket giữ nguyên, nhóm khác được ghi trong excluded để xét lượt sau.

Đóng transaction snapshot trước engine. engine_adapter.py bind policy/hash đã chọn vào AssignmentEngine hiện tại, gọi validator độc lập; không sao chép solver, đổi objective/hard constraints/SLA hoặc chuyển folder assignment. Snapshot rỗng trả NO_WORK; actual UNKNOWN không đọc nghiệm, proposal không có assignment/objective.

Transaction ghi chỉ insert assignment_runs với run_status COMPUTED. Không insert assignment, đổi ticket/owner/reservation/state, tạo review/event/notification hay báo “đã giao”. Solver status và run status tách biệt. Key job/window sinh run ID ổn định; replay trả run cũ. Claim fence được kiểm trước insert khi gọi từ leased job; run COMPUTED chưa được revalidate để giao việc — thuộc P5-04.

## Metadata và canonical bytes

Run lưu input_json, input_hash, policy ID/version/hash/config, taxonomy, candidate hash, analysis IDs, resource inputs, engine source/requirements lock hashes, OR-Tools version, diagnostics, proposal và outcome. Proposal run ID được ánh xạ về ID record; engine_run_id giữ correlation gốc.

MySQL binary JSON có thể đổi chữ số cuối khi xuất measured double (đã tái hiện solve_ms 1.9992000015918165 → 1.9992000015918163). Metadata bổ sung snapshot_json/proposal_json là canonical JSON text, giữ chính xác bytes để tái lập:

- input_hash = SHA256(snapshot_json UTF-8), khớp fingerprint hiện tại của engine.
- proposal_hash = SHA256(proposal_json UTF-8), khớp canonical hash của proposal gốc.
- input_json/proposal dạng object là bản cấu trúc thuận tiện. Bước commit sau phải kiểm checksum và parse canonical text để giữ đúng giá trị ban đầu.

Không làm tròn output solver hoặc sửa hash của candidate/config-lock. Hai mươi proposal thật kiểm roundtrip canonical bytes; diagnostics giữ raw outcome, không nhận COMPUTED là assignment đã lưu.

## File trong lát cắt

Tạo 9 source/test:

- backend/app/modules/dispatch/__init__.py
- backend/app/modules/dispatch/contracts.py
- backend/app/modules/dispatch/repository.py
- backend/app/modules/dispatch/snapshot_builder.py
- backend/app/modules/dispatch/engine_adapter.py
- backend/app/modules/dispatch/service.py
- backend/app/worker/handlers/dispatch_batch.py
- backend/tests/unit/test_dispatch_snapshot.py
- backend/tests/integration/test_dispatch_mysql.py

Sửa backend/app/worker/main.py và config.py để wiring/flags/batch limit/report. snapshot.py và engine.py không được tạo ở modules/dispatch, theo tên thay thế người dùng duyệt. Không move/xóa source; API/DTO/schema/migration/NLP/assignment engine/config-lock/candidate giữ nguyên. Một metadata registry.

## Kiểm chứng mới chạy

[Verification](../../evidence/2026-11-07/P5-03/verification.json), [lệnh thực chạy](../../evidence/2026-11-07/P5-03/commands.json), [JUnit cuối](../../evidence/2026-11-07/P5-03/pytest-runtime-attempt-10.xml).

- **282 PASS / 89,57 giây**: 15 dispatch unit, 19 dispatch MySQL, 132 engine, 25 analysis unit, 21 analysis MySQL, 27 worker unit, 17 worker MySQL, 19 P4 MySQL, 7 health/CORS. Có warning TestClient hiện hữu; không nâng dependency.
- MySQL: order/limit, current gate/blocker/validation/owner/policy, consistent view khi writer đổi state/ticket/resource giữa các SELECT, workload/old assignments/pending reopen, transaction boundary, COMPUTED-only, replay, lost claim rollback, metadata/hash. CP-SAT thật và validator độc lập; NO_WORK và UNKNOWN thật.
- CLI cuối: dispatch-only, model imports/warm-up **0**, startup khoảng 1 giây; 1 claim/ACK, 0 failure, 18 run COMPUTED ở lượt quan sát. BATCH handler thực chạy; NLP_ANALYZE/SLA_SCAN không bị tiêu thụ. Ticket/owner/reservation/requirements/review/state/event/notification giữ nguyên. PID/tree/config/creation kiểm trước stop file, exit0/PID removed/schema cleanup.
- Baseline 971 file, 6 backup; 967 file bảo vệ/755 evidence lịch sử nguyên hash. Candidate13/config-lock5/model11/public fingerprint/OpenAPI15 khớp; APP_ROOT vẫn trên D. Warm-up/status publisher cũ giữ AST.
- Cold backup mới 199 file, checksum đủ trước start và sau shutdown. Instance run 22060→23488 trên 3307 được xác minh version/datadir/schema, graceful shutdown. Toàn bộ **18 schema** đã xóa, kể cả 4 setup fault có chủ đích; DB chính 21 bảng/p4_002/DDL/dữ liệu logic không đổi. 3307 rảnh, PID6004/7780 nguyên, không còn run worker/crash child.
- P5-02 hồi quy nạp pin offline; harness chỉ redirect reference cache sang .local/p5-03-20261107-01/test-references. Không thay output/threshold/guard; CLI dispatch không nạp NLP. Không tải dependency/model hoặc mở holdout.

Lượt lỗi giữ log: attempt05 phát hiện adapter truyền skill_id ngoài contract SkillAssessment; sửa adapter, giữ DTO. Attempt06/08 phát hiện numeric JSON hash; canonical text sửa trong service, không đổi baseline. Attempt07 là lần focused trung gian PASS; attempt09 PASS33, attempt10 PASS282. Không ghi đè artifacts lỗi.

## Chạy và khôi phục

Trong PowerShell mới tại helpdesk trên D:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
./.venv/Scripts/python.exe -m pytest backend/tests/unit/test_dispatch_snapshot.py -q -p no:cacheprovider --basetemp=.local/tmp/<fresh-unit-run>
./scripts/start-worker.ps1 -ConfigFile .local/<fresh-run>/worker.json
```

Cấu hình dispatch-only: analysis_enabled=false, dispatch_enabled=true, max_batch_size=20; bắt buộc db_config_file/schema_name trùng exact test schema và runtime_dir mới dưới .local trên D. Mặc định dispatch_enabled=false giữ compatibility. Xem [runbook](../runbook.md).

Integration cần explicit test admin/evidence env, fixture đọc trước, fresh basetemp/run-id và quyền runtime. Cold backup/start chỉ khi chứng minh datadir rảnh; không initialize/reset DB. Main chỉ audit đọc, migration/seed chỉ schema run; finally cleanup exact names. Stop MySQL chỉ sau đối chiếu PID/tree/port/datadir; worker chỉ stop file đúng config/process run. Không chạy đè runner evidence cũ.

Backup .local/backups/p5-03-20261107-01 có checksum hai source sửa, runbook/file10 và hai runtime files chỉ đọc, cùng cold datadir. Rollback khi được duyệt: dừng đúng run, phục hồi hai source/runbook/file10 từ backup; đối chiếu rồi bỏ 9 source/test mới và p5-dispatch.md của lát cắt. Giữ evidence/backup, không git reset/clean hoặc restore đè DB chính.

P5-03 DONE/26 trên51 task lõi. Chưa P5-04 atomic assignment commit, P5-05 retry/queue nghiệp vụ, P6/UI/G3. Giữ ARCH-01 IN_PROGRESS, NLP-QUAL-01/ENGINE-QUAL-01 và protocol holdout; test chức năng không thay nghiệm thu chất lượng vận hành.
