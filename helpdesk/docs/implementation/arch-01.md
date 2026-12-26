# ARCH-01 — Chuyển đổi cấu trúc đã duyệt

Lượt mới nhất: ARCH-01-analysis-config-01, 07/11/2026. Giữ lịch sử bên dưới và P5-01 DONE riêng; kết quả fingerprint ở mục cuối.

Ngày cập nhật: 07/11/2026. Run: ARCH-01-shared-01.
Nguồn trạng thái duy nhất vẫn là [file 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md).
D-01 giữ toàn bộ mục 7–9 của [báo cáo kiến trúc](../../../outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md); D-02 giới hạn phạm vi ghi.
Người dùng đã duyệt lát cắt shared trong trao đổi ngày 07/11; phạm vi được ghi ở D-03 trong file 10.

## Baseline và quyền thực hiện

Workspace: D:\test\official project; ứng dụng: helpdesk/.
HEAD trước sửa: 6defa4020d07dc0e94871e45a2af85d6ec256a61; Git sạch trước ghi.
Đã đọc AGENTS workspace, AGENTS mirror, không thấy AGENTS con trong phạm vi; dùng helpdesk-task-preflight và helpdesk-verify-change.
Checklist research, mục 7–9 báo cáo và hồ sơ P4 đã được đối chiếu trong khảo sát checkpoint 1.

[Baseline](../../evidence/2026-11-07/ARCH-01-shared-01/baseline.json) lưu SHA256 của 393 file source/config/lock/test/script/docs/research/evidence, không đọc hoặc hash dataset.
Backup bytes của năm file nguồn và file 10 ở helpdesk/.local/backups/arch-01-shared-20261107-01/; manifest backup nằm trong baseline.

Đối chiếu trước sửa: candidate 13/13, config lock 5/5; model cache 11/11 ở kiểm bytes của checkpoint 1, không nạp model.
Manifest P4 khớp 64/65, P3 47/48 (lệch file 10 đã có cập nhật tiếp nối); P2 91/93 (lệch file 10 và runbook); 8 artifact review P4 còn nguyên.
Ba file main/core config/database khác baseline trước P3 nhưng khớp bản P4 đã nghiệm thu. Python/npm lock khớp; package.json và frontend runner khớp P0-03.
Đây là đối chiếu artifact. 217 PASS của P4 ngày 06/11 là evidence lịch sử, không phải test chạy lại cho ARCH-01.

## Diff đã thực hiện

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | shared/__init__.py | Package chung, không import feature |
| Tạo | shared/hashing.py | canonical_hash: cùng canonical JSON, UTF-8 và SHA256 |
| Tạo | shared/errors.py | DomainError: giữ status/code/message/reasons và Exception.args |
| Sửa | core/auth.py | Re-export cùng DomainError từ shared |
| Sửa | services/seed.py | Re-export cùng canonical_hash từ shared |
| Sửa | services/commands.py | Import hash/error trực tiếp từ shared |
| Sửa | services/resources.py | Import hash/error trực tiếp từ shared |
| Sửa | services/tickets.py | Import hash/error trực tiếp từ shared |

Không move/xóa file. Giữ bytes ngoài các thay thế import/definition; không format toàn file.
Không sửa candidate, thresholds, schema/DDL, migration, policy, NLP/engine, CLI hoặc frontend.
Thân nghiệp vụ và các statement khác import của năm file giữ nguyên theo AST, ngoại trừ hai definition đã tách.
API error handler vẫn bắt cùng class; payload hash và analysis job fingerprint giữ nguyên.
resource_json/HTTP serialization, command protocol và seed persistence vẫn ở vị trí cũ, còn thuộc chuyển đổi tiếp theo của ARCH-01.

## Mapping và các guard còn áp dụng

| Hiện tại | Đích D-01 | Guard chính |
| --- | --- | --- |
| core/config.py, database.py | platform/config.py, database.py | APP_ROOT, env/config/model/cache; import cũ/mới |
| core/auth.py | identity, tickets/access, shared/errors | Quyền hiện hành và resource scope; error đã tách |
| api/routes.py | API adapters và identity router | Error envelope, correlation ID, auth contract |
| api/tickets.py, services/tickets.py | modules/tickets | Query/repository và quyền/INTERNAL |
| services/resources.py | modules/resources, modules/policies, HTTP serialization | Workload, immutable policy, response JSON |
| services/commands.py | platform/transactions; event/notify qua module service | Lock order, replay/rollback; chưa chuyển |
| services/seed.py | scripts/data; hashing ở shared | Giữ CLI/fixture; helper hash đã tách |
| models/__init__.py, schemas | Model/DTO theo module, shared contracts | Một metadata registry; compatibility, wire format |
| nlp | modules/analysis khi duyệt version/revalidation | 13 runtime hashes và dependency liên đới |
| assignment | modules/dispatch/engine | Engine thuần, validator/oracle độc lập |
| tests | backend/tests theo loại | pytest.ini và ROOT/parents khi đổi độ sâu |
| scripts, frontend App/API | Scripts theo nhóm; frontend app/shared | Wrapper CLI; realpath/junction |
| Worker/analysis persistence/dispatch commit chưa có | Tạo trong P5 theo cấu trúc đích | Nghiệm thu nghiệp vụ P5 riêng |

APP_ROOT hiện dựa vào parents[3] của core/config.py; chuyển ngang sang platform giữ độ sâu nhưng vẫn cần xác minh.
NLP import core config qua compatibility; không đổi import trong 13 file candidate khi chưa duyệt revalidation.
Test/script hiện dùng nhiều parents[1]; phải chỉnh đúng khi move, không giả cấu trúc đích đã tồn tại.
pytest.ini hiện là pythonpath=backend, testpaths=tests.
Giữ frontend realpathSync/process.chdir và Windows junction C→D cũ; junction đó không trỏ workspace hiện tại.

Candidate v1 giữ nguyên. Khi move NLP cần duyệt loader, collector runtime_hashes, candidate version và manifest đường dẫn mới; revalidate trên dev/validation, giữ lịch sử v1.
Không chỉ cập nhật hash để vượt guard; không đọc holdout hoặc gộp effective_fingerprint vào canonical_hash trong lát cắt này.

## Kiểm chứng mới, không dùng MySQL

[Kiểm tra shared](../../evidence/2026-11-07/ARCH-01-shared-01/shared-checks.json): 13/13 PASS.
Gồm dependency boundary; 8 vector hash Unicode/nested/scalar và key order/invalid JSON; 4 trường hợp DomainError; AST nghiệp vụ; binding ba service; alias cũ/mới; APP_ROOT; job fingerprint; 13 candidate hashes; error envelope ASGI; không import model; kiểm artifact và giới hạn thực thi.
Guard ghi nhận SQL connection=0, network connection=0, dataset/private-config open=0; một socketpair nội bộ asyncio Windows được cho phép riêng.

Lượt harness đầu FAIL vì guard chặn socketpair nội bộ asyncio trước request ASGI.
Giữ [log lần đầu](../../evidence/2026-11-07/ARCH-01-shared-01/shared-checks.log); sửa guard chỉ cho đúng socketpair nội bộ và chạy lại PASS, giữ [log lần hai](../../evidence/2026-11-07/ARCH-01-shared-01/shared-checks-attempt-02.log).
Không sửa source để né lỗi harness.

[JUnit health](../../evidence/2026-11-07/ARCH-01-shared-01/pytest-shared.xml): 7 PASS, 0 fail/error/skip, 3,785 giây.
Lệnh từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-shared-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-shared-01/pytest-shared.xml

Test health dùng ASGI trong bộ nhớ, thiếu/sai config và probe loopback port 1 để xác nhận trạng thái down; không dùng server MySQL dự án, không khởi động API process.
Không thu test_p4_mysql.py. Cache/temp/log mới đặt trên D.
[Lệnh thực chạy](../../evidence/2026-11-07/ARCH-01-shared-01/commands.json) và [diff nguồn](../../evidence/2026-11-07/ARCH-01-shared-01/source.diff) giúp tái kiểm đúng phạm vi.
[Verification cuối](../../evidence/2026-11-07/ARCH-01-shared-01/verification.json) ghi hash, diff và giới hạn sau cập nhật hồ sơ.

## Giới hạn và khôi phục

MySQL fixture, schema drift thực tế, locking/rollback/replay bằng DB, NLP inference, solver, frontend build và worker chưa chạy trong lượt này.
helpdesk/.local/my.ini vẫn trỏ basedir/datadir/log/PID về mirror D:\CodexData; chưa sửa cấu hình, khởi động DB hoặc chứng nhận datadir của workspace mới.
Phạm vi runtime DB phải được trình và duyệt riêng trước MySQL tests.

Có thể khôi phục đúng năm file nguồn bằng backup đã hash; chỉ gỡ ba file shared mới theo manifest nếu cần.
Giữ evidence lần chạy và ghi nhận kết quả/khôi phục; không reset/clean toàn repo hoặc sửa lịch sử nghiệm thu.
ARCH-01 IN_PROGRESS, chưa DONE; giữ 23/51, G0/G1/G2 và trạng thái chưa nghiệm thu G3/G4/G5. P5 chưa triển khai.
Giữ NLP-QUAL-01/ENGINE-QUAL-01 và giới hạn DB cũ. Chưa commit hoặc push.

## ARCH-01-platform-http-01 — 07/11/2026

Người dùng duyệt đúng 5 file tạo/4 file sửa trong trao đổi; D-04 ghi phạm vi.
Lượt này tiếp nối shared, giữ nguyên tám file nguồn shared đã kiểm chứng và toàn bộ artifact shared.
Baseline đầu lát cắt: 408 file được hash; bảy backup gồm bốn source và ba tài liệu.
Không đọc/hash dataset; không sửa cấu hình DB, candidate hoặc migration.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | platform/__init__.py | Package hạ tầng thực |
| Tạo | platform/config.py | Giữ implementation Settings/APP_ROOT, cùng độ sâu parents[3] |
| Tạo | platform/database.py | Giữ implementation Database/DatabaseConfig |
| Tạo | api/middleware.py | Tách correlation middleware |
| Tạo | api/errors.py | Tách bốn exception handler |
| Sửa | core/config.py, core/database.py | Compatibility re-export cùng object |
| Sửa | main.py | Dùng import platform |
| Sửa | api/routes.py | Gọi hai installer, giữ auth/actor/router và endpoint |

Không move/xóa source. Các function body của Settings/Database, năm hàm HTTP được tách, auth/router wiring và app factory khớp AST trước sửa theo phạm vi so sánh trong checks.
APP_ROOT hiện được định nghĩa ở platform/config.py; core/config.py là compatibility export.
.env, DB config tương đối, configs/, models/minilm/<revision>, model-lock và .local/nlp-references vẫn tính từ helpdesk/.
NLP source giữ nguyên và tiếp tục import core alias; không sửa 13 file candidate.

[16 kiểm tra mới](../../evidence/2026-11-07/ARCH-01-platform-http-01/checks.json) PASS:
implementation AST, HTTP AST, wiring AST, dependency boundary, alias, config paths, NLP paths, candidate, import CLI/migration, entrypoint/discovery, OpenAPI, bốn HTTP envelopes, shared integrity, protected artifacts, import isolation và execution guard.
Guard ghi nhận SQL/network/dataset/private-config/model-import đều bằng 0; chỉ cho phép hai socketpair nội bộ asyncio Windows.

OpenAPI 15 paths khớp hoàn toàn giữa app dựng từ backup trước sửa và app hiện tại:
[bản trước](../../evidence/2026-11-07/ARCH-01-platform-http-01/openapi-before.json), [bản sau](../../evidence/2026-11-07/ARCH-01-platform-http-01/openapi-after.json).
Bốn handler DomainError/RequestValidationError/ZoneInfoNotFoundError/SQLAlchemyError được kiểm qua ASGI trong bộ nhớ: status, code, message, reasons và correlation ID/header khớp; không lộ chi tiết exception nội bộ.
Kiểm import bảy file CLI/migration bằng các ImportFrom node liên quan lấy từ AST; không thực thi thân command/migration, upgrade, seed hoặc env.py.
Uvicorn factory và đường dẫn Alembic được resolve mà không khởi động API.

[Health/CORS](../../evidence/2026-11-07/ARCH-01-platform-http-01/pytest-health.xml): 7 PASS, 0 fail/error/skip; JUnit 3,606 giây.
Từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-platform-http-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-platform-http-01/pytest-health.xml

Không thu fixture MySQL. Test down-state dùng loopback port 1; không dùng server MySQL dự án.
[Lệnh thực chạy](../../evidence/2026-11-07/ARCH-01-platform-http-01/commands.json), [baseline/backup](../../evidence/2026-11-07/ARCH-01-platform-http-01/baseline.json), [diff nguồn](../../evidence/2026-11-07/ARCH-01-platform-http-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-platform-http-01/verification.json).
Backup riêng: helpdesk/.local/backups/arch-01-platform-http-20261107-01/.

Kiểm chứng này chưa gồm kết nối DB thật, drift schema thực tế, lock/replay/rollback trên MySQL, inference, solver, frontend build, worker hoặc P5.
my.ini giữ nguyên đường dẫn mirror; runtime DB phải được trình riêng trước sửa/khởi động hoặc chạy fixture.
Khôi phục bằng bảy backup đúng file; chỉ gỡ năm file mới theo manifest khi cần, giữ evidence/nhật ký.
ARCH-01 vẫn IN_PROGRESS; 23/51 và các gate giữ nguyên. Chưa commit/push; chưa triển khai module nghiệp vụ kế tiếp hoặc P5/P6.

## ARCH-01-policies-01 — 07/11/2026

Người dùng duyệt 5 file tạo/3 source sửa, hồ sơ/runbook/file 10 và evidence/backup riêng; D-05 ghi phạm vi.
Baseline: 424 file, sáu backup. Kiểm hash 17 source của hai lát cắt trước trước khi sửa; hai file giao nhau được phép đổi phần policy là services/resources.py và services/tickets.py.
Mười lăm source còn lại giữ nguyên hash; phần không phải policy trong hai file giao nhau giữ nguyên theo AST.
Artifact shared/platform cũ không bị ghi đè.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | modules/__init__.py | Namespace module nghiệp vụ |
| Tạo | modules/policies/__init__.py | Package policies thực |
| Tạo | modules/policies/service.py | Public active/list/validate/create/activate, audit và wakeup |
| Tạo | modules/policies/repository.py | SQL policy và adapter đọc catalog; nhận connection, không commit |
| Tạo | modules/policies/router.py | Ba endpoint policy, nhận serializer từ composition |
| Sửa | services/resources.py | Re-export bốn hàm policy, giữ shared hash/error và logic resource |
| Sửa | api/resources.py | Delegate policy router, giữ resource routes |
| Sửa | services/tickets.py | Dùng public active_policy; các thân hàm giữ nguyên |

Giữ PolicyCreate/Activate/Policy và wire format tại schemas hiện có; không sửa DTO/config/schema/metadata/migration.
Một metadata registry vẫn ở app.models trong giai đoạn compatibility.
Repository không import FastAPI/API/worker, không tạo connection hoặc quản lý transaction.
Public service gọi event/expected từ command hiện có trong cùng connection; router tiếp tục dùng execute với cùng operation/key/payload và authorization callback.
resource_json vẫn do composition truyền vào router; service/repository không phụ thuộc HTTP serialization.

[12 nhóm kiểm tra](../../evidence/2026-11-07/ARCH-01-policies-01/checks.json) PASS:
AST phần không-policy, dependency/transaction boundary, alias, SQL/behavior, OpenAPI, routing/permission guard, shared helper, candidate, hai lát cắt trước, artifact, import isolation và execution guard.
[SQL equivalence](../../evidence/2026-11-07/ARCH-01-policies-01/sql-equivalence.json): 14 ca, 28 statement/bind được đối chiếu trước/sau bằng sqlalchemy.dialects.mysql, không kết nối DB.
Bao gồm active/absent, validation hợp lệ và taxonomy/skill/category lỗi, create/duplicate, activate/absent/stale/immutable và validation khi activate.
Thứ tự SQL, FOR UPDATE, status/version/hash, event và wakeup khớp bản backup.

[Routing equivalence](../../evidence/2026-11-07/ARCH-01-policies-01/routing-equivalence.json): 23 ca ASGI cho năm role, anonymous, thiếu key, payload lỗi, stale và current principal mất quyền trước mutation.
So sánh status/body, serialization, correlation ID/header và command operation/key/payload/callback.
Dùng principal giả lập và command callback adapter để không chạy transaction DB; không thay kết quả này cho nghiệm thu quyền/persistence/locking bằng MySQL.
[OpenAPI trước](../../evidence/2026-11-07/ARCH-01-policies-01/openapi-before.json) và [sau](../../evidence/2026-11-07/ARCH-01-policies-01/openapi-after.json) giữ nguyên 15 paths.

Harness lần đầu FAIL ở cách truy ngược actor từ app.routes; SQL/OpenAPI đã qua.
Giữ [helper đầu](../../evidence/2026-11-07/ARCH-01-policies-01/check-policies-attempt-01.py) và [log đầu](../../evidence/2026-11-07/ARCH-01-policies-01/checks.log).
[Helper hiện tại](../../evidence/2026-11-07/ARCH-01-policies-01/check-policies.py) nhận actor qua installer; [lượt hai](../../evidence/2026-11-07/ARCH-01-policies-01/checks-attempt-02.log) PASS, chỉ dùng lại SQL/OpenAPI cũ khi dữ liệu khớp hoàn toàn.
Không sửa logic ứng dụng để vượt lỗi helper.

[Health/CORS](../../evidence/2026-11-07/ARCH-01-policies-01/pytest-health.xml): 7 PASS, 0 fail/error/skip; JUnit 3,686 giây.
Chạy từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-policies-01/check-policies.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-policies-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-policies-01/pytest-health.xml

Lệnh trên là bản ghi lượt chạy, không dùng lại tên artifact/temp đã tồn tại.
Health down-state chỉ probe loopback port 1, không dùng server MySQL dự án.
Guard của helper: SQL/network/dataset/private config/model import đều bằng 0; hai socketpair nội bộ asyncio Windows được phép.
Git diff ban đầu báo CRLF/blank line ở cuối hai source vừa sửa; chỉ chuẩn hóa EOF, [kiểm AST](../../evidence/2026-11-07/ARCH-01-policies-01/format-check.json) giữ nguyên và diff check PASS.

[Baseline/backup](../../evidence/2026-11-07/ARCH-01-policies-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-policies-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-policies-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-policies-01/verification.json).
Backup riêng: helpdesk/.local/backups/arch-01-policies-20261107-01/.
Khôi phục ba source bằng backup và chỉ gỡ năm source mới theo manifest nếu cần; giữ evidence và nhật ký.

Persistence/transaction thật, schema drift, MySQL fixture, model/solver/frontend/worker/P5 vẫn chưa kiểm.
my.ini không đổi; runtime DB phải được trình riêng. ARCH-01 IN_PROGRESS, 23/51 và các gate giữ nguyên.
Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02, khóa holdout; chưa commit/push, chưa thực hiện lát cắt tiếp theo hoặc P6.

## ARCH-01-resources-read-01 — 07/11/2026

Người dùng duyệt đúng bốn file tạo và hai source sửa, không move/xóa; hồ sơ/runbook/file 10, evidence và backup riêng theo D-06.
Baseline 448 file, năm backup; 23 source của ba lát cắt trước khớp trước sửa, 38 artifact manifest entries đã đối chiếu.
Hai file giao nhau được phép sửa là services/resources.py và api/resources.py; 21 source trước còn lại giữ nguyên hash.
Thân resource_auth/change_resource/resource_json và toàn bộ handler HTTP giữ nguyên AST.

| Thao tác | File từ backend/app/ | Mục đích |
| --- | --- | --- |
| Tạo | modules/resources/__init__.py | Package chứa chức năng đọc thực |
| Tạo | modules/resources/queries.py | Public workload và phép tính reservation/load/remaining/slots |
| Tạo | modules/resources/repository.py | Năm SELECT adapter, nhận connection của caller |
| Tạo | modules/resources/availability.py | utc và phép tính ca/nghỉ/horizon thuần |
| Sửa | services/resources.py | Re-export workload/utc/RESERVED; giữ policy/shared aliases và mutation |
| Sửa | api/resources.py | Import public workload; handler, permission và serializer giữ nguyên |

API dùng public query; caller mutation và test P4 hiện có vẫn dùng alias cũ cùng object.
User/role và assignment/ticket là adapter đọc liên miền rõ trong repository trên registry app.models chung.
Query đọc policy qua public policies.service; không import private policy repository.
Repository chỉ SELECT, không connect/commit/rollback; availability không phụ thuộc SQL/API/feature.
Không đổi owner, reservation, capacity/slots, schema/DTO, command protocol hoặc migration.
APP_ROOT, .env/config/model/cache, CLI, pytest discovery và junction không đổi; chưa chuyển tests/scripts/NLP/assignment.
Candidate giữ nguyên 13 runtime hash, ngưỡng 0,75/0,12 và guard.

[12 nhóm kiểm mới](../../evidence/2026-11-07/ARCH-01-resources-read-01/checks.json) PASS.
[SQL và bind](../../evidence/2026-11-07/ARCH-01-resources-read-01/sql-equivalence.json): 32 ca, 188 cặp statement/bind/order trước-sau khớp bằng MySQL dialect, không kết nối DB.
31 fixture thời gian/phép tính có giá trị kỳ vọng độc lập: đầu/cuối ca, floor phút, UTC naive/aware và timezone, cuối tuần, user/role/manual availability, leave [from,to), leave tương lai, capacity/slots bằng 0, overload phút/slot, remaining chưa biết/bằng 0 và owner RESOLVED không giữ tải.
Chỉ ASSIGNED/IN_PROGRESS/WAITING_REQUESTER giữ reservation; không có lệnh ghi owner hoặc tải.

[ASGI workload](../../evidence/2026-11-07/ARCH-01-resources-read-01/routing-equivalence.json): 9 ca cho anonymous/năm role, own không có resource và role kết hợp.
Status/body/SQL trước-sau khớp; scope Own/Dept, serializer UTC, CORS và correlation header/error body được kiểm.
Actor là principal giả lập, connection là recorder; chưa nghiệm thu auth/persistence/transaction thật.
OpenAPI nguyên document trước-sau khớp, 15 paths.

Helper lần đầu FAIL vì giả định sai correlation ID đầu vào được giữ; middleware hiện hành luôn tạo UUID mới.
Giữ [helper đầu](../../evidence/2026-11-07/ARCH-01-resources-read-01/check-resources-read-attempt-01.py) và [log FAIL](../../evidence/2026-11-07/ARCH-01-resources-read-01/checks.log).
Helper đã sửa kiểm UUID/header/error body, không đổi source ứng dụng; [lượt hai PASS](../../evidence/2026-11-07/ARCH-01-resources-read-01/checks-attempt-02.log).
SQL/OpenAPI từ lượt đầu chỉ dùng lại khi nội dung khớp, không ghi đè.

[Health/CORS](../../evidence/2026-11-07/ARCH-01-resources-read-01/pytest-health.xml): 7 PASS; không thu fixture MySQL.
Checker ghi SQL/network/dataset/private-config/model-import bằng 0; hai socketpair nội bộ asyncio Windows.
Health down-state chỉ probe loopback port 1, không dùng MySQL dự án.
Lệnh thực chạy từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-resources-read-01/check-resources-read.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-resources-read-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-resources-read-01/pytest-health.xml

Đây là bản ghi lệnh đã chạy; không tái dùng tên artifact/temp đã tồn tại.
[Baseline](../../evidence/2026-11-07/ARCH-01-resources-read-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-resources-read-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-resources-read-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-resources-read-01/verification.json).
Backup tại helpdesk/.local/backups/arch-01-resources-read-20261107-01/; phục hồi đúng hai source từ backup và gỡ đúng bốn source mới theo manifest nếu cần, không reset toàn repo.
Nếu khôi phục tài liệu, dùng ba backup tương ứng và bảo toàn nhật ký/evidence theo phạm vi được duyệt.

Chưa kiểm persistence/transaction/locking/replay/schema drift trên MySQL, model/solver/frontend/worker/P5.
my.ini giữ nguyên; runtime DB phải trình riêng. Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02, khóa holdout và lịch sử evidence.
ARCH-01 IN_PROGRESS, 23/51 và các gate giữ nguyên; chưa commit/push hoặc thực hiện lát cắt tiếp theo/P6.


## ARCH-01-transactions-01 — 07/11/2026

Người dùng duyệt tạo platform/transactions.py, sửa services/commands.py; không sửa caller, move/xóa hoặc mở rộng event/notification.
Hồ sơ/runbook/file 10 và evidence/backup riêng thuộc D-07.
Baseline 473 file, bốn backup; 27 source của bốn lát cắt trước khớp trước sửa, 58 artifact manifest entries được đối chiếu.
Chỉ services/commands.py giao nhau với source trước; 26 source còn lại giữ nguyên hash. 294 file evidence lịch sử giữ nguyên.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | platform/transactions.py | Implementation lock_resources/expected/execute, type cho public signature, giữ AST thân hàm |
| Sửa | services/commands.py | Re-export ba hàm cùng object; giữ event/notify cùng implementation và compatibility imports |

Không sửa caller: api/resources.py, api/tickets.py, modules/policies/router.py dùng alias execute mới; services/resources.py, services/tickets.py, modules/policies/service.py giữ binding expected/event/notify.
Thứ tự lock giữ dispatch_state → ticket ID tăng → technician ID tăng → assignment; không đổi idempotency, authorization hiện hành trước replay hoặc engine.begin.
Không đổi key scope/payload hash/retention/response freeze, lỗi VERSION_CONFLICT/IDEMPOTENCY_KEY_REUSED/COMMAND_BUSY hoặc thời điểm trả response sau commit.
Giao diện nghiệp vụ event/notification vẫn là phần ARCH-01 chưa hoàn tất, chưa chuyển sang platform hoặc module khác trong lát cắt này.
core.auth.principal và metadata registry app.models tiếp tục compatibility hiện có; không tạo vòng import ngược về services/commands.
APP_ROOT, .env/config/model/cache, CLI/discovery/junction giữ nguyên; candidate/config/schema/migration không đổi.

[11 nhóm kiểm transaction](../../evidence/2026-11-07/ARCH-01-transactions-01/checks.json) PASS:
AST/default/signature, dependency, alias/caller, lock order, expected version, SQL/callback, auth-before-replay, transaction giả lập, candidate/config, integrity và execution boundary.
[SQL equivalence](../../evidence/2026-11-07/ARCH-01-transactions-01/sql-equivalence.json): 22 ca command + 4 ca lock, 165 statement/bind/order trước-sau khớp bằng MySQL dialect.
[Version checks](../../evidence/2026-11-07/ARCH-01-transactions-01/version-checks.json): bốn ca row/resource version hợp lệ và stale.
Recorder kiểm state lock, sort/dedup ID, current user/role, authorization trước cache, expired cleanup, key reuse, replay không mutation, response freeze và dispatch version bump.
Gồm key rỗng/whitespace/quá dài, key 128 ký tự, resource=False, account inactive, quyền/object bị thu hồi, stale, fault sau event/notification, 1205/1213, lỗi SQL khác, begin/commit failure.
Fake engine.begin ghi thứ tự commit trước return hoặc rollback khi lỗi; không mô phỏng InnoDB/concurrency/durability và không thay nghiệm thu MySQL thật.

[8 nhóm hồi quy workload](../../evidence/2026-11-07/ARCH-01-transactions-01/workload-checks.json) PASS: 32 ca/188 statement-bind, 31 fixture thời gian/phép tính và 9 ca ASGI quyền workload.
Fixture/kỳ vọng giữ từ resources-read-01; chạy mới vào artifact của transactions-01, không chạy script ghi đè evidence cũ.
OpenAPI trước-sau nguyên document giữ 15 paths; UTC serialization, Own/Dept, CORS và correlation PASS.
[Health/CORS](../../evidence/2026-11-07/ARCH-01-transactions-01/pytest-health.xml): 7 PASS; không thu fixture MySQL. Down-state chỉ probe loopback port 1.
Hai checker ghi SQL/network/dataset/private-config/model-import bằng 0; workload có hai socketpair nội bộ asyncio Windows.

Lệnh kiểm mới từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-transactions-01/check-transactions.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-transactions-01/check-workload-regression.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-transactions-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-transactions-01/pytest-health.xml

Đây là lệnh đã chạy, không tái dùng artifact/temp đã tồn tại.
[Baseline và backup](../../evidence/2026-11-07/ARCH-01-transactions-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-transactions-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-transactions-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-transactions-01/verification.json).
Backup helpdesk/.local/backups/arch-01-transactions-20261107-01/: khôi phục đúng commands.py và chỉ gỡ platform/transactions.py theo manifest nếu cần, không reset cả repo.
Ba backup tài liệu dùng cho khôi phục trong phạm vi được duyệt; giữ nhật ký/evidence lịch sử.

Chưa kiểm MySQL persistence/locking/deadlock/rollback/replay/commit recovery/schema drift thật; chưa model/solver/frontend/worker/P5.
my.ini không đổi; runtime DB phải trình riêng. Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02 và khóa holdout.
ARCH-01 IN_PROGRESS; 23/51 và các gate giữ nguyên. Chưa thực hiện lát cắt tiếp theo/P6, commit hoặc push.

## ARCH-01-audit-notification-01 — 07/11/2026

Người dùng duyệt sáu source mới và sửa services/commands.py; hồ sơ/runbook/file 10, evidence và backup riêng theo D-08.
Baseline 497 file, bốn backup; 28 source của năm lát cắt trước khớp trước sửa, 80 artifact manifest entries đã đối chiếu.
27 source không giao nhau và 317 file evidence lịch sử giữ nguyên hash.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | modules/tickets/__init__.py | Namespace ticket audit thực có |
| Tạo | modules/tickets/audit.py | Public event, giữ actor/correlation và before/after |
| Tạo | modules/tickets/repository.py | INSERT ticket_events, trả event id |
| Tạo | modules/notifications/__init__.py | Namespace notification thực có |
| Tạo | modules/notifications/service.py | Public notify, giữ recipient/message/dedupe key |
| Tạo | modules/notifications/repository.py | INSERT notifications |
| Sửa | services/commands.py | Re-export event/notify cùng object, giữ alias transaction và compatibility imports |

Các caller services/tickets.py, services/resources.py và modules/policies/service.py không sửa; event/notify binding đến public service mới.
Service chỉ điều phối payload/dedupe; mỗi repository nhận đúng connection từ command, không connect/begin/commit/rollback hoặc import FastAPI/API/worker/legacy service.
Metadata registry app.models vẫn duy nhất; không đổi bảng, field/default, migration, API/DTO, quyền hoặc người nhận.
Audit giữ ticket_id/actor_id/type/correlation_id/reason và before_after_json; không thêm source parameter hay đổi default source API hiện có.
Notification giữ event/user/kind trong dedupe, ticket_id nullable, message và giá trị trả về None.
Transaction/lock/idempotency/authorization, APP_ROOT/env/config/model/cache, CLI/discovery/junction không đổi.
Phần interface của event/notify hiện có đã tách; nghiệp vụ ticket khác, metadata/model theo module, pipeline và những phần ARCH-01 còn lại chưa được coi hoàn tất.

[14 nhóm kiểm chính](../../evidence/2026-11-07/ARCH-01-audit-notification-01/checks.json) PASS:
signature/default/import compatibility, dependency, alias/caller, lock/version, SQL/callback, auth-before-replay, transaction giả lập, audit payload, notification dedupe, lỗi repository, candidate/config, integrity và execution boundary.
[SQL equivalence](../../evidence/2026-11-07/ARCH-01-audit-notification-01/sql-equivalence.json): 39 ca/178 statement-bind-order khớp trước-sau bằng MySQL dialect.
Gồm 6 audit, 5 notification, 2 lỗi repository, 22 command và 4 lock; bốn ca expected row/resource version nằm trong artifact riêng.
Kiểm độc lập actor, correlation, ticket nullable, before/after lồng nhau/giá trị rỗng, Unicode, recipient, dedupe key và event id; không đổi input.
Dedupe key cùng event/user/kind giữ nguyên; unique enforcement trên DB chưa kiểm.
[Hai lỗi INSERT trong command](../../evidence/2026-11-07/ARCH-01-audit-notification-01/command-write-faults.json) PASS, thêm 25 statement-bind trước-sau:
lỗi audit hoặc notification đều truyền tới command, rollback giả lập, không freeze response hoặc tăng dispatch version/return thành công.
Các bước business update/event/notification dùng cùng recorder connection; không có repository mở transaction riêng.

[Hồi quy workload mới](../../evidence/2026-11-07/ARCH-01-audit-notification-01/workload-checks.json): 8 nhóm PASS, 32 ca/188 statement-bind, 31 fixture thời gian và 9 ca ASGI quyền workload.
OpenAPI nguyên document trước-sau khớp, 15 paths; Own/Dept, UTC serialization, CORS/correlation giữ nguyên.
[Health/CORS](../../evidence/2026-11-07/ARCH-01-audit-notification-01/pytest-health.xml): 7 PASS, không thu fixture MySQL; down-state chỉ probe loopback port 1.
Các checker ghi SQL/network/dataset/private-config/model-import bằng 0; workload có hai socketpair nội bộ asyncio Windows.
Tất cả lượt kiểm trên PASS lần đầu, không sửa ứng dụng để làm checker PASS.

Lệnh kiểm thực chạy từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-audit-notification-01/check-audit-notification.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-audit-notification-01/check-command-write-faults.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-audit-notification-01/check-workload-regression.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-audit-notification-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-audit-notification-01/pytest-health.xml

Không dùng lại artifact/temp đã tồn tại để chạy lại.
[Baseline/backup](../../evidence/2026-11-07/ARCH-01-audit-notification-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-audit-notification-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-audit-notification-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-audit-notification-01/verification.json).
Backup helpdesk/.local/backups/arch-01-audit-notification-20261107-01/: khôi phục đúng commands.py, gỡ đúng sáu source mới theo manifest nếu cần; không reset toàn repo hoặc gỡ các package có thay đổi mới hơn.
Ba tài liệu có backup riêng để khôi phục trong phạm vi được duyệt; giữ evidence và nhật ký lịch sử.

SQL recorder/fake engine.begin không nghiệm thu InnoDB, unique/FK enforcement, concurrency, durability hoặc rollback/commit recovery trên MySQL.
Chưa sửa/start DB, chạy fixture MySQL, nạp model, chạy worker/solver/frontend/P5 hoặc đọc holdout; my.ini giữ nguyên, runtime DB phải trình riêng.
Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02, 23/51, các gate và ARCH-01 IN_PROGRESS.
Chưa thực hiện lát cắt tiếp theo/P6, commit hoặc push.

## ARCH-01-tickets-list-01 — 07/11/2026

Người dùng duyệt tạo modules/tickets/queries.py, sửa modules/tickets/repository.py, services/tickets.py và api/tickets.py; hồ sơ/runbook/file 10, evidence và backup riêng theo D-09.
Baseline 529 file, sáu backup; 34 source của sáu lát cắt trước khớp trước sửa, 105 artifact manifest entries đã đối chiếu.
Hai source giao nhau là services/tickets.py và modules/tickets/repository.py; 32 source trước còn lại và 343 file evidence lịch sử giữ nguyên hash.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | modules/tickets/queries.py | Public list_tickets, projection public_ticket; trả dữ liệu, không HTTP serialization |
| Sửa | modules/tickets/repository.py | Thêm filter/count/page SELECT; giữ nguyên INSERT audit |
| Sửa | services/tickets.py | Re-export public_ticket cùng object; các thân hàm khác giữ nguyên |
| Sửa | api/tickets.py | GET listing delegate public query, serializer giữ ở adapter |

SQL filter thứ tự scope → status → priority → mine → assigned → review giữ nguyên; sort created_at DESC/id DESC, count trước page, offset/limit không đổi.
Scope Own/Assigned/Dept và permission dispatch.review dùng implementation core.auth hiện có, chưa chuyển identity/access trong lát cắt này.
Repository có adapter đọc assignment/review/technician rõ trên registry app.models chung; không mở connection/transaction.
Query không import FastAPI/API/worker hoặc legacy service. Legacy public_ticket cùng object với public query.
Không đổi route signature/decorator, DTO/validation, HTTP JSON, 20 public fields hoặc serialize thời gian.
Mọi handler khác và thân hàm legacy ticket ngoài projection giữ nguyên AST, gồm create/supplement/comment, detail/comment/event INTERNAL filtering.
Không đổi command/lock/idempotency, policy/candidate/config/schema/migration, APP_ROOT/env/model/cache, CLI/discovery/junction.

[12 nhóm kiểm listing](../../evidence/2026-11-07/ARCH-01-tickets-list-01/checks.json) PASS.
[SQL equivalence](../../evidence/2026-11-07/ARCH-01-tickets-list-01/sql-equivalence.json): 91 ca/hành vi, 134 statement-bind-order khớp với thân listing từ backup, MySQL dialect, không kết nối DB.
Gồm tám principal đơn/kết hợp/không quyền, toàn bộ tổ hợp mine/assigned/review, mọi enum status/priority, active owner khác historical owner, review OPEN/IN_REVIEW, sort tie theo id, page rỗng/cuối/max và filter kết hợp.
Expected fixture rows được dựng độc lập bằng quy tắc scope/filter, không dùng production query helper.
Không có read scope vẫn trả 200 với danh sách rỗng; review không đủ dispatch.review vẫn 403 trước SQL, đúng behavior cũ.
Projection public giữ đúng 20 field/thứ tự, loại marker analysis/INTERNAL thừa; không tự thêm trường nội bộ vào listing.

[Routing equivalence](../../evidence/2026-11-07/ARCH-01-tickets-list-01/routing-equivalence.json): 53 ca ASGI status/body/SQL khớp trước-sau, gồm 401/403 và chín ca validation 422.
Actor là principal giả lập; DB là recorder cấp rows theo fixture kỳ vọng, không thực thi predicate trên server.
UTC JSON, allowed CORS và UUID correlation/error body PASS.
OpenAPI trước-sau nguyên document khớp, 15 paths.

[Hồi quy audit/notification/command](../../evidence/2026-11-07/ARCH-01-tickets-list-01/audit-regression-checks.json): 14 nhóm PASS, 39 ca/178 statement-bind, thêm hai lỗi INSERT trong command/25 statement-bind và bốn ca version.
Fixture cũ được đọc và chạy vào artifact mới; không chạy script ghi đè evidence cũ.
[Workload](../../evidence/2026-11-07/ARCH-01-tickets-list-01/workload-checks.json): tám nhóm PASS, 32 ca/188 statement-bind, 31 fixture thời gian, chín ca ASGI.
[Health/CORS](../../evidence/2026-11-07/ARCH-01-tickets-list-01/pytest-health.xml): 7 PASS, không thu fixture MySQL; down-state chỉ probe loopback port 1.
Các checker ghi SQL/network/dataset/private-config/model-import bằng 0; listing/workload mỗi checker có hai socketpair nội bộ asyncio Windows.
Tất cả kiểm trên PASS lần đầu.

Lệnh kiểm mới từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-list-01/check-ticket-list.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-list-01/check-audit-command-regression.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-list-01/check-workload-regression.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-tickets-list-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-tickets-list-01/pytest-health.xml

Đây là bản ghi lệnh đã chạy; không tái dùng artifact/temp đã tồn tại.
[Baseline/backup](../../evidence/2026-11-07/ARCH-01-tickets-list-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-tickets-list-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-tickets-list-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-tickets-list-01/verification.json).
Backup helpdesk/.local/backups/arch-01-tickets-list-20261107-01/: phục hồi ba source đúng backup và chỉ gỡ queries.py mới nếu cần; không reset toàn repo.
Ba tài liệu có backup riêng để khôi phục trong phạm vi được duyệt, giữ lịch sử/evidence và những thay đổi mới hơn.

Chưa kiểm query execution/visibility/authentication thật trên MySQL, persistence/concurrency/locking/rollback/replay/commit recovery hoặc schema drift.
INTERNAL runtime acceptance trên server chưa chạy lại; phần không-list giữ AST và listing projection kiểm bằng fixture.
Chưa sửa/start DB, thu fixture MySQL, nạp model, chạy worker/solver/frontend/P5 hoặc mở holdout; my.ini giữ nguyên, runtime DB phải trình riêng.
Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02; 23/51 và gate giữ nguyên, ARCH-01 IN_PROGRESS.
Chưa thực hiện lát cắt tiếp theo/P6, commit hoặc push.

## ARCH-01-tickets-access-01 — 07/11/2026

Người dùng duyệt tạo modules/tickets/access.py, sửa modules/tickets/repository.py và core/auth.py; không sửa caller; hồ sơ/runbook/file 10, evidence và backup riêng theo D-10.
Baseline 561 file, năm backup; 36 source của bảy lát cắt trước khớp trước sửa, 135 artifact manifest entries đã đối chiếu.
Hai source giao nhau là core/auth.py và modules/tickets/repository.py; 34 source trước còn lại và 374 file evidence lịch sử giữ nguyên hash.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | modules/tickets/access.py | Public scope/get_ticket/is_staff, principal Protocol không import core.auth |
| Sửa | modules/tickets/repository.py | SQL scope/visible ticket/active assignment; giữ audit/listing |
| Sửa | core/auth.py | Re-export ba hàm cùng object, authentication/RBAC còn lại giữ AST |

Caller API/service/query hiện có không đổi; alias scope/get_ticket/is_staff đều trỏ đúng public access.
Access không import ngược core.auth kể cả annotation; repository không mở connection/transaction/commit, registry app.models giữ nguyên.
Own/Assigned/Dept dựa trên permission hợp hiện hành; Manager/Admin không được thêm quyền ticket. Role kiêm có hợp quyền, vẫn phải đủ điều kiện theo đối tượng.
404 cho ticket thiếu/ngoài scope; staff chỉ Dept hoặc active assignment đúng user; assignment đã ended không cấp access/staff.
lock=True vẫn FOR UPDATE trên cùng connection của caller; không thêm transaction hoặc thay lock order.
Authentication/RBAC/Principal/PERMISSIONS và các hàm password/JWT/login/principal/require còn lại giữ AST; không đọc credential runtime.
Audit INSERT/list query/count/page giữ nguyên AST. API/DTO/schema/command, config/candidate/migration, APP_ROOT/env/model/cache, CLI/discovery/junction không đổi.

[Sáu thứ tự import mới](../../evidence/2026-11-07/ARCH-01-tickets-access-01/import-orders.json) PASS trong sáu process:
access trước auth, auth trước access, service trước, query trước, transactions trước và API tickets trước.
Access-first chưa nạp core.auth vào sys.modules; sau composition alias cũ/mới/caller là cùng object, không circular import.

[12 nhóm kiểm access](../../evidence/2026-11-07/ARCH-01-tickets-access-01/checks.json) PASS.
[SQL/guard equivalence](../../evidence/2026-11-07/ARCH-01-tickets-access-01/sql-equivalence.json): 231 ca (11 scope compile, 154 get_ticket và 66 is_staff), 189 statement-bind-order MySQL khớp trước-sau.
189 cặp gồm 11 biểu thức scope được compile riêng và 178 SELECT qua recorder; không có SQL connection thật.
Kỳ vọng visibility/staff từ fixture độc lập cho 11 principal, Own/Assigned/Dept, role kiêm, không quyền, missing, active/historical owner và lock False/True.
[INTERNAL command authorization](../../evidence/2026-11-07/ARCH-01-tickets-access-01/internal-guard-equivalence.json): 66 ca/76 SQL-bind PASS; giữ 404 ngoài scope, 403 own nhưng không staff, FOR UPDATE; không thực hiện mutation.
[ASGI INTERNAL](../../evidence/2026-11-07/ARCH-01-tickets-access-01/routing-internal-equivalence.json): 105 ca detail/comments/events trước-sau khớp status/body/SQL.
Principal giả lập và recorder cấp rows/assignment theo kỳ vọng độc lập; requester/non-staff không thấy INTERNAL comment, nhạy cảm audit hoặc analysis; staff hợp lệ vẫn thấy dữ liệu được phép.
Anonymous 401, Manager/Admin đơn role và ticket không có/ngoài scope 404; UTC/CORS/UUID correlation PASS.
OpenAPI nguyên document trước-sau khớp, 15 paths.

[Listing regression](../../evidence/2026-11-07/ARCH-01-tickets-access-01/listing-checks.json): 11 nhóm PASS, 91 ca/134 statement-bind, 53 ASGI; reference dùng thân listing gốc và scope trước tách access.
[Audit/command regression](../../evidence/2026-11-07/ARCH-01-tickets-access-01/audit-regression-checks.json): 14 nhóm PASS, 39 ca/178 SQL, thêm hai lỗi INSERT/25 SQL và bốn ca version, transaction giả lập.
[Workload regression](../../evidence/2026-11-07/ARCH-01-tickets-access-01/workload-checks.json): tám nhóm PASS, 32 ca/188 SQL, 31 fixture thời gian/chín ASGI.
[Health/CORS](../../evidence/2026-11-07/ARCH-01-tickets-access-01/pytest-health.xml): 7 PASS, không thu fixture MySQL; down-state chỉ probe loopback port 1.
Các checker ghi SQL/network/dataset/private-config/model-import bằng 0; access/listing/workload có socketpair nội bộ asyncio Windows được phép.
Tất cả kiểm trên PASS lần đầu, không sửa source để làm checker PASS.

Lệnh kiểm mới từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-access-01/check-import-orders.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-access-01/check-ticket-access.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-access-01/check-listing-regression.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-access-01/check-audit-command-regression.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-tickets-access-01/check-workload-regression.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-tickets-access-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-tickets-access-01/pytest-health.xml

Đây là bản ghi lệnh đã chạy, không tái dùng artifact/temp đã tồn tại.
[Baseline/backup](../../evidence/2026-11-07/ARCH-01-tickets-access-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-tickets-access-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-tickets-access-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-tickets-access-01/verification.json).
Backup helpdesk/.local/backups/arch-01-tickets-access-20261107-01/: phục hồi hai source đúng backup và chỉ gỡ access.py mới nếu cần, không reset toàn repo.
Ba tài liệu có backup riêng để khôi phục trong phạm vi được duyệt; giữ nhật ký/evidence và thay đổi mới hơn.

Chưa nghiệm thu authentication/query predicate/visibility/INTERNAL trên MySQL thật, locking/isolation/concurrency, persistence/rollback/replay/commit recovery hoặc schema drift.
Recorder/principal/fake transaction không thay nghiệm thu MySQL. Chưa sửa/start DB, thu fixture MySQL, nạp model, chạy worker/solver/frontend/P5 hoặc mở holdout; my.ini giữ nguyên, runtime DB phải trình riêng.
Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02, 23/51 và gate, ARCH-01 IN_PROGRESS.
Chưa thực hiện lát cắt tiếp theo/P6, commit hoặc push.

## ARCH-01-identity-authorization-01 — 07/11/2026

Người dùng duyệt ba source mới trong modules/identity và sửa core/auth.py; hồ sơ/runbook/file 10, evidence và backup riêng theo D-11.
Baseline 604 file, bốn backup; 37 source của tám lát cắt trước khớp trước sửa, 176 artifact manifest entries đã đối chiếu.
Chỉ core/auth.py giao nhau; 36 source trước còn lại và 416 file evidence lịch sử giữ nguyên hash.

| Thao tác | File từ backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | modules/identity/__init__.py | Package authorization thực có |
| Tạo | modules/identity/authorization.py | Principal/PERMISSIONS/principal/require hiện có |
| Tạo | modules/identity/repository.py | SELECT current account/role trên connection của caller |
| Sửa | core/auth.py | Re-export bốn tên cùng object; giữ authentication/JWT/password và ticket-access aliases |

Bảng năm role, dataclass Principal frozen/field order, constructor và require giữ AST; principal giữ hợp quyền từ role hiện hành, không cache account/role.
Account thiếu/inactive vẫn 401 trước role query; permission thiếu vẫn 403; unknown role không cấp thêm permission, Manager/Admin không có quyền ticket mặc định.
Caller API/service/query/transaction không sửa; Principal/PERMISSIONS/principal/require cũ/mới cùng object.
Identity authorization không import ngược core.auth/API/worker/legacy service; repository không connect/begin/commit/rollback, app.models vẫn registry chung.
JWT/password/login/secret/token/decode và ticket-access imports giữ AST. Không đọc credential runtime hoặc thay authentication.
API/DTO/schema/command/lock/idempotency, audit/listing/access/INTERNAL/workload, config/candidate/migration, APP_ROOT/env/cache/CLI/discovery/junction giữ nguyên.

[Tám thứ tự import](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/import-orders.json) PASS trong process mới:
identity trước auth; auth trước identity; transaction/service/query/policy/API trước; access trước identity/auth.
Identity-first và access-first chưa nạp core.auth; alias cùng object sau composition, không circular import.

[12 nhóm kiểm identity](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/checks.json) PASS.
[SQL/behavior](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/sql-equivalence.json): 37 ca principal/72 statement-bind-order MySQL khớp trước-sau.
Gồm đủ 32 tổ hợp năm role, role lặp, unknown role riêng/kết hợp, account thiếu/inactive; giá trị kỳ vọng bảng quyền độc lập, không lấy production helper làm oracle.
[Require matrix](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/require-equivalence.json): 320 ca allow/deny PASS.
[Current account flows](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/current-account-flows.json): hai luồng/7 SQL-bind PASS, thu hồi role hoặc deactivate giữa hai lần đọc được nhìn thấy ở lần sau.
Dataclass frozen/field order/hash và exact permission table được kiểm; account password field giả lập không được trả ra Principal.

[Access/INTERNAL regression](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/access-checks.json): 11 nhóm PASS, 231 ca/189 SQL-bind gồm 11 scope compile, 66 INTERNAL guard/76 SQL và 105 ASGI.
[Listing](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/listing-checks.json): 11 nhóm PASS, 91 ca/134 SQL, 53 ASGI.
[Audit/command](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/audit-regression-checks.json): 14 nhóm PASS, 39 ca/178 SQL và hai lỗi INSERT/25 SQL, bốn ca version, fake transaction.
[Workload](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/workload-checks.json): tám nhóm PASS, 32 ca/188 SQL, 31 fixture thời gian/chín ASGI.
OpenAPI nguyên document so baseline trước lát cắt và các bộ hồi quy khớp, 15 paths.
[Health/CORS](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/pytest-health.xml): 7 PASS, không thu fixture MySQL; down-state chỉ probe loopback port 1.
Các checker ghi SQL/network/dataset/private-config/model-import bằng 0; socketpair nội bộ asyncio Windows được phép.
Tất cả bộ kiểm trên PASS lần đầu; recorder/principal giả lập/fake transaction không thay nghiệm thu MySQL.

Lệnh kiểm mới từ helpdesk/, sau dot-source scripts/use-project-storage.ps1:

    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-identity-authorization-01/check-import-orders.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-identity-authorization-01/check-identity.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-identity-authorization-01/check-access-regression.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-identity-authorization-01/check-listing-regression.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-identity-authorization-01/check-audit-command-regression.py
    ./.venv/Scripts/python.exe evidence/2026-11-07/ARCH-01-identity-authorization-01/check-workload-regression.py
    ./.venv/Scripts/python.exe -m pytest tests/test_health.py -q --tb=short -p no:cacheprovider --basetemp=.local/tmp/arch-01-identity-authorization-20261107-01 --junitxml=evidence/2026-11-07/ARCH-01-identity-authorization-01/pytest-health.xml

Đây là bản ghi lệnh đã chạy, không tái dùng artifact/temp đã tồn tại.
[Baseline/backup](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/verification.json).
Backup helpdesk/.local/backups/arch-01-identity-authorization-20261107-01/: phục hồi core/auth.py đúng backup và chỉ gỡ ba source mới nếu cần, không reset toàn repo.
Ba tài liệu có backup riêng để khôi phục trong phạm vi được duyệt; giữ nhật ký/evidence và thay đổi mới hơn.

[Khảo sát runtime chỉ đọc](../../evidence/2026-11-07/ARCH-01-identity-authorization-01/runtime-readonly-survey.json):
my.ini vẫn dẫn basedir/datadir/log/PID về mirror; workspace có binary/datadir vật lý riêng, chưa xác minh cold consistency hoặc kết nối.
Có hai process mysqld 6004/7780, chưa xác minh executable/datadir; không tác động. Netstat không thấy listener 3307 tại lúc khảo sát.
Helper stop đúng tên stop-local-db.py có guard version/port/datadir; chỉ đọc source, không chạy.
mysql-init.sql hiện không tồn tại; start helper có nhánh auto init-file nếu file xuất hiện, cần xét trong phạm vi runtime được duyệt riêng.
Không đọc db-admin/db/demo-auth content, không sửa/start/stop DB hoặc chạy fixture.
Danh sách hữu hạn chuẩn bị trước P5 và phạm vi runtime tiếp theo được trình trong chat; chưa tự thêm task/dependency hay phê duyệt mới vào file 10.

Chưa nghiệm thu MySQL authentication/current roles/visibility/INTERNAL/locking/persistence/transaction/schema drift thật, hoặc model/worker/pipeline P5.
Giữ NLP-QUAL-01/ENGINE-QUAL-01/INV-02, 23/51, các gate và ARCH-01 IN_PROGRESS.
Chưa thực hiện lát cắt tiếp theo/P6, commit hoặc push.


## ARCH-01-runtime-db-01 — 07/11/2026

D-12 cho phép đúng hai file runtime: .local/my.ini và scripts/start-local-db.ps1; ba tài liệu hiện tại, evidence/backup và runtime writes riêng.
Không sửa source ứng dụng, fixture hoặc migration. Baseline 658 file, năm backup; 40 source của chín lát cắt trước và 226 artifact manifest entries khớp trước sửa.

| File/thao tác | Thay đổi |
| --- | --- |
| Sửa .local/my.ini | Chỉ basedir/datadir/log-error/pid-file từ mirror sang helpdesk/ workspace; giữ port 3307, collation và mọi option khác |
| Sửa scripts/start-local-db.ps1 | Guard D:/workspace/physical paths, option set, loopback/port/collation; chặn init-file/includes, yêu cầu datadir đã có và đọc độc quyền các file trước start; launch Hidden như cũ |

[Cold backup](../../evidence/2026-11-07/ARCH-01-runtime-db-01/cold-backup.json): 206 file / 214.204.176 byte, giữ đồng thời FileAccess.Read + FileShare.None cho toàn bộ file và đối chiếu SHA256 nguồn–backup, không có reparse point.
Backup hai file runtime và ba tài liệu có manifest trong [baseline](../../evidence/2026-11-07/ARCH-01-runtime-db-01/baseline.json).
Datadir backup nằm riêng tại helpdesk/.local/backups/arch-01-runtime-db-20261107-01/mysql-data-cold/; không khôi phục đè DB.
Helper cold-copy đầu lỗi khi tổng hợp dung lượng manifest sau khi copy/hash; giữ log lỗi, khóa lại và kiểm 206/206 để hoàn tất manifest trước start.
[Guard](../../evidence/2026-11-07/ARCH-01-runtime-db-01/start-guard-checks.json) 11 ca PASS với mock launch/input; không sửa ini thật để thử ca lỗi.
Hai lượt mock đầu lỗi scope của harness, giữ log. Observer start đầu chưa parse whole quoted defaults-file argument; giữ log, xác minh cùng instance, không start lại.
Finalizer đầu kiểm link source.diff trước khi tạo artifact nên lỗi thứ tự harness; giữ finalize.log, sửa kiểm pending artifact của chính run và đối chiếu link sau khi tạo.

[Ownership](../../evidence/2026-11-07/ARCH-01-runtime-db-01/ownership.json): start PID 13852, child/listener PID 15452, port 3307; executable/defaults-file đúng workspace, creation time/launcher/tree xác minh.
PID 6004/7780 thuộc cây MySQL80, nghe 3306/33060; không dừng hoặc sửa cấu hình instance này. Không thao tác mirror hoặc initialize/reset.
Kết nối dùng credential local trong bộ nhớ, không ghi credential vào evidence.
[Audit trước](../../evidence/2026-11-07/ARCH-01-runtime-db-01/main-db-before.json) và [sau](../../evidence/2026-11-07/ARCH-01-runtime-db-01/main-db-after.json): MySQL 8.4.13:3307, datadir workspace; helpdesk_dev có 21 bảng gồm alembic_version, registry nghiệp vụ 20 bảng, revision p4_002 và không drift.
Main DB chỉ READ ONLY / consistent snapshot / ROLLBACK; count/fingerprint dữ liệu và DDL trước–sau bằng nhau; không migrate/seed/reset DB chính.

[JUnit mới](../../evidence/2026-11-07/ARCH-01-runtime-db-01/pytest-runtime.xml): 26 PASS, 0 fail/error/skip, gồm đúng 19 P4 MySQL + 7 health/CORS, 14,05 giây theo console.
Chạy pytest.main với đúng tests/test_p4_mysql.py và tests/test_health.py, plugin runtime_db_guard chỉ quan sát SQL/ghi ownership và chặn write ngoài schema test; không sửa test/application để PASS.
Kiểm P4 thật gồm schema/seed guard/FK/unique/history, auth/current role/deactivate/JWT/scope, lock/rollback/idempotency/concurrency, workload/policy và ticket/INTERNAL.
[Schema ownership](../../evidence/2026-11-07/ARCH-01-runtime-db-01/schema-ownership.json): chỉ helpdesk_p4_test_efc59a0dc8e1, intent ghi trước CREATE và success ghi sau; fixture đã DROP, finally không phải DROP thêm; schema set trở lại đúng trước test.
Finally có đường cleanup exact run-owned names nếu setup/test lỗi; lượt này setup/tests PASS nên chưa fault-inject nhánh đó.
Một cảnh báo Starlette/httpx deprecation giữ nguyên; không nâng dependency.

[Shutdown](../../evidence/2026-11-07/ARCH-01-runtime-db-01/shutdown.json) PASS: tái đối chiếu PID/creation/tree/executable/defaults, listener, PID file và SQL version/port/datadir rồi mới gọi stop-local-db.py nguyên bản.
13852/15452 đã thoát, 3307 trống, PID 6004/7780 giữ nguyên; không forced stop.
[Runtime sau](../../evidence/2026-11-07/ARCH-01-runtime-db-01/runtime-after.json) kiểm datadir không bị giữ và cold backup nguyên vẹn; physical runtime bytes có thay đổi hợp lệ, không tuyên bố datadir byte-identical sau start/test/shutdown.
[Lệnh](../../evidence/2026-11-07/ARCH-01-runtime-db-01/commands.json), [diff](../../evidence/2026-11-07/ARCH-01-runtime-db-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-runtime-db-01/verification.json).

Khôi phục cấu hình/helper bằng đúng hai backup đã hash khi instance của lượt này đã dừng; không chạy helper cấu hình cũ dẫn mirror.
Ba tài liệu có backup riêng; giữ evidence/lịch sử và chỉnh sửa mới hơn. Cold data chỉ là bản dự phòng, mọi restore DB là thao tác riêng cần duyệt; lượt này không phục hồi đè.
Không chạy full suite 217, API process riêng/browser/frontend, inference/solver/worker hoặc fault-injection process crash; 217 PASS vẫn là evidence lịch sử.
MySQL regression P4 không thay nghiệm thu lease/retry/analysis/dispatch/assignment pipeline P5 hoặc toàn ARCH-01.
Giữ 23/51, G0/G1/G2, chưa G3/G4/G5; NLP-QUAL-01/ENGINE-QUAL-01/INV-02 không đóng; ARCH-01 IN_PROGRESS.
P5 vẫn NOT_STARTED; phạm vi bắt đầu P5 và phần chuẩn bị còn lại chỉ trình trong chat để duyệt. Chưa P6/commit/push.


## ARCH-01-analysis-config-01 — 07/11/2026

D-14 cho phép đúng hai source tạo và một source sửa, ba tài liệu hiện tại, evidence/backup riêng và kiểm không DB.
Baseline811 file, bốn backup tại .local/backups/arch-01-analysis-config-20261107-01; trước sửa các manifest đã nghiệm thu khớp,365 artifact entries được đối chiếu.

| Thao tác | File dưới backend/app/ | Nội dung |
| --- | --- | --- |
| Tạo | modules/analysis/__init__.py | Package giao diện có chức năng thực, không tự import NLP |
| Tạo | modules/analysis/configuration.py | analysis_hash chuyển nguyên function AST; chỉ phụ thuộc hashlib/platform config/shared hashing |
| Sửa | services/tickets.py | Re-export cùng object; giữ imports khác và toàn bộ caller/AST còn lại |

Giữ đúng năm chuỗi đường dẫn/order: configs/nlp-candidate-v1.json, configs/nlp-rules-v1.json, configs/references-v1.json, configs/taxonomy-v1.json, backend/app/nlp/model-lock.json.
Giữ read_bytes, SHA256 từng file, canonical JSON/SHA256, policy_hash và lỗi ban đầu; không đổi fingerprint/dedupe nlp:<ticket>:<revision>:<config_hash>.
APP_ROOT từ platform và alias cũ là cùng object/trỏ helpdesk workspace; env/config/model/cache/CLI/discovery/junction không chuyển.
Không chỉnh candidate/config-lock/NLP/engine/DTO/schema/migration, worker P5-01 hoặc caller API/service.

[Import](../../evidence/2026-11-07/ARCH-01-analysis-config-01/import-orders.json):8 process mới PASS; alias old/new/API cùng object, analysis-first không import API/service/NLP/worker.
[Checks](../../evidence/2026-11-07/ARCH-01-analysis-config-01/checks.json):10 nhóm PASS; function AST nguyên vẹn, caller và module service ngoài extraction giữ AST, dependency chỉ platform/shared/stdlib.
[Hash](../../evidence/2026-11-07/ARCH-01-analysis-config-01/hash-equivalence.json):72 cặp success trước–sau so oracle JSON/SHA256 độc lập,7 cặp lỗi (2 policy không JSON,5 read errors),2 kiểm policy object đi nguyên vào canonical hash.
Tám policy vector dùng file thật và tám bộ bytes recorder; không sửa config để thử thay bytes. Spy xác nhận đúng path/read order.
[Job dedupe](../../evidence/2026-11-07/ARCH-01-analysis-config-01/job-dedupe-equivalence.json):24 cặp statement/bind/order/return bằng MySQL dialect recorder, không có connection thật.
OpenAPI mới từ app factory khớp nguyên document15 paths với artifact identity đã nghiệm thu; baseline OpenAPI là evidence lịch sử, current là kiểm mới.
[Health](../../evidence/2026-11-07/ARCH-01-analysis-config-01/pytest-health.xml):7 PASS, chỉ down-state loopback port1; không thu fixture MySQL hoặc chạy API process.
Guard:0 SQL connection/network ngoài health probe,0 dataset/private config/model cache opens và0 model/worker runtime imports. Không nạp model/chạy worker hoặc mở holdout.
Candidate13/13 và config-lock5/5 khớp, không đổi hashes để vượt guard. Bộ kiểm thực thi PASS lần đầu.
Một apply_patch ban đầu bị từ chối do context blank-line không khớp; xác minh backup/source còn nguyên và không có partial write, rồi áp dụng đúng context.

Lệnh tại helpdesk/, sau dot-source scripts/use-project-storage.ps1, với temp/evidence D riêng:

    ./.venv/Scripts/python.exe -B evidence/2026-11-07/ARCH-01-analysis-config-01/check-import-orders.py
    ./.venv/Scripts/python.exe -B evidence/2026-11-07/ARCH-01-analysis-config-01/check-analysis-config.py
    ./.venv/Scripts/python.exe -B evidence/2026-11-07/ARCH-01-analysis-config-01/check-health.py

[Baseline/backup](../../evidence/2026-11-07/ARCH-01-analysis-config-01/baseline.json), [lệnh](../../evidence/2026-11-07/ARCH-01-analysis-config-01/commands.json), [source diff](../../evidence/2026-11-07/ARCH-01-analysis-config-01/source.diff), [verification](../../evidence/2026-11-07/ARCH-01-analysis-config-01/verification.json).
Khôi phục chỉ services/tickets.py và ba tài liệu bằng backup, gỡ đúng hai source mới nếu rollback được thực hiện; giữ evidence/chỉnh sửa mới hơn, không reset/clean toàn repo.
P5-01 DONE/70 PASS/model/DB là lịch sử được giữ hash; lần này không tái nghiệm thu MySQL persistence/unique/replay/transaction hoặc NLP/worker/pipeline P5-02.
Giữ24/51, gate/quality blocker/holdout lock và ARCH-01 IN_PROGRESS; chưa P6/commit/push.
P5-02 đủ dependency P5-01/P2-04; phạm vi nối job NLP → analysis → policy/gate chỉ trình trong chat để duyệt, không tạo thêm dependency từ các chuyển đổi được để chặng sau.
