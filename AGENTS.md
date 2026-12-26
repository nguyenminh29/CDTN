# Repository Guidelines

## Điểm vào bắt buộc cho mỗi phiên

Dự án IT Helpdesk nằm trực tiếp tại `D:\CDTN\official project`; ứng dụng ở `helpdesk/`, thiết kế ở `research/`. Chỉ dùng đường dẫn vật lý này cho clone, cấu hình và các lệnh hiện hành; người clone không cần tạo hoặc sử dụng junction hay đường dẫn tương thích trên máy phát triển. Cài mới theo [hướng dẫn clone](helpdesk/docs/clone-setup.md). Đường dẫn trong evidence và hồ sơ theo mốc lịch sử chỉ để đối chiếu, không phải vị trí cài đặt hiện hành. File này áp dụng cho toàn bộ workspace hiện tại. Trước khi làm việc, đọc cả [AGENTS của bản mirror gốc](D:/CodexData/.chatgpt-projects/g-p-6ac071b07cb88191927555708c8dd823/AGENTS.md) và AGENTS con nếu có. Mirror gốc nằm ngoài workspace này, chỉ đọc để đối chiếu; không chuyển sang sửa/chạy ứng dụng ở đó. Không cần bỏ thuộc tính chỉ đọc hoặc sửa file AGENTS do mirror sinh ra để áp dụng quy tắc này.

## Nguồn chuẩn và quyền sửa

- `research/` của dự án là nguồn chuẩn về thiết kế; file kế hoạch **10** là nguồn trạng thái task và quyết định đã duyệt. Chỉ phần được xác nhận mới thuộc baseline; file 07 và các biến thể lab 08 không tự được áp dụng.
- Mục **7–9** của báo cáo `outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md` đã được người dùng chốt. Áp dụng dần theo **D-01 / ARCH-01** trong file 10; chưa tự thực hiện migration chỉ vì đọc AGENTS.
- Chỉ tạo/sửa/di chuyển/xóa file trong phạm vi người dùng đã đồng ý. Ngoài phạm vi, hoặc cần thay đổi baseline: báo lý do, file bị ảnh hưởng, phương án và kiểm tra dự kiến; **đợi phê duyệt trước khi ghi**. Không coi im lặng là đồng ý.
- Giữ `sources/` chỉ đọc, bảo toàn evidence và migration lịch sử. Code đang chạy là bằng chứng hiện trạng, không tự thay giá trị chuẩn của `research/`.

## Phạm vi workspace

Dùng đường dẫn trên **D:**; không tạo bản làm việc trên C:. Không sửa dự án khác hoặc `.codegraph/codegraph.db` như tác dụng phụ. Đọc task/phụ thuộc hiện tại trong file 10 thay vì suy bước tiếp theo từ lịch sử chat.

## 1. Thứ bậc tài liệu và xử lý mâu thuẫn

Các đường dẫn bên dưới tính từ **project root** nêu trên, trừ khi ghi rõ khác. Quy chuẩn được người dùng xác nhận ngày 06/11/2026.

1. Tuân thủ yêu cầu/phê duyệt rõ ràng mới nhất của người dùng và AGENTS đang áp dụng. Yêu cầu khảo sát hoặc sửa tài liệu không tự cho phép triển khai chặng tiếp theo.
2. **`research/` là giá trị chân lý** về nghiệp vụ, kiến trúc, thuật toán, dữ liệu và nghiệm thu. Bộ đã chốt là 00–05, 09 và các quyết định `CONFIRMED` trong file 10. File 10 là nguồn trạng thái task/dependency/quyết định duy nhất.
3. Quyết định mới đã xác nhận chỉ cập nhật đúng phần được ghi rõ; không vô hiệu toàn bộ đặc tả cũ. Nếu các tài liệu chuẩn còn mâu thuẫn, báo đường dẫn/mục và chờ làm rõ; không tự chọn phương án thuận tiện để code.
4. **D-01 tiếp nhận toàn bộ mục 7–9 của báo cáo kiến trúc** làm phụ lục quy chuẩn tổ chức code và lộ trình chuyển đổi. Phần folder của file 09 mục 4 được cập nhật theo D-01; quy tắc nghiệp vụ, contract, stack, solver và đánh giá vẫn theo research. Các nhận xét khác trong báo cáo không tự thành thay đổi được phê duyệt.
5. `helpdesk/docs/`, source/schema/test/evidence xác minh hiện trạng thực thi. Nếu code khác research, ghi độ lệch và đề xuất xử lý, không sửa nghiên cứu để hợp thức hóa code. Chat cũ hoặc báo cáo chưa duyệt không đứng trên baseline.
6. Không phải mọi file nghiên cứu đều được duyệt: 07 và biến thể deadline hard constraint trong lab 08 vẫn ngoài baseline. Không lấy số đo pilot/lab thay nghiệm thu ứng dụng hoặc thực nghiệm cuối.

## 2. Checklist bắt đầu mỗi phiên — trước mọi ghi file

### 2.1. Đọc theo thứ tự bắt buộc

1. Đọc file này, AGENTS bản mirror và AGENTS con trong phạm vi sửa. Kiểm tra đúng workspace trên D: và các thay đổi đang có; không ghi đè chỉnh sửa của người dùng.
2. Đọc `research/START_HERE.md`, `research/README.md` và mục phạm vi/nguyên tắc của `research/00_Muc_luc_va_Doi_chieu_BM02.md`.
3. Đọc `research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md`: mục 1–3, task và dependency trong mục 5, ARCH-01, gate liên quan trong mục 4, nhật ký/blocker mới nhất trong mục 11 và toàn bộ mục 13. Không mặc định trạng thái buổi trước vẫn đúng.
4. Đọc đủ phần đặc tả theo bảng dưới, không chỉ tìm tên hàm/API cần sửa.
5. Đọc đầy đủ **mục 7, 8, 9** của `outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md`; đối chiếu D-01 và ARCH-01. Đích kiến trúc đã chốt không có nghĩa mọi folder đã tồn tại hoặc được di chuyển ngay.
6. Đọc hồ sơ triển khai/runbook, source, schema, config, test và evidence liên quan đúng version. CodeGraph chỉ hỗ trợ khảo sát: kiểm freshness/coverage và đọc bù source bị bỏ sót; không tự ghi/reindex graph.

| Task/chặng | Research cần đọc theo phạm vi |
| --- | --- |
| P0–P1: nền, contract, policy, dữ liệu | 00, 01, 02, 03, 05, 09 và task trong 10 |
| P2: NLP | 03; policy/gate của 01; contract/pipeline của 09; dữ liệu/đánh giá của 05 |
| P3: engine/baseline | 04; baseline/metrics của 05; capacity/SLA và contract của 09 |
| P4–P5: API, DB, worker | 02, 09 và UC/quyền tương ứng trong 01 |
| P6–P7: UI, lifecycle, ngoại lệ | 01; API/transaction của 02; reopen/SLA của 09 |
| P8–P10: test, thực nghiệm, bàn giao | 05; invariant của 01; persistence/API của 02; 09 |
| ARCH-01 hoặc đổi vị trí module | 02; file 09 mục 4; D-01/ARCH-01 trong 10; báo cáo mục 7–9; đặc tả của module bị chạm |

Không đọc được tài liệu bắt buộc thì báo chính xác file/mục thiếu và dừng phần phụ thuộc; không đoán nội dung. Khảo sát tài liệu không đòi khởi động DB/model/API.

### 2.2. Báo phạm vi đầu phiên

Trước khi sửa, nêu ngắn gọn:

- Task ID, đầu ra, dependency đủ bằng chứng DONE và đầu vào còn thiếu thuộc task nào.
- Tài liệu/mục, decision ID làm căn cứ và độ lệch hiện trạng so với cấu trúc đích.
- File hoặc nhóm đường dẫn dự kiến tạo/sửa/di chuyển/xóa; yêu cầu/phê duyệt nào cho phép các thao tác đó.
- Kiểm tra dự kiến và tác động có thể cần duyệt: API/DB, candidate hash, đường dẫn, dependency hoặc baseline.

Nếu chưa được giao task, chỉ đề xuất bước đủ phụ thuộc theo file 10, không tự code. Không tự mở P5/worker hoặc refactor toàn repo khi người dùng chỉ yêu cầu báo cáo/cập nhật tài liệu.

## 3. Quy trình phê duyệt thay đổi

**Không tự ý chỉnh sửa file khi chưa có sự đồng ý của người dùng.** Áp dụng cả tạo file, format, rename/move, delete, codegen, script ghi file, migration/seed, cập nhật hash và công cụ ghi DB/index. Không dùng một công cụ khác để né quy tắc.

- Có thể đọc/tìm kiếm/phân tích và chuẩn bị diff đề xuất. Chỉ ghi khi yêu cầu hiện tại hoặc phê duyệt còn hiệu lực đã cho phép rõ phạm vi file/thao tác. Đã được đồng ý phạm vi thì thực hiện trong phạm vi đó, không xin lại cho từng lệnh.
- Giao một task không tự cho phép sửa mọi file research, thay baseline hoặc chỉnh thêm ngoài phạm vi đã đồng ý. Nếu chưa rõ quyền sửa, trình danh sách cụ thể và **đợi xác nhận trước khi ghi**.
- Mọi thay đổi khác chuẩn đã chốt — actor/lifecycle/quyền, auto/review, contract/schema, objective/hard constraints, SLA/policy, stack/process, data/protocol, dependency hoặc kiến trúc D-01 — phải báo lại và **chờ phê duyệt trước khi sửa tài liệu hay hiện thực phương án mới**. Source khác chuẩn, test fail hoặc “dễ làm hơn” không tạo quyền tự thay đổi.
- Yêu cầu thay đổi trình trong trao đổi: vấn đề/bằng chứng; file/mục hiện tại; phương án giữ chuẩn và phương án mới; affected tasks/files/API/DB/data/test/hash; diff dự kiến, kiểm chứng và cách khôi phục. Không tự ghi proposal vào research/file 10 nếu chưa được phép ghi file đó.
- Im lặng, hết thời gian chờ, nhãn `PENDING_APPROVAL` hoặc test PASS không phải đồng ý. Trong lúc chờ chỉ tiếp tục phần độc lập đã được giao và được phép.
- Sau phê duyệt, ghi decision ở mục 13 file 10 trong phạm vi được phép: nội dung, ngày, người chốt, affected tasks/files, trạng thái. Đồng bộ tài liệu/code/test theo phương án đã duyệt, bảo toàn lịch sử; không mở rộng phê duyệt cục bộ ra toàn dự án.
- Cập nhật tiến độ cuối phiên trong file 10 cũng phải nằm trong quyền ghi của task; nếu chưa có, bàn giao nội dung/diff nhật ký để duyệt thay vì tự sửa hoặc đánh dấu DONE.

## 4. Kiến trúc đích đã chốt theo D-01

Giữ **modular monolith**, một repo, một MySQL và backend package chung; API/worker có entrypoint riêng. Không thêm microservices/broker/Redis/Celery, DDD/CQRS hoặc tầng chỉ để đủ tên folder.

```text
helpdesk/backend/app/
  main.py, bootstrap.py
  api/                  # router chung, dependencies, middleware, errors/serialization HTTP
  platform/             # config, database, transactions/lock/idempotency, logging
  shared/               # errors, hashing, clock, contracts liên module
  modules/
    identity/ tickets/ resources/ policies/ analysis/
    dispatch/engine/    # engine thuần; snapshot builder/commit ở ngoài engine
    reviews/ notifications/
  worker/               # main, runner, job_repository, scheduler, handlers
  models/               # metadata registry/compatibility export khi chuyển tiếp
helpdesk/backend/tests/ # unit, contracts, integration, worker
helpdesk/frontend/src/ # app, pages, features, shared, test
helpdesk/tests/e2e/     # khi pipeline tồn tại
helpdesk/scripts/      # dev, data, validation, release
```

Cây đầy đủ và trách nhiệm từng file ở báo cáo mục 7. Tạo dần theo chức năng thực, không tạo folder rỗng hàng loạt. Giữ lifecycle `configs/`, `datasets/`, model/runtime/local cache; không di chuyển `work/`, sources hoặc evidence lịch sử để “chuẩn hóa”. Thí nghiệm mới dùng mẫu `experiments/<id>/{README.md,src,config,manifests,runs/<run-id>}` trong vùng được giao; app không import experiment.

### 4.1. Ranh giới phụ thuộc bắt buộc

- `main/bootstrap` chỉ wiring; `router → service/queries → repository → DB`. Router không tự tính workload/eligibility hoặc tự ghi nghiệp vụ.
- Repository nhận connection của command, không tự commit, không import FastAPI/router. Service điều phối quyền, transition và invariant.
- Module dùng public service/contract; query liên miền có adapter rõ. Không import private repository/model chéo tràn lan hoặc tạo vòng phụ thuộc.
- `shared` không import feature; chỉ giữ khái niệm dùng chung, không gom mọi thứ vào `utils`.
- `analysis` và `dispatch/engine` không import API/worker; engine không query/ghi DB. NLP/solve ngoài transaction ghi.
- Worker điều phối; rule/commit protocol ở service để API/manual operation dùng chung invariant.
- Validator/oracle giữ implementation độc lập, không dùng lại helper dựng model/filter để tự xác nhận nghiệm. Kiểm cả source cùng graph, không tin graph thiếu cạnh là không có dependency.

### 4.2. Mapping chuẩn từ báo cáo mục 8

| Hiện tại | Đích |
| --- | --- |
| `core/config.py`, `core/database.py` | `platform/config.py`, `platform/database.py` |
| `core/auth.py` | identity authentication/authorization; tickets access; shared errors |
| `api/routes.py` | auth router và API dependencies/middleware/errors |
| API/service ticket | `modules/tickets/`, tách query/repository phù hợp |
| `services/resources.py` | resources; policies riêng; HTTP serialization riêng |
| `services/commands.py` | platform transactions; giữ lock/idempotency; event/notify qua giao diện rõ |
| `services/seed.py` | `scripts/data/`; canonical hash sang shared hashing |
| Model/schema tập trung | Model theo module, một metadata registry; DTO nội bộ theo module, contract công khai dùng chung |
| `nlp/`, `assignment/` | Giữ trước; chuyển sang analysis và dispatch/engine khi có kế hoạch compatibility/hash được duyệt |
| Frontend App/API | app composition, shared API client, features theo P6/P7 |
| Test/script hiện tại | Chuyển dần theo loại; cập nhật discovery/import và giữ wrapper lệnh runbook |

## 5. Lộ trình chuyển đổi và guard bắt buộc

Theo báo cáo mục 9: **baseline → chuẩn hóa nhỏ → tách module → P5 theo kiến trúc mới → P6/P7 theo feature → khóa chuẩn mở rộng**. ARCH-01 quản lý đổi cấu trúc; nghiệp vụ P5/P6/P7 vẫn có task và nghiệm thu riêng. Hướng kiến trúc được duyệt không đồng nghĩa migration đã làm hoặc được thực hiện ngay trong mọi task.

Trước mỗi lát cắt đã được phép:

1. Kiểm baseline source/config/lock/evidence, mapping old/new và chỉnh sửa sẵn có. Backup/artifact chỉ tạo trong phạm vi được phép.
2. Chọn diff nhỏ giữ hành vi; không gộp move toàn code, thay model/solver/policy và phát triển worker trong một lần.
3. Kiểm `APP_ROOT`/`parents[3]`, `.env`, config/model/cache, import, pytest discovery, CLI/runbook và Windows junction C→D trước khi move.
4. **Candidate NLP kiểm `runtime_hashes`:** format/import/move cũng có thể làm mất hiệu lực. Báo ảnh hưởng và duyệt phương án version/revalidation trước khi chạm file. Không sửa hash để vượt guard, không tắt kiểm tra, không tune trên holdout cuối.
5. Giữ nguyên `schema_v1`, migration đã bàn giao và snapshot/evidence cũ. Một metadata registry; kiểm schema drift. Không tự reset DB, sửa migration lịch sử hoặc seed lại dữ liệu đang có.
6. Kiểm API/JSON/DTO, quyền/INTERNAL, lock order, rollback/idempotency, revision/version, unique owner và capacity/slots theo phạm vi. Giữ NLP-QUAL-01 và ENGINE-QUAL-01 đến khi có bằng chứng giải quyết đúng protocol.

## 6. Thực thi, style và kiểm chứng

Dùng `helpdesk/docs/runbook.md` và lệnh tương ứng cấu trúc thực; không chạy theo folder đích chưa tồn tại. Trong PowerShell mới tại `helpdesk/`, trước build/test/cài/tải đã được phép:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
```

Giữ runtime/lock đã kiểm, không tự nâng package. API dùng `./scripts/start-api.ps1`; frontend dùng Node portable đã pin và `npm --prefix frontend run dev` hoặc `run build`. Chỉ khởi động DB/worker hoặc migration/seed khi task cho phép; không dừng tiến trình không rõ chủ.

- Python: bốn space, `snake_case`, class `PascalCase`, explicit imports, public type và SQL dễ đọc. TS/TSX: hai space, component `PascalCase`, function `camelCase`, giữ strict mode. Bổ sung lint/formatter theo task đã duyệt; không format toàn repo ngoài phạm vi.
- pytest: `test_*.py`/`test_*`; lệnh hiện hành `./.venv/Scripts/python.exe -m pytest ...`; cập nhật config khi chuyển test. Chạy focused tests rồi regression phù hợp; không bịa coverage threshold hoặc số PASS.
- Lock/concurrency/transaction phải kiểm trên MySQL test riêng; không nghiệm thu bằng SQLite. Đọc fixture trước khi chạy vì có tạo/xóa schema test.
- Với tài liệu, kiểm diff/link/task/decision và tính nhất quán; không cần khởi động ứng dụng chỉ để sửa hướng dẫn.
- Phân biệt test mới chạy với evidence lịch sử; ghi PASS/FAIL và giới hạn. Không parse/predict/tune holdout cuối trước P9/protocol đã duyệt.
- Secret ở `.local/`/env, không đưa vào log/report/frontend; không giao venv/dependencies/model binary hoặc credential như source.

## 7. Kết thúc và bàn giao phiên

1. Rà soát diff chỉ trong file/thao tác được phép; kiểm hash/phần bảo vệ, không ghi đè evidence. Artifact mới dùng run-id riêng khi được phép.
2. Báo đầu ra, file thay đổi, kiểm tra thực chạy, lỗi còn mở, yêu cầu đang chờ duyệt và phần chưa làm. Có thiết kế hoặc có file chưa đủ để DONE.
3. Khi được phép ghi file 10: cập nhật đúng dòng task, thêm nhật ký mục 11, ghi quyết định mục 13 khi có phê duyệt; không sửa dòng lịch sử. Giữ mẫu số 51 task lõi, ARCH-01 theo dõi riêng, không đóng gate theo tỷ lệ task.
4. Nêu bước/task kế tiếp với dependency hiện tại; chưa tự thực hiện ngoài phạm vi. Khi tiếp tục sau compaction, đọc lại trạng thái và quyền sửa trước khi ghi tiếp.

## 8. Rule và skill Codex của repository

- File này là rule hướng dẫn dự án. [Thiết lập Codex](.codex/README.md) ghi cách nạp, bản đồ code đã khảo sát và giới hạn kiểm chứng; không thay research hoặc trở thành bảng trạng thái task thứ hai.
- `.codex/rules/helpdesk.rules` chỉ là execution policy cho prefix lệnh Git; không cấp quyền sửa file, chạy DB/worker hoặc đổi baseline. Không coi prefix rules là lớp bảo vệ đầy đủ mọi cú pháp shell hay đường dẫn.
- Skill riêng đặt tại `.agents/skills/`: `helpdesk-task-preflight` cho kiểm task/dependency/phạm vi trước triển khai; `helpdesk-verify-change` cho chọn và chạy kiểm chứng đúng tác động. Đọc `SKILL.md` tương ứng khi tác vụ cần; skill không tự cấp quyền triển khai ARCH-01/P5 hoặc cập nhật file 10.
- Các việc phổ thông như Word, PDF, spreadsheet, presentation, Figma và cấu hình Codex dùng skill hệ thống/plugin sẵn có khi phù hợp. Không sao chép kho skill hệ thống vào repo hoặc tự cài thêm dependency/skill cho công việc chưa được giao.
