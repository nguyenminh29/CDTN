# Thiết lập Codex — IT Helpdesk

Rule dự án là [AGENTS.md](../AGENTS.md); research vẫn là nguồn chuẩn. File này ghi cách nạp và phạm vi khảo sát ngày **06/11/2026**, không thay bảng trạng thái file 10.

**Đường dẫn hiện hành — 23/12/2026:** chỉ dùng workspace vật lý `D:\CDTN\official project`; chạy lệnh ứng dụng từ `D:\CDTN\official project\helpdesk`. Người clone không cần tạo hoặc dùng junction/đường dẫn tương thích. Cài mới theo [hướng dẫn clone](../helpdesk/docs/clone-setup.md); vận hành theo phần đầu [runbook](../helpdesk/docs/runbook.md). Số liệu và đường dẫn khác trong các snapshot khảo sát bên dưới được giữ nguyên để đối chiếu lịch sử, không phải vị trí clone/chạy hiện hành. Thông tin venv/Python gốc trên C trong [START_HERE](../research/START_HERE.md) chỉ áp dụng cho môi trường đã có trên máy phát triển; máy clone dùng Python portable trên D theo hướng dẫn cài mới.

## Thành phần và cách nạp

| Thành phần | Vai trò |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | Rule hướng dẫn: research/approval, task, D-01, invariant và checklist |
| [config.toml](config.toml) | Giữ ngân sách đọc AGENTS mặc định 32 KiB; kế thừa model, sandbox, approval và tools |
| [helpdesk.rules](rules/helpdesk.rules) | Starlark execution policy: review prefix git reset/clean, gồm dry-run; không có allow ngoài sandbox |
| [helpdesk-task-preflight](../.agents/skills/helpdesk-task-preflight/SKILL.md) | Đọc task/dependency/căn cứ và chuẩn bị phạm vi triển khai |
| [helpdesk-verify-change](../.agents/skills/helpdesk-verify-change/SKILL.md) | Chọn test theo tác động, nhận diện script/fixture có ghi và bàn giao kết quả |

Codex đọc hướng dẫn qua AGENTS. File .rules kiểm prefix lệnh, không chứa nghiệp vụ bằng Markdown. Skill repository đặt ở .agents/skills, được khám phá từ CWD lên Git root; không cần sao chép vào .codex/skills hoặc thư mục người dùng. Hai skill có thể được chọn theo mô tả mặc định hoặc gọi bằng $helpdesk-task-preflight / $helpdesk-verify-change.

Project .codex chỉ được nạp khi project trusted. Ghi nhận khảo sát ngày 06/11/2026: cấu hình người dùng khi đó có D:/test/official project là trusted. Đây là ghi nhận lịch sử, không xác nhận trust cho đường dẫn D:/CDTN/official project hiện tại; đợt cập nhật đường dẫn không sửa cấu hình người dùng. Khởi động lại Codex để nạp rules mới; skill thường được phát hiện tự động, khởi động lại nếu chưa xuất hiện. Tạo file chưa chứng minh phiên đang mở đã nạp lại policy.

Prefix rules chỉ bổ trợ, không bao phủ mọi git -C, executable tuyệt đối, alias/wrapper, cú pháp shell hoặc công cụ ghi khác. Approval phạm vi theo AGENTS vẫn áp dụng. Rule không chặn Python/pytest/Node và không tự cho phép DB/worker. Với git reset/clean đã được duyệt, execution policy vẫn có thể yêu cầu xác nhận riêng; không diễn giải đó thành cần chốt lại nghiệp vụ.

Khi CLI codex có trong PATH, kiểm policy không thực thi lệnh đích:

    codex execpolicy check --pretty --rules .codex/rules/helpdesk.rules -- git clean -fdx
    codex execpolicy check --pretty --rules .codex/rules/helpdesk.rules -- git status --short --branch

Lệnh đầu phải match prompt; lệnh sau không match rule dự án. Không match không có nghĩa được cấp quyền vượt sandbox. Đã xác thực bằng CLI thật codex-cli 0.167.0 ngoài sandbox: git clean -fdx khớp prompt, git status và prefix Python/pytest không khớp rule. Trong sandbox đầu phiên CLI không xuất hiện trên PATH; ngoài sandbox đã tìm được executable của app. Chưa kiểm việc phiên đang mở nạp lại policy.

Theo tài liệu chính thức: [AGENTS discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [execution rules](https://learn.chatgpt.com/docs/agent-configuration/rules), [local skill discovery](https://learn.chatgpt.com/docs/build-skills). Word/PDF/Sheets/Slides/Figma và cấu hình Codex tiếp tục dùng skill hệ thống/plugin sẵn có khi phù hợp; không cài/sao chép thêm kho skill trong lần này.

## Căn cứ research và đối chiếu code

Đã đọc START_HERE, README, phạm vi/nguyên tắc 00; role/lifecycle/gate 01; kiến trúc/transaction 02; NLP 03; mô hình/status 04; baseline/protocol/AT 05; contract/workload/worker/SLA 09; trạng thái/dependency/ARCH-01/nhật ký/quyết định 10; toàn bộ báo cáo kiến trúc mục 7–9.

D-00 giữ 00–05/09; D-01 chốt tổ chức code theo báo cáo mục 7–9; D-02 giới hạn quyền ghi. Mục 7.3 file 02 và mục 4 file 09 còn minh họa layout cũ: áp dụng D-01 cùng mapping, không tự sửa research hoặc di chuyển toàn code. 07 và biến thể lab 08 ngoài baseline.

| Phần khảo sát | Source/đường dẫn hiện tại trong helpdesk/ | Điều cần bảo toàn |
| --- | --- | --- |
| API/health | backend/app/main.py, api/ | Health scope api_database; không warm-up model/start worker ở API |
| Settings/storage | core/config.py, scripts/use-project-storage.ps1, frontend/scripts/app.mjs | APP_ROOT dùng parents[3]; cache/temp trên D:; giữ realpath/junction |
| Auth/command | core/auth.py, services/commands.py, API/service ticket/resource | Quyền hiện hành trước replay; lock state → ticket → technician → assignment; event/notify/response cùng transaction |
| Model/migration | backend/app/models/, backend/migrations/schema_v1.py và versions/p4_001.py, p4_002.py | Một metadata, unique active owner; giữ lịch sử migration |
| NLP candidate | nlp/service.py, configs/nlp-candidate-v1.json | Guard 13 runtime/config hashes; import/format/move có thể làm candidate vô hiệu |
| Engine | assignment/engine.py, snapshot.py, cpsat.py, baselines.py, sla.py, validator.py | Engine thuần, validator độc lập; weighted priority và SLA risk/projection; không strict priority/deadline hard constraint |
| Test/runner | pytest.ini, tests/, scripts/verify-*-stage.py | Test vẫn ở helpdesk/tests; P4 fixture tạo/xóa schema MySQL riêng; verify có thể ghi đè evidence cũ |
| Frontend | frontend/src/App.tsx, api.ts, package.json | UI health còn là khung; dùng Node/npm portable và lock hiện có |

Các path core/, api/, services/, nlp/, assignment/ trong bảng là tương đối từ backend/app/; path frontend và scripts tính từ helpdesk/. Kiểm lại tồn tại trước dùng, không coi bảng này là kết quả migration.

Snapshot file 10 lúc khảo sát: **23/51 DONE**, G0/G1/G2 có evidence lịch sử; ARCH-01 và P5 NOT_STARTED, chưa G3+. P5 có dependency nghiệp vụ đủ nhưng chưa được giao trong yêu cầu này. NLP-QUAL-01/ENGINE-QUAL-01 còn mở. Phiên sau đọc lại file 10, không chọn task hoặc đóng gate từ snapshot này.

Cây dự án hiện nằm trực tiếp ở root; không có .chatgpt-projects/... tương đối. Mirror gốc đã đọc tại D:/CodexData/.chatgpt-projects/g-p-6ac071b07cb88191927555708c8dd823; chỉ dẫn tuyệt đối cũ trong research/runbook chưa được sửa. Chạy lệnh tương đối từ helpdesk/ của workspace hiện tại; không dùng ứng dụng/DB mirror để thay bản đang khảo sát.

## Git tại thời điểm khảo sát

Kết quả đọc ngoài sandbox lúc kiểm tra cuối:

- Git root D:/test/official project, Git dir tại .git; branch main theo dõi origin/main; remote có tên origin; HEAD d02f858 (Initial commit).
- **7.922 file đang staged thêm mới**; 7.413 file nằm trong .venv của lab cũ, 7 file trong model của lab, 2.914 path __pycache__/pyc (có giao nhau với venv). Đây là tình trạng index được quan sát, không phải thao tác stage của lần thiết lập.
- AGENTS.md đang staged và nội dung working tree trùng bản staged. .agents/ và .codex/ còn untracked, chưa staged.
- Đầu phiên trong sandbox từng báo master chưa commit, không remote và tất cả untracked. Kết quả khác lần kiểm ngoài sandbox; chưa đủ bằng chứng xác định nguyên nhân hoặc thời điểm thay đổi. Không dùng quan sát đầu phiên làm trạng thái Git cuối.
- Chưa có .gitignore root; helpdesk/.gitignore loại venv/runtime/local/model cache/node_modules/dist và env secret của ứng dụng. .codegraph/.gitignore loại index/daemon. Ignore của helpdesk không áp dụng cho work/.
- sources/ hiện rỗng. Chưa audit nội dung toàn bộ file staged để chuẩn bị publish. Cần rà phạm vi venv/model/cache của lab và dữ liệu riêng trước commit/push.
- Lần thiết lập không chạy git add, commit, đổi branch/remote, sửa ignore, reset/clean hoặc sửa .git. Giữ nguyên index hiện có; xử lý danh sách staged/ignore là phạm vi riêng, không tự unstage hoặc xóa artifact lịch sử.

## Kiểm chứng lần thiết lập

Chỉ kiểm rule/skill/cấu hình và tính nguyên vẹn, không nghiệm thu lại ứng dụng. Trước ghi, đã lấy SHA256 tổng hợp path + bytes của **484 file**: source/config/test/docs/lock, research, evidence, work, báo cáo kiến trúc và .codegraph/codegraph.db. Candidate khớp **13/13**. Đây không chứng nhận hành vi ứng dụng hay tính đúng mọi artifact lịch sử; holdout chỉ đọc bytes để hash.

Kết quả kiểm chứng:

- Hash tổng hợp 484 file trước/sau trùng nhau: b2ea8aed129fa691cd509b0f9e8bcab0e1aa48b763837465eb6981415bc0d5e2. Candidate 13/13 khớp.
- Validator skill-creator: cả hai SKILL.md PASS. Metadata YAML, default_prompt, tên skill, implicit invocation mặc định và độ dài mô tả UI PASS.
- TOML hợp lệ; AGENTS nhỏ hơn ngân sách 32 KiB. Kiểm 17 liên kết file trong các tài liệu mới/được sửa, UTF-8 và trailing whitespace PASS. Không có tuyên bố đã sửa mọi link lịch sử trong research.
- Kiểm cú pháp subset Starlark, 8 ví dụ match/not_match và prefix Python/Node PASS. Parser Codex CLI 0.167.0 thực đã kiểm thêm git clean, git status và Python/pytest như mục cách nạp.
- Chưa xác minh hot reload hoặc chạy lại test/build ứng dụng; không khởi động API/DB/model/worker, không chạy verify/finalize lịch sử. File 10 và task/gate giữ nguyên.
