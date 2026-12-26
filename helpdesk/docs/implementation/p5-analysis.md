# P5-02 — durable analysis pipeline

Ngày 07/11/2026. Phạm vi đã duyệt theo D-15 trong [kế hoạch](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). Nghiệm thu P5-02 độc lập với ARCH-01; giữ D-01/D-02, schema/API và candidate đã khóa.

## Luồng thực thi

Worker chỉ nhận explicit schema test `helpdesk_p5_test_[a-f0-9]{12}`; không có fallback DB chính. `worker/main.py` warm-up LocalMiniLMEncoder một lần, khởi tạo NLPService với candidate production và reference cache dưới runtime_dir, rồi đăng ký NLP_ANALYZE. Mỗi job dùng cùng encoder/reference embeddings; view policy riêng không đổi shared service hay nạp model lại.

Snapshot đọc trong transaction ngắn gồm ticket và policy immutable gắn với ticket/job. Fingerprint giữ nguyên năm đường dẫn và thuật toán public analysis_hash. Policy đã retired vẫn là bản lịch sử của ticket; không tự thay bằng policy active hiện tại hoặc reset deadline. Inference/rule/policy chạy ngoài transaction ghi, dùng contract NLP/P2 nguyên trạng. Không đổi ngưỡng, rule/reference, model hoặc file candidate để đạt READY.

Commit mới lock dispatch_state → ticket → job claim; kiểm owner/attempt/status/lease, input/row revision, binding và nội dung/hash policy, fingerprint, effective fields và validation. Kết quả cũ không ghi đè correction, owner, remaining hoặc hạn gốc. Analysis immutable có unique ticket/revision/config; effective data, ANALYZED, review và notification dùng cùng connection/transaction. Repository không tự connect/commit. Event worker có actor null/source WORKER/correlation nlp-job:<id>; caller API cũ vẫn default source API.

Gate dùng NLP/policy thật và blocker đang mở. P1/Critical hoặc bất kỳ blocker chưa xử lý đều chặn auto. READY ở đây là đủ thông tin để điều phối, chưa phải assignment. Job stale revision được coi superseded; xung đột snapshot được retry hữu hạn. Dữ liệu manual/owner có sẵn được giữ khi lưu raw analysis.

Lỗi inference retry hữu hạn bằng mã lỗi allowlist, không lưu exception/secret. Sau FAILED, callback phục hồi bền vững mở NLP_ERROR review/notification đúng một lần; nếu crash trước callback commit, lượt sau thử lại. Nếu analysis đã commit trước crash/ACK, replay dùng immutable record; cả trường hợp hết attempt cũng hoàn tất job từ kết quả đã có, không thêm event/review/notification. Không ACK thành công DISPATCH_WAKEUP/SLA_SCAN khi chưa có handler; timer vẫn được xét giữa job.

## File nguồn/test

Tạo:

- backend/app/modules/analysis/{contracts,pipeline,service,repository}.py
- backend/app/modules/tickets/analysis.py
- backend/app/modules/reviews/{__init__,service,repository}.py
- backend/app/worker/handlers/{__init__,analyze_ticket}.py
- backend/tests/unit/test_analysis_service.py
- backend/tests/integration/test_analysis_mysql.py

Sửa:

- backend/app/modules/tickets/repository.py — SQL snapshot/apply và optional event source.
- backend/app/modules/tickets/audit.py — keyword source mặc định API, giữ caller.
- backend/app/worker/main.py — composition một model; retry atomic status publish khi Windows reader giữ file; cleanup engine/PID trong finally.
- backend/app/worker/runner.py — callback recovery terminal, giữ heartbeat/fence/timer.
- backend/app/worker/job_repository.py — claim dedupe metadata, locking guard, terminal recovery và ACK kết quả đã commit.

Không move/xóa source. Không sửa worker/config.py, start-worker.ps1, .env.example, pytest.ini, frozen NLP/engine/config-lock/DTO/schema/migration.

## Kiểm chứng mới chạy

[Evidence P5-02](../../evidence/2026-11-07/P5-02/verification.json) và [lệnh thực chạy](../../evidence/2026-11-07/P5-02/commands.json). Evidence ARCH/P5-01 trước đây là lịch sử, được kiểm checksum lại, không thay kết quả mới.

- Focused unit ban đầu: 51 PASS. Bộ cuối: **116 PASS / 91,55 giây**, gồm 25 analysis unit, 21 analysis MySQL, 27 worker unit, 17 worker MySQL, 19 P4 MySQL và 7 health/CORS. Một deprecation warning TestClient hiện hữu; không nâng dependency.
- Inference thật offline: development reference chức năng cho READY, text chưa rõ cho review, Critical và blocker; rollback toàn bộ analysis/event/review/notification khi ghi lỗi; guard revision/correction/validation/effective hash/policy/owner/lease/attempt.
- Ba process crash thật exit 17 sau analysis commit trước ACK: READY; REVIEW_REQUIRED; REVIEW_REQUIRED ở attempt cuối. Review case giữ đúng 1 analysis, 2 event, 4 review, 5 notification sau replay/restart.
- CLI thật: ba job (READY/Critical/low-information), 3 claims/3 ACK, 0 failure, model warm-up 1 lần, 11 files/384 chiều; startup 14,75 giây. DISPATCH_WAKEUP/SLA_SCAN nguyên trạng, pipeline_ready false.
- Candidate 13/13, config-lock 5/5, model 11/11; analysis fingerprint/alias và OpenAPI 15 paths khớp baseline; 831 file bảo vệ giữ checksum.
- Hai MySQL cycle có cold backup độc lập (197 và 198 file, toàn bộ checksum PASS), ownership PID/tree/port/datadir trước start/stop. Toàn bộ **17 schema test** đã xóa, kể cả 6 setup failures có chủ đích; DB chính 21 bảng/revision p4_002/DDL và dữ liệu logic không đổi. Không migrate/seed/consume job DB chính.
- Không còn worker/crash child/MySQL của run; 3307 rảnh, PID 6004/7780 không đổi. Network audit không có nonlocal/holdout attempt.

Lỗi giữ nguyên log: smoke đầu WinError 5 khi replace status.json trong lúc reader mở; sửa trong main.py đã duyệt, test reader và smoke mới PASS. Guard shutdown cycle02 ban đầu từ chối vì helper suy root thiếu một parent; chỉ sửa helper evidence, tái xác minh rồi shutdown PASS. Không có lệnh shutdown sai instance.

## Chạy lại trong phạm vi được duyệt

Trong PowerShell mới tại helpdesk:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
./.venv/Scripts/python.exe -m pytest backend/tests/unit/test_analysis_service.py backend/tests/worker/test_runtime.py -q -p no:cacheprovider --basetemp=.local/tmp/<fresh-unit-run>
```

Integration cần explicit HELPDESK_P5_TEST_ADMIN_FILE, HELPDESK_P5_EVIDENCE_DIR và fresh basetemp trên D. Fixture tạo/migrate/seed riêng schema thuộc run rồi finally drop. Đọc fixture/guard và có quyền runtime trước khi chạy. Không chạy lại nguyên trạng evidence runner cũ vì tên artifact đã tồn tại; sao chép/điều chỉnh sang run-id mới, audit main read-only và finally cleanup.

CLI dùng `./scripts/start-worker.ps1 -ConfigFile .local/<run>/worker.json`. Config chứa database và schema test trùng nhau; model pin offline, runtime_dir mới trên D. Dừng bằng stop file đúng config chỉ sau chứng minh PID/creation/tree/executable. MySQL start cần cold backup mới và chứng minh datadir rảnh; stop-local-db.py chỉ sau đối chiếu ownership/3307/datadir. Xem [runbook](../runbook.md).

## Giới hạn và khôi phục

Đây là nghiệm thu chức năng P5-02 trên schema test. Reference READY không phải ước lượng khái quát hóa; giữ NLP-QUAL-01/ENGINE-QUAL-01 và khóa holdout. Lỗi dữ liệu/concurrent writes/exception được chèn có chủ đích chỉ kiểm nhánh lỗi, không thay output model. Timer chưa có dispatch/SLA implementation; chưa solve/assignment commit/UI/G3, chưa P5-03+/P6. P5-02 DONE/25 trên 51 task lõi; ARCH-01 IN_PROGRESS, các gate giữ nguyên.

Backup tại .local/backups/p5-02-20261107-01 có manifest SHA256 và hai cold datadir backup. Khi được duyệt rollback: dừng đúng process run, phục hồi 5 source sửa và runbook/file10 từ backup đã kiểm; chỉ bỏ 12 source/test mới và p5-analysis.md của lát cắt sau đối chiếu manifest. Không git reset/clean, không phục hồi đè DB chính, không xóa evidence/backup lịch sử.
