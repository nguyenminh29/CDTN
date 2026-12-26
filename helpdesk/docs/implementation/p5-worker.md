# P5-01 — Worker runtime

Version: WORKER-P5-01-20261107-v1. Ngày: 07/11/2026. D-13 cho phép đúng lát cắt hạ tầng.
Nguồn trạng thái: [file 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md); chuẩn worker/transaction theo research 02 mục 10, 09 mục 7–11 và D-01.

P5-01 DONE, 24/51 task lõi. ARCH-01 IN_PROGRESS; G0/G1/G2 giữ nguyên, chưa G3/G4/G5.
P5-02–05 chưa triển khai. Không coi handler giả hoặc timer opportunity là pipeline nghiệp vụ đã chạy.

## File và ranh giới

| Tạo/sửa, tính từ helpdesk/ | Trách nhiệm |
| --- | --- |
| Tạo backend/app/worker/__init__.py | Package runtime |
| Tạo backend/app/worker/config.py | Config bắt buộc, DB/schema/path guard; engine riêng, không fallback API/main DB |
| Tạo backend/app/worker/main.py | Entrypoint offline, warm-up, readiness/PID/status và loop/stop |
| Tạo backend/app/worker/runner.py | Singleton, claim → handler ngoài transaction → fenced ack/retry; heartbeat connection riêng |
| Tạo backend/app/worker/job_repository.py | SQL trên connection caller; không connect/begin/commit/rollback |
| Tạo backend/app/worker/scheduler.py | Timer opportunities trước/sau từng job, không chờ queue rỗng |
| Tạo scripts/start-worker.ps1 | Start Hidden với config rõ ràng, log/PID ownership trong runtime riêng trên D |
| Tạo backend/tests/worker/test_runtime.py và test_jobs_mysql.py | 27 unit + 17 MySQL; fake handler chỉ nằm trong test |
| Sửa pytest.ini và .env.example | Discovery tests + backend/tests; offline/config instructions không secret |

Không move/xóa source. Giữ public API/DTO/metadata/migration/candidate/lock và 42 source/runtime của các lát cắt trước.
Runtime DB source/my.ini giữ nguyên bản ARCH-01-runtime-db-01; không sửa cấu hình MySQL lần này.

## Protocol đã thực hiện

WorkerConfig bắt buộc db_config_file/schema_name/runtime_dir, schema chỉ helpdesk_p5_test_<12 hex>; từ chối helpdesk_dev, host/port/path không đúng, option lạ và timing không hữu hạn.
Config/private DB file/runtime phải thuộc helpdesk/.local trên D sau resolve; không dùng HELPDESK_DB_CONFIG_FILE làm fallback.
Startup xác minh server 8.4.13:3307/datadir workspace/DATABASE()/p4_002; lấy named lock theo schema trước khi warm-up.
Model pin e8f8c211226b894fcb81acc59f3b34ba3efd5f42 được verify 11 file, load CPU/offline và encode đúng một câu warm-up tổng hợp.
Xác minh DB và singleton lại sau warm-up rồi mới ready/claim. API health giữ scope cũ, không bị đổi thành chứng nhận pipeline.
Readiness file có scope worker_runtime_test_schema, pipeline_ready=false và danh sách business_handlers rỗng.

Claim: đọc tối đa 32 candidate ID theo available_at/id không locking; locking read PK/current status/type/time bằng FOR UPDATE SKIP LOCKED rồi tăng attempt_count.
Cách tách này tránh locking filesort khóa rộng hàng chờ trên MySQL. Mục tiêu vẫn một worker, không nghiệm thu throughput nhiều worker.
Mọi heartbeat/ack/fail kiểm RUNNING, owner so sánh binary, attempt_count và lease còn hạn theo UTC server.
Attempt là fencing token: claim cũ không được cập nhật kể cả worker identifier được dùng lại.
Lease hết hạn của type được hỗ trợ chuyển RETRY; hết max_attempts chuyển FAILED, giữ last_error an toàn; không ACK ngầm khi worker chết.
Singleton session được kiểm lại trước claim/ack; heartbeat kiểm holder trên connection riêng. Mất ownership không ghi kết quả thành công.
Handler chạy ngoài transaction claim/heartbeat/ack; repository chỉ nhận connection, transaction ngắn do runner sở hữu.
last_error chỉ lưu code whitelist, không lưu raw exception/SQL/bind/credential/nội dung ticket.
Mặc định lease120s, heartbeat30s, poll1s, max_attempts3, backoff5/15/45s. Với ba lần thực hiện tối đa, chỉ hai lần retry dùng delay5/15; slot45 vẫn nằm trong cấu hình mẫu.
MODEL_INVALID/DATA_INVALID có thể fail không retry qua JobFailure; review nghiệp vụ/analysis/dispatch chưa hiện thực trong P5-01.

Scheduler kiểm BATCH/SLA_SCAN/RESOURCE_RESCAN trước và sau job; callback lỗi được cô lập bằng counter, không log exception thô.
Business callback chưa đăng ký báo handler_implemented=false; không tạo/ACK SLA hoặc dispatch thành công giả.
Độ trễ timer vẫn phụ thuộc thời lượng một handler đang chạy; test backlog dùng clock điều khiển trên MySQL thật, không phải benchmark SLA production.

## Kiểm chứng mới

[JUnit cuối](../../evidence/2026-11-07/P5-01/pytest-runtime-attempt-03.xml): 70 PASS, 0 failure/error/skip, console22,35s: 27 unit, 17 P5 MySQL, 19 P4 và 7 health.
Gồm rollback không implicit commit, due/type filtering, hai connection SKIP LOCKED, owner/case/attempt/expiry fencing, recovery/exhaustion, heartbeat qua handler dài, backoff/last_error và permanent failure.
Có lost singleton, CLI từ chối DB chính trước readiness, backlog timer, singleton chặn worker thứ hai trước model warm-up, business job chưa có handler giữ nguyên PENDING.
Child test tự os._exit(17) sau claim commit/trước ACK; worker mới phục hồi persisted lease và attempt2. Đây là test hạ tầng với fake handler, chưa chứng minh crash sau assignment commit của P5-04.
Fault fixture sau CREATE và sau migration được kiểm MySQL thật; finally cleanup exact schema được kiểm cả setup lỗi.

[Worker thật](../../evidence/2026-11-07/P5-01/offline-worker-attempt-02.json): model384 chiều,11 file pin, một warm-up12,751s trước readiness; audit có2 kết nối loopback MySQL,0 mạng ngoài/holdout.
Ba job NLP_ANALYZE/DISPATCH_WAKEUP/SLA_SCAN không đổi, claim=ack=0; scheduler có18/13/10 opportunities nhưng0 business handler calls.
Worker launcher/root4912 và cây được ghi trong [ownership](../../evidence/2026-11-07/P5-01/worker-ownership-before-stop-attempt-02.json), tái kiểm trước stop; exit0, PID file đã gỡ, không forced stop.
Venv hiện có dùng base Python3.12.14 được pyvenv.cfg dẫn trên C; chỉ đọc runtime cũ, không tạo bản project/runtime mới trên C. Cache/temp/log/config mới ở D.
[Discovery](../../evidence/2026-11-07/P5-01/discovery.json):261 test được collect,44 worker mới;0 test thực thi/DB/model/holdout, chỉ đọc scenario phát triển khi import test_assignment.
Full217/261 chưa chạy;217 PASS trước đây vẫn là evidence lịch sử.

[Audit DB cuối](../../evidence/2026-11-07/P5-01/final-db-audit.json): main helpdesk_dev chỉ READ ONLY/consistent snapshot/ROLLBACK;21 bảng/p4_002/registry20 và không drift, count/fingerprint/DDL không đổi toàn phiên.
14 schema của mọi lượt đã DROP, gồm ba P4 và11 P5; sáu lỗi setup chủ động qua ba lượt test. Không main migrate/seed/reset/restore hoặc tiêu thụ job chính.
[Cold backup mới](../../evidence/2026-11-07/P5-01/cold-backup.json):196 file, giữ simultaneous exclusive read handles và SHA256; sáu backup file hiện có trong [baseline](../../evidence/2026-11-07/P5-01/baseline.json).
Backup riêng .local/backups/p5-01-20261107-01; backup cũ nguyên vẹn.
[Shutdown MySQL](../../evidence/2026-11-07/P5-01/shutdown.json): cây19740→17800 được tái kiểm PID/creation/tree/port/datadir rồi stop-local-db.py;3307 trống,6004/7780 giữ nguyên.
[Runtime sau](../../evidence/2026-11-07/P5-01/runtime-after.json): cold196/196 nguyên vẹn; physical files thay đổi runtime hợp lệ, không tuyên bố datadir byte-identical.

## Lượt lỗi giữ nguyên

Unit đầu27 PASS. MySQL lượt đầu67 PASS/1 FAIL do locking filesort claim giữ rộng queue; sửa đúng repository P5 theo PK rồi lượt02 đạt68 PASS.
Thêm kiểm singleton-loss, DB/schema sau warm-up và CLI main rejection; source cuối đạt70 PASS ở lượt03, không sửa test/source P4.
Offline lượt đầu vượt timeout90s (warm-up thực tế102,385s); owner harness thiếu base interpreter của venv và conhost nên cleanup guard từ chối.
Context đã drop schema đầu trong lúc worker chưa được dừng; worker không có handler/claim/ACK. Sau đối chiếu exact interpreter/tree/config/creation, cây22416/20392/21632 được dừng êm.
Giữ log timeout/owner guard; sửa harness, dùng runtime/schema mới và timeout300s, dừng worker trước DROP ở lượt cuối.
Source bổ sung kiểm lại DB/singleton sau warm-up để chặn readiness nếu DB mất trong khi nạp model.
Finalizer đầu dừng do CRLF ở các dòng mới bị git diff --check báo trailing whitespace; chỉ sửa line ending phần đã chạm, giữ nội dung/hành vi và log finalize.log.
Một cảnh báo Starlette/httpx giữ nguyên, không nâng dependency.

## Lệnh, giới hạn và khôi phục

[Lệnh thực chạy](../../evidence/2026-11-07/P5-01/commands.json), [source diff](../../evidence/2026-11-07/P5-01/source.diff), [docs diff](../../evidence/2026-11-07/P5-01/documents.diff), [verification](../../evidence/2026-11-07/P5-01/verification.json).
Lệnh nghiệm thu cuối, chạy tại helpdesk/ sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe -B evidence/2026-11-07/P5-01/offline-worker-smoke-attempt-02.py
    ./.venv/Scripts/python.exe -B evidence/2026-11-07/P5-01/run-runtime-tests-attempt-03.py
    ./.venv/Scripts/python.exe -B evidence/2026-11-07/P5-01/check-discovery.py

Runner test gọi pytest.main cho đúng hai test worker và tests/test_p4_mysql.py/tests/test_health.py, plugin quan sát SQL/bảo vệ schema; không monkeypatch production để giả PASS.
Test warm-up fake chỉ trong unit/MySQL để cô lập hạ tầng; worker entrypoint thật dùng model pin, không fake handler.
Chưa inference ticket/policy persistence/dispatch/assignment commit, SLA business handler, HTTP process/browser/frontend, full regression, DB-server crash hoặc restore rehearsal.
P5-02 cần trình riêng public analysis_hash trước khi ghi. Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02 và khóa holdout; chưa P6/commit/push.
Khôi phục chỉ dùng manifest để hoàn lại pytest.ini/.env.example/runbook/file10 và gỡ đúng file mới nếu được thực hiện rollback; giữ lịch sử/evidence/chỉnh sửa mới hơn, không git reset/clean.
DB và worker của run đã dừng; cold backup chỉ là dự phòng, không restore đè. Runtime/private config/temp chỉ ở D, manifest hash không công khai credentials.
