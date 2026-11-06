# Báo cáo source code, kiến trúc và đề xuất cấu trúc thư mục

**Dự án:** IT Helpdesk — Chuyên đề tốt nghiệp  
**Ngày khảo sát:** 06/11/2026  
**Phạm vi:** ứng dụng `helpdesk/`, các script nghiên cứu trong `work/` và tài liệu triển khai liên quan. Đường dẫn source trong báo cáo được tính từ thư mục dự án chứa hai thư mục này.

## 1. Nhận định chính

Ứng dụng hiện phù hợp với **modular monolith**: một backend chia thành các module, dùng chung MySQL; frontend tách riêng; NLP và bộ phân công có thể tái sử dụng trong một tiến trình worker. Đây là hướng nên tiếp tục cho quy mô hiện tại.

Điểm mạnh rõ nhất là thiết kế tính nhất quán dữ liệu: DTO kiểm tra revision/hash, command có transaction và idempotency, DB chặn hai assignment hiệu lực cho một ticket, solver có validator độc lập. Ranh giới giữa tính toán đề xuất và ghi assignment cũng đã được thể hiện trong code.

Phần còn thiếu quan trọng nhất là **tích hợp worker**. Backend đang lưu job, nhưng chưa có thành phần nhận job, chạy NLP, tạo snapshot, gọi solver và commit kết quả. Frontend hiện mới kiểm tra kết nối. Vì vậy chưa thể mô tả hệ thống như một luồng tự động hoàn chỉnh từ giao diện tới phân công.

Cách chia folder hiện tại sử dụng đồng thời hai hướng: theo tầng kỹ thuật (`api`, `services`, `models`, `schemas`) và theo năng lực (`nlp`, `assignment`). Nên chuyển dần sang **module theo nghiệp vụ**, giữ thuật toán độc lập, làm rõ tầng điều phối và tầng lưu trữ. Việc chỉ đổi tên hoặc di chuyển folder sẽ chưa giải quyết được sự phụ thuộc đang có.

## 2. Phương pháp và độ tin cậy của CodeGraph

Phiên làm việc có cơ sở dữ liệu `D:/CodexData/.codegraph/codegraph.db`, metadata ghi CodeGraph **1.6.2**, trạng thái index `complete`. Không có tool MCP CodeGraph được expose trong phiên, nên khảo sát sử dụng truy vấn SQLite **read-only** trên graph có sẵn, kết hợp đọc trực tiếp source. Không chạy lại index hoặc thay đổi database này.

| Phép kiểm tra | Kết quả |
| --- | --- |
| Toàn bộ index | 149 file, 1.977 node, 4.500 edge |
| Đối chiếu SHA-256 source với index | 149/149 file khớp |
| Source ứng dụng được tính trong khảo sát | 40 file Python/TS/TSX trong `backend/app` và `frontend/src` |
| Source ứng dụng có trong graph | 39 file, 505 node |
| File thiếu trong graph | `helpdesk/backend/app/models/__init__.py`; đã đọc trực tiếp |
| Quan hệ import giữa file runtime được resolve | 78 cặp file phân biệt |
| Chu trình import trong phần graph runtime đã resolve | Không phát hiện; không đủ để khẳng định toàn source không có chu trình |
| Script Python trong `work/` có trong graph | 13 file, 183 node |
| File thuộc `helpdesk/evidence/` trong graph | 44 file; không tính thành module runtime |

“Node” gồm file, import, biến, class, method và function, không đồng nghĩa số hàm. Graph còn nhiều reference không resolve, gồm lời gọi thư viện và tên động; số này không phải số lỗi chương trình. Các phụ thuộc quan trọng có wildcard import, import trong hàm hoặc file model bị thiếu đều được đối chiếu bằng source.

Số liệu trên chỉ bao phủ file CodeGraph đã index và inventory runtime nêu rõ, không phải thống kê mọi file trong workspace. Không tính runtime portable, dependency, model binary, cache hoặc bản sao evidence vào kích thước ứng dụng.

**Bằng chứng tái lập:** [codegraph-evidence.json](codegraph-evidence.json), [script truy vấn](analyze-codegraph.cjs), [graph import chi tiết](runtime-dependencies.mmd). Không sửa source ứng dụng, dữ liệu, các file tham chiếu hoặc kế hoạch tiến độ trong lần khảo sát này.

## 3. Bản đồ module hiện tại

### 3.1. Ứng dụng `helpdesk/`

Số dòng dưới đây là dòng vật lý, gồm comment và dòng trống; số file gồm `__init__.py`, không dùng làm thước đo chất lượng.

| Module | File / dòng | Trách nhiệm và điểm vào chính | Nhận xét |
| --- | --- | --- | --- |
| `backend/app/main.py` | 1 / 57 | `create_app()`, lifespan, CORS, health, lắp router | Có app factory; health readiness vẫn chứa truy vấn policy trực tiếp |
| `core/` | 4 / 182 | `Settings`, `Database`, JWT, password, `Principal`, permission và object scope | Auth đang gộp token, quyền, query ticket và lỗi nghiệp vụ |
| `api/` | 4 / 175 | Auth, user hiện tại, ticket, resource và policy HTTP API | Write delegate tới command/service; read còn viết SQL ngay trong router |
| `services/` | 5 / 384 | Command transaction, tiếp nhận/bổ sung ticket, comment/event, workload, policy và seed | Nghiệp vụ, query, serialize và hạ tầng đang cùng tầng |
| `models/` | 1 / 86 | SQLAlchemy Core `Table`, metadata, FK, unique/check/index | Khai báo **20 bảng nghiệp vụ** trong một file rất nén; cộng `alembic_version` là 21 bảng theo evidence migration |
| `schemas/` | 7 / 836 | Enum, config, dataset, HTTP payload, DTO NLP/snapshot/proposal/command | Hợp đồng dữ liệu là nền tảng tốt; `contracts.py` bao phủ nhiều nghiệp vụ tương lai |
| `nlp/` | 7 / 461 | Encoder MiniLM offline, preprocess, rule, rank, policy, information gate; `NLPService` | Module độc lập đã có chức năng; API chưa gọi inference |
| `assignment/` | 7 / 542 | Snapshot validation, lọc cặp, CP-SAT, baseline, SLA projection, validator; `AssignmentEngine` | Không ghi DB; trả proposal và diagnostics, phù hợp để worker điều phối |
| `frontend/src/` | 3 / 71 | `main.tsx`, `App.tsx`, `getHealth()` | UI loading/error/retry/empty; chưa có login, ticket hay màn hình theo role |

`backend/app/__init__.py` còn một dòng; CSS, config, migration và scripts không nằm trong tổng dòng module ở bảng trên.

Các nhóm hỗ trợ:

- `backend/migrations/`: Alembic `p4_001` → `p4_002`; migration đầu dùng schema snapshot cố định, tránh phụ thuộc model tương lai. Phải giữ snapshot này khi refactor.
- `configs/`: taxonomy, policy, resource seed, reference, rule, config lock và candidate NLP. Đây là đầu vào versioned, không phải các hằng số tùy ý có thể sửa theo mỗi lần chạy.
- `datasets/`: fixture và dữ liệu phát triển/validation/test; tách khỏi dữ liệu vận hành MySQL.
- `scripts/`: chuẩn bị môi trường/DB/model, migrate/seed, chạy kiểm tra, validation và đóng gói evidence. Nhiều script có mục đích theo mốc P0–P4, nên tách script vận hành với script nghiệm thu.
- `tests/`: 6 module test về contract, health, encoder, NLP service, assignment và MySQL P4. Chưa có thư mục frontend test hoặc E2E trong source đã khảo sát.
- `evidence/`, `docs/`: bằng chứng nghiệm thu và hướng dẫn; các `runtime-snapshot` là bản lưu lịch sử.

### 3.2. Source trong `work/`

`work/` hiện là vùng nghiên cứu theo đợt công việc, không phải package ứng dụng. Cần phân biệt kết quả pilot với implementation hiện hành.

| Nhóm | Source / dữ liệu chính | Vai trò và hạn chế |
| --- | --- | --- |
| `feasibility-20261017` — dữ liệu/model | `build_dataset.py`, `fetch_model.py` | Tạo bộ dữ liệu synthetic, tải model phục vụ pilot |
| Pilot NLP | `nlp_experiment.py` | ONNX/tokenizers, so max-reference/mean-top3/centroid, lựa chọn ngưỡng và đánh giá. Khác runtime hiện tại dùng SentenceTransformer/PyTorch và max-reference |
| Pilot phân công | `assignment_experiment.py` | Dict snapshot, baseline, các biến thể objective CP-SAT, metrics, controlled/synthetic cases |
| Guard và kiểm chứng | `guard_experiment.py`, `queue_candidate_experiment.py`, `pipeline_and_verify.py`, `edge_verification.py` | Thử pre/post SLA gate, phương án queue deadline, oracle liệt kê và pipeline mô phỏng; không có transaction hoặc commit assignment |
| Báo cáo/đóng gói | `build_report.py`, `check_deliverables.py` | Tổng hợp artifact, kiểm hash và deliverable; không thuộc runtime |
| `or-tools-learning-20261017` | `build_material.py`, `export_pack.py`, `finalize_local.py` | Sinh tài liệu/lab trong `research/`, xác minh và xuất gói học tập |
| `ba-review`, `implementation-plan`, `chat-cleanup` | Các JSON before/verification/review | Hồ sơ công việc; không có module Python ứng dụng trong inventory hiện tại |

Phụ thuộc nổi bật trong pilot: `pipeline_and_verify`, `guard_experiment` và `edge_verification` cùng dùng `assignment_experiment`; `queue_candidate_experiment` dùng thêm guard. Điều này hợp lý cho thí nghiệm nhưng chưa tạo thành API ổn định để backend import.

**Vấn đề khả chuyển cụ thể:** `work/or-tools-learning-20261017/export_pack.py:9` hardcode output trên ổ C. Nếu cần tái sử dụng, thêm `--output-dir` và mặc định theo project root. Không chạy lại nguyên trạng chỉ để kiểm báo cáo vì script có tác dụng ghi/copy artifact.

Pilot đã tiêu thụ tập test exploratory của nó theo `pipeline_and_verify.py`. Không gộp các chỉ số pilot này với holdout cuối hiện tại. Khảo sát không chạy lại experiment, parse holdout cuối hoặc dùng nó để tune.

## 4. Kiến trúc và luồng xử lý thực tế

### 4.1. Thành phần đã có và phần dự kiến

```mermaid
flowchart LR
    UI[React UI khung] -->|health ready| API[FastAPI]
    CLIENT[HTTP client nghiệp vụ] -->|API v1| API
    API --> AUTH[JWT và quyền hiện tại]
    API --> TX[Command transaction]
    TX --> DB[(MySQL)]
    DB --> JOB[worker_jobs PENDING]
    JOB -. chưa có consumer .-> WORKER[Worker dự kiến P5]
    WORKER -. gọi ngoài transaction ghi .-> NLP[NLPService độc lập]
    WORKER -. snapshot và propose .-> ENGINE[AssignmentEngine độc lập]
    ENGINE --> VALIDATOR[Validator độc lập]
    WORKER -. revalidate và atomic commit .-> DB
```

Mũi tên nét đứt là thiết kế tích hợp chưa triển khai. Việc DB có bảng `worker_jobs`, `assignment_runs`, `review_cases` và DTO `CommitResult` không đồng nghĩa đã có consumer hoặc command cho mọi workflow.

### 4.2. Tạo ticket: luồng hiện có

1. `api/tickets.py:create` nhận payload đã validate và principal từ dependency auth; tính Critical hint bằng rule nhẹ.
2. `services/commands.py:execute` mở transaction, khóa state khi command ảnh hưởng điều phối, đọc lại quyền hiện tại và kiểm idempotency.
3. `services/tickets.py:create_ticket` lấy active policy, tính priority/deadline ban đầu, insert ticket, event, job `NLP_ANALYZE`, notification và review Critical nếu cần.
4. Response idempotency được lưu cùng transaction. HTTP trả sau khi transaction hoàn tất.
5. Job còn pending; chưa có bước tự chạy NLP hoặc tạo assignment.

Đây là nền phù hợp cho xử lý bất đồng bộ: HTTP ghi nhận yêu cầu nhanh, model/solver không chạy trong transaction ghi.

### 4.3. NLP độc lập

`AnalysisRequest` → normalize/template → rule signals → kiểm giới hạn token → encode → xếp hạng category theo max cosine → xác định task/skill → `AnalysisResult` → áp policy → information gate → `PipelineResult`.

Encoder pin revision, kiểm checksum, chạy offline và từ chối input vượt 128 token. Cosine là điểm tương đồng, không phải xác suất đúng. Gate xét cả blocker, không chỉ threshold. Module không tự lưu analysis vào DB hay thay owner.

### 4.4. Phân công độc lập

`DispatchSnapshot` → kiểm version/hash/catalog → tính capacity/slots → lọc eligibility → SLA pre-gate → CP-SAT hoặc baseline → `Proposal` → validator hard constraints độc lập → queue projection → rebuild hữu hạn nếu cần.

Hàm mục tiêu là `F = M × U + V`: ưu tiên giảm tổng trọng số ticket chưa giao, sau đó tối ưu chi phí skill/load/risk. `OPTIMAL` chỉ là tối ưu cho model/batch đang giải. Không suy ra đó là lịch vận hành tối ưu hoặc pipeline tối ưu sau projection. Owner cũ được giữ ngoài biến quyết định.

## 5. Đánh giá kiến trúc

### 5.1. Những thiết kế nên giữ

| Thiết kế | Bằng chứng trong source | Lợi ích |
| --- | --- | --- |
| App factory và dependency injection ban đầu | `main.py:14`, `nlp/service.py:31`, `assignment/engine.py:39` | Có thể truyền settings, encoder, clock và solver factory để kiểm tra độc lập |
| Tách proposal khỏi persistence | `assignment/engine.py:1`, `propose()` | Không giữ khóa DB trong lúc solve, không nhầm COMPUTED với COMMITTED |
| Transaction + idempotency | `services/commands.py:36` | Gộp mutation, audit, job và response; retry cùng key không tạo nghiệp vụ hai lần |
| Quyền hiện tại được đọc lại | `core/auth.py:31`, `services/commands.py:43` | Thay role hoặc vô hiệu tài khoản có hiệu lực dù token chưa hết hạn |
| Owner guard tại DB | `models/__init__.py`, `ticket_assignments.active_ticket_id` | UNIQUE trên generated column chặn hai owner hiệu lực, vẫn lưu lịch sử |
| Contract bất biến và fingerprint | `schemas/contracts.py:39`, `EffectiveTicketData`, `DispatchSnapshot` | Chặn dữ liệu thiếu/stale và binding sai giữa dữ liệu với revision |
| Validator độc lập | `assignment/validator.py:1` | Tính lại hard constraints mà không dùng helper lọc/solver; giảm nguy cơ tự kiểm bằng cùng lỗi |
| Reproducibility | model lock, config hash, candidate runtime hashes, evidence | Theo dõi được source/config nào tạo kết quả nào |

### 5.2. Điểm cần cải thiện theo ưu tiên

**P1 — cần xử lý trước hoặc trong tích hợp P5; P2 — cải thiện khả năng bảo trì và mở rộng.** Đây là mức ưu tiên đề xuất, không phải kết luận mọi mục là bug đang xảy ra.

| Ưu tiên | Phát hiện | Ảnh hưởng | Hướng xử lý |
| --- | --- | --- | --- |
| P1 | Worker, claim/lease/retry, snapshot builder và commit proposal chưa có | Ticket đã lưu chưa đi tới phân công tự động | Thực hiện P5 theo thứ tự hiện có; revalidate toàn batch trong transaction, xử lý job stale/retry/crash |
| P1 | HTTP dùng active policy từ DB, trong khi `NLPService` và `AssignmentEngine` nạp policy từ folder | P5 phải giải quyết binding policy; nếu nối trực tiếp có thể xử lý khác version | Xác định nguồn policy cho từng run; đưa policy/version/hash thống nhất vào context, từ chối mismatch |
| P1 | Logic thời gian/tải hiện diện ở `services/resources.py:28`, `assignment/snapshot.py` và `assignment/sla.py` | HTTP workload và snapshot tương lai có thể lệch availability/horizon/reservation | Chia sẻ quy tắc runtime hoặc có contract/parity tests; validator/oracle độc lập vẫn giữ implementation riêng |
| P2 | Router đọc SQL trực tiếp; service ticket dùng `active_policy` và `resource_json` từ service resource | Khi thêm feature, thay đổi một miền kéo theo router và service miền khác | Tách query/repository theo nghiệp vụ; policy có public service riêng; serialization đặt ở HTTP adapter |
| P2 | `core/auth.py` gộp JWT, permission, SQL scope, ticket lookup và `DomainError` | Auth phụ thuộc ticket/assignment; khó kiểm riêng và mở rộng quyền | Tách authentication, authorization và ticket access/query; lỗi chung ra shared, ánh xạ HTTP ở API |
| P2 | Runtime import `canonical_hash` từ `services/seed.py` | Command và nghiệp vụ phụ thuộc module khởi tạo dữ liệu | Đưa canonical JSON/hash sang `shared/hashing.py`; seed chuyển sang script/fixture |
| P2 | 6 wildcard import trong runtime; 146 dòng dài trên 120 ký tự | Khó biết symbol đến từ đâu; review SQL/transaction khó; CodeGraph bỏ sót model | Dùng explicit import, format chuẩn, tách biểu thức nhiều bước; không dùng số dòng làm mục tiêu tối ưu |
| P2 | Model tập trung ở `models/__init__.py`; schema contract gom nhiều miền | Thêm lifecycle/review/notification làm file chung phình và tăng xung đột chỉnh sửa | Tách model theo module, có metadata registry chung; chia contract theo nhóm với public API rõ |
| P2 | `scope()` trả mọi ticket khi có `ticket.read_dept`; chưa lọc department | Phù hợp protocol một department hiện tại; chưa hỗ trợ nhiều đơn vị | Khi mở rộng: bổ sung department vào context/data, scope SQL và test cách ly; chưa cần áp multi-tenant ngay |
| P2 | `workload()` query user/role/assignment/skill trong vòng lặp technician | Số query tăng tuyến tính, và mutation gọi lại workload toàn bộ | Đo số query trên fixture lớn, gom query/batch trước khi tối ưu nâng cao |
| P2 | Comment/docstring P0 còn tồn tại sau P4; chưa thấy config formatter/linter/CI của ứng dụng trong các đường dẫn khảo sát | Người mới có thể hiểu sai trạng thái và thiếu chuẩn code chung | Cập nhật mô tả hiện tại, giữ lịch sử trong evidence; bổ sung Ruff/type checking và lint frontend theo từng phạm vi |

`main.py:34` trả readiness theo kết nối DB, dù policy có thể `not_initialized`; đây là scope `api_database` đã công bố. Nên giữ scope rõ, và khi có worker hãy thêm health riêng cho worker/pipeline thay vì đổi nghĩa ngầm của endpoint hiện tại.

### 5.3. Chất lượng thuật toán và độ hoàn thiện sản phẩm

- Hồ sơ [NLP service](../../helpdesk/docs/implementation/nlp-service.md) ghi validation chỉ **4/40 mẫu (10%)** qua normal-auto gate; unsafe quan sát 0/4 chưa đủ chứng minh chất lượng vận hành. Đây là hạn chế chất lượng đã được dự án ghi nhận, không phải chỉ vấn đề folder.
- Hồ sơ [assignment engine](../../helpdesk/docs/implementation/assignment-engine.md) có phản ví dụ soft objective + projection làm coverage kém greedy. Refactor phải giữ và kiểm lại hành vi này, không âm thầm đổi mô hình để làm kết quả đẹp hơn.
- JUnit [lần P4 review](../../helpdesk/evidence/2026-11-06/P4-review-01/pytest-native.xml) ghi **217 test, 0 failure/error/skipped** lúc 10:02 ngày 06/11. Đây là **evidence có sẵn**, không phải kết quả chạy lại trong lần khảo sát này.
- Có test MySQL thật cho concurrency, replay, rollback và quyền; chưa có chứng cứ trong khảo sát rằng pipeline worker, recovery toàn luồng hoặc UI nghiệp vụ đã được nghiệm thu.

## 6. Nhận xét cách trình bày và tổ chức code

Contract và NLP có tên miền khá rõ: `AnalysisRequest`, `EffectiveTicketData`, `DispatchSnapshot`, `Proposal`. Các giá trị `input_revision`, `row_version`, `resource_version`, `dispatch_version` được phân biệt; nên giữ cách đặt tên này trong cả API và UI.

Nhóm cần chuẩn hóa nhiều nhất là HTTP/service/model: nhiều import ghép, câu lệnh một dòng, alias quá ngắn và hàm chưa có type. Ví dụ `c`, `p`, `t`, `pr`, `r` xuất hiện xuyên qua transaction và logic quyền, khiến người đọc phải nhớ ngữ cảnh. Model có 86 dòng nhưng khai báo 20 bảng; ít dòng không đồng nghĩa dễ đọc.

Quy ước nên áp dụng:

1. Explicit import; không dùng wildcard hoặc re-export vô tình để router thấy helper từ module khác.
2. Format nhất quán; một bước nghiệp vụ trên một câu lệnh; SQL nhiều điều kiện xuống dòng theo nhóm.
3. Type cho public service/command; dùng tên `connection`, `principal`, `ticket`, `policy_row` trong nghiệp vụ. Các biến toán như `x`, `U`, `V`, `M` giữ trong solver, kèm định nghĩa rõ.
4. Router chỉ nhận/validate DTO, lấy dependency, gọi use case và chuyển response; SQL truy vấn thuộc repository/query module.
5. Service kiểm quyền, state transition và transaction protocol; repository dùng connection được cấp, không tự commit.
6. Comment giải thích invariant, thứ tự lock hoặc lý do lựa chọn; trạng thái nghiệm thu theo ngày để ở docs/evidence.
7. Không trừu tượng hóa validator/oracle bằng cách dùng lại helper solver, vì tính độc lập là mục tiêu kiểm chứng.

Ví dụ trình bày lại một hàm **giữ cùng ý nghĩa**, có thể áp dụng khi thực hiện refactor riêng:

```python
from collections.abc import Mapping
from typing import Any

from app.shared.errors import DomainError


def ensure_expected_version(
    row: Mapping[str, Any],
    expected_version: int,
    *,
    version_field: str = "row_version",
) -> None:
    if row[version_field] != expected_version:
        raise DomainError(
            409,
            "VERSION_CONFLICT",
            reasons=("STALE_SNAPSHOT",),
        )
```

Đoạn trên minh họa chuẩn mục tiêu; `app.shared.errors` là đường dẫn đề xuất, chưa có trong source hiện hành. Không triển khai đổi code trong báo cáo này.

## 7. Template folder đề xuất

### 7.1. Cấu trúc tổng thể

Đề xuất dưới đây là **cấu trúc đích**. Tạo dần file khi có chức năng thực, không cần tạo sẵn mọi folder rỗng. Giữ một repo, một MySQL và backend package chung; API và worker có entrypoint riêng.

```text
helpdesk/
├── README.md
├── backend/
│   ├── pyproject.toml                  # package, lint/type/test config khi bổ sung
│   ├── requirements.in
│   ├── requirements.lock.txt
│   ├── app/
│   │   ├── main.py                     # API app factory
│   │   ├── bootstrap.py                # wiring settings, DB, module dependencies
│   │   ├── api/
│   │   │   ├── router.py               # lắp public router từng module
│   │   │   ├── dependencies.py
│   │   │   ├── middleware.py
│   │   │   ├── errors.py
│   │   │   └── serialization.py
│   │   ├── platform/
│   │   │   ├── config.py
│   │   │   ├── database.py             # engine/connection; metadata chung
│   │   │   ├── transactions.py         # idempotency và lock protocol chung
│   │   │   └── logging.py
│   │   ├── shared/
│   │   │   ├── errors.py
│   │   │   ├── hashing.py
│   │   │   ├── clock.py
│   │   │   └── contracts/              # chỉ DTO giao tiếp giữa các module
│   │   │       ├── enums.py
│   │   │       ├── analysis.py
│   │   │       └── dispatch.py
│   │   ├── modules/
│   │   │   ├── identity/
│   │   │   │   ├── router.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── authentication.py
│   │   │   │   ├── authorization.py
│   │   │   │   ├── repository.py
│   │   │   │   └── models.py
│   │   │   ├── tickets/
│   │   │   │   ├── router.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── service.py          # nhận/bổ sung; thêm lifecycle ở P6
│   │   │   │   ├── queries.py
│   │   │   │   ├── access.py
│   │   │   │   ├── repository.py
│   │   │   │   └── models.py          # ticket/comment/event/required skill
│   │   │   ├── resources/             # router, schemas, service, availability,
│   │   │   │                          # repository, models
│   │   │   ├── policies/              # config contract, service, repository, models
│   │   │   ├── analysis/
│   │   │   │   ├── service.py          # NLPService
│   │   │   │   ├── encoder.py
│   │   │   │   ├── preprocess.py
│   │   │   │   ├── ranking.py
│   │   │   │   ├── rules.py
│   │   │   │   ├── gate.py
│   │   │   │   ├── repository.py       # persistence analysis; chưa có hiện tại
│   │   │   │   └── model-lock.json
│   │   │   ├── dispatch/
│   │   │   │   ├── service.py          # snapshot -> propose -> commit orchestration
│   │   │   │   ├── snapshot_builder.py # DB -> DispatchSnapshot; khác helper thuần
│   │   │   │   ├── commit.py           # revalidate và commit batch P5
│   │   │   │   ├── repository.py
│   │   │   │   ├── models.py
│   │   │   │   └── engine/
│   │   │   │       ├── engine.py
│   │   │   │       ├── snapshot.py     # kiểm snapshot, lọc cặp, resource arithmetic
│   │   │   │       ├── cpsat.py
│   │   │   │       ├── baselines.py
│   │   │   │       ├── sla.py
│   │   │   │       └── validator.py
│   │   │   ├── reviews/               # phát triển command/UI ở P7
│   │   │   └── notifications/         # service/repository/models khi cần API
│   │   ├── worker/
│   │   │   ├── main.py                # entrypoint riêng, warm-up model một lần
│   │   │   ├── runner.py
│   │   │   ├── job_repository.py      # claim/lease/ack/retry trên MySQL
│   │   │   ├── models.py              # worker_jobs
│   │   │   ├── scheduler.py
│   │   │   └── handlers/
│   │   │       ├── analyze_ticket.py
│   │   │       └── dispatch_batch.py
│   │   └── models/
│   │       └── __init__.py            # compatibility/metadata registry; không dồn DDL
│   ├── migrations/                   # giữ nguyên lịch sử p4_001/p4_002/schema_v1
│   └── tests/
│       ├── unit/                      # rule, gate, resource math, engine
│       ├── contracts/                 # DTO/hash/version/wire format
│       ├── integration/               # MySQL/API/idempotency/repository
│       └── worker/                    # lease/retry/stale/crash recovery
├── frontend/
│   └── src/
│       ├── app/                       # App, router, providers
│       ├── pages/                     # composition cho từng màn hình
│       ├── features/
│       │   ├── auth/
│       │   ├── tickets/               # api, types, hooks, components
│       │   ├── workload/
│       │   └── reviews/
│       ├── shared/
│       │   ├── api/                   # HTTP client và generated API types
│       │   ├── ui/
│       │   └── lib/
│       └── test/
├── tests/e2e/                         # API-worker-UI, bổ sung khi pipeline tồn tại
├── configs/                           # versioned policy/taxonomy/rule/reference
├── datasets/                          # giữ đường dẫn/quyền của holdout đã khóa
├── scripts/
│   ├── dev/                           # start DB/API/worker
│   ├── data/                          # prepare fixture và seed
│   ├── validation/                    # NLP/engine/integration verification
│   └── release/                       # export/package
├── docs/
│   ├── architecture/                  # module map, dependency rules, ADR
│   ├── implementation/
│   └── runbook.md
├── evidence/                          # immutable run artifacts và historical snapshot
├── models/                            # model cache; áp lifecycle/cache policy riêng
├── .runtime/                          # toolchain local
└── .local/                            # credential/cache/runtime data riêng máy
```

Thư mục `work/` hiện nằm ngoài `helpdesk/`. Giữ nguyên lịch sử đó. Với thí nghiệm mới, có thể dùng mẫu sau trong vùng nghiên cứu đã được dự án chọn; không import từ đây vào `app`:

```text
experiments/<experiment-id>/
├── README.md                         # câu hỏi, protocol, dữ liệu và giới hạn
├── src/                              # runner/analysis, có CLI args
├── config/                           # cấu hình thí nghiệm
├── manifests/                        # source/config/data hash
└── runs/<run-id>/                     # metrics/predictions/log; không ghi đè run cũ
```

Không di chuyển `work/`, reference đã sync hoặc evidence lịch sử như một phần của việc áp template. Chỉ migration artifact được phê duyệt mới có mapping/manifest tương ứng.

### 7.2. Quy tắc phụ thuộc

- `main/bootstrap` lắp dependency; không chứa nghiệp vụ.
- `router` → `service/queries` → `repository` → DB. Repository không import router/FastAPI và không tự quản lý commit của command.
- Module giao tiếp qua service/contract công khai; tránh import private repository/model của nhau từ nhiều nơi. Khi cần query liên miền, đặt orchestration/query adapter được xác định rõ.
- `shared` chỉ chứa khái niệm thật sự dùng chung, không biến thành folder `utils` cho mọi thứ. Không import feature module ngược vào `shared`.
- `analysis` và `dispatch/engine` không import worker/API. Bản thân engine vẫn không gọi DB.
- Worker chỉ điều phối; business rule và commit protocol ở module service để API thao tác thủ công sau này dùng được cùng invariant.
- Giữ dependency graph không vòng ở public service. Kiểm cả import source, không chỉ phần graph CodeGraph resolve được.

Nếu một module mới chỉ có vài hàm, bắt đầu bằng `router.py`, `service.py`, `schemas.py`; chỉ thêm repository/model riêng khi đã có nhu cầu persistence. Chưa cần chia mọi module thành nhiều tầng domain/application/infrastructure hoặc tạo framework repository tổng quát.

## 8. Mapping từ cấu trúc hiện tại sang cấu trúc đích

| Hiện tại | Đích / cách xử lý |
| --- | --- |
| `core/config.py`, `core/database.py` | `platform/config.py`, `platform/database.py` |
| `core/auth.py` | Tách vào `modules/identity`, `modules/tickets/access.py`, `shared/errors.py` |
| `api/routes.py` | Auth router + dependency/error/middleware API chung |
| `api/tickets.py`, `services/tickets.py` | `modules/tickets`; query SQL ra `queries/repository` |
| `services/resources.py` | Resource workload/availability sang `modules/resources`; policy functions sang `modules/policies`; `resource_json` sang HTTP serialization |
| `services/commands.py` | `platform/transactions.py`, giữ nguyên lock order/idempotency; `event/notify` delegate qua giao diện nghiệp vụ rõ |
| `services/seed.py` | Seed sang `scripts/data`; hash sang `shared/hashing.py` |
| `models/__init__.py` | Chia bảng theo module; một metadata/registry chung, có compatibility export trong giai đoạn chuyển |
| `schemas/contracts.py`, `http.py` | DTO nội bộ theo module; chỉ contract liên module giữ trong `shared/contracts`; giữ wire format/version |
| `nlp/` | Trước mắt giữ nguyên; khi chuyển sang `modules/analysis`, cập nhật candidate/hash protocol có version |
| `assignment/` | Có thể giữ nguyên ở bước đầu; về sau đặt trong `modules/dispatch/engine` |
| `frontend/src/api.ts`, `App.tsx` | Health client vào shared API; App thành composition, feature UI phát triển theo P6 |
| `tests/` | Chuyển dần theo loại kiểm thử; cập nhật `pytest.ini`/pythonpath khi đổi vị trí |
| `scripts/` | Phân nhóm theo mục đích và giữ wrapper tương thích cho lệnh runbook |

**Ràng buộc đặc biệt:** `NLPService.__init__` đối chiếu `runtime_hashes` của candidate với source/config. Đổi import, format hoặc di chuyển file có thể làm candidate mất hiệu lực dù thuật toán không đổi. Phải tạo version/candidate và evidence mới theo protocol dev/validation; không sửa hash để bỏ qua guard và không tune trên holdout cuối. Snapshot migration/evidence cũ giữ nguyên.

`APP_ROOT` hiện dựa vào `parents[3]` của `core/config.py`. Nếu đổi vị trí file hoặc layout package, phải kiểm lại đường dẫn `.env`, config, model và cache thay vì chỉ thay import. Giữ xử lý Windows junction trong frontend runner cho đến khi đã xác minh đường dẫn mới.

## 9. Lộ trình áp dụng thực tế

| Bước | Thay đổi | Điều kiện kiểm tra |
| --- | --- | --- |
| 1. Chốt baseline | Giữ checksum, module map, test/evidence hiện tại; xác định file liên quan candidate NLP | Phân biệt evidence cũ với kết quả mới, không mở holdout cuối |
| 2. Chuẩn hóa ít rủi ro | Explicit import, type/public signature, tách hash/error/serialization ở từng phạm vi nhỏ | Test quyền, response JSON, idempotency và rollback không đổi; kiểm guard candidate nếu source liên quan |
| 3. Tách module nghiệp vụ | Tickets/resources/policies/identity; thêm repository theo query thực tế | API contract giữ nguyên; cùng SQLAlchemy metadata, không drift DDL; không sửa migration cũ |
| 4. Triển khai P5 | Worker entrypoint, lease/retry, analysis persistence, snapshot, propose, atomic commit | Kiểm stale revision/policy, crash sau commit trước ack, expired lease, tổng capacity/slots và duy nhất owner |
| 5. Phát triển P6/P7 | Feature UI, lifecycle, review/correction; business rule dùng service chung | E2E từ create tới close và nhánh ngoại lệ; kiểm visibility INTERNAL tại backend |
| 6. Khóa chuẩn mở rộng | Lint/type, dependency boundary check, config/evidence version, runbook | Build frontend + test unit/contract/MySQL/worker tương ứng phạm vi thay đổi |

Ưu tiên các thay đổi nhỏ giữ hành vi; không gộp di chuyển toàn code, thay mô hình solver, đổi policy và phát triển worker trong một lần. Folder đích phục vụ các bước này, không thay thế tiêu chí nghiệm thu.

## 10. Bằng chứng và giới hạn khảo sát

Đã đọc các điểm vào API/service/transaction/model, DTO, NLP, engine/validator, frontend và script pilot; dùng CodeGraph để truy vấn symbol, import/call và kiểm checksum. Chưa đo tải, profile số query, gọi API đang chạy hoặc nghiệm thu DB hiện tại trong lần này. Không chạy lại test ứng dụng; lệnh Python kiểm tra tĩnh phụ trợ không hoàn tất và đã dừng, không dùng làm bằng chứng. Các kết luận runtime cần kiểm động được mô tả như rủi ro hoặc phần còn thiếu, không gán thành lỗi đã tái hiện.

Các artifact của báo cáo:

- [CodeGraph evidence](codegraph-evidence.json): scope, checksum từng file, inventory runtime, import/call edges, symbol, wildcard/long-line/route cross-check và metadata JUnit lịch sử.
- [Script audit read-only](analyze-codegraph.cjs): chỉ đọc CodeGraph/source và ghi kết quả vào folder báo cáo. Đường dẫn project trong script là snapshot của workspace này.
- [Mermaid graph import runtime](runtime-dependencies.mmd): chỉ gồm cạnh import giữa file đã resolve; không phải sơ đồ triển khai đầy đủ.

Chạy lại tại project root bằng Node có `node:sqlite`:

```powershell
node ./outputs/codegraph-review-20261106/analyze-codegraph.cjs D:/CodexData
```

Lệnh này cập nhật hai artifact phân tích cạnh báo cáo, không chỉnh source và không mở kết nối MySQL. Nếu cần lưu lần khảo sát mới độc lập, sao chép script sang folder output mới trước khi chạy.
Duyệt mục ##7 đến mục ##9