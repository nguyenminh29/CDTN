> **Demo chính hiện tại — đường dẫn cập nhật 23/12/2026:** dùng `D:\CDTN\official project\helpdesk\scripts\MO-DEMO-5173.cmd`.
> API8000, MySQL3307, worker live. Xem [kịch bản và kết quả kiểm tra trước bảo vệ](defense-demo-check.md).
> Các mốc/run/launcher lịch sử bên dưới được giữ để đối chiếu, không thay hướng dẫn main hiện tại.

## Đường dẫn và lệnh hiện hành — 23/12/2026

Chỉ clone repository vào workspace vật lý `D:\CDTN\official project`; ứng dụng là `D:\CDTN\official project\helpdesk`. Mọi lệnh hiện hành dùng đường dẫn này; người clone không cần tạo hoặc dùng junction/đường dẫn tương thích. **Máy clone mới phải hoàn tất [hướng dẫn cài mới](clone-setup.md) trước khi chạy launcher bên dưới.** Mirror `D:\CodexData` chỉ đọc để đối chiếu trên máy phát triển, không phải nơi clone/chạy ứng dụng. Không chạy lại runner hoặc lệnh theo đường dẫn trong các mốc lịch sử để ghi đè evidence.

Trong mỗi PowerShell mới:

```powershell
Set-Location -LiteralPath 'D:\CDTN\official project\helpdesk'
. ./scripts/use-project-storage.ps1 | Out-Null
./scripts/demo-control.ps1 -Action check -Port 5173
```

Mở bản chính bằng `./scripts/MO-DEMO-5173.cmd`, hoặc chạy `./scripts/demo-control.ps1 -Action start -Port 5173`. Giao diện ở `http://127.0.0.1:5173`, API ở cổng 8000 và MySQL ở cổng 3307. Dừng phiên do launcher quản lý bằng `./scripts/TAT-DEMO-5173.cmd`; xem [hướng dẫn nhấp đúp](../scripts/DEMO-NHAP-DUP.md). Các nút bản thử được giữ riêng trên máy phát triển, không thuộc repo bàn giao hoặc quy trình clone mới. Controller dùng chung không thay đổi.

Launcher lấy root từ vị trí script. MySQL đọc `.local/my.ini`; API đọc cấu hình DB `.local/showcase/db.json`; worker đọc `.local/main-intake-worker.json`; model ở `models/minilm/` và toolchain ở `.runtime/`, đều dưới thư mục ứng dụng. Storage helper đặt cache/temp ở `.local/` của tiến trình.

Riêng `.venv/` đã có trên máy phát triển vẫn dùng Python 3.12.14 gốc tại `C:\Users\AD\.cache\codex-runtimes\codex-primary-runtime\dependencies\python`. Giữ phụ thuộc đó; không sửa tay `pyvenv.cfg` hoặc coi việc đổi workspace là đã chuyển Python. Máy clone mới dùng Python portable trên D theo hướng dẫn cài mới, không cần Codex hoặc đường dẫn Python của máy phát triển. Dùng Python của venv và Node/npm portable đã pin, giữ dependency lock.

---

**Hồ sơ lịch sử — không phải hướng dẫn cho người clone:** phần theo các mốc triển khai bên dưới giữ nguyên đường dẫn, lệnh và kết quả tại thời điểm ghi nhận. Không tạo đường dẫn cũ hoặc chạy các lệnh này chỉ để cài dự án. Cài mới dùng [clone-setup.md](clone-setup.md), vận hành dùng phần hiện hành phía trên; rerun thực nghiệm cần phạm vi, guard và artifact mới được duyệt riêng.

# Chạy local — Backend P4 và UI khung

## NLP-v2 cô lập — D-44,26/11/2026

**Run NLP-V2-20261126-01 đã hoàn tất nhánh eligible0/24:** giữ v1 và dừng trước test mới. Focused31PASS/regression59PASS/replay-oracle25configPASS; số đo và giới hạn trong phụ lục. Không chạy các bước test hoặc tái dùng output/run-id này. Code/config/data đã freeze; version/rerun mới cần phạm vi/run-id mới được duyệt, không sửa hash guard.

[Hồ sơ](implementation/nlp-improvement-v2.md), [CLI/protocol](../experiments/nlp-improvement-v2/README.md), [phụ lục](report/appendix-nlp-v2.md). App/worker tiếp tục dùng candidate v1; experiment không được app import. Chạy từ `D:\test\official project\helpdesk` bằng wrapper mới `evidence/2026-11-26/NLP-V2-20261126-01/invoke.ps1`, tên phase rõ ràng; wrapper dot-source storage và remap tmp/cache/pytest sang `.local/nlp-v2-20261126-01` trênD, model pin offline.

Hai bundle dev-only≤16reference/category/80tổng; cùng validation60/30,12điểm/bundle/tối đa24cấu hình, v1 cố định. Leakage exact/near/semantic/manual phải PASS trước data lock; focused và ba regression được chỉ định trước validation freeze. `freeze.py validation` khóa source/config/protocol/environment; `run_validation.py` và `select_candidate.py` không đọc test/authoring. Không ứng viên đạt thì giữ v1, không mở test/không thêm cấu hình.

Nếu có đúng một v2 đạt: `freeze.py test`; `predict_test.py predict --method v1` và v2 chạy thành hai process mới; `predict_test.py seal` xác minh100ID/method và hai writers đã exit. Chỉ `replay.py` sau seal được đọc nhãn mới để tính metrics/oracle/so sánh tốt-bằng-kém. Không chỉnh code/config/candidate theo test. Khóa là thủ tục, cùng assistant tạo/gán nhãn, không có custodian độc lập; không gọi160paraphrases là160sự cố độc lập. Metric count/denominator/support/null, normal/safety, category, information-pass/auto_ready/selective/unsafe/composite phải tách rõ.

Outputs/evidence exclusive-create đúng scope và run mới. Draft thay trước freeze phải giữ old bytes/hash/lý do trong ledger authoring được chặn khỏi validation/inference; ledger metadata tiến trình riêng không chứa nhãn. Hai wrapper showcase lệch frozen được ghi old/current/diff ở preflight, không chạy hoặc sửa chúng. Không gọi runner P9/harness lịch sử vào output cũ, không DB/API/worker/Git/CodeGraph hoặc cập nhật archive/slide trong đợt này.

**Hiện tại:** BACKEND-P4-20261106-v1, 06/11/2026 (Asia/Barnaul). Xem mục 6 cho migration/auth/API P4. **Các mục 1–5 dưới đây giữ hướng dẫn và evidence khung P0-03 (05/11).** Dùng môi trường và lock đã kiểm ở [P0-02](implementation/environment.md). Đây là hướng dẫn chạy khung API/UI, chưa phải bàn giao/cài mới hệ thống P10.

## 0. Workspace và compatibility — ARCH-01-platform-http-01, 07/11/2026

Workspace hiện tại là D:\test\official project; chạy lệnh từ D:\test\official project\helpdesk.
Các đường dẫn D:\CodexData trong phần nghiệm thu P0/P4 bên dưới là lịch sử của mirror, không phải vị trí chạy cho phiên hiện tại.
API vẫn dùng scripts/start-api.ps1 và factory app.main:create_app; app-dir vẫn là backend.

| Import cũ được giữ | Implementation hiện tại |
| --- | --- |
| app.core.config.APP_ROOT / Settings | app.platform.config |
| app.core.database.Database / DatabaseConfig | app.platform.database |
| app.core.auth.DomainError | app.shared.errors.DomainError |
| app.services.seed.canonical_hash | app.shared.hashing.canonical_hash |

Alias cũ/mới là cùng object. APP_ROOT từ platform/config.py vẫn dùng parents[3] và trỏ helpdesk/; .env, DB config tương đối, configs, model cache và reference cache không chuyển vị trí.
Correlation middleware và bốn error handler ở app/api/{middleware,errors}.py; endpoint/wire format giữ nguyên.

Cấu hình .local/my.ini hiện vẫn dẫn basedir/datadir/log/PID về mirror. Chưa sửa cấu hình, khởi động DB, chạy migration/seed hoặc fixture MySQL trong các lát cắt ARCH này.
Chỉ thực hiện phần runtime DB sau phạm vi duyệt riêng và xác minh đúng instance/datadir; không chạy các lệnh DB trong phần lịch sử dưới đây để kiểm ARCH.

Kiểm không dùng MySQL phải chỉ định tests/test_health.py; pytest không chỉ định test sẽ thu cả fixture MySQL P4.
Dùng run-id, log và basetemp mới dưới D:, sau dot-source scripts/use-project-storage.ps1; không chạy lại script verify/finalize lịch sử để ghi đè evidence.
Kết quả mới: 16 kiểm tra adapter/import/path/contract và 7 health PASS; chưa tái nghiệm thu DB hoặc toàn pipeline.
[Hồ sơ ARCH-01](implementation/arch-01.md), [verification platform/HTTP](../evidence/2026-11-07/ARCH-01-platform-http-01/verification.json).

### 0.1. Policy module — ARCH-01-policies-01, 07/11/2026

Các endpoint /api/v1/policies và /api/v1/policies/{pid}/activate giữ nguyên URL, DTO, permission và response.
Implementation ở app.modules.policies.router/service/repository; api/resources.py delegate phần policy.
Bốn tên app.services.resources.active_policy/validate_policy/create_policy/activate_policy vẫn re-export cùng hàm public trong app.modules.policies.service.
Ticket và workload đọc cùng public active_policy; alias shared hash/error vẫn giữ nguyên.

Repository nhận connection từ command/reader, không tự connect/commit/rollback; event và wakeup vẫn ở cùng command transaction.
Serializer được truyền từ API composition; service/repository không import FastAPI.
Chưa đổi metadata/schema/migration, policy/candidate, lock order hoặc idempotency protocol.

Kiểm mới: 12 nhóm PASS, gồm 14 ca policy/28 statement-binds bằng MySQL dialect và 23 ca routing/permission ASGI; OpenAPI 15 paths khớp; 7 health PASS.
Recorder, principal giả lập và command callback adapter phục vụ kiểm không DB, chưa thay kiểm persistence/transaction thật.
Giữ log helper FAIL lần đầu và lượt sửa PASS; evidence cũ không ghi đè.
[Hồ sơ](implementation/arch-01.md), [verification policies](../evidence/2026-11-07/ARCH-01-policies-01/verification.json).
Runtime DB vẫn cần phạm vi duyệt riêng; không dùng lệnh DB trong phần lịch sử để nghiệm thu lát cắt này.

### 0.2. Resource read module — ARCH-01-resources-read-01, 07/11/2026

GET /api/v1/technicians/workload giữ nguyên contract và quyền Own/Dept.
Implementation đọc ở app.modules.resources.queries/repository/availability.
app.services.resources.workload/utc/RESERVED giữ alias cùng object; các hàm mutation/serializer chưa chuyển.
Query dùng public active_policy; repository nhận connection, chỉ SELECT; ca/nghỉ/horizon giữ phép tính cũ.

Kiểm mới: 12 nhóm PASS, 32 ca/188 statement-bind bằng MySQL dialect, 31 fixture thời gian/phép tính, 9 ca ASGI quyền workload; OpenAPI 15 paths khớp, 7 health/CORS PASS.
Đây là kiểm recorder/principal giả lập không DB; chưa thay nghiệm thu persistence/transaction/auth thật.
Lượt đầu helper FAIL do giả định correlation ID đầu vào; giữ log và helper, sửa kiểm theo UUID middleware hiện hành rồi chạy lại PASS.
Không sửa cấu hình/start DB, nạp model, chạy worker hoặc thu fixture MySQL.
[Hồ sơ](implementation/arch-01.md), [verification resources-read](../evidence/2026-11-07/ARCH-01-resources-read-01/verification.json).
Lệnh và backup/run-id riêng ghi trong hồ sơ; runtime DB vẫn phải được duyệt riêng.

### 0.3. Transaction compatibility — ARCH-01-transactions-01, 07/11/2026

app.platform.transactions là implementation của lock_resources/expected/execute.
app.services.commands giữ re-export cùng object, caller hiện tại không đổi.
event/notify vẫn ở service cũ; giao diện nghiệp vụ của hai hàm này là phần ARCH-01 tiếp tục theo dõi riêng.
Lock order, current authorization trước replay, key scope/hash/retention, response freeze và engine.begin giữ nguyên.

Kiểm mới: 11 nhóm transaction PASS, gồm 22 ca command + 4 ca lock/165 statement-bind và 4 ca version.
Hồi quy workload: 8 nhóm PASS, 32 ca/188 statement-bind, 31 fixture thời gian và 9 ca ASGI; OpenAPI 15 paths khớp; 7 health/CORS PASS.
SQL recorder và fake engine.begin chỉ chứng minh thứ tự và kết quả giả lập; chưa nghiệm thu persistence/concurrency/commit trên MySQL.
Không sửa/start DB, thu fixture MySQL, nạp model hoặc chạy worker. Runtime DB vẫn cần phạm vi duyệt riêng.
[Hồ sơ](implementation/arch-01.md), [verification transactions](../evidence/2026-11-07/ARCH-01-transactions-01/verification.json).
Dùng run-id/temp mới nếu chạy lại; không ghi đè evidence cũ.

### 0.4. Audit/notification compatibility — ARCH-01-audit-notification-01, 07/11/2026

app.modules.tickets.audit.event và app.modules.notifications.service.notify là public interface hiện có.
app.services.commands giữ alias cùng object; caller không đổi.
Repository dùng connection và transaction của command; không tự connect/commit.
Actor/correlation/before-after, recipient/message/dedupe và default schema giữ nguyên.

Kiểm mới: 14 nhóm chính PASS, 39 ca/178 statement-bind trước-sau; hai ca lỗi INSERT trong command/25 statement-bind PASS.
Hồi quy workload: 8 nhóm PASS, 32 ca/188 SQL, 31 fixture thời gian, 9 ASGI; OpenAPI 15 paths khớp; 7 health/CORS PASS.
Recorder/fake transaction chưa thay kiểm MySQL persistence, unique/FK, locking, rollback hoặc commit recovery thật.
Chưa sửa/start DB, thu fixture MySQL, nạp model hoặc chạy worker; runtime DB vẫn cần duyệt riêng.
[Hồ sơ](implementation/arch-01.md), [verification audit/notification](../evidence/2026-11-07/ARCH-01-audit-notification-01/verification.json).
Lệnh và backup/run-id mới ghi trong hồ sơ; giữ nguyên các mục nghiệm thu lịch sử.

### 0.5. Ticket listing compatibility — ARCH-01-tickets-list-01, 07/11/2026

GET /api/v1/tickets delegate app.modules.tickets.queries.list_tickets; serializer ở adapter cũ.
app.services.tickets.public_ticket re-export cùng public_ticket trong query.
Filter/order/pagination và Own/Assigned/Dept giữ nguyên, scope/dispatch.review vẫn dùng core.auth hiện có.
Repository thêm SELECT và giữ nguyên INSERT audit; các route/thân hàm ticket còn lại giữ nguyên AST.

Kiểm mới: 12 nhóm listing PASS, 91 ca/134 statement-bind và 53 ca ASGI; OpenAPI 15 paths khớp.
Projection giữ 20 public fields, loại marker INTERNAL; recorder cấp rows từ kỳ vọng độc lập, principal ASGI giả lập.
Audit/command regression 14 nhóm PASS, workload tám nhóm PASS; 7 health/CORS PASS.
Chưa nghiệm thu query/authorization/visibility/INTERNAL trên MySQL thật hoặc persistence/transaction thật.
Chưa sửa/start DB, thu fixture MySQL, nạp model hoặc chạy worker; runtime DB vẫn cần duyệt riêng.
[Hồ sơ](implementation/arch-01.md), [verification tickets-list](../evidence/2026-11-07/ARCH-01-tickets-list-01/verification.json).
Dùng run-id/temp mới cho rerun, không ghi đè evidence cũ.

### 0.6. Ticket access compatibility — ARCH-01-tickets-access-01, 07/11/2026

app.modules.tickets.access chứa scope/get_ticket/is_staff; core.auth giữ alias cùng object, caller không đổi.
Access dùng principal Protocol, không import core.auth ở runtime; sáu thứ tự import trong process mới PASS.
Own/Assigned/Dept, quyền hợp khi kiêm role, active assignment, 404/staff/INTERNAL và lock=True/FOR UPDATE giữ nguyên.
Authentication/RBAC còn lại và audit/listing giữ AST; không cấp quyền ticket mặc định cho Manager/Admin.

Kiểm mới: 12 nhóm access PASS, 231 ca/189 cặp SQL-bind, 66 INTERNAL guard/76 SQL, 105 ASGI detail/comments/events.
Listing regression 11 nhóm PASS, audit/command 14 nhóm PASS, workload tám nhóm PASS; OpenAPI 15 paths khớp; 7 health/CORS PASS.
SQL dùng recorder cấp rows theo fixture độc lập, principal ASGI giả lập; chưa nghiệm thu visibility/locking hoặc transaction trên MySQL thật.
Chưa sửa/start DB, thu fixture MySQL, nạp model hoặc chạy worker; runtime DB vẫn cần phạm vi riêng.
[Hồ sơ](implementation/arch-01.md), [verification tickets-access](../evidence/2026-11-07/ARCH-01-tickets-access-01/verification.json).
Dùng run-id/temp mới nếu chạy lại, không ghi đè evidence lịch sử.

### 0.7. Identity authorization compatibility — ARCH-01-identity-authorization-01, 07/11/2026

app.modules.identity.authorization chứa Principal/PERMISSIONS/principal/require.
core.auth giữ re-export cùng object; caller không đổi, authentication/JWT/password/login và ticket-access aliases giữ nguyên.
Current account/role qua repository dùng connection của caller; không thêm connection/transaction hoặc permission cho Manager/Admin.
Tám import orders process mới PASS, identity/access-first không nạp core.auth.

Kiểm mới: 12 nhóm identity PASS, 37 principal/72 SQL-bind, 320 require, hai luồng đọc lại account-role/7 SQL.
Hồi quy access/INTERNAL 11 nhóm, listing 11 nhóm, audit/command 14 nhóm, workload tám nhóm PASS; OpenAPI 15 paths khớp; 7 health/CORS PASS.
Recorder/principal/fake transaction chưa thay nghiệm thu MySQL thật.
my.ini vẫn dẫn mirror; chỉ khảo sát script/process/path, chưa sửa/start DB hoặc thu MySQL fixture.
[Hồ sơ](implementation/arch-01.md), [verification identity](../evidence/2026-11-07/ARCH-01-identity-authorization-01/verification.json).
Runtime DB và phần chuẩn bị P5 tiếp theo phải được duyệt riêng; không chạy các lệnh DB lịch sử để nghiệm thu lát cắt này.

### 0.9. Runtime workspace — ARCH-01-runtime-db-01, 07/11/2026

Phần hướng dẫn mirror ở mục 1–6 là lịch sử. Cập nhật D-12: .local/my.ini nay trỏ đúng basedir/datadir/log/PID của D:\test\official project\helpdesk, giữ 127.0.0.1:3307 và utf8mb4_0900_ai_ci.
Start helper chặn init-file/includes/option ngoài baseline và path ngoài workspace hoặc reparse point; yêu cầu datadir đã có và có thể giữ handle đọc độc quyền.
Không chạy prepare/initialize/reset hoặc migrate/seed DB chính trong lượt ARCH này.
Trước start phải xác minh ownership/port/datadir, backup hai runtime file và cold backup có hash khi datadir không được dùng; không dừng process không rõ nguồn.
PID 6004/7780 MySQL80 được giữ nguyên. Khi dừng, tái đối chiếu cây PID/creation time/executable/defaults-file, listener 3307 và SQL datadir rồi mới dùng scripts/stop-local-db.py.

Lượt mới đã chạy đúng 19 P4 MySQL + 7 health PASS bằng runner evidence, temp D mới và plugin ghi exact schema ownership trước CREATE.
Schema helpdesk_p4_test_efc59a0dc8e1 đã được fixture DROP; finally xác nhận không còn schema thuộc run; DB chính chỉ đọc, p4_002/21 bảng/không drift và fingerprint trước–sau giữ nguyên.
Instance do lượt này start 13852 → 15452 đã shutdown êm; 3307 đang trống tại kết thúc kiểm. Không coi lệnh stop là được phép dùng cho mọi listener.
Các lệnh dưới ghi lại lần chạy, không tái dùng artifact/temp đã có:

    . ./scripts/use-project-storage.ps1 | Out-Null
    ./evidence/2026-11-07/ARCH-01-runtime-db-01/cold-backup.ps1
    ./evidence/2026-11-07/ARCH-01-runtime-db-01/verify-cold-backup.ps1
    ./evidence/2026-11-07/ARCH-01-runtime-db-01/check-start-guard.ps1
    ./evidence/2026-11-07/ARCH-01-runtime-db-01/start-owned.ps1
    ./evidence/2026-11-07/ARCH-01-runtime-db-01/verify-owned.ps1
    ./.venv/Scripts/python.exe -B evidence/2026-11-07/ARCH-01-runtime-db-01/run-runtime-tests.py
    ./evidence/2026-11-07/ARCH-01-runtime-db-01/stop-owned.ps1

Runner gọi pytest.main cho đúng tests/test_p4_mysql.py tests/test_health.py -q --tb=short -p no:cacheprovider, basetemp .local/tmp/arch-01-runtime-db-20261107-01 và JUnit trong evidence cùng run.
Cold helper/guard/observer có lỗi harness đã giữ log; kết quả cuối và mọi lệnh ở [commands](../evidence/2026-11-07/ARCH-01-runtime-db-01/commands.json) và [verification](../evidence/2026-11-07/ARCH-01-runtime-db-01/verification.json).
Chưa chạy full suite/model/solver/worker/API process/frontend hoặc fault-inject cleanup; P5 nghiệm thu riêng, ARCH-01 IN_PROGRESS, giữ 23/51/gate và các quality limitation.

### 0.10. Worker P5-01 — 07/11/2026

P5-01 chỉ nghiệm thu runtime; pipeline/analysis/dispatch chưa triển khai. Xem [hồ sơ](implementation/p5-worker.md) và [verification](../evidence/2026-11-07/P5-01/verification.json).
Chạy một worker qua scripts/start-worker.ps1 -ConfigFile với JSON riêng dưới helpdesk/.local trên D; bắt buộc db_config_file/schema_name/runtime_dir, không fallback DB API hoặc helpdesk_dev.
P5-01 chỉ cho schema helpdesk_p5_test_<12 hex>. DB đã có migration p4_002; worker không tự migrate/seed/initialize.
Các config/log/PID phải dùng runtime mới; helper từ chối artifacts cũ. Startup Hidden, offline, verify pin11 file và warm-up một lần trước readiness/claim.
Named lock singleton theo schema; heartbeat/ACK/retry kiểm owner/attempt/lease. Repository nhận connection, không commit; không giữ transaction trong handler/model.
Stop bằng file stop của đúng runtime sau tái kiểm launch/tree/creation/config/PID; không dừng worker lạ. Không dùng Stop-Process theo tên chung.
Model/worker readiness ở status.json, scope worker_runtime_test_schema; pipeline_ready=false, business_handlers=[] và timer handler_implemented=false.
Không ACK thành công job chưa có handler. NLP_ANALYZE/DISPATCH_WAKEUP/SLA_SCAN giữ nguyên chờ P5-02 trở đi được duyệt.
Config mẫu không chứa credential (đường dẫn tương đối từ helpdesk):

```json
{
  "db_config_file": ".local/<run>/worker-db.json",
  "schema_name": "helpdesk_p5_test_0123456789ab",
  "runtime_dir": ".local/<run>/worker",
  "lease_seconds": 120,
  "heartbeat_seconds": 30,
  "max_attempts": 3,
  "retry_backoff_seconds": [5, 15, 45]
}
```

Mẫu không phải schema thật hoặc quyền tự tạo/start runtime. Venv vẫn dùng base interpreter hiện có theo pyvenv.cfg; source/temp/cache/log/config mới trên D.
Nghiệm thu mới70 PASS (27 unit/17 P5 MySQL/19 P4/7 health), model thật offline warm-up12,751s ở lượt cuối;14schema mọi lượt đã cleanup và main DB không đổi.
Các lượt lỗi được giữ; không tái dùng evidence/temp/launcher cũ. 261 test collect chỉ xác nhận discovery, chưa full suite PASS.
Giữ24/51, ARCH-01 IN_PROGRESS, các gate/quality limitation; chưa P5-02+/P6/commit/push.

### 0.11. Public analysis fingerprint — ARCH-01-analysis-config-01

app.modules.analysis.configuration.analysis_hash là giao diện public; app.services.tickets.analysis_hash và export API cũ vẫn cùng object.
Chỉ chuyển implementation, không đổi năm path strings/read bytes/SHA256/canonical hash/policy_hash hoặc job dedupe. APP_ROOT/env/config/model/cache không đổi.
Không chuyển NLP/engine hay cập nhật candidate/config-lock. 8 import orders/10 nhóm hash-AST-dependency/24 SQL recorder pairs và7 health PASS không DB.
Kiểm mới chỉ định health; không chạy pytest chung để tránh fixture MySQL/NLP. Hash-byte variants dùng recorder, không ghi config.
[Hồ sơ](implementation/arch-01.md), [verification](../evidence/2026-11-07/ARCH-01-analysis-config-01/verification.json), [lệnh](../evidence/2026-11-07/ARCH-01-analysis-config-01/commands.json).
Giữ P5-01 DONE/24/51 và ARCH-01 IN_PROGRESS; P5-02 chưa triển khai, các chuyển đổi chặng sau không tự thành dependency mới.

### 0.12. P5-02 analysis pipeline — 07/11/2026

NLP_ANALYZE nay có handler thật: snapshot → inference offline ngoài transaction → immutable analysis/effective policy/gate/review. Worker warm-up encoder một lần và dùng cache tham chiếu riêng dưới runtime_dir; chỉ schema test explicit, không fallback/consume job DB chính. Public analysis_hash và candidate giữ nguyên; caller API/contract không đổi.

Commit lock state → ticket → claim, kiểm lease/attempt/owner/revision/policy/effective data/validation. Không ghi đè correction/owner/remaining hoặc kéo dài deadline; P1/Critical/blocker vẫn review. Replay/crash sau analysis commit không nhân đôi event/review/notification, kể cả attempt cuối. Lỗi inference retry hữu hạn rồi NLP_ERROR có review bền vững.

[Xem hồ sơ P5-02](implementation/p5-analysis.md), [116 PASS](../evidence/2026-11-07/P5-02/pytest-runtime-attempt-05.xml), [CLI thật](../evidence/2026-11-07/P5-02/offline-worker-attempt-03.json), [verification](../evidence/2026-11-07/P5-02/verification.json). Artifact/schema/temp mới theo run-id; không chạy đè runner evidence cũ.

Lệnh CLI vẫn ./scripts/start-worker.ps1 -ConfigFile .local/<run>/worker.json; đọc config/fixture và quyền runtime trước khi chạy. Chỉ dùng model pin offline, không download/holdout. MySQL start cần ownership/datadir rảnh và cold backup mới; stop chỉ instance run tạo. Hai cycle đã shutdown, 17 schema đã cleanup, PID6004/7780 giữ nguyên. Smoke lỗi Windows status file và lỗi helper root được giữ log, sửa và tái kiểm PASS; xem evidence/commands.

Chỉ P5-02 DONE,25/51; ARCH-01 IN_PROGRESS, NLP-QUAL-01/ENGINE-QUAL-01/gates giữ nguyên. DISPATCH_WAKEUP/SLA_SCAN chưa handler, timer chưa thực thi dispatch/SLA; chưa P5-03+/assignment/P6/G3. Hồ sơ P5-01 giữ nguyên evidence lịch sử.

### 0.13. P5-03 dispatch snapshot/COMPUTED — 07/11/2026

Public modules/dispatch dùng snapshot_builder.py và engine_adapter.py; không tạo hai tên snapshot.py/engine.py cũ. Single READ ONLY consistent snapshot → đóng transaction → engine/validator hiện tại → chỉ lưu assignment_runs COMPUTED. Không có assignment mới hoặc thông báo đã giao; pipeline_ready vẫn false.

Worker thêm analysis_enabled=true, dispatch_enabled=false, max_batch_size=20 mặc định. Dispatch-only có thể dùng analysis_enabled=false, dispatch_enabled=true với exact test schema/config/runtime mới trên D; không nạp model. DISPATCH_WAKEUP và BATCH timer tạo proposal; SLA_SCAN/RESOURCE_RESCAN nghiệp vụ và assignment commit còn ở task sau. Model pin offline chỉ dùng khi hồi quy P5-02.

Metadata giữ canonical snapshot_json/proposal_json và SHA256 để tái lập qua MySQL JSON double serialization. Bước commit sau phải xác minh canonical bytes, policy/version/revision/effective/owner và nguồn lực hiện hành; COMPUTED không chứng minh đã giao.

[Hồ sơ](implementation/p5-dispatch.md), [282 PASS](../evidence/2026-11-07/P5-03/pytest-runtime-attempt-10.xml), [CLI cuối](../evidence/2026-11-07/P5-03/offline-dispatch-smoke-02.json), [verification](../evidence/2026-11-07/P5-03/verification.json). Lệnh CLI vẫn scripts/start-worker.ps1 -ConfigFile .local/<fresh-run>/worker.json; đọc fixture/guard, có quyền runtime và run-id mới trước chạy, không chạy đè evidence.

Nghiệm thu P5-03: cold backup199 file,18 schema test/4 setup-fault cleanup,main DB nguyên,MySQL/worker run đã shutdown/3307 rảnh/PID6004/7780 nguyên. Giữ candidate/config-lock/schema/migration/holdout. P5-03 DONE/26 trên51; ARCH-01 IN_PROGRESS và quality blocker/gates giữ nguyên. Chưa P5-04+/P6/commit/push.

### 0.14. P5-04 atomic dispatch commit — 08/11/2026

P5-04 thêm public DispatchService.dispatch/commit và modules/dispatch/commit.py theo D-01; compute() vẫn COMPUTED-only để hồi quy P5-03. Canonical snapshot_json/proposal_json được checksum/parse và giữ nguyên text/hash, không dựng lại từ MySQL JSON double. Current state→ticket IDs tăng→technicians tăng→assignments, revalidate gate/version/policy/owner/skill/role/ca/SLA và tổng phút/slots; assignment/ticket/event/notification/run COMMITTED/dispatch version cùng transaction. Clock lấy sau khi chờ lock; final claim fence trước commit.

Worker config thêm dispatch_commit_enabled=false và dispatch_max_retries=2 (0–3). Muốn AUTO trên schema test run explicit: analysis_enabled=true, dispatch_enabled=true, dispatch_commit_enabled=true; dùng db_config_file/schema_name/runtime_dir mới dưới .local trên D. Entry commit và worker vẫn chặn DB chính. COMPUTED-only giữ dispatch_commit_enabled=false. CLI vẫn ./scripts/start-worker.ps1 -ConfigFile .local/<fresh-run>/worker.json. Không tái dùng runner/evidence/runtime cũ.

Finite retry lấy snapshot mới ngoài transaction ghi; claim mới có compute key theo attempt, durable receipt theo job ngăn lặp sau crash trước ACK, cả attempt cuối. Chưa queue/reason/resource-review/rescan P5-05 hoặc SLA_SCAN; pipeline_ready chưa được nâng từ nghiệm thu này.

[Hồ sơ](implementation/p5-commit.md), [verification](../evidence/2026-11-07/P5-04/verification.json), [344 hồi quy PASS](../evidence/2026-11-07/P5-04/pytest-runtime-attempt-03.xml), [1 concurrency bổ sung PASS](../evidence/2026-11-07/P5-04/pytest-runtime-attempt-04.xml), [DB audit](../evidence/2026-11-07/P5-04/final-db-audit-attempt-02.json). HTTP tạo ticket→NLP offline→CP-SAT→AUTO COMMITTED thật; sáu rollback fault, stale/time-boundary/batch/unique/replay/crash/fence PASS. Có warning TestClient hiện hữu; không nâng dependency. CLI đầu timeout cold warm-up được giữ log, harness mới120s/focused96/full sau PASS.

Cold backup p5-04-20261107-01 mới200/200 hash;14 schema/4 setup-fault cleanup;main21bảng/p4_002/DDL/logic nguyên, candidate13/config5/model11/OpenAPI15/fingerprint giữ. Instance8204→20800 shutdownêm/3307rảnh, inventory có sẵn5896/7916 giữ nguyên; helper bảo vệ inventory mới theo creation/parent, không dùng PID lịch sử làm nhận diện hiện tại. Không holdout/commit/push. Chỉ P5-04 DONE/27 trên51; ARCH-01 IN_PROGRESS, gates và quality blocker giữ nguyên. P5-05 trình riêng trước triển khai.

### 0.15. P5-05 queue/rescan và notification Own — 08/11/2026

Worker COMMIT mode P5-04 nay bật queue_enabled và nối RESOURCE_RESCAN (interval hiện hữu30s) cùng BATCH. READY/QUEUED được xét từ DB; DISPATCH_WAKEUP chỉ là tín hiệu. Job hết retry không bỏ ticket: timer mới vẫn thử khi có tài nguyên. Mode COMPUTED-only giữ nguyên; không thêm flag/config/dependency hoặc chạy solver trong transaction ghi.

Thiếu skill/availability/phút/slots tạo queue/resource review không blocker; chỉ reason mới tạo thông báo, scan lặp/replay/crash không spam. AUTO_ASSIGNED đóng đúng current-revision resource review cùng transaction assignment/ticket/event/notification/run/version; giữ các blocker thông tin/Critical/SLA. Giữ nguyên canonical text/hash, lock/revalidation, finite retry/receipt P5-04.

GET /api/v1/notifications có page/page_size≤100/unread_only, chỉ inbox principal hiện tại. PATCH cùng path với {"notification_ids":[1,2]} chỉmark-read≤100ID dương; tấtcả phảiOwn,khác/missing404 vàrollback,toàn payload đổirecipient/content422. Read_at đầu tiên giữ khi replay; không trảstored message/event/comment INTERNAL,kind lạ thànhNOTICE. Không thêmquyền Manager/Admin hoặc đổi dispatch version khi đọc/mark-read.

[Hồ sơ](implementation/p5-queue.md),[verification](../evidence/2026-11-08/P5-05/verification.json),[394 PASS](../evidence/2026-11-08/P5-05/pytest-runtime-attempt-02.xml),[DB audit](../evidence/2026-11-08/P5-05/final-db-audit.json). Tạo runtime/config/evidence mới trênD,đọc fixture/guard,trước lệnh dùng use-project-storage.ps1. Worker vẫn scripts/start-worker.ps1 -ConfigFile .local/<fresh-run>/worker.json với exact schema run; main chỉđọc. Không chạyđè runner lịch sử.

Nghiệmthu:49 P5-05 +345 hồi quy;resource API wakeup/timer sau exhausted job/crash queue+assignment cả attempt cuối/notification Own rollback+concurrency PASS.11schema/4setup-fault cleanup;main21bảng/p4_002/DDL/logic nguyên.Cold201/201,instance14712→6872 shutdownêm/3307rảnh,inventory5896/7916 nguyên.1225file/984evidence,candidate13/config5/model11/fingerprint giữ;OpenAPI16 chỉthêmnotification,15path/components cũkhớp. GiữwarningTestClient,khôngnâng dependency/holdout/commit/push. P5-05 DONE/28 trên51;ARCH-01 IN_PROGRESS,gates/quality giữ;trìnhP6-01 trướcghi,chưaP6/UI/G3.

### 0.16. P6-01 lifecycle API — 08/11/2026

Bảy POST /api/v1/tickets/{id}/{accept,start,progress,request-info,resolve,confirm-close,confirm-information} đã nghiệm thu theo D-19. Dùng Bearer, Idempotency-Key và expected_version; DTO mới/OpenAPI ở [hồ sơ lifecycle](implementation/p6-lifecycle.md) và [snapshot OpenAPI](../evidence/2026-11-08/P6-01/openapi-current.json). start/progress giữ contract cũ. Accept chỉ lưu accepted_at;start riêng sau accept. WAITING_REQUESTER giữ owner/remaining/reservation/deadline;requester comment không tự tiếp tục. Chỉ current technician owner xác nhận đủ thông tin bằng confirm-information +reason để về IN_PROGRESS. Progress tăng thực tế vẫn lưu/cảnh báo OVERLOAD;resolve cần solution và thả tải nhưng giữ assignment;close chỉ requester hiện hành từ RESOLVED,không pending reopen,kết thúc assignment cùng transaction. Không quyền staff xử lý/đóng thay mặc định hoặc P7 reopen/reassign.

Current account/role/owner kiểm trước replay;state/version chỉ kiểm mutation mới;giữ lock order/atomic row+dispatch version/event/notification/response P5. API lifecycle chặn DB chính, chỉ exact schema test run với prefix P5 hiện hành;đừng dùng db.json chính để ghi thử. DB chính chỉđọc. Rerun cần run-id/evidence/backup/basetemp mới trênD,coldbackup/current inventory/ownership/cleanup cảsetup lỗi/guarded shutdown;không chạyđè runner lịch sử. Trước mỗi lệnh: `. ./scripts/use-project-storage.ps1 | Out-Null`. Unit: `./.venv/Scripts/python.exe -B -m pytest backend/tests/unit/test_ticket_lifecycle.py -q -p no:cacheprovider --basetemp=.local/tmp/<fresh-p6-run>`. MySQL phải đọc fixture và ownership guard trước chạy;modelpin offline chỉhồi quy,khôngholdout.

[513 PASS](../evidence/2026-11-08/P6-01/pytest-runtime-attempt-02.xml),[DB audit](../evidence/2026-11-08/P6-01/final-db-audit.json),[verification](../evidence/2026-11-08/P6-01/verification.json). 119 lifecycle+394 hồi quy;rollback/concurrency/current rights/replay/crash ACK/tải-slots giữ nguyên PASS. Main21bảng/p4_002/DDL/logic khôngđổi,schemaset khôi phục,cold202/202,instance run16072→8088 đãshutdown/3307rảnh;inventory cótrước giữ. Giữ schema/migration/candidate/protocol P5/permissions/start/progress,ARCH-01 IN_PROGRESS/gates/quality blocker. P6-01 DONE29/51;P6-02 chỉ trình,UI/G3 chưa nghiệmthu;chưa Git commit/push.

### 0.17. P6-02 Requester workspace — 08/11/2026

Requester UI đã nghiệm thu theo D-20: login/create/Own list-detail/public comment/supplement/notification/confirm-close API thật. Session/token/snapshot retry chỉ memory; reload đăng nhập lại, logout/401 hủy request và polling. Poll5s chỉ màn hình đang mở; ticket/comment/notification có phân trang. Retry mạng giữ nguyên key/payload qua điều hướng;409 tải lại và người dùng xem lại trước thao tác mới. Timestamp hiển thị Asia/Barnaul ·UTC+07:00, thời lượng phút; pending reopen chặn close.

GET ticket thêm requester_progress allowlist job đúng revision, review công khai/nhóm message cố định, pending_reopen/can_confirm_close; assignment cũ thêm accepted_at, chỉ ownership đã lưu. Không raw error/payload/analysis/INTERNAL hoặc tài khoản khác trong projection mới. Paths/OpenAPI23 components cũ, quyền/schema/migration/candidate/P5 protocol/dependency giữ nguyên.

Chạy nghiệm thu trên schema test mới có ownership journal và backup mới; không trỏ UI write vào DB chính. Trước mọi lệnh tại `D:\test\official project\helpdesk`: `. ./scripts/use-project-storage.ps1 | Out-Null`. API dùng `HELPDESK_DB_CONFIG_FILE=.local/<fresh-run>/db.json` của exact schema run rồi `./scripts/start-api.ps1`. Frontend dùng Node24.22.2/npm11.19.1 đã pin: `npm --prefix frontend run dev` hoặc `run build`; client API mặc định `http://127.0.0.1:8000`, có thể đặt `VITE_API_BASE_URL` công khai, cần CORS origin cụ thể. Proxy Vite cũ chỉ phục vụ health. Worker dùng start-worker với config test schema, model pin offline. Đọc fixture/guard trước rerun; dùng thư mục mới, không chạy đè runner lịch sử hoặc tự migration/seed DB chính.

[Hồ sơ và đề nghị P6-03](implementation/p6-requester.md),[520 test](../evidence/2026-11-08/P6-02/pytest-runtime-attempt-02.xml),[33 browser checks](../evidence/2026-11-08/P6-02/browser-checks.json),[verification](../evidence/2026-11-08/P6-02/verification.json). Main21 bảng/p4_002/DDL/logic không đổi;13 schema cleanup gồm2 setup-fault;MySQL own9112→1440 shutdownêm,cold203/203,process có trước giữ;API/frontend/worker/Edge run dừng. CUA lỗi sandbox nên dùng Edge/CDP riêng và Node built-ins; không dependency mới.503/lost response inject ở proxy,401/409 backend thật;pending reopen fixture chỉ kiểm guard,không là P7. Giữ lỗi đã sửa/quality blockers/holdout,warning Ant Design/bundle. P6-02 DONE30/51;ARCH-01 IN_PROGRESS,G3 chưa đóng,P6-03 chỉ trình,chưa triển khai tiếp/commit/push.

### 0.18. P6-03 Technician workspace — 12/11/2026

Theo D-21, P6-03 DONE/31 trên51. Technician đăng nhập bằng permission hiện hành, Assigned list/detail có phân trang; tài khoản kiêm Requester đổi workspace, Requester giữ hoạt động. Chỉ current owner được accept/start/progress/resolve; accept/start riêng, remaining phút không âm và tăng thực tế được cảnh báo OVERLOAD. WAITING_REQUESTER progress không resume. Resolve cần solution, remaining0/thả tải, giữ assignment đến requester close. GET Own thành công không cho tiếp tục xử lý khi mất owner.403/404/409 refetch principal/detail/workload, khóa thao tác cũ;409 yêu cầu xem lại. Session/token/retry memory, logout/401 hủy request/xóa dữ liệu; quyền đổi bỏ client/snapshot cũ. Poll5s khi trang đang mở, retry giữ nguyên key/payload/assignment qua điều hướng. Không thêm backend endpoint/dependency.

[Hồ sơ và phạm vi P6-04 đề nghị](implementation/p6-technician.md), [535 hồi quy MySQL/P5/P4/engine/health](../evidence/2026-11-12/P6-03/pytest-runtime-attempt-02.xml), [84 lifecycle focused](../evidence/2026-11-12/P6-03/pytest-runtime-attempt-03.xml), [40 browser checks](../evidence/2026-11-12/P6-03/browser-checks.json), [verification](../evidence/2026-11-12/P6-03/verification.json). Node24.22.2/npm11.19.1 build PASS. Edge/CDP/profile D riêng do CUA sandbox không khởi tạo. Giữ warning Ant Design/bundle/TestClient và các log harness lỗi; form remaining đã kiểm giá trị mới/giữ chỉnh sửa chưa gửi.

Lần chạy mới luôn `. ./scripts/use-project-storage.ps1 | Out-Null` tại D:\test\official project\helpdesk; dùng evidence/backup/runtime/basetemp mới. PYTHONPATH cần backend và thư mục audit evidence cho subprocess. API dùng scripts/start-api.ps1 cùng HELPDESK_DB_CONFIG_FILE của exact schema run; Node/npm portable hiện có. Đọc fixture/guard trước chạy, không chạy đè runner lịch sử. Main READ ONLY, cold backup mới/current ownership/finally cleanup kể cả setup lỗi/stop chỉ process run. Lượt này14 schema cleanup, main21 bảng/p4_002/DDL/logic nguyên,cold204/204,MySQL15628→16044 shutdown êm/3307 rảnh,protected5416/6996 giữ. API/frontend/proxy/Edge run dừng.1.502 protected files/1.236 evidence/candidate13/config5/model11/OpenAPI23 nguyên; .codegraph/codegraph.db đổi hash chưa rõ tác nhân, không tool graph/reindex/restore, đã ghi riêng trong hồ sơ. Không holdout/commit/push; ARCH-01 IN_PROGRESS, quality blocker/G3 giữ. P6-04 chỉ trình, chưa triển khai.

### 0.19. P6-04 Supervisor workspace và G3 —12/11/2026

Theo D-22, P6-04 DONE32/51. Supervisor đọc queue/reason/blocker, detail/effective data, candidates/workload/audit API thật; ba workspace dùng TicketStatus chung, theo current permissions và hợp role. Hai GET `/api/v1/supervisor/review-cases` và `/api/v1/tickets/{tid}/candidates` kiểm dispatch.review/resource scope, pagination/allowlist/INTERNAL, REPEATABLE READ+READ ONLY snapshot. Candidates dùng policy gắn ticket (kể cả RETIRED), current skill/role/account/ca/nghỉ/phút/slots; tách resource exclusions khỏi ticket gate/blocker, có as_of/version. HTTP không NLP/solve/ghi/job. Quyền bị thu hồi/401 hủy request/client/snapshot memory cũ.

[Hồ sơ và phạm vi P7-01 đề nghị](implementation/p6-supervisor.md), [41 focused](../evidence/2026-11-12/P6-04/pytest-runtime-attempt-01.xml), [576 hồi quy](../evidence/2026-11-12/P6-04/pytest-runtime-attempt-04.xml), [31 browser](../evidence/2026-11-12/P6-04/browser-checks.json), [verification](../evidence/2026-11-12/P6-04/verification.json). Node24.22.2/npm11.19.1 build PASS. [G3 thực chạy](../evidence/2026-11-12/P6-04/g3-demo.json): Requester tạo qua UI/API, mất phản hồi/retry cùng key/payload → worker MiniLM pin offline/CP-SAT AUTO COMMITTED → Technician accept/start/progress/solution-resolve → Requester confirm-close. Sáu SQL snapshots cùng assignment/run,event/notify không trùng,tải45→40→0/slot thả khi resolve,assignment kết thúc khi close. G3 đạt chức năng trên exact schema test run; pipeline_ready=false diagnostic cũ giữ nguyên, không thay chất lượng vận hành/P9 hoặc G4+.

Rerun dùng thư mục mới; không chạy đè evidence/runner lịch sử. Tại D:\test\official project\helpdesk, luôn `. ./scripts/use-project-storage.ps1 | Out-Null`; API qua scripts/start-api.ps1 với HELPDESK_DB_CONFIG_FILE exact schema run; Node/npm portable hiện có; PYTHONPATH backend+evidence audit cho subprocess. Đọc fixture/guard trước chạy. Cold backup mới/current ownership/cleanup finally cảsetup lỗi,main READ ONLY,stop đúng process run/model offline/dev-reference/không holdout. Lượt này25 schema cleanup,main21 bảng/p4_002/10 snapshot nguyên,cold205/205;MySQL21940→16964 shutdownêm,protected5416/6996 giữ,API/frontend/proxy/worker/Edge run dừng. Giữ attempt02 lỗi2 import guard đã sửa wiring đúng file,không nới test;warning/CUA sandbox fallback Edge/CDP/profileD riêng. CodeGraph tiếp tục drift chưa rõ writer,chỉ quan sát bytes/stat/bản backup;không graph tool/reindex/restore hoặc dừng process graph. ARCH-01 IN_PROGRESS,quality blockers/INV-02 giữ;P7-01 chỉ trình,chưa triển khai/commit/push.

### 0.20. P7-01 Review/Critical/manual assign —12/11/2026

Theo D-23, P7-01 DONE33/51. POST `/api/v1/tickets/{tid}/review-decision` dùng ReviewDecision contract-v1: CORRECT, VALIDATE, CORRECT_AND_VALIDATE, changes theo category code/required skill id+code, expected_version/reason/resolved_reasons. Không nhận priority/owner/force hoặc question. Request-info dùng endpoint P6-01 riêng với question công khai và reason audit riêng. Mỗi reason được xử lý rõ; information validation không đóng resource/risk/P1 blocker. Request-info mới mở lại case đã resolved và giữ quyết định trước trong audit.

Correction derived tăng row/dispatch version, vô hiệu marker; impact/urgency tăng input_revision, giữ nlp_analyses gốc. Requirements được canonical theo skill_id trước hash để SQL đọc lại đúng marker. Policy gắn ticket, deadline từ created_at/lấy hạn sớm hơn; correction sau giao giữ owner/accepted/remaining/reservation và mở DATA_CHANGED_AFTER_ASSIGNMENT. Late NLP/snapshot cũ không ghi đè correction. Validation đúng revision/effective hash/policy không đưa P1 vào auto.

POST `/api/v1/tickets/{tid}/manual-assign` dùng ManualAssign hiện hành: dispatch.override, OPEN/chưa owner, expected_version, technician_id, reason, risk_acknowledged khi Critical/risk/breach. Dữ liệu đã manual validate và không còn blocker thông tin; recheck current skill/account/role/ca/nghỉ/policy/phút/slots dưới singleton/ticket/technician/assignment locks. Assignment/ticket/review/event/notification/response cùng transaction; current authority trước replay. Không force/reassign hoặc solver/NLP trong HTTP.

Supervisor có hai form thật, một pending command slot/ticket trong memory session, retry key/payload qua điều hướng; pin version lúc bắt đầu sửa,403/404/409 refetch và xem lại. Form đóng reason chỉ cho thông tin; resource cases được kết thúc khi giao thành công. Candidates thêm catalog/options allowlist, không đổi quyền/INTERNAL. Footer “Chỉ đọc” trong Workspace.tsx ngoài danh sách vẫn giữ vì chưa được duyệt riêng; hồ sơ ghi rõ giới hạn này và history-analysis UI.

[Hồ sơ và phạm vi P7-02 đề nghị](implementation/p7-review.md), [650 PASS](../evidence/2026-11-12/P7-01/pytest-runtime-attempt-06.xml), [47 browser checks](../evidence/2026-11-12/P7-01/browser-checks.json), [SQL audit](../evidence/2026-11-12/P7-01/final-db-audit.json), [G3 chạy lại](../evidence/2026-11-12/P7-01/browser-attempt-02/g3-demo.json), [verification](../evidence/2026-11-12/P7-01/verification-final.json). Node24.22.2/npm11.19.1 build PASS. 67 exact schema cleanup, main21 bảng/p4_002/16 READ ONLY snapshot nguyên,cold206/206;MySQL7564→22632 shutdown êm,protected5972/7652 giữ,các API/proxy/frontend/Edge/MySQL port run rảnh. Candidate13/config5/model11/contract/schema/migration/NLP/solver/dependency/evidence trướcP7/HEAD/staging giữ.

Lần mới luôn `. ./scripts/use-project-storage.ps1 | Out-Null` tại D:\test\official project\helpdesk; evidence/backup/runtime/basetemp mới, đọc fixture/guard/current ownership trước chạy. API bằng scripts/start-api.ps1 cùng HELPDESK_DB_CONFIG_FILE exact schema run, worker config test schema/model offline/dev-reference. Main READ ONLY; cold backup/finally cleanup cảsetup lỗi và stop đúng process run. Không chạy đè runner/evidence lịch sử. CUA sandbox lỗi nên Edge/CDP/profile D riêng; giữ FAIL/resume chain, một mutable journal đầu/basetemp03 tái dùng và fragment5ký tự network audit dòng991 được ghi minh bạch trong checks/hồ sơ,không sửa log. CodeGraph tiếp tục drift chỉ quan sát bytes/stat/backup,không tool/reindex/restore/stop. Chưa P7-02/G4/commit/push;ARCH/quality blocker/holdout giữ nguyên.

### 0.21. P7-02 unable/reassign/escalation —13/11/2026

Theo D-24, P7-02 DONE34/51. POST `/api/v1/tickets/{tid}/unable` dùng expected_version/reason và chỉ current technician owner trong trạng thái giữ việc; mở TECHNICIAN_UNABLE có audit/dedupe, giữ owner/remaining/slots/accepted_at/deadline. POST `/reassign` dùng Reassign contract-v1 với confirmed remaining_minutes dương, technician_id, reason và risk_acknowledged khi cần. Dữ liệu hiện tại phải được xác thực; kiểm lại current policy/hash/version/skill/account/role/ca/nghỉ/phút/slots dưới lock, cùng người loại reservation cũ trước phép tính. Old ended_at/REASSIGNED và new assignment/ticket ASSIGNED/review/event/notification/response cùng transaction; người nhận mới cần accept/start, kể cả cùng technician. Lỗi kiểm tra hoặc ghi giữ toàn bộ trạng thái cũ.

POST `/escalate` dùng ReviewDecision(action=ESCALATE,escalation_target,reason,expected_version); nhánh ESCALATE của `/review-decision` dùng cùng operation/key/receipt. Ghi action/target/reason và owner tại quyết định; giữ owner/tải/blocker, đổi người qua reassign. Current authorization kiểm trước replay; reassign còn kiểm current assignment khớp receipt; receipt hết hạn theo retention chung. Form pin version từ lúc soạn, giữ key/payload qua điều hướng/mất phản hồi;403/404/409 yêu cầu refetch/xem lại. Footer Supervisor đã sửa đúng dòng được duyệt.

Nghiệm thu: 726 hồi quy và77 focused source cuối,38 browser checks, Node24.22.2/npm11.19.1 build, SQL độc lập và G3 chạy lại PASS. [Hồ sơ P7-02](implementation/p7-exceptions.md),[manifest cuối](../evidence/2026-11-13/P7-02/verification-final.json),[SQL](../evidence/2026-11-13/P7-02/final-db-audit.json),[G3](../evidence/2026-11-13/P7-02/g3-demo.json). Retention thêm sau full được focused77 kiểm; không nhận là một lượt full727. Giữ warning TestClient/Ant Design/bundle,quality blockers,INV-02 và diagnostic pipeline_ready=false lịch sử.

Run tại workspace `D:\test\official project\helpdesk`: dot-source storage trong mỗi PowerShell; dùng run-id/attempt mới, không chạy đè runner lịch sử hoặc capture lại baseline/backups đã có. Evidence `evidence/2026-11-13/P7-02`,backup `.local/backups/p7-02-20261113-01`,runtime `.local/p7-02-20261113-01`;journal/basetemp/reference cache riêng từng attempt.37 exact schema đã cleanup,hai setup fault cleanup PASS,main READ ONLY12 snapshot nguyên,cold207/207;API/frontend/Edge/MySQL của run shutdown đầy đủ và cổng3307/8000/8001/5173/9223rảnh. Không trỏ UI write vào DB chính hoặc dùng PID lịch sử làm ownership.

Manifest khóa sau log đóng;giữ mọi FAIL/resume chain và fragment audit mới5 ký tự dòng1815/2770 cùng fragment P7-01,không khẳng định audit đầy đủ. CodeGraph chỉ bytes/stat/drift,không query/reindex/restore hoặc dừng process graph;model pin offline/dev-reference,holdout vẫn khóa. Chưa reopen/RESUME_REOPEN/P7-03 hoặc SLA scan/P7-04;phạm vi P7-03 đề nghị riêng trong hồ sơ. Không Git commit/push.

### 0.22. P7-03 reopen/resume/reassign sau resolve —13/11/2026

Theo D-25, P7-03 DONE35/51. POST `/api/v1/tickets/{tid}/reopen` dùng ReopenRequest hiện hành: expected_version/reason,Own/RESOLVED;trả202 với pending REOPEN_REQUEST/review_case_id/requested_at,giữ RESOLVED/owner/solution/resolved_at/attempt,không đặt tải mới. Requester hiển thị chờ xử lý lại và chặn confirm-close. GET requester_progress.reopen_request chỉ công bố reason của đúng Requester/ticket/pending case sau scope check;không lấy INTERNAL/staff reason/case khác,reason/mốc còn sau reload.

POST `/review-decision` action=RESUME_REOPEN dùng expected_version/remaining_minutes dương/reason. Supervisor/current scope trước replay;current-read lock state→tickets tăng→technicians tăng→assignments,clock sau lock waits;kiểm policy/effective validation/revision/owner account-role/skill/availability/ca/nghỉ/phút/slots. Thành công đặt reservation+IN_PROGRESS cùng transaction. Reassign từ pending dùng DTO cũ với risk_acknowledged khi cần,đóng old/mở new atomic→ASSIGNED,new accept/start;thất bại giữ pending/owner/attempt. Archive solution/resolved_at/requested_at trước tăng attempt đúng một lần,xóa current solution/resolved_at khi tiếp tục,giữ deadline gốc. Retry qua điều hướng giữ key/payload;403/404/409 tải lại/xem lại;CLOSED reopen409.

[Hồ sơ P7-03 và phạm vi P7-04 đề nghị](implementation/p7-reopen.md),[813 hồi quy source cuối](../evidence/2026-11-13/P7-03/pytest-runtime-attempt-02.xml),[29 browser checks](../evidence/2026-11-13/P7-03/browser-checks.json),[SQL độc lập](../evidence/2026-11-13/P7-03/final-db-audit.json),[G3 chạy lại](../evidence/2026-11-13/P7-03/g3-demo.json),[manifest](../evidence/2026-11-13/P7-03/verification-final.json). Focused278 trước bổ sung cuối;full813 kiểm source cuối. Node24.22.2/npm11.19.1 build PASS;warning TestClient/Ant Design/bundle và quality blockers giữ nguyên.

Rerun tại D:\test\official project\helpdesk: dot-source storage mỗi PowerShell,run-id/attempt mới,đọc fixture/guard trước chạy. Evidence `evidence/2026-11-13/P7-03`,backup `.local/backups/p7-03-20261113-01`,runtime `.local/p7-03-20261113-01`;journal/basetemp/reference cache/log riêng từng attempt.24 schema cleanup gồm migration/seed setup faults,main8 READ ONLY snapshot21bảng/p4_002/DDL/logic nguyên,cold208/208;API/frontend/Edge/MySQL run shutdown đầy đủ,protected6084/7952 giữ,cổng3307/8000/8001/5173/9223rảnh. Không ghi vào DB chính hoặc dùng PID lịch sử để dừng tiến trình.

Đóng log trước manifest;2944 Python network records hợp lệ,khôngnetwork fragment/nonlocal-holdout attempt ghi nhận. Browser HTTP journal có fragment25ký tự dòng295/424 được giữ/hash;capture-surfaces retry dùng ownership record còn nguyên và kiểm current CIM/ports,không sửa journal hoặc khẳng định đầy đủ. Giữ fragment P7-01/P7-02 và mọi lỗi/resume chain (UTC/role union/allowlist,CP1252,case-sensitive wait,evidence-name shutdown guard). CUA sandbox lỗi nên Edge/CDP/profile riêngD;modelpin offline/dev-reference,holdout khóa;graph chỉ bytes/stat,không query/reindex/restore/process handling. P7-04 mới là đề nghị,không SLA monitor/report hoặc Git commit/push trong task này;ARCH-01/quality/G3 chức năng giữ.

### 0.23. P7-04 — SLA scan và báo cáo tổng hợp

P7-04 DONE/36 trên51, SLA-P7-04-20261113-v1 theo D-26; [hồ sơ/định nghĩa và phạm vi P7-05 đề nghị](implementation/p7-sla.md), [manifest cuối](../evidence/2026-11-13/P7-04/verification-final.json). WorkerConfig phải bật rõ `sla_enabled=true`; `sla_scan_seconds=60`, `sla_warning_minutes=60` mặc định. Có thể dùng `analysis_enabled=false` cho SLA-only worker; vẫn giữ guard exact test schema/loopback, lease/retry/singleton. Timer claim SLA_SCAN giữa backlog; receipt DB trước ACK, restart/crash sau commit không nhân warning. Không mở worker/DB chính ngoài phạm vi được duyệt.

Clock nghiệp vụ UTC/DATETIME(6): warning khi `0 < due_at-now <=60 phút`, breach còn nhu cầu khi `due_at<=now`; resolve đúng deadline là on-time. Dedupe ticket+SHA256 due_at UTC microsecond+mức, độc lập row_version/remaining. Scan giữ owner/priority/deadline/tải; event/review/notification và mutation dispatch_status liên quan atomic. RESOLVED thường dừng warning; pending REOPEN_REQUEST tiếp tục trên deadline gốc, giữ requested_at/history và chưa đặt tải mới. Nhận cảnh báo là current owner và Supervisor active.

`GET /api/v1/reports/dispatch` và `/api/v1/reports/sla` dùng `report.read` hiện hành, scope bộ phận và aggregate bảo vệ INTERNAL. `as_of` do server lấy trong READ ONLY consistent snapshot, không nhận historical as_of; window `(start,end]` mặc định24h, timestamp có timezone, end không sau as_of. Dispatch cohort theo created_at, đếm assignment đã lưu AUTO/MANUAL trước as_of, run creation/status/solver riêng. SLA cohort theo due_at gồm review/queued/unassigned/pending; completed và current demand loại trừ nhau. Missed=(completed late+current demand)/toàn due cohort; pending có resolved_at cũ vẫn là demand. Denominator0 trảnull/count0; deadline missing/invalid báo riêng, risk proxy không thay SLA thực. Xem hồ sơ cho tử số/mẫu số từng field và current snapshot ngoài window.

Hồi quy source cuối879 PASS, CLI crash/restart06 PASS,28 browser checks, Node24.22.2/npm11.19.1 build/SQL oracle/G3 chức năng PASS. SLA oracle: due5,completed2(on1/late1),demand3(pending1),missed4/5; dispatch8 created/5 assigned(AUTO1/MANUAL4). Giữ focused01/03 mỗi lượt116PASS/1FAIL do harness PID/typed Win32 crash hook, collection05 lỗi fixture path; không đổi log hoặc gọi117PASS. Full879 kiểm source cuối và ca crash thật sau sửa harness.

Evidence `evidence/2026-11-13/P7-04`, backup `.local/backups/p7-04-20261113-01`, runtime `.local/p7-04-20261113-01`; journal/basetemp/cache/log riêng từng attempt.30 schema cleanup kể cả setup lỗi;main12 READ ONLY snapshots21bảng/p4_002/DDL/logic nguyên,cold209/209 reverify. MySQL24084→19220 shutdownêm,protected6084/7952 giữ;15 API/frontend/browser identity hết,cổng3307/8000/8001/5173/9223rảnh. Log writer đóng trước manifest;2.389protected/16backup/candidate13/config5/model11 nguyên.39 JSONL mới hợp lệ/1.460 Python network records; không khẳng định audit mạng toàn cục. Giữ fragment lịch sử P7-01/P7-02/P7-03 và evidence lỗi. Graph checksum có thay đổi quan sát,không quy writer/freshness hoặc query/reindex/restore/stop. CUA sandbox lỗi dùng Edge/CDP/profile riêngD;offline model/dev-reference,holdout khóa. Giữ ARCH-01/quality blockers/INV-02/G3 chức năng;P7-05 mới là đề nghị,chưa source/commit/push hoặc xử lý graph.

### 0.24. P7-05 — Workspace quản lý và optimistic state hash

P7-05 DONE/37 trên51 theo D-27; [contract/evidence và phạm vi P7-06 đề nghị](implementation/p7-management.md),[manifest](../evidence/2026-11-14/P7-05/verification-final.json).921 hồi quy cuối/36 browser/Node pin build/SQL oracle/G3/integrity/shutdown PASS;giữ mọi lỗi/fragment đã ghi trong hồ sơ. Chạy tại `D:\test\official project\helpdesk`, dot-source `scripts/use-project-storage.ps1` trong từng PowerShell. Dùng Node24.22.2/npm11.19.1 portable và dependency đã pin; không cài/nâng package.

Admin/Manager đăng nhập cùng memory session. Workspace Quản lý hiện tab theo capability hiện hành/hợp role; Admin không tự có workload/report/policy, Manager không tự có ticket detail/user.manage. Admin technician configuration chỉ allowlist tối thiểu department1; workload vẫn theo resource.read/Own. Command nguồn lực P4 dùng resource_version, policy tạo version mới và activate DRAFT. Report API/UI giữ as_of/window/cohort/count/denominator/null và phân biệt run COMMITTED với solver status.

User/taxonomy create/update/deactivate dùng Idempotency-Key + expected_state_hash lấy từ GET projection hiện hành (create_state_hash cho create). Create chỉ khi email/ID/code chưa tồn tại; PUT user là trạng thái đích, password bỏ qua/null giữ nguyên. PUT catalog không đổi ID/code; deactivate giữ row/FK/history. Credential chỉ input/Argon2; không password/hash trong response/audit/log. Catalog ngoài enum pin lưu inactive; bật hoặc ngừng danh mục đang pin/policy tham chiếu bị409. Không tự sửa candidate/config-lock/schema/migration để bỏ guard.

Retry sau mất response giữ key/payload;409 phải tải và xem lại trước hành động mới. Account/role/resource scope hiện hành luôn được kiểm trước replay. Evidence `evidence/2026-11-14/P7-05`, backup `.local/backups/p7-05-20261114-01`, runtime `.local/p7-05-20261114-01`, log/journal/basetemp riêng. DB chính chỉ READ ONLY; CREATE/migrate/seed/write/drop chỉ exact schema thuộc run. Cold backup mới và current ownership trước start/stop; cleanup cả setup lỗi, chỉ dừng process thuộc run. Model pin offline/dev-reference; holdout vẫn khóa. Đóng writers trước manifest, giữ lỗi/fragment lịch sử. Chưa P7-06, Git commit/push hoặc CodeGraph handling.

Nghiệm thu mới:48 schema test dọn kể cả4 migration/seed faults,main8 READ ONLY snapshots21bảng/p4_002/DDL/logic nguyên,cold210/210 reverify;MySQL14404→5964 shutdownêm,protected6084/7952 nguyên,19 live identity hết và năm cổng run rảnh.2554 protected/2244 evidence lịch sử/15 backup,candidate13/config5/model11/analysis_hash giữ;33 paths/components cũ nguyên,11 admin paths mới. Browser04/extra02 và build03 là kết quả cuối;giữ các FAIL trước,JWT test fragment do introspection và shutdown01 collision guard trong evidence. Không rerun vào artifact/basetemp/cold backup tên cũ;dùng run-id và tên evidence mới,không nới guard vì FileExistsError. P7-06 chỉ là đề nghị trong hồ sơ;ARCH/quality/G3 chức năng giữ nguyên.

### 0.25. P7-06 — Bộ kịch bản ngoại lệ tích hợp

P7-06 DONE/38 trên51 theo D-28; [hồ sơ và phạm vi P8-01 đề nghị](implementation/p7-scenarios.md), [ma trận từng kịch bản](../evidence/2026-11-14/P7-06/scenario-matrix.json), [manifest cuối](../evidence/2026-11-14/P7-06/verification-final.json). Low score/incomplete/request-info trước-sau giao,Critical/manual,thiếu skill/capacity rồi resource retry,unable/reassign,pending reopen/resume và SLA warning/breach đã nghiệm thu. Critical vẫn chặn auto sau validation;queue resource không blocker tự retry;WAITING giữ reservation/comment không resume;pending close409/failed resume422 giữ attempt-owner/reservation0,đủ nguồn lực mới attempt2 trên hạn gốc. Mỗi chặng đi qua UI hoặc HTTP contract hiện hành và actual worker,không dùng fixture SQL/service tạo transition.

Kết quả mới:8focused03 PASS,921test cũ PASS trong regression02(928PASS/1FAIL assertion403/404 ở test mới;giữ lỗi,không gọi full929PASS),19browser ngoại lệ+16G3,Node24.22.2/npm11.19.1 build và SQL51stages/117receipt comparisons PASS. SQL/arithmetic độc lập kiểm owner/account-role/skill/phút-slots/deadline/attempt/replay/audit/reason/INTERNAL;G3 actualUI/real offline NLP-CP-SAT AUTO COMMITTED đến CLOSED.SLA dùng clock fixture riêng cho monitor,không sửa created_at/due_at hoặc policy. Nguồn dev/reference chỉ chứng minh chức năng,holdout vẫn khóa.

Lượt mới luôn ở `D:\test\official project\helpdesk`,dot-source `scripts/use-project-storage.ps1` trong mỗi PowerShell trước test/build.Dùng run-id/attempt/evidence/backup/runtime/basetemp/journal/cache mới;đọc fixture/guard và xác minh current ownership trước start/stop.Không chạy đè runner lịch sử.Đợi `ready.json` của runtime trước mở Edge để port9223 không làm setup bịguardchặn.Shell có thể coi native stderr warning là lỗi khi ErrorAction Stop;đọc artifact/exit code và cleanup thật,không coi wrapper failure là pytest FAIL/PASS hoặc nới guard.

Run P7-06-20261114-01:50exact schema đãdọn gồm4migration/seed faults;main12READONLYsnapshot21bảng/p4_002/DDL-logic nguyên,cold211/211 giữ.Mọi business writes chỉschema thuộc run,API/worker dùng config explicit,modelpin offline/dev-reference,khôngDB chính. MySQL9760→11564 shutdownêm sau current PID/tree/listener/datadir check,protected6536/6060 giữ;26trackedidentity API/frontend/browser hết,cổng3307/8000/8001/5173/9223rảnh.2748protected/2407evidence lịch sử/candidate13/config5/model11/analysisHash/OpenAPI44/source-schema-migration-dependency nguyên;34JSONL/3138Pythonnetworkrecords khôngfragment mới hoặc nonlocal/holdout attempt ghi nhận,không audit toànmáy.Đóngwriters trướcseal,giữ lỗi/fragment lịch sử. Chưa P8-01/G4/P9,Git commit/push,baseline hoặc CodeGraph handling;quality/ARCH/INV-02 giữ.

### 0.26. P8-01 — MySQL consistency và fault injection

Theo D-29, test mới `backend/tests/integration/test_p8_consistency_mysql.py` dùng HTTP create/review/lifecycle hiện hành, public manual/dispatch contract và CP-SAT thật. Mỗi actor có connection/transaction riêng; barrier trước singleton lock, timeout hữu hạn và lưu mọi outcome. SQL cuối/arithmetic độc lập kiểm một owner, tổng remaining/slots cả batch và reservation WAITING_REQUESTER. Hook sau SQL write chỉ trong test; assignment/ticket/event/notification/receipt/version cùng rollback và retry/replay chỉ commit một lần. Vi phạm UNIQUE trực tiếp chỉ test tầng DB trên schema thuộc run, rollback probe lịch sử.

[Hồ sơ và phạm vi P8-02 đề nghị](implementation/p8-consistency.md). Run `P8-01-20261114-01`, evidence `evidence/2026-11-14/P8-01`; backup `.local/backups/p8-01-20261114-01`. Không chạy lại artifact/temp cũ. Trước runtime dot-source `scripts/use-project-storage.ps1`; cần cold backup mới, current PID/tree/listener/datadir ownership và quyền đúng schema test. DB chính READ ONLY; không migrate/seed/reset DB chính. Model offline/dev-reference khi regression cần, holdout khóa. Cleanup setup lỗi, chỉ stop process run và đóng writers trước seal. Production source/schema/migration/candidate/dependency giữ nguyên; không dùng test FAIL làm quyền tự sửa.

Nghiệm thu P8-01:26 focused01 và955 regression03 trên cùng test SHA PASS;regression02 có955 pytest PASS nhưng lỗi prefix cache được giữ/rerun03.4setup-fault/138schema cleanup,main7READONLY snapshot nguyên,cold212/212,guarded shutdown/writers đóng/integrity PASS. [Manifest](../evidence/2026-11-14/P8-01/verification-final.json). Chỉ P8-01 DONE39/51;P8-02 đề nghị chờ duyệt,G4 chờP8-02–04/rubric. Không chạy mới G3/browser/build trong diff test/docs-only;giữ evidence lịch sử.

### 0.27. P8-02 — Stale snapshot/correction/thời gian trôi

P8-02 DONE40/51 theo D-30;[hồ sơ/phạm vi P8-03 đề nghị](implementation/p8-stale.md),[manifest](../evidence/2026-11-14/P8-02/verification-final.json). Skill/availability/capacity/policy đổi trongsolve hoặc trướccommit→bỏ cảproposal;policy cũ giữbinding,ticket mới dùngpolicy mới. Correction đúng row/input/dispatch version vàmarkers/gate;NLP late/retry/replay giữcorrection/history. Clock đổi tronglúc chờsingleton:revalidate sau lock,hếtca/residual/deadline/risk gate đúngpolicy dùversionkhôngđổi;existingowner/tải giữ.

25focused06/980regression02 trêncùng testSHA cuối PASS;focused01 NUL configFAIL/03-05 mỗi25PASS bảntrước/04 23PASS-2FAIL clockfixture đượcgiữ. Ràcache/runtime trướcchạy,remap P5/P7 chỉplugin test,TEMP/cache/pycache/env dưới`.local/p8-02-20261114-01`;FSguard chỉOUT/runtime/basetemp,NUL chỉopen. SQL54stages/48actoroutcomes từhailượt cuối,4setupfault/183schema cleanup,main13READONLYsnapshot nguyên,cold213/213,current PID+creation/SQLdatadir/shutdown/writersđóng/seal PASS. Modelpin offline/dev-reference,holdoutkhóa;khôngchạy mớiG3/browser/build trongdiff test-docs. P8-03 chờduyệt,G4 chờP8-03–04/rubric;khôngproduction/baseline/Git/CodeGraph changes.

### 0.28. P8-03 — Crash/restart và durable recovery

P8-03 DONE41/51 theo D-31; [hồ sơ/phạm vi P8-04 đề nghị](implementation/p8-recovery.md), [manifest](../evidence/2026-11-14/P8-03/verification-final.json), [SQL/process/fence](../evidence/2026-11-14/P8-03/recovery-matrix.json). Focused04 **16 PASS**, regression05 **996 PASS** cùng testSHA cuối; actual API/worker/MySQL/NLP pin offline/CP-SAT. Trước commit rollback; sau commit/trước ACK replay giữ ticket/jobID/analysis/run receipt/assignment-event-notification. Lease/heartbeat/reclaim/retry/owner-attempt fence và startup BATCH/RESOURCE_RESCAN/SLA từ DB PASS; unique owner/phút/slots kiểm raw SQL/arithmetic độc lập. 98 SQL stages, 54 process executions và 20 crash thực trong hai lượt cuối; số lượt lặp không tăng số scenario.

Run P8-03-20261114-01:mọi runtime/cache/temp/journal mới trên D, P5/P7 prefix remap trong plugin test; main READ ONLY, 242 schema cleanup gồm4 setup faults, 11 main snapshots nguyên21bảng/p4_002/DDL-logic, cold214/214; current PID+creation/tree/listener/datadir xác minh trước stop, writers đóng/seal. Focused01 giữ14PASS/2FAIL/1teardownERROR do warm-up46s vượt readiness45s, verified cleanup exit79; final readiness analysis120s và marker-aware cleanup. Giữ focused03 15PASS/1FAIL reader Windows, regression02 985PASS/11FAIL thiếu alias và lỗi verifier về wakeup; cuối sửa harness, không production. Alias P802/P803 và mọi TEMP/cache/pycache được kiểm trỏ vào attempt05 trước pytest. Không chạy lại runner/evidence cũ. Dot-source storage và dùng helper/run-id riêng; không start DB chính/worker ngoài exact test schema. Production/baseline/holdout giữ; không chạy mới browser/build/G3 trong diff test-docs; G4 chờP8-04/rubric, Git/CodeGraph duyệt riêng.

## 1. Chuẩn bị

- Chạy PowerShell từ thư mục `helpdesk/`.
- Từ 05/11/2026, mở ứng dụng tại `D:\CodexData\.chatgpt-projects\g-p-6ac071b07cb88191927555708c8dd823\helpdesk`. Trước các lệnh bên dưới, chạy `. ./scripts/use-project-storage.ps1 | Out-Null` trong mỗi terminal mới để file tạm và cache của tiến trình nằm trên D; không đổi biến môi trường Windows toàn máy.
- Máy hiện tại đã có `.venv`, Node portable 24.22.2, dependencies và MySQL 8.4.13. Nếu thiếu, tái tạo theo [hồ sơ môi trường](implementation/environment.md), dùng lock hiện có.
- API dùng tài khoản ứng dụng trong `.local/db.json` do P0-02 tạo; không dùng `.local/db-admin.json`. Không in/commit hai file này.
- Mặc định không cần `.env`. Để đổi cấu hình, sao chép [`.env.example`](../.env.example) sang `.env` nếu chưa có; đường dẫn DB tương đối được tính từ `helpdesk/`, không từ thư mục gọi lệnh. CORS nhận JSON array gồm origin cụ thể. Các biến `VITE_*` là công khai với trình duyệt.
- Không chạy lại script khởi tạo DB khi đã có dữ liệu. P0-03 chỉ đọc kết nối, không tạo bảng/seed/migration.

## 2. Chạy

DB đã chạy trên `127.0.0.1:3307` ở lần nghiệm thu. Khi chưa chạy, dùng script hiện có; script từ chối nếu cổng đã có listener:

```powershell
./scripts/start-local-db.ps1
```

Mở PowerShell thứ nhất tại `helpdesk/`, chạy **một** API process:

```powershell
./scripts/start-api.ps1
```

Mở PowerShell thứ hai tại `helpdesk/`, chạy Vite:

```powershell
$env:PATH = "$PWD/.runtime/node-v24.22.2-win-x64;$env:PATH"
./.runtime/node-v24.22.2-win-x64/node.exe ./.runtime/node-v24.22.2-win-x64/node_modules/npm/bin/npm-cli.js --prefix frontend run dev
```

Mở [UI local](http://127.0.0.1:5173/). UI trống gọi `GET /health/ready` bằng `fetch` qua proxy Vite đến API cổng 8000; thông báo thành công chỉ xuất hiện khi API/DB trả đúng trạng thái. Có loading, error và nút thử lại; request timeout sáu giây. Không có dashboard, ticket, login hoặc kết quả nghiệp vụ giả.

Backend: [liveness](http://127.0.0.1:8000/health/live), [readiness](http://127.0.0.1:8000/health/ready), [OpenAPI](http://127.0.0.1:8000/docs). Nếu cổng 8000/5173 đang dùng, kiểm tra tiến trình của mình trước; không tự dừng tiến trình không rõ nguồn gốc. API không tự start DB, model hay worker.

Nhấn `Ctrl+C` trong hai cửa sổ để dừng API/Vite. Nếu cần dừng riêng DB dự án, dùng `./.venv/Scripts/python.exe scripts/stop-local-db.py`; không dừng MySQL80 cũ. Các tiến trình local không được cài làm service tự khởi động.

## 3. Ý nghĩa health và cấu hình

| Endpoint / cấu hình | Hành vi |
| --- | --- |
| `GET /health/live` | 200 nếu API đang phục vụ; không phụ thuộc DB/model |
| `GET /health/ready` | 200 khi `SELECT 1` qua SQLAlchemy/PyMySQL thành công; thiếu/sai config hoặc DB lỗi trả 503, không trả credentials/exception thô |
| `scope=api_database` | Chỉ nghiệm thu khung API/DB. Worker, model, policy trả `not_implemented`, không coi pipeline hoặc G0 sẵn sàng |
| `HELPDESK_DB_CONFIG_FILE` | Mặc định `.local/db.json`, đọc credential riêng đã có, không ghi secret vào URL trong log |
| `HELPDESK_CORS_ORIGINS` | Mặc định hai origin loopback cổng 5173; không wildcard |
| `HELPDESK_API_TARGET` | Proxy Vite server-side, mặc định `http://127.0.0.1:8000` |
| `VITE_API_BASE_URL` | Mặc định rỗng (same-origin qua proxy dev); nếu gọi API trực tiếp phải có CORS origin tương ứng. Đổi biến frontend cần chạy lại Vite/build |

Vite runner thống nhất cả `root` và `process.cwd()` về đường dẫn vật lý để tránh lỗi junction C→D khi build/tối ưu dependency. Production static hosting/SPA fallback chưa triển khai; lệnh build dưới kiểm tra artifact, không tự phục vụ `dist`.

## 4. Kiểm tra lại

```powershell
# Khi API/Vite/DB đang chạy; chỉ đọc DB, lưu kết quả vào evidence P0-03.
./.venv/Scripts/python.exe scripts/check-local-app.py

# Khung health/CORS/error; dùng thư mục test tạm riêng trong workspace.
# Dùng tên mới nếu chạy lại để giữ log của lần trước.
./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=.local/pytest-manual-01

$env:PATH = "$PWD/.runtime/node-v24.22.2-win-x64;$env:PATH"
./.runtime/node-v24.22.2-win-x64/node.exe ./.runtime/node-v24.22.2-win-x64/node_modules/npm/bin/npm-cli.js --prefix frontend run build
```

Bằng chứng: [HTTP/DB](../evidence/2026-11-05/P0-03/integration-results.json), [pytest](../evidence/2026-11-05/P0-03/pytest.log), [build](../evidence/2026-11-05/P0-03/frontend-build.log), [trình duyệt](../evidence/2026-11-05/P0-03/browser-check.md), [kiểm tra bàn giao](../evidence/2026-11-05/P0-03/verification.json). Script ghi lại evidence thuộc P0-03, không chạy các script finalize của P0-02 để ghi đè lịch sử.

## 5. Giới hạn còn giữ

Tại nghiệm thu P0-03 chưa có schema nghiệp vụ/migration/auth. P4 nay bổ sung DB/auth/API theo mục 6; worker và UI theo role chưa triển khai. DB cũ chưa audit vì chưa có connection; DB mới rỗng không cho phép suy ra DB cũ rỗng. P0-04 chuẩn hóa DTO/enum và P0-05 policy/seed là các task tiếp theo; P4-01 mới thực hiện migration.

P2-01 có encoder MiniLM độc lập; P2-02–04 đã bổ sung analyze/reference/rule/policy/information gate có version, xem [hồ sơ model](implementation/nlp-model.md) và [NLP Service/G1](implementation/nlp-service.md). Candidate validation chỉ qua gate 4/40 mẫu (10%), cần giữ giới hạn này khi tích hợp. API chưa nạp model hoặc nối worker; `model=not_implemented` trong health vẫn chỉ thành phần tích hợp chưa có. P3 engine độc lập đã DONE; pipeline API→worker và assignment commit vẫn chờ P5.

Build còn cảnh báo Ant Design `use client` và bundle >500 kB; không chặn P0-03, chưa tối ưu bundle ngoài phạm vi. Lần kiểm tra đầu bị hạn chế truy cập loopback/thư mục tạm trong phiên thực thi; chạy lại kiểm tra local với quyền phù hợp và basetemp trong `.local` đã PASS. Lỗi dev optimizer do junction được sửa tại runner, không đổi lock/dependency.

## 6. Backend P4 — cập nhật 06/11/2026

P4-01–05 đã có schema/auth/API thật; các mô tả chưa có trong phần P0-03 phía trên là lịch sử nghiệm thu khung. Dùng [hồ sơ P4](implementation/p4-backend.md) và [kế hoạch 10](../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) cho trạng thái hiện tại. UI vẫn là khung P0-03; chưa có login/ticket UI P6, chưa worker P5.

Chạy tại `D:\CodexData\.chatgpt-projects\g-p-6ac071b07cb88191927555708c8dd823\helpdesk`, trong mỗi terminal:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
# Nếu MySQL portable cổng 3307 chưa chạy:
./scripts/start-local-db.ps1
# Migration/seed chỉ cho schema dự án đã được audit; không reset dữ liệu:
./.venv/Scripts/python.exe scripts/migrate-and-seed.py
# Khởi động một API process, không khởi động worker:
./scripts/start-api.ps1
```

Nếu cổng 3307 đã có listener, kiểm tra đúng MySQL dự án rồi bỏ qua start-local-db; không dừng tiến trình không rõ nguồn. Không chạy prepare-local-db để thay credentials/datadir của DB đã có dữ liệu. Migration unknown schema phải dừng để backup/clone/mapping, không stamp hoặc xóa bảng. Tài liệu và bằng chứng cũ giữ nguyên trong evidence.

OpenAPI trực tiếp ở `/docs` hoặc `/openapi.json`. Đăng nhập JSON `email/password` qua `/api/v1/auth/token`, đưa access_token vào Bearer. Account demo: requester, requester2, tech2–tech5, supervisor, manager, admin với hậu tố `@helpdesk.demo`. requester2 kiêm Technician 1 do cùng user_id=101 của seed đã chốt. Password ngẫu nhiên và JWT secret chỉ ở file riêng `.local/demo-auth.json`; không sao chép vào log, báo cáo hoặc frontend. Có thể cấu hình HELPDESK_JWT_SECRET ở môi trường; tối thiểu 32 ký tự. Token mặc định 30 phút, không có refresh flow.

Mọi write P4 cần Idempotency-Key; dùng key mới cho hành động mới, giữ key cũ khi retry đúng payload. Supplement gửi expected_version của ticket, resource API dùng resource_version; activate policy dùng row_version. Bổ sung AUTO sau giao là comment; sửa input rõ ràng dùng mode=INPUT và reason, mở review nhưng giữ owner. Không gửi category/skill/estimate qua supplement.

Kiểm tra lại:

```powershell
# Cần MySQL thật và quyền tạo/xóa chỉ schema kiểm thử riêng từ .local/db-admin.json.
./.venv/Scripts/python.exe -m pytest tests/test_p4_mysql.py -q --tb=short
# Smoke tạo API process tạm, đọc DB chính; không ghi ticket hoặc chạy worker.
./.venv/Scripts/python.exe scripts/check-p4-http.py
```

Không chạy lại các script evidence vào cùng tên nếu cần giữ riêng một lần nghiệm thu; chọn thư mục/log mới. `scripts/update-p4-plan.py` chỉ dành cho nghiệm thu có JUnit PASS; không thay việc rà soát tiêu chí. Hồi quy 06/11: 217 PASS (19 P4 MySQL). API readiness vẫn có scope api_database, không chứng nhận pipeline hoặc G3. Policy up; worker/model tích hợp chưa triển khai. Bắt đầu P5 theo điều kiện trong hồ sơ P4 khi được giao; không có tự động chạy P5 khi API khởi động.


## 7. P8-04 — Nghiệm thu chức năng lõi,19/11/2026

P8-04 DONE42/51, G4 đạt chức năng6/6gate,75/100 theo research05 §17; G3 tái nghiệm thu UI/API/worker/MySQL thật. 1058regression02 và3focused04 cùng testSHA cuối PASS. [Test-report](test-report.md), [hồ sơ/phạm vi P9-01](implementation/p8-acceptance.md), [manifest](../evidence/2026-11-19/P8-04/verification-final.json).

Run `P8-04-20261119-01`: dot-source storage rồi remap TEMP/TMP/cache/pycache/NLP test aliases P802/P803/P804 vào `.local/p8-04-20261119-01`; basetemp riêng từng lượt. Exact MySQL test schema mới, migration/seed chỉ trong schema run; main READ ONLY/fingerprint trước-sau. Cold backup mới215file dưới `.local/backups/p8-04-20261119-01` giữ hash; không restore/reset main hoặc sửa migration cũ. Model pin offline/dev-reference, holdout chỉhash/no parsing/prediction/tuning.

Lệnh đã chạy: `run-tests.ps1 -Attempt 04`, `run-tests.ps1 -Attempt 02`, `run-setup-faults.ps1`, `run-live.ps1` và browser driver/scenario/permission trong evidence run. Đây là harness/evidence lịch sử có guard tồn tại; không chạy lại cùng run-id hoặc ghi đè file. Lượt mới phải có phạm vi/run-id mới và rà các đường ghi trước chạy. Node24.22.2 chạy TypeScript strict/noEmit theo tsconfig và Vite config hiện hành; Vite cache/dist được override vào runtime run, không đổi source/dependency.

Trình tự đóng: browser identity PID/executable/profile/creation/listener→Browser.close; gửi finish cho live harness→stop đúng child handles→finally drop exact schema→READ ONLY main audit; MySQL current config/tree/creation/listener/SQL datadir→shutdown êm; kiểm PID+creation writers và cổng; giữ read handles chặn ghi log/JSONL trước seal manifest. Không dừng process lạ. Giữ mọi lượt lỗi và giới hạn audit chỉ process run.

NLP-QUAL-01/ENGINE-QUAL-01 OPEN, ARCH-01 IN_PROGRESS, INV-02 legacy DB limitation giữ. G4 không thay P9/G5/P10/G6 hoặc chất lượng vận hành. P9-01 chỉ bàn giao để duyệt; chưa mở holdout, Git commit/push hoặc CodeGraph.

## 8. P9-01 — Protocol và CLI đánh giá,19/11/2026

P9-01 DONE43/51 theo D-33; chỉ dev/validation, model pin offline và CP-SAT hiện hành. [Protocol/metric/phạm vi P9-02](implementation/p9-protocol.md), [CLI README](../experiments/p9-evaluation-v1/README.md), [config](../experiments/p9-evaluation-v1/config/protocol-v1.json), [frozen manifest](../experiments/p9-evaluation-v1/manifests/frozen-v1.json), [evidence seal](../evidence/2026-11-19/P9-01/verification-final.json). 222regression PASS gồm31protocol;252engine-gold outcomes/20oracle,28pipeline simulation/42238dispatch,CLI replay/drift/protected3579 PASS trên source cuối. P9-02/holdout cần duyệt riêng. Candidate production giữ nguyên cả bytes/hash/status lịch sử; manifest experiment khóa candidate đó riêng.

Chạy trong `D:\test\official project\helpdesk`, PowerShell mới dot-source `scripts/use-project-storage.ps1`; đặt `PYTHONDONTWRITEBYTECODE=1`. CLI trong experiment tự chuyển TEMP/cache về `.local/p9-01-20261119-01`, chỉ CPU/local files, không tải package/model hoặc dùng DB/API/worker. Ví dụ kiểm drift: `./.venv/Scripts/python.exe -B experiments/p9-evaluation-v1/src/freeze.py check`. Tái chạy theo README với output/run-id **mới** trong experiment/runs; existing outputs và frozen manifest bị guard chặn ghi đè. `run_nlp.py --split dev|validation`, `run_engine.py`, `run_pipeline.py --predictions <run-nlp>/predictions.json` kiểm cùng lock_id/receipt; `summarize.py` tổng hợp engine và `simulate_sla.py --input <raw.json.gz>` tính lại SLA từ raw jobs. Không có quyền parse holdout qua các lệnh này.

Ba tầng tách riêng; Random0–9/mean/population std/support; cùng gate/policy/resources/order/tie. Simulator completion→ca→arrival→scan→dispatch→start, non-preemptive/ngoài ca dừng rồi tiếp tục owner; review/unassigned đến hạn trong SLA denominator, future due censored/missing deadline riêng. Cold fresh-process import/load/first inference tách warm10probe; status/failure/runtime luôn giữ. Script kiểm cuối không cập nhật candidate/hash để vượt drift.

Evidence `evidence/2026-11-19/P9-01`, backup `.local/backups/p9-01-20261119-01`; harness `invoke.ps1` có guard ngoài phạm vi ghi/network, byte-only holdout audit. Đây là harness/evidence của run hiện tại; không chạy đè log/source snapshots/run-id cũ. Giữ mọi lỗi và preliminary artifacts; đóng Python/log writers trước seal. NLP-QUAL-01/ENGINE-QUAL-01 OPEN, INV-02/ARCH-01 giữ; G5/G6 chưa đạt. Không Git commit/push/CodeGraph.

## 9. P9-02 — NLP final holdout,19/11/2026

P9-02 DONE44/51 theo D-34; [hồ sơ/kết quả/phạm vi P9-03 đề nghị](implementation/p9-nlp.md), [manifest seal](../evidence/2026-11-19/P9-02/manifest.json). Phê duyệt chỉ inputs.jsonl và labels.locked.jsonl để NLP độc lập; adapter/read-authorization riêng trong evidence, frozen source/config/manifest P9-01 nguyên bytes. Holdout đã đánh giá/đã xem; không tune rồi báo lại như test độc lập. Quyền này không mở P9-03/P9-04.

Chạy tại `D:\test\official project\helpdesk`; dot-source storage trước runtime, rồi `evidence/2026-11-19/P9-02/invoke.ps1` remap mọi cache/temp vào `.local/p9-02-20261119-01`. Model CPU4threads pin offline; explicit reference cache mới theo attempt. `run-nlp-holdout.py check --out <new.json>` kiểm frozen code/data/environment trước model; `evaluate --out evidence/2026-11-19/P9-02/runs/<new>` inference; `aggregate --predictions <evaluation>/predictions.json --out <new>` chỉ replay metric. Dùng Name/output mới, giữ log/source/failed attempts; không chạy đè run cũ. Lệnh đầy đủ và exit/PID/elapsed ở `command-*.json`.

27reader/ID/projection/failure/oracle tests PASS không parse holdout; actual evaluation60/60 ID unique/khớp đủ, labels đọc sau predictions,0inference/benchmark failures; replay và independent arithmetic PASS mọi field,4184protected hashes/P9-01frozen/candidate/production/history nguyên. Category accuracy bảo thủ7/60=11,67%, conditional7/56=12,5%, macro-F1=.1236897; skill exact7/56/micro-F1=.1694915;information và auto-ready5/60,review55/60,selective0/5/unsafe0/10. Nullgold4/support/denominator/confusion/errors đầy đủ, không che kết quả thấp. NLP-QUAL-01 OPEN; ENGINE-QUAL-01/INV-02/ARCH-01 giữ, G5/G6 chưa đạt.

Cold import/hash/load/reference/first inference tách warm1+10probe, không cold-disk claim; warm probe mean48,776ms/p9570,556ms và full60sample mean48,898ms/p9572,828ms trên máy đã pin. Preparation đầu lỗi UTF-8 PowerShell trước execution được giữ; sửa harness ASCII rồi PASS. Backup `.local/backups/p9-02-20261119-01`; logs/JSONL và current writer identities kiểm sau đóng trước seal. Audit chỉ run-owned Python, optional IPv6 loopback probe bị chặn; không DB/API/worker/browser, Git commit/push hoặc CodeGraph. Scope P9-03 trong hồ sơ cần duyệt riêng.

## 10. P9-03 — Engine development gold, 20/11/2026

P9-03 DONE, 45/51 theo D-35; [hồ sơ, kết quả và phạm vi P9-04 đề nghị](implementation/p9-engine.md), [manifest](../evidence/2026-11-20/P9-03/manifest.json). Giữ nguyên engine, bốn baseline, validator và frozen protocol trên 16 dispatch/review scenarios cùng 2 counterexample P3. Đây là **development gold đã dùng trong phát triển**; không gọi là engine holdout độc lập mới. Tám command/commit cases ngoài phạm vi engine. Cùng snapshot, gate, policy, resources, order/tie, horizon 240 phút, solver 2 giây/1 worker, weights 9/3/1 và Random seeds 0–9. Mỗi scenario độc lập reset state; PRNG/cursor giữ đúng qua SLA rebuild, regression kiểm thêm multi-batch.

Chạy từ `D:\test\official project\helpdesk`; PowerShell mới dùng `evidence/2026-11-20/P9-03/invoke.ps1 -Name <new> -PythonArguments @(...)`, dot-source storage và remap cache/temp/basetemp sang `.local/p9-03-20261120-01`. `run-engine-gold.py check --out <new.json>` kiểm frozen/environment trước engine; `evaluate --out evidence/2026-11-20/P9-03/runs/<new>` đánh giá; `replay --evaluation <run> --out <new.json>` tái tổng hợp; `drift --out <new.json>` chỉ thay inventory bản sao trong bộ nhớ. `review.py --evaluation <run> --out <new.json>` kiểm độc lập gate/hard pairs, baseline trace/PRNG/cursor, SLA projection/rebuild, objective/bound/enumeration, metric/count/support/report và integrity. Logs/outputs/source snapshots có guard không ghi đè. Bộ report/seal pin lượt bàn giao 01; không chạy đè `report.py` hoặc reseal manifest cũ. Rerun cần artifact/report/seal run-id mới.

252 outcomes/274 attempts gồm 20 OPTIMAL và 254 NOT_APPLICABLE; 0 hard violations/failures, 20 oracle checks PASS. Final regression 182 PASS gồm 19 harness + 132 assignment + 31 protocol tests. Replay, drift, final hash/environment, independent-review-02 (kể cả CSV 252 rows), 4288 protected files, backup và writers/seal PASS. Tests-01 có 18 PASS/1 FAIL do so sánh float tuyệt đối; giữ source/log/XML, tolerance chỉ cho trường float. Raw coverage: OR 11/26, RR/Least 13/26, Skill 12/26; weighted: OR 51/85, RR/Least 45/85, Skill 42/85. Random suite seed mean raw 46,1538% ± 2,9792 điểm%, weighted 55,0588% ± 5,0410 điểm%. Hồ sơ/raw/CSV có đủ by-priority, fit, util, status, runtime, support/null và các trường hợp tốt/bằng/kém.

Waiting created→proposed assignment chỉ tại snapshot, chưa commit/follow-up; thiếu `ready_at` → N/A, pending age giữ riêng. SLA projection là risk proxy. Full assignment timer tách solve/greedy selection và enumeration; fresh-process hash/import riêng, không cold-disk hoặc operational claim. ENGINE-QUAL-01 OPEN: tái lập tradeoff weighted/raw và projection OR 1/2 so RR/Least 2/2. Frozen/candidate/production và kết quả NLP holdout nguyên vẹn; NLP-QUAL-01/INV-02/ARCH-01 giữ, G5/G6 chưa đóng. Backup `.local/backups/p9-03-20261120-01`; evidence seal trước DONE, manifest cuối pin 3 tài liệu. Python writers/PID-creation và read handles chặn ghi log đã kiểm. Audit chỉ Python thuộc run, 0 holdout decode; không DB/API/worker/model/Git/CodeGraph. P9-04 cần duyệt riêng adapter/cohort, đúng hai holdout path/hash, manifest và simulation theo hồ sơ.

## 11. P9-04 — Pipeline/SLA mô phỏng, 20/11/2026

P9-04 DONE, 46/51 theo D-36; [hồ sơ, kết quả và phạm vi P9-05 chờ duyệt](implementation/p9-pipeline.md), [manifest](../evidence/2026-11-20/P9-04/manifest.json). Tái dùng predictions P9-02 nguyên vẹn; đúng hai holdout file/hash được duyệt chỉ để dựng cohort/truth. [Adapter manifest](../evidence/2026-11-20/P9-04/adapter-manifest-01.json) pin source/ID mapping/60ID/30nhóm/window/batch/config/resources trước chạy. Giữ nguyên frozen simulator/engine/bốn baseline và Random0–9, PRNG/cursor xuyên batch; không inference hoặc tuning.

Từ `D:\test\official project\helpdesk`, PowerShell mới chạy `evidence/2026-11-20/P9-04/invoke.ps1 -Name <new> -PythonArguments @(...)`; wrapper dot-source storage rồi remap mọi cache/temp sang `.local/p9-04-20261120-01`. `run-pipeline-holdout.py check --out <new.json>` kiểm parent/predictions/hai holdout/environment; `pin --out <new-manifest.json>` parse hash-bound đúng hai file và tạo cohort/mapping; `evaluate --manifest <pinned> --out evidence/2026-11-20/P9-04/runs/<new>` chạy; `replay --manifest <pinned> --evaluation <run> --out <new.json>` tính lại SLA từ raw jobs; `drift --manifest <pinned> --out <new.json>` thử tamper bản sao trong bộ nhớ. `review.py --manifest <pinned> --evaluation <run> --out <new.json>` kiểm độc lập. `report.py --evaluation <run> --out <new-report-dir>` tạo bảng/CSV/comparisons/errors. Dùng tên mới, không ghi đè manifests/logs/source snapshots. Review/report/seal bàn giao hiện pin report-01/evaluation-01; rerun cần artifact/review/seal riêng, không reseal manifest cũ.

14simulation/1190dispatch/3402events; mọi phương pháp assigned/finished5/60, weighted29/324, review/pending55. SLA missed **mô phỏng**53/58 gồm53review/unassigned chưa finish; due assigned0/5missed, due unassigned nonreview0/0→N/A. Missing deadline2, future-censored0, missing duration6, missing gold priority2, P1weighted-excluded2; không bỏ mẫu hoặc bịa truth. Assigned/ready waiting mean8,2833phút,p9541,0833,support5; pending censored55IDs riêng. Fit0,6/support5; mean snapshot max/std/range util0,442255/0,186730/0,442255 bằng nhau giữa phương pháp. Random seed mean±std coverage8,3333%±0,weighted8,9506%±0,SLA91,3793%±0; support10, không suy tương đương tổng quát.

85OPTIMAL/1105NOT_APPLICABLE,1190COMPUTED,0hard violations/exception/no-solution quan sát. Full dispatch mean OR6,1574ms, RR3,3646, Least4,1491, Skill4,8642, Random seed-mean3,6743±0,4860; solve/selection và simulation wall tách, không cold-disk hoặc vận hành claim. Final181tests gồm18harness+132assignment+31protocol PASS; independent full event/work/pause/owner/non-preemption/reservation/snapshot/choice-state/SLA-metric/CSV/replay/drift/4454protected/2backup/writers-seal PASS. Hai warning dependency bool inversion giữ; không failed Python command, không nâng package.

Đây là synthetic holdout đã xem ở P9-02, zero NLP delay và NO_MANUAL_INTERVENTION;55review giữ tới cuối, không dự báo SLA doanh nghiệp. NLP-QUAL-01/ENGINE-QUAL-01 OPEN; cohort này không cho thấy lợi ích OR về coverage/SLA, P9-03 counterexamples giữ. Frozen/P9-02/P9-03/candidate/production nguyên, ARCH-01/INV-02 giữ. Backup `.local/backups/p9-04-20261120-01`; evidence seal trước DONE, manifest cuối pin ba tài liệu. Audit chỉ Python thuộc run; decode events chỉ hai path/hash đã duyệt, writers/PID-creation/read handles kiểm trước seal. Không model/DB/API/worker/Git/CodeGraph. P9-05 tổng hợp bảng/hình, lỗi/tradeoff/RQ và derived artifacts đã seal cần duyệt riêng; G5/G6 chưa nghiệm thu.


## P9-05 — Tổng hợp ba tầng kết quả đã seal (20/11/2026)

Phạm vi D-37 và [hồ sơ kết quả/RQ/G5 đề nghị/P10-01 scope](implementation/p9-results.md). Evidence `evidence/2026-11-20/P9-05`, aggregate cuối `runs/P9-05-20261120-aggregate-02`, figures cuối `figures-04`; backup `.local/backups/p9-05-20261120-01`, runtime/cache/temp `.local/p9-05-20261120-01`. Chỉ đọc sealed P9-02/P9-03/P9-04 và evidence chức năng P8-04 đã kiểm hash/provenance. Không decode holdout/inference/solve/simulation/ablation mới hoặc cài dependency.

Từ PowerShell tại helpdesk, wrapper `invoke.ps1` tự dot-source storage rồi trỏ cache/temp về runtime P9-05 trên D:. Tất cả tên lệnh/output phải **mới**, không chạy đè các run đã seal. Các mẫu lệnh sau phục vụ review/tái tổng hợp trong phạm vi được duyệt, không tạo thực nghiệm mới:

```powershell
& ./evidence/2026-11-20/P9-05/invoke.ps1 -Name '<new-preflight>' -PythonArguments @('evidence/2026-11-20/P9-05/aggregate-results.py','check','--out','evidence/2026-11-20/P9-05/<new-preflight>.json')
& ./evidence/2026-11-20/P9-05/invoke.ps1 -Name '<new-aggregate>' -PythonArguments @('evidence/2026-11-20/P9-05/aggregate-results.py','aggregate','--out','evidence/2026-11-20/P9-05/runs/<new-run-id>')
& ./evidence/2026-11-20/P9-05/invoke.ps1 -Name '<new-replay>' -PythonArguments @('evidence/2026-11-20/P9-05/aggregate-results.py','replay','--run','evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02','--out','evidence/2026-11-20/P9-05/<new-replay>.json')
```

Không dùng `-m pytest` cho wrapper: entrypoint là chuỗi `pytest`. Focused tests đã chạy `pytest -q evidence/2026-11-20/P9-05/test_results_aggregation.py --basetemp=.local/p9-05-20261120-01/pytest-final-03 -p no:cacheprovider --junitxml=evidence/2026-11-20/P9-05/tests-final-03.xml`: 12PASS. Figures dùng `render-figures.py --run <aggregate> --out <new-figures>` với `-Interpreter Plot` (ReportLab Charts có sẵn trên Python bundle riêng), rồi `rasterize-figures.py --figures <new-figures>` và `--verify` qua Sharp có sẵn. Không cài thêm package vào venv frozen. `review.py --run <aggregate> --figures <figures> --out <new-review>.json` kiểm arithmetic/CSV/57bar values-SVGgeometry-PNG/provenance/protected inventory. `verify-documents.py --out <new-doc-check>.json` kiểm link/inventory/32comparison cells/RQ/figure QA/history. Các receipt/source snapshots/log/audit/child Node exit được giữ theo tên command.

14 cặp CSV/JSON, 3.022 data rows; 5 SVG/5 PNG, 5 RQ và 53 NLP error/unadjudicable records. Source-run/count/denominator/support/unit trong từng bảng/hình. Random population std qua10seeds đúng cấp scenario/suite/simulation, không lấy3.022rows làm sample size. N: routed accuracy7/60,macro-F1.1236897275,auto5/60,review55/60,selective0/5,unsafe0/10;khôngthay metric bằng raw ranking. E là development gold16+2,ORraw11/26/weighted51/85 vsRR-Least13/26/45/85;Randomraw46,1538%±2,9792điểm%/weighted55,0588%±5,0410;counterexamplesweighted/rawvàprojectionlossgiữ. P:mọimethod5/60assigned,29/324weighted,53/58missedmôphỏng;55review/pendinggiữ,2missingdeadline/6missingduration/0futurecensored;runtimeORcaohơnkhôngcóưu thếcoverage/SLA.

RQ-04 chưa có controlled ablation tách skill/load/risk, chỉ kết luận cấu hình/counterexamples đã kiểm. RQ-05 dùng historical10AT/19mapping/assertion/actual-JUnitPASS, không rerun DB/UI; simulation NO_MANUAL_INTERVENTION không ước lượng hiệu quả can thiệp Helpdesk. NLP-QUAL-01/ENGINE-QUAL-01 OPEN; INV-02/ARCH-01 giữ. Synthetic holdout60/30nhóm đãxem ởP9-02 vàengine developmentgold khôngchứngminhchấtlượngvậnhành.

12tests/replay/independent aggregation/figure pixels/links/4620protected hashes/2backup PASS. Giữ tests-final02 launcherFAIL vàdocument-check01 forward-linkFAIL; các lượt sửa tests-final03/check02 PASS, không xóa log/source/exit1. Figures01–03 là các bản QA lịch sử, final04 nền trắng/legend/title vừa khung. Seal Evidence sau đóng Python/Node writers/PID-creation/read handles; sau đó mới ghi DONE47/51 và seal Final gồm ba tài liệu. G5 có đề nghị nghiệm thu riêng trong hồ sơ, chưa tự đóng; P10-01 phạm vi báo cáo5chương/sơ đồ chờ duyệt. G6/Git commit-push/CodeGraph vẫn riêng; không DB/API/worker/model hoặc thay frozen/baseline.

P9-05 seal addendum: Final attempt01 FAIL ở guard trạng thái vì PowerShell5 đọc sai dấu gạch dài trong UTF-8 script không BOM; evidence seal/hash/data checks vẫn nguyên. Giữ `seal.ps1` và error text, tạo `seal-final-v2.ps1` dùng ASCII/[char]0x2014 và kiểm lại đầy đủ trước manifest. Một read-only preparation command dùng `$PSScriptRoot` rỗng cũng được ghi trong `seal-addendum-01.json`; sửa dùng workspace `$PWD`, không có write trong lệnh lỗi. Các lỗi này không phải thí nghiệm mới hoặc lỗi kết quả nghiên cứu; final manifest giữ toàn bộ lỗi đã xử lý.


## P10-01 — Báo cáo năm chương, sơ đồ và nghiệm thu G5 (20/11/2026)

Theo D-38, người dùng nghiệm thu G5 ở mức có kết quả nghiên cứu được kiểm chứng theo file10 và đầy đủ giới hạn P9-05. Theo D-39, P10-01 tạo [bản nguồn Markdown năm chương](report/README.md), references và10cặpMermaid/SVG; [hồ sơ/kiểm chứng/phạm viP10-02 đề nghị](implementation/p10-report.md). Các mục P0–P9 ở trên giữ lịch sử; trạng thái mới theo file10.

Số liệu tái dùng P9-05 đã seal, phân biệt NLP synthetic holdout, engine development gold và SLA mô phỏng NO_MANUAL_INTERVENTION. Giữ kết quả thấp, weighted/raw tradeoff, projection loss, RQ-04 thiếu controlled ablation và RQ-05 chức năng tách hiệu quả con người chưa đo. NLP-QUAL-01/ENGINE-QUAL-01 OPEN, INV-02 và ARCH-01 IN_PROGRESS giữ; G6 chưa nghiệm thu. Worker và các service lifecycle/dispatch/reassign còn guard schema test, chưa nghiệm thu production.

P10-01 chỉ kiểm tài liệu/metadata trong bộ nhớ, không start DB/API/worker/model hoặc rerun P9. [Integrity/backup đầu phiên](../evidence/2026-11-20/P10-01/baseline.json) kiểm P9-05/frozen/candidate trước ghi; backup 3 file `.local/backups/p10-01-20261120-01`; runtime/temp/cache `.local/p10-01-20261120-01` trên D. [Đính chính có phê duyệt](../evidence/2026-11-20/P10-01/p9-results-correction.json) chỉ câu đảo P10-02/P10-03 cuối mục8 p9-results, giữ old/new hash và backup bytes; không sửa manifest/evidence P9-05 lịch sử.

Harness P10-01 ở `evidence/2026-11-20/P10-01/`; không chạy đè command/output đã seal. Wrapper `invoke.ps1` dot-source storage, trỏ runtime riêng D rồi chạy Python với log/source snapshot/audit open/receipt. `survey.py` chỉ import metadata và so migration trong bộ nhớ; `check-numbers.py` kiểm sealed tables/provenance/cell và arithmetic. Không chạy lại prepare/correction/governance/assembler trên artifact đã có. Renderer dùng Graphviz WASM/Sharp sẵn có; nguồn Mermaid và SVG native, không cài Mermaid.js. [Visual QA](../evidence/2026-11-20/P10-01/visual-qa.json) và so pixel/geometry chữ trên 10 SVG; render01 lỗi nhãn được giữ, render02 sửa.

[Content check cuối](../evidence/2026-11-20/P10-01/content-check-final.json), [integrity](../evidence/2026-11-20/P10-01/integrity-final.json), [writers](../evidence/2026-11-20/P10-01/writers-final.json), [seal](../evidence/2026-11-20/P10-01/manifest.json) pin bản cuối; P10-01 chỉ DONE48/51 khi các kiểm chứng đủ. Các kết quả 1058 PASS và P9 tests trong báo cáo là evidence lịch sử, không phải test mới P10-01.

Bước cần duyệt tiếp: **P10-02 = cài mới, seed, model cache, migration, backup/restore** theo file10, dependency P8-04 DONE. Scope hữu hạn ở p10-report mục8: runtime sạch/dependencies/model offline/schema thử riêng/SQL backup-restore/smoke/ownership-cleanup/log-manifest. Không chạy nguyên trạng migrate-and-seed.py vì pin helpdesk_dev và ghi evidence P4. **P10-03 = đóng gói source, data/config, hướng dẫn, bản nộp**, phụ thuộc P10-01/P10-02. P10-04 slide/diễn tập, G6, Git commit/push và CodeGraph riêng; chưa thực hiện trong P10-01.

P10-01 đã hoàn tất và ghi DONE48/51 sau evidence seal; manifest bàn giao khóa báo cáo/sơ đồ/tài liệu cuối. G5 nghiên cứu theo D-38; G6/P10-02–04 chưa nghiệm thu.


## P10-02 — Cài sạch/restore/demo10, D-40, checkpoint20/11/2026

IN_PROGRESS;48/51 giữ. [p10-install](implementation/p10-install.md), [hướng dẫn demo](demo.md), [evidence](../evidence/2026-11-20/P10-02/baseline.json). Scope p10-report§8 và bổ sung người dùng đã duyệt; source/config/lock/migration/frozen không đổi, runtime/backup D riêng.

Đã thực chạy: integrity P10-01/frozen244/candidate13/model11/env71 khớp, baseline5682/backup bytes3; copy source261/model11/toolchain pin/cache npm497, venv mới; npm ci offline91package và build Node24.22.2/npm11.19.1 exit0; cold backup mới250file/current ownership/no unknown stop; demo static6PASS/4MySQL SKIP. Giữ frontend attempt01/02 FAIL và03 byte-log PASS; không đổi nhãn log cũ.

Thiếu71wheel offline; [danh sách URL/SHA256/bytes](../evidence/2026-11-20/P10-02/artifact-download-proposal.md) chờ duyệt theo điều kiện người dùng. Chỉ đọc metadata, chưa tải wheel; backend sạch/migration/seed/reseed/restore/model/API/UI/worker/demo runtime chưa chạy. Không coi venv tạo được, model copy hoặc frontend build là nghiệm thu toàn task.

Harness mới prepare-demo.py/demo-tickets.json/test_demo.py dưới evidence P10-02 giữ nguyên10nội dung showcase và public logic. Bản prepared chạy lại chỉ đọc/so row-DDL, giữ thao tác người chấm; partial setup fail closed, reset có kiểm soát dùng schema thử mới thuộc run. Credential ở private local; không source/report/log/gói giao. Phiên bản harness này chưa có acceptance MySQL.

Sau artifact được duyệt: cài lock hoàn toàn offline; kiểm mainREADONLY/owned exact schemas, p4_002/metadata, seed2lần; logical backup/restore row-DDL-FK-index-generated-owner-dedupe-audit; normalAUTO+demo10 và UI/API/worker/model offline trên sạch/sau restore, setupfault cleanup và PID/creation/executable/port/datadir; đóng writers/kiểm protected-frozen-candidate-old evidence rồi seal nghiệm thu. Chỉ khi đủ mới DONE49/51. P10-03 scope dự kiến ở p10-install§8, chưa đóng gói; G6/Git/CodeGraph riêng.


## P10-02 — Nghiệm thu cài sạch, demo10 và restore (20/11/2026)

P10-02 DONE49/51 sau D-40/D-41; mục checkpoint phía trên được giữ làm lịch sử. [Kết quả và hướng dẫn hiện hành](implementation/p10-install.md#9-nghiệm-thu-p10-02-tiếp-nối--20112026), [demo](demo.md#p10-02-đã-nghiệm-thu--phiên-bản-hiện-hành-sau-checkpoint), [verification](../evidence/2026-11-20/P10-02/acceptance-verification.json), [seal/manifest](../evidence/2026-11-20/P10-02/acceptance-manifest.json).

Đã tải đúng71wheel proposal SHA25664995575eb9653fb7607e8a0f0f04dda9c08ac7c3269493e7758243e43deb4a9, kiểm hash/known size trước cài. Ngoại lệ download-r2 chỉ đúng URL Torch đã duyệt, có backup/diff/preflight; không đổi lock/URL/version/hash. Venv bootstrap mới → install.py/offline requirements `--no-index --only-binary=:all: --require-hashes --no-deps`; riêng pip force-reinstall từ wheel đã duyệt;71version và pip check sau runtime PASS. npm ci offline91package checkpoint giữ, build cuối pin exit0. Bản cài `.local/p10-02-20261120-01/installation/helpdesk`; temp/cache/log/private đềuD.

Runtime dùng cold clone251file trong bản cài, kiểm SHA/current ownership trước start, không start DB chính gốc; original251bytes hashes và main clone READ ONLY row/DDL trước-sau bằng nhau. Chỉ hai exact schema run; Alembic p4_002/21bảng/32FK/metadata/reseed không drift/trùng; logical dump private → restore schema mới có cùng row/count/hash/DDL/FK/index/generated/unique/dedupe/audit.4setupfault cleanup PASS; unknown MySQL6032/7472 giữ PID/creation. Schema thử và process run đã cleanup, cổng3307/8000/5173/9225rảnh, writers0 trước seal.

Phiên bản đã kiểm: prepare-demo-resume-03.py/test_demo-resume-03.py; JSON10text nguyên,10PASS/0SKIP sạch và10PASS/0SKIP restore, gồm4ca MySQL trước SKIP. Reentry giữ toàn bộ row/DDL và comment người chấm, partial fail closed. Hai normal smoke11/12 nằm ngoài10demo: real model offline→AUTO COMMITTED→accept/start/resolve/close, không manual validation. UI5role mỗi lượt/16PNG/CDP/API trace và SQL oracle độc lập owner/skill/ca/phút/slots PASS. Worker model warm1,0failure; SLA_SCAN tắt trong smoke, không nhận nghiệm thu SLA hoặc chất lượng vận hành mới.

Frontend Vite chỉ proxy /health: đặt `VITE_API_BASE_URL=http://127.0.0.1:8000` trong environment/.env.local của bản cài riêng trước dev/build; không có secret ở biến VITE. Mỗi shell dot-source scripts/use-project-storage.ps1; API qua scripts/start-api.ps1, Node portable pin, worker exact test schema/private paths đúng APP_ROOT. Không chạy nguyên trạng scripts/migrate-and-seed.py vì script đó pin helpdesk_dev/evidenceP4. Runner nghiệm thu đã seal có run/schema/output cố định, không chạy lại đè; lượt mới cần đích mới trong phạm vi được giao. Credential/dump/profile/cache/venv/model binary không thuộc source giao.

Ba file showcase đổi trước continuation được backup/ghi nhận, không restore đè; hai PID session cũ không còn trong snapshot đầu. Giữ mọi checkpoint/lỗi/diff/traceback/deprecation. Frozen244/candidate13/model11/source/config/lock/migration/evidence cũ khớp; audit mạng chỉ run-local, không toàn hệ thống. NLP-QUAL-01/ENGINE-QUAL-01 OPEN, INV-02/ARCH-01/RQ-04 giữ. P10-03/P10-04/G6/Git commit-push/CodeGraph chưa thực hiện.


## P10-03 — Wrapper portable của bản giải nén

[Hồ sơ bàn giao](implementation/p10-package.md), D-42 ngày21/11/2026. Archive source và artifact offline riêng có MANIFEST.json SHA256; README/package/HUONG_DAN.md trong archive là điểm vào cài/chạy/dừng/backup-restore. Wrapper package/helpdesk.ps1 nhận source từ vị trí script và OfflineRoot/RuntimeRoot/RunId mới trên D, không tái dùng runtime P10-02.

Verify trước install; install dựng venv/node_modules/cache/datadir mới từ71wheel/91tarball/11model/two tool archives đã xác minh. Demo thực thi migration/seed/reseed/public transitions/normalAUTO/UI, logicalbackup/restore exact schema và cleanup. Credential sinh riêng ở private, không copy rawdump hoặc .local vào archive. Dot-source storage từ chính bản cài trước build/test; mọi temp/cache/log ở run mới trên D. Giữ source/config/lock/migration/candidate/frozen và evidence lịch sử; hash/ownership lệch thì dừng, không sửa guard hoặc dừng unknown process. P10-03 chưa thay nghiệm thu G6/P10-04.


### P10-03 đã nghiệm thu từ archive

[Hồ sơ P10-03](implementation/p10-package.md#6-nghiệm-thu-từ-bản-giải-nén-và-bản-bàn-giao-cuối):cài mới offline/runtime03,demo03 10PASS0SKIP sạch và10PASS0SKIP restore,normalAUTO/UI5role mỗi lượt/backup-restore/oracle/setupfault4/cleanup PASS. Password/root/JWT mới chỉ ở runtime private. Lượt lỗi01 được giữ;source/config/lock/migration/candidate/frozen gốc vàdrift main/showcase đầu phiên không bị ghi đè. Archive cuối cómanifest toàn nội dung;dùng README/package/HUONG_DAN.md và run-id/runtime mới,tránh harness đường cố định. P10-03 DONE50/51;P10-04/G6 vàquality/ARCH giữ riêng.


## P10-04 — Slide và diễn tập từ archive đã seal,21/11/2026

Đây là addendum hiện hành, các checkpoint/nghiệm thu phía trên giữ lịch sử. [Hồ sơ diễn tập](implementation/p10-rehearsal.md), [bộ PowerPoint/preview/lời dẫn/Q&A](../../outputs/P10-04-20261121-01/README.md), [kịch bản8cảnh](../../outputs/P10-04-20261121-01/kich-ban-dien-tap.md), [actual/source/time](../../outputs/P10-04-20261121-01/rehearsal-results.json), [bảng trình G6](../../outputs/P10-04-20261121-01/G6-crosswalk.md).

Lượt mới chạy từ outputs/P10-04-20261121-01/extracted/{source,offline}; runtime thành công helpdesk/.local/p10-04-20261121-01/runtime-02. Installer wrapper nguyên P10-03, run-id p10-03-p10-04-20261121-02 giữ prefix guard; metadata actual_task=P10-04, created_for=P10-02 chỉ compatibility. Controller bổ sung ở P10-04, không sửa package/source. Cài offline/p4_002/seed-reseed/model11/API/UI/worker/two schemas/restore và cleanup có receipt; controller đã dừng sau lượt kiểm, không coi5173 còn live thường trực.

10PASS0SKIP mỗi lượt sạch/restore; normalAUTO2lượt tớiCLOSED, UI5role/lượt/SQLoracle21bảng32FK. Cảnh kỹ năng hiếm, queue-release, unable/reassign, SLA/stale/restart và nghiên cứu có phần minh chứng bằng evidence lịch sử đã kiểm; full transition của review/reopen không được gọi là live mới chỉ từ ảnh trạng thái. Thời gian thực trong JSON là automation hoặc artifact review, không là thời gian nói của con người.

Muốn chạy lại phải dùng RuntimeRoot/run-id mới và điều phối riêng trong vùng P10-04 được cho phép, giữ guard/no-overwrite/ownership/exact schema/network fence. Không chạy lại script hồ sơ vào runtime01/02 hoặc sửa marker để reuse datadir. Credential ở private bản cài, không đưa vào CLI/report; main DB chỉ đọc, cleanup cả setupfail và chỉ stop process thuộc run. Wrapper stop là cooperative request với đúng RuntimeRoot, chờ finally/receipt. Không reset showcase hoặc DB chính để tái tạo trạng thái.

Deck20slide v3/11native table/20notes đã xem toàn bộ, finalizer0warning và numericCSVcheck. Không có native Office/projector test; tập nói/thiết bị trình chiếu vẫn cần người trình bày thực hiện. Giữ NLP-QUAL-01/ENGINE-QUAL-01 OPEN, RQ-04 thiếu ablation, INV-02/ARCH-01 và test-schema guard. G6 trình riêng, chưa tự đóng, không Git commit/push hoặc CodeGraph.

## D-50 — chạy riêng rehearsal trước cutover main, 02/12/2026

Hướng dẫn mới ở [hồ sơ intake promotion](implementation/intake-promotion.md)
và [demo](demo.md#d-50--bản-rehearsal-structured-intake-02122026).
UI5175/API53901/MySQL50317 dùng bản sao main12 ticket; 5173/5174 và DB nguồn giữ nguyên.

```powershell
cd "D:\test\official project\helpdesk"
./scripts/start-main-intake.ps1 -Rehearsal
./scripts/stop-main-intake.ps1 -Rehearsal
```

Chỉ dùng runtime đã chuẩn bị, exact pin/schema/datadir/migration/candidate; không
khởi tạo lại datadir có sẵn. Stop xác minh PID/creation/child và dùng worker stop
file + SQL SHUTDOWN, không kill process theo mỗi tên hoặc mỗi cổng. Credential,
logs và SQL dump nằm private local. Không sao chép chúng vào archive bàn giao.
Hash v1 cho ticket/job cũ được giữ, policy mới chỉ áp cho ticket mới. Giữ nguyên
p4_001/p4_002/schema_v1 và bản bàn giao P10 cũ. Backup/restore của rehearsal không
cấp quyền restore đè main hoặc bỏ qua chốt cutover cuối; sau write mới cần giữ
DB/event/history mới và đối soát trước khi quay lại. Giữ P10-04 IN_PROGRESS50/51,
G6/NLP-QUAL-01/ENGINE-QUAL-01/ARCH-01 và kết quả P9 lịch sử.


## D-51 — chạy main structured intake sau cutover 03/12/2026

Main chính là http://127.0.0.1:5173 (API8000); trial5174 vẫn độc lập. Main đã
migrate, kích hoạt policy intake và giữ12ticket cũ. Có thêm5ticket nghiệm thu;
hai ticket luồng normal/manual đã đóng, ba case an toàn còn review để minh họa.
Không seed/reset DB, không đổi mật khẩu/tài khoản/ca/skill để thử lại.

Từ D:\test\official project\helpdesk, khi toàn bộ cổng main đang rảnh:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
$controller = 'evidence/2026-12-03/INTAKE-MAIN-CUTOVER-20261203-01/runtime.py'
./.venv/Scripts/python.exe -B $controller db-start
./.venv/Scripts/python.exe -B $controller api-start
./.venv/Scripts/python.exe -B $controller ui-start
./.venv/Scripts/python.exe -B $controller worker-start
# Dừng riêng các tiến trình main đã được controller ghi nhận:
./.venv/Scripts/python.exe -B $controller stop
```

Controller dùng launcher DB/API/worker hiện hành, giữ pin/schema/path/PID guards;
log và receipt ở `.local/intake-main-cutover-20261203-01`. Worker warmup offline
khoảng1–3phút. Chỉ archive runtime worker đã dừng, không xóa log hoặc dừng process
lạ. Nếu cổng đã chạy, mở web và kiểm trạng thái thay vì chạy start lần nữa.
Không dùng start-demo.ps1 để thay bản5174 hoặc start-main-intake -Rehearsal để
mở main: wrapper -Rehearsal vẫn chỉ mở5175. Credential lấy từ private local.

Thử tạo yêu cầu: chọn Wi-Fi, mô tả “Máy không tìm thấy tên Wi-Fi văn phòng.”
ở hiện tượng, dùng tác động/khẩn cấp đúng thực tế. Hai câu hỏi bắt buộc ở form;
“Tôi chưa rõ” hợp lệ và có thể chuyển IT xem xét. Xem “Chờ phân tích” khi worker
warmup, “Chờ nguồn lực” khi thiếu điều kiện nguồn lực, “IT đang xem xét” khi cần
review. Không hứa tất cả ticket tự giao. Ticket cũ vẫn giữ policy/owner/hạn gốc.

Backup trước/sau write ở `.local/backups/intake-main-cutover-20261203-01`;
không phục hồi backup cũ đè ticket mới. Xem docs/implementation/intake-promotion.md
và evidence cutover để đối chiếu actual PASS/giới hạn. Task vẫn50/51, quality/G6 OPEN.
