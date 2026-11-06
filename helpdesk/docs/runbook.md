# Chạy local — Backend P4 và UI khung

**Hiện tại:** BACKEND-P4-20261106-v1, 06/11/2026 (Asia/Barnaul). Xem mục 6 cho migration/auth/API P4. **Các mục 1–5 dưới đây giữ hướng dẫn và evidence khung P0-03 (05/11).** Dùng môi trường và lock đã kiểm ở [P0-02](implementation/environment.md). Đây là hướng dẫn chạy khung API/UI, chưa phải bàn giao/cài mới hệ thống P10.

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
