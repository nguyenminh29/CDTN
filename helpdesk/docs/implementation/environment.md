# Môi trường phát triển — P0-02

**Bằng chứng:** ENV-20261105-v1, ngày 05/11/2026 (Asia/Barnaul). Trạng thái task chỉ theo [kế hoạch 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). Tiếp tục kiểm kê INV-20261104-v1; giữ baseline 00–05/09.

> Hồ sơ này ghi mốc P0-02. Sau P0-03 đã có khung API/UI thật; trạng thái hiện hành xem [runbook](../runbook.md) và kế hoạch 10. Các nhận xét “chưa có API/UI” bên dưới mô tả thời điểm P0-02, không ghi đè bằng chứng lịch sử.

## Kết quả đã chạy

| Thành phần | Phiên bản / kết quả thực |
| --- | --- |
| Backend | Python 3.12.14, venv riêng `helpdesk/.venv`, không dùng site-packages của pilot |
| Frontend runtime | Node 24.22.2 LTS, npm 11.19.1; portable trong `.runtime/` |
| Frontend build | React 19.3.1, React DOM 19.3.1, Router DOM 7.18.5, Ant Design 5.29.3, TypeScript 5.9.3, Vite 7.3.7; TypeScript và build fixture PASS |
| DB đã đăng nhập | **MySQL server 8.4.13**, `127.0.0.1:3307`, schema mới `helpdesk_dev`, tài khoản ứng dụng `helpdesk_app@127.0.0.1` |
| Storage / session | InnoDB, utf8mb4 / utf8mb4_0900_ai_ci, UTC `+00:00`, REPEATABLE-READ |
| DB smoke | SQLAlchemy/PyMySQL truy vấn server/schema/grant; bảng **TEMPORARY** InnoDB ghi/đọc tiếng Việt và emoji; rollback; xóa bảng tạm. `SHOW TABLES` trước/sau đều `[]` trên **DB mới này** |
| DB vận hành local | Đã dừng êm bằng SQL `SHUTDOWN`, mở lại không cần init SQL, kết nối lại bằng tài khoản ứng dụng và smoke DB PASS |
| API/auth fixture | FastAPI/HTTPX, Pydantic/settings, Argon2, PyJWT: import và chạy fixture trong process PASS; chưa có API ứng dụng |
| Solver | OR-Tools 9.15.6755 CP-SAT, hai ticket cạnh tranh skill/phút/slot: OPTIMAL, objective 12; trả `(ticket 0 → tech 1, ticket 1 → tech 0)`; tính lại eligibility/tải/slot PASS |
| NLP | Sentence Transformers 5.7.0 / Transformers 4.57.6 / torch 2.15.0+cpu; MiniLM torch CPU, **offline**, ba câu tiếng Việt → `(3,384)`, vector hữu hạn/chuẩn hóa; `max_seq_length=128` |
| Dependency | `pip check` PASS; freeze toàn bộ Python **sau** smoke vào `backend/requirements.lock.txt`; frontend có phiên bản trực tiếp chính xác và `package-lock.json` |

Danh sách đầy đủ: [environment.txt](../../environment.txt). Chi tiết kết quả, cosine và thời gian: [smoke-results.json](../../evidence/2026-11-05/P0-02/smoke-results.json); [DB restart](../../evidence/2026-11-05/P0-02/db-restart.json); [build log](../../evidence/2026-11-05/P0-02/frontend-build.log); [pip check](../../evidence/2026-11-05/P0-02/pip-check.txt).

Model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, license trong model card là Apache-2.0. Cache **PyTorch safetensors**, không dùng ONNX pilot. [Manifest](../../evidence/2026-11-05/P0-02/model-cache.json) có hash từng file và đối chiếu SHA-256 upstream cho file LFS. Một lần đo: nạp model trong process 1.366 giây, encode đầu 0.061 giây, encode warm batch ba câu 0.027 giây; không phải benchmark cold disk, latency pipeline hoặc số đo chất lượng. P2-01 vẫn cần quy trình nạp/warm-up/timing phù hợp ứng dụng và máy demo.

## Source và DB thực tế sau buổi này

`helpdesk/` mới có dependency manifest/lock, scripts môi trường, fixture build và evidence. Chưa có `backend/app/main.py`, API nghiệp vụ, UI gọi API, worker, Alembic migration hoặc seed. Không dùng fixture HTTP trong smoke để đóng P0-03. Chưa tạo schema ticket/assignment hay nghiệm thu locking/invariant P4-01/P8.

MySQL80 hiện hữu vẫn Running ở 3306/33060; Node 22 cũ còn nguyên. DB Helpdesk cũ **vẫn chưa audit được** vì chưa có thông tin kết nối. DB mới rỗng không chứng minh DB cũ không tồn tại/rỗng. `INV-02` được gỡ cho connectivity P0-02 bằng instance mới; giới hạn audit cũ vẫn được giữ trong lịch sử và sẽ xét lại ở P4-01 nếu có connection.

DB mới là process local, không đăng ký Windows service và không tự chạy khi khởi động máy; API/worker có thể dùng cùng DB này ở task sau. Hiện để DB mới chạy trên 3307 để tiếp tục P0-03. Secret ngẫu nhiên ở `.local/db.json` (ứng dụng) và `.local/db-admin.json` (quản trị); không có trong evidence/lockfile. Tài khoản ứng dụng chỉ được cấp quyền trên `helpdesk_dev.*`, không có quyền global; API/worker sẽ dùng tài khoản này. `.local/`, `.runtime/`, `.venv/`, model cache và `node_modules/` được loại bằng `.gitignore` trước khi tạo.

## Cách dùng tiếp trên máy hiện tại

Các lệnh dưới chạy từ thư mục `helpdesk/`, trong PowerShell. Không cần kích hoạt venv hoặc đổi PATH toàn máy.

```powershell
# Chỉ start nếu cổng 3307 chưa chạy. Script từ chối nếu đã có listener.
./scripts/start-local-db.ps1
./.venv/Scripts/python.exe ./scripts/smoke-environment.py
./.venv/Scripts/python.exe -m pip check

# Thêm Node portable vào PATH của phiên này để subprocess dùng đúng Node 24.
$env:PATH = "$PWD/.runtime/node-v24.22.2-win-x64;$env:PATH"
```

Lệnh build:

```powershell
./.runtime/node-v24.22.2-win-x64/node.exe ./.runtime/node-v24.22.2-win-x64/node_modules/npm/bin/npm-cli.js --prefix frontend run smoke:build
# Dừng riêng instance của dự án; script kiểm tra port/version/datadir trước SHUTDOWN.
./.venv/Scripts/python.exe ./scripts/stop-local-db.py
```

Không đọc/in `.local/*.json` ra log hoặc đưa vào Git. `smoke-environment.py` yêu cầu DB mới chưa có bảng nghiệp vụ; sau P4-01 phải sửa fixture cho phù hợp, không xóa bảng nghiệp vụ để chạy lại P0-02. `finalize-environment.py` là tiện ích ghi kết quả của **mốc ENV-20261105-v1**, không dùng nó để ghi đè evidence lịch sử bằng một phiên bản môi trường khác.

## Tạo môi trường mới cùng cấu hình

Yêu cầu Python 3.12 x64 và PowerShell trên Windows, mạng để tải lần đầu. `download-runtimes.ps1` dùng URL phiên bản chính xác, kiểm Node SHA-256 theo SHASUMS và MySQL theo MD5 công bố; SHA-256 cục bộ của archive được lưu trong [runtime-downloads.json](../../evidence/2026-11-05/P0-02/runtime-downloads.json). Các nhánh phiên bản ứng viên nằm ở `requirements.in`, nhưng **cài lại dùng lock**, không resolve lại range.

```powershell
./scripts/download-runtimes.ps1
# Dùng Python 3.12 thực của máy; thay đường dẫn này bằng interpreter 3.12 đã cài.
& '<python-3.12.exe>' -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements.lock.txt
$env:PATH = "$PWD/.runtime/node-v24.22.2-win-x64;$env:PATH"
./.runtime/node-v24.22.2-win-x64/node.exe ./.runtime/node-v24.22.2-win-x64/node_modules/npm/bin/npm-cli.js --prefix frontend ci
./.venv/Scripts/python.exe scripts/cache-smoke-model.py

# Chỉ dùng trên thư mục DB mới; script từ chối ghi đè DB/config hiện có.
./.venv/Scripts/python.exe scripts/prepare-local-db.py
./.runtime/mysql-8.4.13-winx64/bin/mysqld.exe "--defaults-file=$PWD/.local/my.ini" --initialize-insecure
./scripts/start-local-db.ps1
# Đợi server ready; init SQL đặt mật khẩu/cấp quyền trước khi nhận kết nối.
./.venv/Scripts/python.exe scripts/smoke-environment.py
```

Đây là hướng dẫn tái lập môi trường, chưa phải nghiệm thu cài mới toàn bộ hệ thống của P10-02/AT-23. Không có migration/seed nghiệp vụ ở P0-02. Không commit credential, datadir hoặc archive runtime vào source.

## Lỗi đã gặp và giới hạn

- Lệnh bị hạn chế mạng/DNS và đọc dịch vụ ở lần chạy đầu; thao tác tương ứng đã chạy được với quyền thực thi phù hợp. Tạo venv qua junction cũng cần chạy lại bước ensurepip; venv cuối đã có pip và import/check thành công.
- Workspace hiển thị tại `C:\Users\AD\.codex\.chatgpt-projects\…` nhưng vị trí vật lý là `D:\CodexData\.chatgpt-projects\…`. Build Vite đầu dùng hai root khác nhau gây lỗi emitted HTML absolute filename. Script `frontend/scripts/build-environment.mjs` dùng `realpathSync` thống nhất root; build lại PASS, không đổi stack.
- Root chỉ có host `localhost` ban đầu không đăng nhập được qua TCP khi `skip-name-resolve=ON`. Đã bổ sung account quản trị `root@127.0.0.1` trong script khởi tạo; sửa riêng DB mới, sau đó `SHUTDOWN`/restart/reconnect PASS. Một lần sửa dùng dừng cưỡng bức đúng process của DB mới sau khi đối chiếu đường dẫn binary; lần nghiệm thu sau dùng dừng êm.
- Ant Design có cảnh báo bundler bỏ qua chỉ thị `use client` trong SPA; build PASS. FastAPI/Starlette TestClient với HTTPX hiện có cảnh báo deprecated; fixture PASS. Ở P0-03 có thể dùng HTTPX ASGITransport cho test để tránh phụ thuộc TestClient; không thêm `httpx2` ngoài stack chỉ vì cảnh báo.
- `npm install` báo 0 vulnerabilities tại thời điểm cài; đây không phải audit bảo mật ứng dụng. esbuild postinstall chưa được npm tự cho phép, nhưng binary optional package đã đủ và build thực PASS.
- Chưa kiểm chứng vòng đời API/UI/worker, concurrency MySQL, NLP accuracy/gate, bốn baseline hoặc ba tầng thực nghiệm. Không đóng G0 hoặc P2/P3/P4 từ smoke này.

Nguồn chính thức dùng khi chuẩn bị: [Node archive](https://nodejs.org/en/download/archive/v24.22.2), [MySQL 8.4 downloads](https://dev.mysql.com/downloads/mysql/8.4.html), [MySQL Windows manual configuration](https://dev.mysql.com/doc/refman/8.4/en/windows-install-archive.html), [Sentence Transformers installation](https://www.sbert.net/docs/installation.html). Các phiên bản ở bảng trên lấy từ runtime/package/server thực đã chạy; không suy ra tương thích từ trang tài liệu.
