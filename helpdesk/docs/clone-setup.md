# Cài CDTN từ một bản clone mới

Quy trình này tạo **instance demo mới** trên Windows x64. Không dùng để nâng cấp, phục hồi hoặc reset DB đang có. Clone repository vào `D:\CDTN\official project` và chỉ chạy lệnh ứng dụng tại `D:\CDTN\official project\helpdesk`, bằng đường dẫn vật lý. Người clone không cần tạo hoặc dùng junction/symlink hay đường dẫn tương thích của máy phát triển. Đường dẫn khác trong evidence/hồ sơ theo mốc lịch sử không phải chỉ dẫn cài đặt.

Candidate hiện tại khóa cổng MySQL `3307`, schema `helpdesk_p5_test_fa56dd5b850c`, migration `p4_003_intake`, phiên bản MySQL và đường dẫn trên ổ D:. Mẫu pin công khai chỉ chứa thông tin này, không chứa credential. Script chép nguyên byte để giữ nguyên candidate hash. Muốn đổi đường dẫn/schema/runtime cần trình duyệt candidate riêng trước; không tự sửa hash hoặc tắt guard.

## 1. Chuẩn bị và clone

Cần Windows 10/11 x64 có Git, Windows PowerShell 5.1 hoặc PowerShell 7, `curl.exe`, `tar.exe` và kết nối tải dependency/model. Python **3.12.14 x64** được chuẩn bị ở mục 1.2, không cần cài Python sẵn hoặc có Codex. Cài **Microsoft Visual C++ Redistributable x64** theo mục 1.3 trước khi khởi tạo MySQL. Node **24.22.2**, npm **11.19.1** và MySQL **8.4.13** được chuẩn bị bằng script bên dưới; không dùng MySQL service có sẵn làm DB thay thế. Cổng `3307`, `8000`, `5173` phải trống khi cài mới. Không dừng tiến trình lạ để chiếm cổng.

```powershell
New-Item -ItemType Directory -Path 'D:\CDTN' -Force | Out-Null
git clone https://github.com/nguyenminh29/CDTN.git 'D:\CDTN\official project'
Set-Location 'D:\CDTN\official project\helpdesk'
```

### 1.1. Nếu PowerShell chặn script

Nếu gặp `running scripts is disabled`, xem policy bằng lệnh dưới. Trên máy cá nhân, sau khi xem nội dung script từ repo đã clone, có thể cho phép script cục bộ **chỉ trong cửa sổ PowerShell hiện tại**:

```powershell
Get-ExecutionPolicy -List
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -ErrorAction Stop
Get-ExecutionPolicy
```

Không cần mở PowerShell bằng Administrator; thiết lập `Process` hết hiệu lực khi đóng cửa sổ. Không đổi `LocalMachine`/`CurrentUser` và không dùng `Unrestricted` hoặc tắt policy toàn máy. Nếu `MachinePolicy`/`UserPolicy` do tổ chức quản lý vẫn chặn script, dừng và nhờ quản trị viên cho phép đúng repo; không cố vượt Group Policy. Với `RemoteSigned`, file tải từ Internet có thể vẫn cần chữ ký: dùng `git clone` như trên, không giải quyết bằng cách bỏ chặn hàng loạt file không rõ nguồn. Xem [tài liệu execution policy của Microsoft](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1).

### 1.2. Cài Python 3.12.14 x64 có checksum

[Python.org](https://www.python.org/downloads/release/python-31214/) chỉ phát hành source cho 3.12.14, không có bộ cài Windows chính thức. Dùng bản portable **Python Build Standalone do Astral phát hành**, không phải installer của Python.org; bản `install_only_stripped` có Python, thư viện chuẩn và công cụ tạo venv/pip. Tham khảo [tài liệu nhà phát hành](https://docs.astral.sh/python-build-standalone/).

| Thuộc tính | Giá trị cố định |
| --- | --- |
| Release | [Astral `20260901`](https://github.com/astral-sh/python-build-standalone/releases/tag/20260901) |
| Artifact Windows x64 | [`cpython-3.12.14+20260901-x86_64-pc-windows-msvc-install_only_stripped.tar.gz`](https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-x86_64-pc-windows-msvc-install_only_stripped.tar.gz) |
| Kích thước | `21980728` byte |
| SHA-256 | `7c45c9622400d578709a9b2cddbe8124cc21d382409d9f13406d706d28e31b14` |
| Nguồn checksum | Trường `digest` của asset trong [GitHub Release API](https://api.github.com/repos/astral-sh/python-build-standalone/releases/tags/20260901) |

Chạy từ `helpdesk/`, sau bước xử lý policy nếu cần. Lệnh sau chỉ dùng vùng `.runtime/` bị Git bỏ qua; không đổi PATH hệ thống hoặc thay interpreter của venv hiện hữu. Bản Python này phải được giữ nguyên vị trí sau khi tạo `.venv` ở mục 2.

```powershell
$ErrorActionPreference = 'Stop'
. ./scripts/use-project-storage.ps1 | Out-Null
$env:PYTHONDONTWRITEBYTECODE = '1'
$clonePythonName = 'cpython-3.12.14+20260901-x86_64-pc-windows-msvc-install_only_stripped.tar.gz'
$clonePythonUrl = 'https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-x86_64-pc-windows-msvc-install_only_stripped.tar.gz'
$clonePythonSha256 = '7c45c9622400d578709a9b2cddbe8124cc21d382409d9f13406d706d28e31b14'
$clonePythonArchive = Join-Path $PWD ('.runtime/downloads/' + $clonePythonName)
$clonePythonPart = $clonePythonArchive + '.part'
$clonePythonRoot = Join-Path $PWD '.runtime/python-3.12.14-20260901'
if (Test-Path -LiteralPath $clonePythonRoot) { throw 'Python target already exists; preserve it and inspect before continuing.' }
New-Item -ItemType Directory -Path (Split-Path -Parent $clonePythonArchive) -Force | Out-Null
if (-not (Test-Path -LiteralPath $clonePythonArchive)) {
  if (Test-Path -LiteralPath $clonePythonPart) { throw 'Partial Python download exists; inspect it before retrying.' }
  curl.exe --fail --location --proto '=https' --proto-redir '=https' --output $clonePythonPart $clonePythonUrl
  if ($LASTEXITCODE -ne 0) { throw 'Python download failed; do not extract the partial file.' }
  if ((Get-Item -LiteralPath $clonePythonPart).Length -ne 21980728 -or
      (Get-FileHash -LiteralPath $clonePythonPart -Algorithm SHA256).Hash -ine $clonePythonSha256) {
    throw 'Python archive checksum/size mismatch; stop without extracting.'
  }
  Move-Item -LiteralPath $clonePythonPart -Destination $clonePythonArchive
}
if ((Get-Item -LiteralPath $clonePythonArchive).Length -ne 21980728 -or
    (Get-FileHash -LiteralPath $clonePythonArchive -Algorithm SHA256).Hash -ine $clonePythonSha256) {
  throw 'Existing Python archive checksum/size mismatch; preserve it for inspection.'
}
New-Item -ItemType Directory -Path $clonePythonRoot -ErrorAction Stop | Out-Null
tar.exe -xzf $clonePythonArchive -C $clonePythonRoot
if ($LASTEXITCODE -ne 0) { throw 'Python extraction failed; preserve the target for inspection.' }
$clonePython = Join-Path $clonePythonRoot 'python/python.exe'
& $clonePython -B -c "import sys,struct,ssl,sqlite3,venv,ensurepip; assert sys.version_info[:3] == (3,12,14); assert struct.calcsize('P') == 8; print('Python 3.12.14 x64: bootstrap OK')"
if ($LASTEXITCODE -ne 0) { throw 'Python version/architecture/bootstrap check failed; stop here.' }

./scripts/setup-clone.ps1 -Action plan -PythonExe $clonePython
```

Nếu tải offline, đặt nguyên artifact vào `.runtime/downloads/` với tên đúng ở bảng rồi chạy cùng khối lệnh; kích thước/hash vẫn được kiểm. Không thay URL bằng `latest`, không dùng bản Python embedded thiếu venv/pip và không sửa candidate để vượt kiểm phiên bản. Nếu target Python đã tồn tại hoặc giải nén lỗi, giữ lại để xem xét, không giải nén đè. Nếu dùng Python 3.12.14 x64 đã được tổ chức kiểm chứng thay cho nguồn trên, đặt `$clonePython` thành đường dẫn executable thật và chạy cùng kiểm tra version/architecture cùng `plan`.

`plan` chỉ đọc. Bản clone mới phải trả `FRESH_INSTALL_ALLOWED`, `candidate_changes: 0` và exit code `0`. `EXISTING_INSTANCE_PRESERVED`/exit code `2` nghĩa là đã có cấu hình hoặc dữ liệu: dừng quy trình cài mới, giữ nguyên chúng. Không xóa `.local/` để vượt kiểm tra.

### 1.3. Cài Microsoft Visual C++ Redistributable x64

[MySQL 8.4 yêu cầu Visual C++ 2019 Redistributable trên Windows](https://dev.mysql.com/doc/refman/8.4/en/windows-installation.html). Microsoft hiện khuyến nghị gói **Visual C++ v14 Redistributable** cho ứng dụng xây dựng bằng MSVC 2017/2019/2022/2026; chọn kiến trúc **X64** cho demo này. Xem [trang tải và thông tin tương thích chính thức](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/).

1. Tải [**vc_redist.x64.exe từ Microsoft**](https://aka.ms/vc14/vc_redist.x64.exe). Có thể lưu tại `D:\CDTN-install-media\vc_redist.x64.exe` để dùng lại khi cài offline.
2. Trước khi chạy, mở **Properties → Digital Signatures** của file, chọn chữ ký **Microsoft Corporation → Details** và kiểm tra Windows báo chữ ký hợp lệ. Nếu chữ ký thiếu hoặc không hợp lệ, dừng và tải lại từ trang Microsoft.
3. Mở file, chấp nhận điều khoản và chọn **Install**. Windows có thể yêu cầu quyền Administrator qua UAC cho bộ cài này; nếu máy do tổ chức quản lý, nhờ quản trị viên cài. Các lệnh dự án vẫn chạy trong PowerShell thông thường.
4. Nếu bộ cài báo đã có phiên bản tương đương hoặc mới hơn, giữ nguyên bản đó; dùng **Repair** khi cần sửa runtime. Hoàn tất bộ cài và khởi động lại Windows nếu được yêu cầu, rồi mở lại PowerShell, về `D:\CDTN\official project\helpdesk` và nạp lại storage theo mục 2.

Gói này cài thư viện dùng chung của Windows. Link Microsoft trỏ tới bản v14 được cập nhật theo thời gian, nên hướng dẫn xác minh bằng chữ ký nhà phát hành thay vì gán một checksum cố định cho link đó. Không sửa runtime lock hoặc candidate hash của dự án khi cài gói này; không tải DLL rời từ trang khác để chữa lỗi `VCRUNTIME140.dll`/`MSVCP140.dll`.

Sau khi hoàn tất bước `setup-clone.ps1 -Action tools` ở mục 2, có thể kiểm tra MySQL nạp được runtime bằng lệnh sau từ `helpdesk/`. Lệnh chỉ in phiên bản, không khởi động server hoặc tạo/ghi database:

```powershell
& './.runtime/mysql-8.4.13-winx64/bin/mysqld.exe' --version
if ($LASTEXITCODE -ne 0) { throw 'MySQL runtime check failed; inspect the Visual C++ x64 installation before configuring the database.' }
```

Kết quả phải hiển thị MySQL **8.4.13**. Nếu còn báo thiếu DLL hoặc chạy lỗi, dừng trước mục 4 để kiểm tra/Repair gói x64 từ Microsoft; giữ nguyên DB/config/log hiện hữu.

## 2. Cài dependency và runtime đúng lock

Các lệnh còn lại chạy từ `helpdesk/`. Trong **mỗi cửa sổ PowerShell mới**, xử lý policy nếu cần, nạp storage và đặt lại đường dẫn Python trước khi cài/build/test/tải:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
$env:PYTHONDONTWRITEBYTECODE = '1'
$clonePython = Join-Path $PWD '.runtime/python-3.12.14-20260901/python/python.exe'
& $clonePython -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Venv creation failed; stop here.' }
./.venv/Scripts/python.exe -m pip install --only-binary=:all: -r backend/requirements.lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed; stop here.' }
./.venv/Scripts/python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Backend dependency check failed; stop here.' }

./scripts/setup-clone.ps1 -Action tools
if ($LASTEXITCODE -ne 0) { throw 'Toolchain preparation failed; stop here.' }
$env:PATH = (Join-Path $PWD '.runtime/node-v24.22.2-win-x64') + ';' + $env:PATH
npm.cmd --prefix frontend ci
if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed; stop here.' }
npm.cmd --prefix frontend run build
if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed; stop here.' }
```

Không nâng phiên bản hoặc thay lock để chữa lỗi cài đặt. Hai ZIP runtime được kiểm kích thước/SHA-256 theo [toolchains.lock.json](../configs/install/toolchains.lock.json), lấy từ manifest runtime đã kiểm của dự án; executable Node/MySQL và phiên bản npm được kiểm tiếp sau giải nén. Nếu URL bản pin không còn tải được, dừng và dùng đúng artifact đã kiểm hoặc trình phương án thay runtime; không tự dùng bản mới.

Có thể chuẩn bị offline hai ZIP nguyên gốc `node-v24.22.2-win-x64.zip`, `mysql-8.4.13-winx64.zip` rồi thay lệnh `tools` bằng:

```powershell
./scripts/setup-clone.ps1 -Action tools -ArchiveDirectory 'D:\CDTN-install-media'
```

Offline toàn bộ còn cần wheel Python, cache npm và model đúng lock; hai ZIP trên chỉ thay bước tải Node/MySQL. Script từ chối archive sai hash và giữ file tải dở để xem xét.

## 3. Chuẩn bị model

```powershell
./.venv/Scripts/python.exe -B scripts/cache-nlp-model.py
if ($LASTEXITCODE -ne 0) { throw 'Pinned model cache preparation failed; stop here.' }
```

Lệnh tải các file được khóa trong `backend/app/nlp/model-lock.json`, kiểm từng kích thước/hash, không chạy dự đoán hoặc thực nghiệm. Có thể chép cache model đúng revision từ nguồn đã được kiểm vào `helpdesk/models/minilm/`; bước cấu hình tiếp theo vẫn xác minh hash. Xem thông tin model/giấy phép trong [model-lock.json](../backend/app/nlp/model-lock.json).

## 4. Sinh cấu hình riêng và khởi tạo instance mới

**Bước này tạo DB mới**, chạy migration hiện hữu đến `p4_003_intake`, seed tài khoản/taxonomy/tài nguyên tổng hợp rồi kích hoạt `policy-intake-v1` qua service hiện hữu. Không đọc/tạo ticket từ tập thực nghiệm, không dùng holdout và không chạy worker trong lúc khởi tạo.

Để có sẵn 10 ticket trình diễn cho bản 5173, chọn lệnh có `-WithDemoTickets` dưới đây. Gói [demo-5173-v1](../datasets/demo-5173-v1/README.md) hoàn toàn giả lập, gồm sáu sự cố, hai mô tả thiếu thông tin, một câu hỏi và một ca HIGH/HIGH. Nó không phải dữ liệu benchmark hoặc kết quả nghiệm thu. Manifest khóa checksum của JSON trước khi nạp.

```powershell
./scripts/setup-clone.ps1 -Action configure -InitializeNewInstance -WithDemoTickets
if ($LASTEXITCODE -ne 0) { throw 'Fresh instance configuration failed; stop and inspect private logs.' }
```

Nếu muốn DB mới chưa có ticket, dùng cùng lệnh nhưng bỏ `-WithDemoTickets`. **Chỉ chọn một lần khởi tạo.** Không chạy lại configure để thêm demo vào instance đã có. Cờ demo chỉ hợp lệ với `-Action configure -InitializeNewInstance`; không dùng script seed trực tiếp.

Script từ chối `.env`, datadir hoặc cấu hình instance có sẵn trước khi ghi. Chỉ khởi động tiến trình MySQL do chính lần cài này tạo, xác minh danh tính server rồi dừng nó sau khi hoàn tất. Nạp demo còn kiểm marker sở hữu, process/PID, cổng, datadir, server UUID, schema, migration, policy và các bảng nghiệp vụ phải trống. Mỗi ticket được tạo qua cùng transaction/service mà API dùng, với event, notification và job thật; không ép phân loại, assignment hay trạng thái bằng SQL. Không reset schema, không sửa migration, không ghi evidence lịch sử. Kết quả/log mới nằm trong `.local/clone-setup/<run-id>/`.

`demo-tickets.json` trong thư mục run riêng ghi ID của 10 ticket được tạo; không chứa credential. `demo-attempt.json` đánh dấu đã bắt đầu: chạy lại sẽ bị từ chối để tránh tạo trùng. Nếu lỗi giữa chừng, các command đã commit và log được giữ; command đang lỗi rollback theo transaction hiện hữu. Không tự xóa ticket hoặc chạy đè để thử lại.

| File riêng được sinh | Vai trò |
| --- | --- |
| `.local/db.json`, `.local/showcase/db.json` | Kết nối app, user DB riêng chỉ được cấp quyền trong schema mới |
| `.local/db-admin.json` | Credential quản trị instance MySQL cục bộ |
| `.local/demo-auth.json` | Mật khẩu demo và JWT secret ngẫu nhiên |
| `.local/my.ini` | MySQL chỉ bind loopback, datadir tại dự án |
| `.local/integration-instance.json` | Bản sao nguyên byte của pin công khai |
| `.local/main-intake-worker.json` | Cấu hình worker cho instance mới |
| `.env` | Đường dẫn DB, CORS, API URL và chế độ model offline; không chứa mật khẩu |

Các file trên bị Git bỏ qua. Chỉ xem credential bằng editor cục bộ; không đưa nội dung vào ảnh chụp/log chia sẻ. Bảo vệ quyền truy cập tài khoản Windows và thư mục `.local/`: Git ignore không phải mã hóa hoặc phân quyền filesystem. Đây là môi trường demo cục bộ; không mở cổng ra Internet bằng cấu hình này.

Nếu lỗi giữa chừng, script giữ nguyên DB/config/log đã tạo để chẩn đoán; không có `--force`, reset hoặc resume tự động. File SQL bootstrap có credential được xóa sau khi thành công; khi thất bại nó có thể còn trong vùng riêng. Không chạy lại bằng cách xóa dữ liệu: cần xem lỗi và lập phương án phục hồi phù hợp trước.

## 5. Kiểm tra và chạy

```powershell
./scripts/demo-control.ps1 -Action check -Port 5173
if ($LASTEXITCODE -ne 0) { throw 'Demo preflight failed; inspect its result before starting.' }
./scripts/demo-control.ps1 -Action start -Port 5173
```

Hoặc mở `scripts/MO-DEMO-5173.cmd`. Frontend ở `http://127.0.0.1:5173`, API ở `http://127.0.0.1:8000`. Trạng thái:

```powershell
./scripts/demo-control.ps1 -Action status -Port 5173
```

Đăng nhập bằng email demo (`requester@helpdesk.demo`, `requester2@helpdesk.demo`, `tech2@helpdesk.demo` đến `tech5@helpdesk.demo`, `manager@helpdesk.demo`, `supervisor@helpdesk.demo`, `admin@helpdesk.demo`) và mật khẩu vừa sinh trong `.local/demo-auth.json`. Nếu đã chọn `-WithDemoTickets`, đăng nhập `requester@helpdesk.demo` để xem đủ 10 ticket có tiêu đề `[DEMO 01]` đến `[DEMO 10]`. Ban đầu chúng OPEN/PENDING_ANALYSIS; worker bắt đầu xử lý khi launcher mở bản 5173. Trạng thái sau đó phụ thuộc nội dung, policy và thời điểm chạy, không bảo đảm mọi ca được auto-assign. Nếu không chọn demo, DB mới chưa có ticket và có thể tạo qua UI. Lịch làm việc, kỹ năng và capacity vẫn theo config mẫu; ngoài giờ hoặc không đủ điều kiện có thể chờ/review đúng policy.

Health API/DB thành công chỉ xác nhận phạm vi API/DB. Kiểm thêm trạng thái worker trong kết quả launcher và thao tác qua UI; không coi health là bằng chứng toàn bộ pipeline/nghiệm thu. Hai nút mở/tắt bản thử 5174 chỉ được giữ riêng trên máy phát triển, không thuộc repo bàn giao; bản clone không cần chúng và chỉ chạy theo hướng dẫn bản chính 5173 ở trên.

Đóng demo bằng `scripts/TAT-DEMO-5173.cmd` hoặc:

```powershell
./scripts/demo-control.ps1 -Action stop -Port 5173
```

## 6. Kiểm chứng và bảo toàn lịch sử

Test riêng của bộ cài không khởi động DB, model hoặc kết nối mạng:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
$env:PYTHONDONTWRITEBYTECODE = '1'
$cloneTestRun = '.local/clone-setup-tests-' + [guid]::NewGuid().ToString('N')
./.venv/Scripts/python.exe -B -m pytest scripts/test_setup_clone.py -p no:cacheprovider --basetemp $cloneTestRun
```

Có thể thêm `scripts/test_clone_demo.py` vào lệnh trên để kiểm tra manifest, payload và guard demo mà không mở DB. Kiểm thử MySQL của demo nằm ở `backend/tests/integration/test_clone_demo_mysql.py`, chỉ chạy khi đặt `HELPDESK_CLONE_DEMO_MYSQL_TESTS=1`; test tự tạo instance/cổng/datadir/credential riêng trong `.local/`, không dùng DB chính và dừng process do chính test tạo. Test cần runtime MySQL đã chuẩn bị; không chạy cả bộ integration ngoài phạm vi chỉ để thử gói demo.

Không dùng các script cũ `download-runtimes.ps1` hoặc `migrate-and-seed.py` để thay quy trình này: chúng gắn với đợt chuẩn bị/evidence lịch sử. Không chạy lại thực nghiệm để cài ứng dụng. Giữ nguyên `evidence/`, `outputs/`, `sources/`, candidate và migration cũ.

Bộ cài có test cho guard không ghi đè, pin/hash, cấu hình riêng và xử lý archive. Việc cài trọn vẹn từ máy sạch cần được xác minh trên Windows x64 có đường dẫn chuẩn còn trống; không thực hiện bằng cách ghi đè instance đang dùng. Đối chiếu [runbook](runbook.md) và [kế hoạch nghiên cứu](../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) cho các gate còn lại.
