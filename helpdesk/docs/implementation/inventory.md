# Kiểm kê source, DB, máy thử và dữ liệu

**Task:** P0-01.  
**Mã bằng chứng:** INV-20261104-v1.  
**Ngày kiểm tra:** 04/11/2026, Asia/Barnaul (UTC+07:00).  
**Căn cứ:** [START_HERE](../../../research/START_HERE.md), [kế hoạch 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md), file 00; file 01 mục 2A, 3–5; file 02 mục 7, 11, 13; file 09 mục 1–5. Trạng thái công việc chỉ theo dõi trong kế hoạch 10.

## 1. Kết luận và vị trí triển khai

Chưa tìm thấy repository ứng dụng Helpdesk, backend/frontend, migration, SQL dump hoặc cấu hình kết nối DB Helpdesk trong các vị trí đã kiểm tra. Những source Python hiện có thuộc bộ lab và thử khả thi, chưa phải ứng dụng tích hợp. **Tạo mới ứng dụng trong `helpdesk/` của workspace này**, theo cấu trúc file 09; lần kiểm kê này mới tạo hồ sơ và bằng chứng, chưa dựng API/UI/worker hay khởi tạo Git.

MySQL **đã có trên máy**: dịch vụ `MySQL80` đang chạy, có listener 3306/33060; binary client/server là **8.0.43**. **Chưa truy xuất schema logic Helpdesk** do chưa có kết nối/tài khoản/tên schema được cấu hình cho dự án. Không kết luận máy không có DB cũ hoặc DB cũ rỗng. Quyền đọc thư mục `Data` bị từ chối cả khi kiểm tra ngoài môi trường hạn chế; đây không phải kết quả `SHOW DATABASES`.

Đường triển khai tiếp theo là chuẩn bị môi trường và **DB ứng dụng mới, riêng biệt theo MySQL 8.4 đã chốt** ở P0-02/P4-01. Việc thiếu DB cũ không chặn hoàn tất kiểm kê. Nếu xuất hiện repo/DB cũ sau buổi này, phải bổ sung mapping và audit bản sao trước migration; kết luận tạo mới không cho phép ghi đè hệ thống hiện có.

| Vị trí | Đường dẫn và vai trò |
| --- | --- |
| Workspace | `C:\Users\AD\.codex\.chatgpt-projects\g-p-6ac071b07cb88191927555708c8dd823` |
| Thư mục triển khai ứng dụng | `<workspace>\helpdesk` — chưa có repository Git hoặc code ứng dụng |
| Tài liệu thiết kế/kế hoạch | `<workspace>\research`; kế hoạch 10 tiếp tục là nguồn trạng thái duy nhất |
| Tài liệu kiểm kê | `<workspace>\helpdesk\docs\implementation\inventory.md` |
| Bằng chứng | `<workspace>\helpdesk\evidence\2026-11-04\P0-01` |

Mapping thống nhất cho các task sau: `backend/`, `frontend/`, `configs/`, `datasets/`, `experiments/`, `tests/`, `docs/` và `evidence/` trong kế hoạch là đường dẫn tương đối từ `helpdesk/`. Các thư mục chưa có chỉ được tạo khi thực hiện task tương ứng.

## 2. Phạm vi tìm kiếm và giới hạn kết luận

- Đọc danh sách file gồm file ẩn trong workspace, `D:\cđtn`, `C:\Users\AD\source\repos` và `C:\Users\AD\Documents\Codex`. Loại thư viện cài sẵn, `.git`, `node_modules`, môi trường ảo, model cache và thư mục tạm khỏi tìm source ứng dụng. `source\repos` không có file được tìm thấy; mã thoát `rg=1` được giữ trong evidence.
- Tìm bổ sung theo tên Helpdesk/ITSM/ticket và `AGENTS.md` trong `D:\Học`, `D:\Ứng dụng Py`, Downloads và Desktop. Thấy một sơ đồ `.drawio` Helpdesk và một icon ticket của bài Java khác; chưa thấy repo ứng dụng Helpdesk. Đây chỉ là tìm theo tên, không phải kiểm toán nội dung toàn bộ các bài học.
- Kiểm tra marker `package.json`, `alembic.ini`, `pyproject.toml`, `.env*`, Compose và file `.sql/.db/.sqlite*` trong nhóm tìm kiếm chính: không có marker ứng dụng. Các `requirements.txt` hiện có thuộc lab.
- Không quét toàn bộ ổ đĩa, Git remote, Drive/cloud, nội dung các file nén hoặc credential store. Không suy từ kết quả tìm kiếm cục bộ rằng repo/DB không thể tồn tại ở nơi khác.
- `sources/` hiện rỗng. Không sửa, đổi tên, di chuyển hoặc xóa tài liệu đồng bộ. Hash của toàn bộ 65 file tham chiếu hiện có dưới `research/` được lưu trước khi cập nhật kế hoạch.

Chi tiết vị trí và danh sách file: [filesystem-observation.json](../../evidence/2026-11-04/P0-01/filesystem-observation.json).

## 3. Source cũ và cách tái sử dụng

| Nguồn thực tế | Có gì đã kiểm tra | Giữ hoặc dùng lại | Phải làm lại/đối chiếu trước khi tích hợp |
| --- | --- | --- | --- |
| `research/00–05`, `09`, `START_HERE.md` và kế hoạch 10 | Bộ thiết kế đã chốt; các file 00–05/07/09 tại `D:\cđtn` trùng SHA-256 với bản workspace | Dùng bản `research/` làm căn cứ hiện hành | Không dùng thư mục bản sao để tạo kế hoạch thứ hai; README ở hai nơi khác hash |
| `research/08_OR_Tools_Hoc_tu_goc_va_Lab_nho/` | 10 lab + bonus; các file được kê trong manifest đều khớp SHA-256 | Dùng lab 01–09 làm ví dụ phát triển, kiểm tra công thức và solver status | Không coi log lab là bằng chứng API/MySQL; lab 10 có deadline hard constraint ngoài baseline |
| `work/feasibility-20261017/assignment_experiment.py` | Có eligibility, phút/slots, biến `x/u`, weighted objective 9/3/1, validator tính lại tải và bốn baseline; 9 script pilot khớp hash manifest | Tham khảo hàm dựng tình huống, phép tính và cách ghi raw outcomes | Chuyển sang contract P0-04; bổ sung ca/thời gian, revision, owner hiện hữu, policy và persistence. File còn chứa nhánh `OR_lex_priority`, `OR_queue_deadline`; không sao chép chúng vào mô hình chính |
| `work/feasibility-20261017/nlp_experiment.py` | Encoder ONNX/tokenizers, max-reference cùng mean-top-3/centroid thử nghiệm; rule chọn một skill và tham số nằm trong script | Tham khảo preprocess, tokenizer, cosine/ranking và cách lưu output | Dùng backend Sentence Transformers/PyTorch theo 09; trả skill/min-level/evidence và version theo contract; kiểm tra token trên title + description; chỉ max-reference thuộc baseline |
| `work/feasibility-20261017/guard_experiment.py`, `pipeline_and_verify.py` | Pipeline headless, dữ liệu/snapshot JSON; không commit MySQL | Tham khảo ca lỗi và ý tưởng pre/post risk gate | Làm lại worker/job, transaction, revalidation, retry, audit và thông báo thật; `max_rebuilds=3` của pilot không tự thay giới hạn file 09 |
| `work/feasibility-20261017/.venv/` | Python 3.12.14; metadata OR-Tools/ONNX/tokenizers/NumPy hiện đọc được | Ghi nhận môi trường thử cũ | Không dùng nguyên môi trường pilot làm lock ứng dụng; tạo môi trường riêng và kiểm chứng toàn stack ở P0-02 |

Không có bằng chứng code ứng dụng cho auth/năm role, API/UI, SQLAlchemy/Alembic, unique active owner, idempotency, job lease, lifecycle/reassign/reopen hay SLA bền vững. Những phần này phải được triển khai và kiểm tra ở các task đã có; không đóng task dựa vào tên script hoặc kết quả pilot.

## 4. DB/schema thực tế

| Hạng mục | Quan sát | Ý nghĩa đối với triển khai |
| --- | --- | --- |
| Cài đặt | `C:\Program Files\MySQL\MySQL Server 8.0\bin`; `mysql.exe` và `mysqld.exe` báo 8.0.43 | Có MySQL cũ; chưa phải MySQL 8.4 của file 09 |
| Dịch vụ và cổng | `MySQL80=Running`; listener TCP 3306 và 33060, cùng PID tại thời điểm kiểm tra | Có server đang hoạt động; không chứng minh đăng nhập hoặc schema Helpdesk tồn tại |
| Cấu hình được đọc | `C:\ProgramData\MySQL\MySQL Server 8.0\my.ini`: port 3306, mysqlx_port 33060, InnoDB, datadir trỏ `...\Data` | Chỉ trích các khóa cho phép; không lưu password/secret |
| DB config của dự án | Không tìm được `.env`, URL kết nối, SQL dump/migration; không có biến môi trường DB theo prefix đã kiểm tra và không có ba file login mặc định đã dò | Chưa có kết nối Helpdesk để thực hiện audit schema |
| Schema vật lý/logic | Thư mục Data: access denied. Chưa chạy SQL, chưa có `SHOW CREATE TABLE`, danh sách FK/index/enum, số dòng hoặc mẫu dữ liệu | **Chưa xác minh**, không được ghi “không có bảng”, “schema đúng” hoặc “DB trống” |
| Hướng tiếp tục | P0-02 chuẩn bị instance MySQL 8.4 riêng và tài khoản/schema phát triển; P4-01 tạo migration/seed trên DB mới | Giữ MySQL80 hiện hữu; tên schema/port mới kiểm tra xung đột khi cấu hình. Nếu có DB Helpdesk cũ, audit clone trước khi quyết định mapping |

P0-02 phải ghi phiên bản trả bởi **server đã kết nối**, driver và kết quả truy vấn, không chỉ `mysql.exe --version`. P4-01 xác nhận engine/collation, FK/index và generated unique active owner theo file 02. Lần này chưa nghiệm thu connectivity, migration, locking hoặc invariant DB.

Bằng chứng máy/dịch vụ và lỗi quyền: [host-observation.json](../../evidence/2026-11-04/P0-01/host-observation.json). Các lệnh kiểm kê không start/stop dịch vụ, thay cấu hình, cài package hoặc sửa DB.

## 5. Máy hiện tại và runtime quan sát được

| Thành phần | Kết quả tại máy đang làm việc | Việc còn phải kiểm tra |
| --- | --- | --- |
| Máy | Dell Precision 5530; Windows 11 Pro 64-bit, 10.0.26200; 12 logical CPU; RAM vật lý 16.88 GB decimal, khoảng 15.72 GiB | Chưa xác nhận đây là máy demo cuối; chưa benchmark ứng dụng/model |
| Dung lượng | Khoảng 268.9 GB trống ở ổ chứa workspace tại lần audit | Đây là snapshot dung lượng, không phải yêu cầu phần cứng |
| Python | `work/feasibility-20261017/.venv/Scripts/python.exe`: 3.12.14; `python` trên PATH trỏ WindowsApps | Tạo venv ứng dụng riêng theo 09; không giả định alias `python` là runtime đã cài đủ |
| Node/npm | Node thực 22.14.0; npm có trên PATH | Baseline chọn Node 24 LTS; chuẩn bị và pin runtime/build ở P0-02, chưa tự hạ baseline theo máy |
| Package trong venv pilot | OR-Tools 9.15.6755; ONNX Runtime 1.31.0; tokenizers 0.23.3; NumPy 2.5.4 | Metadata không thay import/inference/solve thật |
| Package chưa có trong venv pilot | Sentence Transformers, torch, FastAPI, Uvicorn, SQLAlchemy, Alembic, PyMySQL, pytest | Không suy ra chúng vắng trên toàn máy; P0-02 xác nhận trong venv ứng dụng |
| Công cụ | Git và `rg` có sẵn; mysql/mysqld không có trên PATH, tìm được binary bằng đường dẫn đầy đủ | Chưa khởi tạo Git ở workspace hoặc `helpdesk/`; chưa có commit ứng dụng để dẫn |

## 6. Dữ liệu, model và tài liệu đầu vào

| Artifact | Kết quả kiểm tra trực tiếp | Quy tắc dùng tiếp |
| --- | --- | --- |
| `work/feasibility-20261017/dataset.json` | `pilot-synthetic-20261017-v1`; 150 mẫu tự tạo, 150 incident groups; split reference/validation/test = 50/40/60. Category: NETWORK 30, HARDWARE 28, SOFTWARE 27, ACCOUNT_ACCESS 26, EMAIL_COLLAB 27, OTHER 12 | Dữ liệu pilot có thể tham khảo cho dev sau rubric; không phải mục tiêu khoảng 200 mẫu của P1-02 đã hoàn thành |
| Độc lập dữ liệu pilot | Không trùng group hoặc description nguyên văn giữa ba split. Chưa kiểm tra đầy đủ trùng ý/template. Manifest tự ghi test đã sử dụng trong exploratory pilot | Lập test độc lập mới theo P1/P9; không đổi tên 60 mẫu test cũ rồi báo holdout mới; không dùng toàn bộ dữ liệu cũ làm reference mặc định |
| `assignment_snapshots.json` | 69 snapshot, 69 ID khác nhau; 20 normal + 20 scarce + 20 overloaded + 9 không có trường regime | Tham khảo trường hợp phát triển; chưa audit từng snapshot với contract, ca, SLA và invariant hiện hành; chưa đóng P1-04 hoặc P3 |
| `model/` và `model_manifest.json` của pilot | MiniLM `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`; cả 7 file khớp bytes/SHA-256 manifest. Weight hiện có là `onnx/model.onnx` 470,301,610 bytes; không có weight PyTorch `.bin/.safetensors` ở model root | Có thể dùng config/tokenizer/revision làm đầu mối tải và đối chiếu ở P2-01. ONNX cache không tự đáp ứng Sentence Transformers/PyTorch; chưa xác minh license, cold load, warm inference trong buổi này |
| Kết quả JSON/log và `locked_nlp_config.json` của pilot | Artifact có thật, giữ nguyên; có thử nhiều phương pháp ngoài max-reference | Chỉ là evidence thử khả thi cũ; không nhận ngưỡng/metric làm cấu hình hoặc kết quả cuối; không đóng P2/P9 |
| `research/06_BM02_Nguyen_van_Doi_chieu.md` | Chưa có trong workspace/bản `D:\cđtn` được tìm kiếm | Ghi thiếu nguồn; không chặn PoC theo baseline Markdown đã chốt |
| DOCX | Tìm thấy `D:\BM CĐTN\BM-02_De_cuong_chi_tiet_A44189.docx` cùng BM01/BM03; đã ghi size/hash. Chưa thấy đúng tên `BM-02_De_cuong_chi_tiet_A44189_v2.docx` hoặc `Ke_hoach_IT_Helpdesk_NLP_OR_Tools_8_tuan.docx` trong các vị trí đã dò | Chỉ xác minh file tồn tại, chưa đọc/đối chiếu nội dung và version. Không kết luận bản BM02 khác tên chính là bản v2 được dẫn; không nhập nội dung mới vào baseline |

Chi tiết count, overlap, package, hash model/lab/script và file DOCX: [artifact-audit.json](../../evidence/2026-11-04/P0-01/artifact-audit.json).

## 7. Bàn giao sang task tiếp theo

1. **P0-02:** Chuẩn bị Python 3.12 trong venv riêng, Node 24 LTS và MySQL 8.4 riêng; ghi `environment.txt`. Kiểm tra import, encode tiếng Việt, solve CP-SAT và DB connectivity thật trước khi pin dependency. MySQL 8.0.43/Node 22.14.0 là hiện trạng cần xử lý, chưa phải quyết định đổi công nghệ.
2. **P0-04** có thể làm sau kiểm kê: chốt DTO/enum Analysis, EffectiveData, Snapshot, Proposal, revision/reason/blocker và RESUME_REOPEN theo 01/02/09 trước khi port script.
3. **P1/P2/P3:** Tách dữ liệu pilot khỏi holdout mới; cache lại model đúng runtime; chỉ chuyển các phần source phù hợp sau đối chiếu contract/policy. Chưa có task nào ở các chặng này được nghiệm thu bởi buổi kiểm kê.
4. **P4-01:** Đường mặc định là cài schema ứng dụng mới. Chỉ bổ sung đường migrate DB cũ khi có connection/schema cũ thực sự và đã audit/backup bản sao theo 02 mục 11.

Không thay scope, năm role, max-reference, weighted objective, hard constraints, SLA risk proxy hoặc ba tầng đánh giá/bốn baseline. Không nhập mean-top-3, strict priority, queue deadline hard constraint, shadow/pilot hay backend ONNX của thử cũ vào thiết kế chính. Không triển khai O-01–03 trong P0-01.

## 8. Cách tái kiểm và bảo toàn tham chiếu

- `collect_inventory.ps1`: thu danh sách file, marker, version binary và metadata cấu hình đã lọc. Chạy `-HostChecks` trong phiên có quyền đọc metadata máy/dịch vụ; lỗi quyền được lưu thành `UNAVAILABLE`, không biến thành danh sách schema rỗng.
- `audit_artifacts.py`: dùng Python của venv pilot để đọc JSON/metadata và tính SHA-256; không import hoặc chạy các experiment. Hash model đối chiếu với manifest cũ, không tải lại Internet trong buổi này.
- [reference-hashes-before.json](../../evidence/2026-11-04/P0-01/reference-hashes-before.json), [pilot-hashes-before.json](../../evidence/2026-11-04/P0-01/pilot-hashes-before.json): mốc trước khi cập nhật kế hoạch; không ghi đè ở lần chạy sau.
- [verification.json](../../evidence/2026-11-04/P0-01/verification.json): kiểm tra output/link, trạng thái kế hoạch và hash sau khi hoàn tất; trong nhóm tham chiếu chỉ kế hoạch 10 được phép đổi ở buổi này. Đây là kiểm tra artifact kiểm kê, không phải test nghiệm thu ứng dụng.
