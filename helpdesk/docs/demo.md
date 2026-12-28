> **Demo chính hiện tại — đường dẫn cập nhật 23/12/2026:** dùng `D:\CDTN\official project\helpdesk\scripts\MO-DEMO-5173.cmd`.
> API8000, MySQL3307, worker live. Xem [kịch bản và kết quả kiểm tra trước bảo vệ](defense-demo-check.md).
> Các mốc/run/launcher lịch sử bên dưới được giữ để đối chiếu, không thay hướng dẫn main hiện tại.

## Mở demo hiện hành từ D:\CDTN\official project

Máy clone mới cần hoàn tất [hướng dẫn cài mới](clone-setup.md) tại `D:\CDTN\official project` trước; không cần tạo hoặc dùng junction/đường dẫn tương thích. Sau khi có instance, nhấp đúp `D:\CDTN\official project\helpdesk\scripts\MO-DEMO-5173.cmd` để mở bản chính, và `TAT-DEMO-5173.cmd` cùng thư mục để dừng đúng phiên do launcher quản lý. Repo bàn giao chỉ hướng dẫn bản chính; các nút bản thử được giữ riêng trên máy phát triển và không cần cho người clone. Xem [hướng dẫn nhấp đúp](../scripts/DEMO-NHAP-DUP.md).

Nếu dùng PowerShell, vào `D:\CDTN\official project\helpdesk`, nạp `. ./scripts/use-project-storage.ps1 | Out-Null`, rồi chạy `./scripts/demo-control.ps1 -Action start -Port 5173`. Các lệnh kiểm cấu hình và đường dẫn runtime hiện hành nằm ở đầu [runbook](runbook.md). Thông tin venv dùng Python gốc trên C trong runbook chỉ áp dụng cho môi trường đã có trên máy phát triển; máy clone dùng Python portable theo hướng dẫn cài mới.

---

**Hồ sơ lịch sử — không phải hướng dẫn cho người clone:** phần dưới giữ nguyên đường dẫn, lệnh và kết quả theo từng mốc. Không tạo đường dẫn cũ hoặc chạy các launcher/runner lịch sử để cài dự án; dùng hướng dẫn cài mới và các lệnh hiện hành ở trên. Rerun demo/thực nghiệm theo mốc cần phạm vi và artifact mới được duyệt riêng.

# Xem sản phẩm với 10 ticket mẫu

Chạy PowerShell tại `D:\test\official project\helpdesk`.

```powershell
./scripts/start-demo.ps1
```

Mở <http://127.0.0.1:5174>. API demo dùng cổng 8002. MySQL dự án cổng 3307 cần đang chạy, có thể khởi động bằng `./scripts/start-local-db.ps1` khi cổng đang trống.

Đăng nhập `requester@helpdesk.demo` để thấy cả 10 ticket. `tech2@helpdesk.demo` có việc được giao. Các tài khoản `requester2`, `tech3`, `tech4`, `tech5`, `supervisor`, `manager`, `admin` cùng hậu tố `@helpdesk.demo` xem dữ liệu theo quyền. Mật khẩu lấy trường `password` trong `.local/demo-auth.json` trên máy.

Các ví dụ gồm mạng LAN, máy in, tài khoản nội bộ, Outlook, Excel, mô tả thiếu thông tin, sự cố Critical và họp trực tuyến. Có trạng thái đã giao, đang xử lý, chờ Requester, đã giải quyết, đã đóng, chờ xử lý lại, review và chờ phân tích. Lịch trực và capacity trong database demo là dữ liệu giả lập phục vụ xem giao diện.

Database demo là schema riêng được ghi trong `.local/showcase/ownership.json`, có tài khoản MySQL riêng chỉ được cấp quyền trên schema đó. Ticket, phân tích, phân công, sự kiện và thông báo đi qua API/service hiện hành. Kết quả đối chiếu nằm ở `.local/showcase/verification.json`. Các lần mở lại giữ dữ liệu bạn đã thao tác.

Worker phân tích chạy khi chuẩn bị dữ liệu rồi dừng để giữ các trạng thái minh họa, gồm một ticket chờ phân tích. Bản demo đang mở phục vụ thao tác API/UI, ticket mới tạo sẽ chờ worker. Bộ mẫu phục vụ trình diễn chức năng, chất lượng NLP/engine theo protocol P9 được đánh giá riêng.

```powershell
./scripts/stop-demo.ps1
```

Lệnh dừng kiểm tra danh tính các process demo đã ghi nhận. Dữ liệu demo được giữ lại. File cấu hình mặc định và database `helpdesk_dev` được đối chiếu riêng khi chuẩn bị.


## Bản cài sạch và người chấm — P10-02

**Checkpoint 20/11/2026: chưa nghiệm thu bản cài backend/restore/demo mới.** Frontend cài offline và build đã PASS; backend đang chờ duyệt 71 wheel trong [đề nghị artifact](../evidence/2026-11-20/P10-02/artifact-download-proposal.md). Các bước dưới là hướng dẫn cho runtime P10-02 sau khi migration/seed và smoke được xác minh, chưa phải bản giao P10-03. Theo dõi [p10-install](implementation/p10-install.md) và [file10](../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). Showcase có sẵn ở phần đầu giữ nguyên dữ liệu và launcher frozen.

### Chuẩn bị dependency và model

Dùng D: và đúng Python3.12.14, Node24.22.2/npm11.19.1, MySQL8.4.13; giữ nguyên backend requirements.lock.txt và frontend package-lock.json. Chuẩn bị wheelhouse đã kiểm SHA256 theo danh sách được duyệt, cache npm đủ artifact và 11 file model revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` đúng model-lock.json. Model nằm tại `models/minilm/<revision>` bên trong app được cài; không cần mạng khi chạy. Chi tiết đường dẫn/hash và kết quả cài hiện tại ở [manifest bản sao](../evidence/2026-11-20/P10-02/installation-source-manifest.json).

Bản cài của run này là `.local/p10-02-20261120-01/installation/helpdesk`, cache/temp/runtime trên D. Tạo venv mới rồi cài wheel bằng `pip install --no-index --find-links <wheelhouse> --only-binary=:all: --require-hashes --no-deps -r <offline-requirements.txt>`; kiểm71version và `pip check`. Frontend dùng `npm ci --offline --no-audit --no-fund --cache <cache-riêng>` từ lock, sau đó `npm run build`. Các lệnh của run được ghi trong [install.py](../evidence/2026-11-20/P10-02/install.py); không thay lock khi thiếu artifact.

### Khởi tạo và chạy lại 10 ticket

[demo-tickets.json](../evidence/2026-11-20/P10-02/demo-tickets.json) giữ nguyên nội dung10ticket hiện có, có nguồn/hash và trường `demo_number`, `title`, `description`, `impact`, `urgency`, category/skill Supervisor xác minh, trạng thái ban đầu và cờ phân tích/thủ công. Không có credential hoặc nhãn holdout. Bộ demo là synthetic showcase. Các xác minh thủ công không được gọi là kết quả NLP AUTO.

Trước prepare, harness cài đặt phải kiểm ownership/port/datadir, tạo schema thử mới theo `helpdesk_p5_test_<12hex>`, chạy Alembic đến p4_002 và gọi seed public hiện hành. Seed dùng mật khẩu phát sinh trong private local; chạy seed lần hai phải giữ toàn bộ row/hash. Chỉ sau kiểm đó mới có db.json, demo-auth.json và owner.json thuộc runtime sạch. **Checkpoint hiện tại chưa tạo các file này và chưa chạy MySQL.** Không sử dụng script migrate-and-seed.py lịch sử để khởi tạo bản thử vì script pin DB/evidence cũ.

Ví dụ gọi harness demo sau khi các file private đã được tạo và kiểm:

```powershell
$p10Root = 'D:\test\official project\helpdesk'
$p10Install = Join-Path $p10Root '.local/p10-02-20261120-01/installation/helpdesk'
$p10Evidence = Join-Path $p10Root 'evidence/2026-11-20/P10-02'
$p10Private = Join-Path $p10Install '.local/demo-clean'
Set-Location -LiteralPath $p10Install
. ./scripts/use-project-storage.ps1 | Out-Null
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_DATASETS_OFFLINE = '1'
& ./.venv/Scripts/python.exe -B $p10Evidence/prepare-demo.py prepare `
  --app-root $p10Install --private $p10Private `
  --db-config $p10Private/db.json --credentials .local/demo-auth.json `
  --owner $p10Private/owner.json --result $p10Evidence/demo-clean-01.json
```

prepare chỉ gọi API/service hiện hành và worker frozen; resource demo dùng lịch trực giả lập cả tuần00:00–23:59 Asia/Barnaul, capacity240phút/max_active5 được Manager cập nhật qua API có reason. Chín ticket được phân tích offline;7ticket có Supervisor xác minh thông tin/điều phối để dựng trạng thái minh họa. Ticket10 tạo sau khi dừng worker, giữ PENDING_ANALYSIS. Audit/notification/review/assignment được ứng dụng tạo theo transaction hiện hành.

| Demo | Nội dung | Ticket / dispatch ban đầu |
| --- | --- | --- |
| 01 | Mạng LAN kế toán | ASSIGNED / ASSIGNED |
| 02 | Mạng bàn nhân sự, tech2 có việc | ASSIGNED / ASSIGNED |
| 03 | Máy in kẹt giấy, remaining20 | IN_PROGRESS / ASSIGNED |
| 04 | Khóa tài khoản, chờ xác minh | WAITING_REQUESTER / ASSIGNED |
| 05 | Outlook đã resolve | RESOLVED / ASSIGNED |
| 06 | Excel đã requester đóng | CLOSED / FINISHED |
| 07 | Máy in mờ, có yêu cầu reopen | RESOLVED / ASSIGNED; REOPEN_REQUEST chờ xử lý |
| 08 | Mô tả thiết bị chưa đủ | OPEN / REVIEW_REQUIRED |
| 09 | Sự cố Critical toàn văn phòng | OPEN / REVIEW_REQUIRED |
| 10 | Ứng dụng họp/micro | OPEN / PENDING_ANALYSIS |

ID thực được lưu trong manifest private; không giả định ID1–10 khi có ticket smoke riêng. Các ticket smoke có mapping riêng và giữ lịch sử. Chạy lại prepare đã hoàn tất chỉ READ ONLY/so row và DDL; không xóa ticket/trao đổi hoặc đặt lại trạng thái người chấm đã thay đổi. Chọn tên result mới để không ghi đè evidence. Chuẩn bị dở sẽ dừng và giữ journal để kiểm, không tự reset. Muốn trạng thái ban đầu mới phải khởi tạo schema thử mới có ownership mới theo harness được nghiệm thu; giữ bản cũ để đối chiếu.

### Tài khoản và thao tác thử

Đăng nhập bằng email hậu tố `@helpdesk.demo`. Mật khẩu và jwt_secret phát sinh ở `.local/demo-auth.json` của **bản cài đang chạy**; đọc tại máy, giữ private và loại khỏi source/report/log/gói bàn giao. Không dùng mật khẩu từ ví dụ lịch sử. Các tài khoản:

| Tài khoản | Vai trò và thao tác |
| --- | --- |
| requester | Xem10ticket của mình, gửi trao đổi công khai, bổ sung thông tin, confirm-close/reopen đúng lifecycle |
| requester2 | Requester kiêm Technician1; hai workspace vẫn chịu kiểm Own/assigned |
| tech2–tech5 | Xem việc được giao, accept rồi start, cập nhật remaining, request-info, resolve |
| supervisor | Review/candidates, xác minh/điều phối/reassign/escalation đúng quyền; không mặc định có report.read |
| manager | Nguồn lực/policy/report và vận hành đúng quyền |
| admin | Quản lý người dùng/quyền; không suy thành quyền ghi mọi nghiệp vụ |

Trình diễn trạng thái tĩnh với worker dừng: requester xem demo04 và bổ sung thông tin; tech sở hữu demo03 cập nhật remaining; requester xem demo05 rồi confirm-close; supervisor xem review demo07/08/09 và audit. Hành động làm tiến triển dữ liệu được giữ khi mở lại/chạy lại prepare.

Luồng normal mới: bật live worker với analysis/dispatch/commit đã cấu hình; tạo ticket đủ thông tin bằng nội dung smoke development reference đã được kiểm trong evidence cài mới. Chờ AUTO/COMMITTED, đăng nhập đúng technician nhận việc→bắt đầu→ghi solution/resolve, requester confirm-close. Kiểm nguồn assignment=AUTO/audit và tải phút/slot bằng SQL độc lập. Nếu review do gate thì xử lý như review thật và ghi kết quả; không dùng manual validation để gọi normal AUTO PASS. Kết quả thực chạy bản sạch/sau restore sẽ được ghi trong p10-install, hiện đang chờ.

### Bật API, frontend và worker

Chỉ chạy khi server MySQL thuộc runtime đã được kiểm PID/creation/executable/port/datadir, schema owner và config private. Cổng backend8000,frontend5173,MySQL3307 phải thuộc phiên thử này. API nhận config DB exact schema qua biến môi trường, dùng demo-auth private của bản cài:

```powershell
# Tại p10Install, sau dot-source storage như trên; cửa sổ API riêng.
$env:PYTHONPATH = Join-Path $p10Install 'backend'
$env:HELPDESK_DB_CONFIG_FILE = Join-Path $p10Private 'db.json'
& ./.venv/Scripts/python.exe -B -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

Cửa sổ frontend riêng, cũng tại p10Install và dot-source storage; thêm thư mục Node pin đã giải nén vào PATH của cửa sổ đó, rồi chạy `npm --prefix frontend run dev`. Mở <http://127.0.0.1:5173>. API `/health/ready` chỉ báo scope API/DB, không thay kiểm worker/model.

Worker dùng `python -B -m app.worker.main --config <private-live-worker.json>` trong cùng bản cài/PYTHONPATH, offline env như trên. File private-live-worker.json được harness runtime tạo với db_config_file của schema hiện tại, schema_name exact, runtime_dir mới dưới `.local`, analysis_enabled=true, dispatch_enabled=true, dispatch_commit_enabled=true và timing hợp lệ. Không bật worker bằng config mặc định hoặc schema helpdesk_dev. Bật live worker sẽ làm demo10 tiến triển, vì vậy bộ trạng thái minh họa chỉ được giữ khi worker dừng.

### Dừng, khởi tạo lại và lỗi thường gặp

Dừng worker bằng stop file trong runtime_dir riêng của worker hoặc Ctrl+C ở đúng cửa sổ worker; chờ process kết thúc và worker.pid được gỡ. Dừng frontend/API bằng Ctrl+C trong cửa sổ vừa mở. Dừng MySQL bằng wrapper ownership của runtime cài đặt, sau kiểm lại PID/creation/executable/port/datadir; không dừng process không thuộc run. Launcher showcase có sẵn ở phần đầu dùng stop-demo.ps1 riêng và giữ dữ liệu.

| Hiện tượng | Cách xử lý |
| --- | --- |
| Thiếu wheel hoặc npm cache | Dừng install, lập URL/hash artifact thiếu để duyệt; giữ lock. Không coi môi trường cũ là cài sạch |
| Model/hash/candidate không khớp | Đối chiếu11file/revision/model-lock và13runtime hash; chuẩn bị lại đúng artifact, không sửa guard/hash để vượt kiểm |
| Cổng có chủ khác hoặc datadir không khớp | Dừng setup, giữ snapshot và kiểm ownership trước khi tiếp tục |
| 401 hoặc login sai | Kiểm đang dùng credential private của đúng schema/bản cài; đăng nhập lại khi token hết hạn |
| 403/404 khi xem/ghi ticket | Kiểm role/Own/current owner và workspace; Supervisor không có report.read mặc định |
| 409/row_version | Đọc lại chi tiết trước thao tác; request mới dùng version mới, retry transport dùng lại key/payload cũ |
| Ticket PENDING_ANALYSIS lâu | Xem worker status/log private, offline model, schema và stop file; API ready không chứng minh worker đang chạy |
| WORKER_STOP_FILE_EXISTS | Xác nhận worker cũ đã dừng; dùng runtime_dir mới thuộc phiên có ownership, giữ log cũ |
| DEMO_PARTIAL_RUN_REQUIRES_INSPECTION | Giữ manifest/journal/DB hiện có, kiểm phần đã commit; chưa có quyền tự xóa hoặc quay lùi thao tác |

[test_demo.py](../evidence/2026-11-20/P10-02/test_demo.py) cần chạy với private P10_DEMO_TEST_CONFIG trỏ đúng runtime đã chuẩn bị. Tại checkpoint,6ca static PASS/4ca MySQL SKIP; chưa được dùng hướng dẫn mới để tuyên bố nghiệm thu demo/restore. P10-03 phải mang đủ JSON/script/test/hướng dẫn **sau** khi chúng đã qua kiểm sạch và restore.


## P10-02 đã nghiệm thu — phiên bản hiện hành sau checkpoint

P10-02 DONE49/51 theo D-40/D-41; [hồ sơ cài/restore](implementation/p10-install.md#9-nghiệm-thu-p10-02-tiếp-nối--20112026) và [kiểm nghiệm thu](../evidence/2026-11-20/P10-02/acceptance-verification.json). Phần checkpoint phía trên là lịch sử. Dùng [prepare-demo-resume-03.py](../evidence/2026-11-20/P10-02/prepare-demo-resume-03.py) cùng [test_demo-resume-03.py](../evidence/2026-11-20/P10-02/test_demo-resume-03.py) đã kiểm; giữ demo-tickets.json nguyên10nội dung. Bản prepare-demo.py ban đầu được giữ để đối chiếu lỗi tên bảng SQL, không dùng bản đó làm runner hiện hành.

Hai lượt sạch/sau restore đều10PASS/0SKIP, gồm đủ4ca MySQL. Prepared reentry chỉ đọc và so fingerprint toàn bộ row/DDL; không tạo trùng10ticket hoặc xóa trao đổi người chấm. Partial setup không tự reset; phải kiểm journal/ownership. Demo dùng7cờ manual validation và không thay nghiệm thu normal AUTO: hai ticket smoke ngoài bộ10 có nguồn AUTO/COMMITTED/model thật và history đến CLOSED riêng. Ticket10 ban đầu PENDING_ANALYSIS được phép tiến triển khi bật live worker; pending reopen vẫn chặn close.

Runtime nghiệm thu đã dừng và hai schema thử đã được cleanup theo ownership; private logical backup trên D giữ trạng thái sạch sau smoke. Để trình diễn lại cần provision schema/run mới được phép, restore backup vào schema mới và tạo owner receipt đúng schema. Chỉ dùng command `check`/prepared reentry trên schema hiện có; không chạy seed/reset/restore đè lên nơi người chấm đang thao tác. Quy trình CLI phía trên giữ các tham số private; thay đường dẫn script bằng phiên bản03 và dùng `.local` của đúng APP_ROOT bản cài. Không sao chép credential vào lệnh chat, source hoặc log.

UI dev cần public `VITE_API_BASE_URL=http://127.0.0.1:8000` trong environment/.env.local của bản cài riêng; proxy Vite hiện chỉ có /health. Sau dot-source storage, API qua scripts/start-api.ps1, Node24.22.2/npm11.19.1 và worker config exact schema; model pin offline. Dừng bằng stop file/handle của run, kiểm PID+creation+executable+port/datadir, không dùng session showcase cũ để dừng process. P10-03/G6/Git/CodeGraph riêng.


## P10-03 — Chạy từ archive và run mới

[Hồ sơ đóng gói](implementation/p10-package.md) theo D-42. Archive có README và package/HUONG_DAN.md; dùng package/helpdesk.ps1 verify/install/demo với source/offline/runtime-root trên D và run-id mới. Hướng dẫn này thay đường chạy cố định P10-02 khi dùng bản bàn giao; evidence/hướng dẫn checkpoint giữ để đối chiếu.

Gói mang nguyên demo-tickets.json/prepare-demo-resume-03.py/test_demo-resume-03.py đã nghiệm thu. Password/JWT/root mới chỉ ở runtime private; không dùng credential cũ. Cài sạch tạo datadir và hai schema thử riêng, không restore đè dữ liệu/log hiện có. Controller kiểm demo/reentry/normalAUTO/backup-restore/UI rồi cleanup theo ownership; stop dùng yêu cầu của chính runtime, không PID session showcase cũ. Chỉ nhận kết quả P10-03 sau verification và seal mới; P10-04/G6 riêng.


### P10-03 đã nghiệm thu từ archive

[Hồ sơ P10-03](implementation/p10-package.md#6-nghiệm-thu-từ-bản-giải-nén-và-bản-bàn-giao-cuối):cài mới offline/runtime03,demo03 10PASS0SKIP sạch và10PASS0SKIP restore,normalAUTO/UI5role mỗi lượt/backup-restore/oracle/setupfault4/cleanup PASS. Password/root/JWT mới chỉ ở runtime private. Lượt lỗi01 được giữ;source/config/lock/migration/candidate/frozen gốc vàdrift main/showcase đầu phiên không bị ghi đè. Archive cuối cómanifest toàn nội dung;dùng README/package/HUONG_DAN.md và run-id/runtime mới,tránh harness đường cố định. P10-03 DONE50/51;P10-04/G6 vàquality/ARCH giữ riêng.


## P10-04 — Slide và diễn tập từ archive đã seal,21/11/2026

Đây là addendum hiện hành, các checkpoint/nghiệm thu phía trên giữ lịch sử. [Hồ sơ diễn tập](implementation/p10-rehearsal.md), [bộ PowerPoint/preview/lời dẫn/Q&A](../../outputs/P10-04-20261121-01/README.md), [kịch bản8cảnh](../../outputs/P10-04-20261121-01/kich-ban-dien-tap.md), [actual/source/time](../../outputs/P10-04-20261121-01/rehearsal-results.json), [bảng trình G6](../../outputs/P10-04-20261121-01/G6-crosswalk.md).

Lượt mới chạy từ outputs/P10-04-20261121-01/extracted/{source,offline}; runtime thành công helpdesk/.local/p10-04-20261121-01/runtime-02. Installer wrapper nguyên P10-03, run-id p10-03-p10-04-20261121-02 giữ prefix guard; metadata actual_task=P10-04, created_for=P10-02 chỉ compatibility. Controller bổ sung ở P10-04, không sửa package/source. Cài offline/p4_002/seed-reseed/model11/API/UI/worker/two schemas/restore và cleanup có receipt; controller đã dừng sau lượt kiểm, không coi5173 còn live thường trực.

10PASS0SKIP mỗi lượt sạch/restore; normalAUTO2lượt tớiCLOSED, UI5role/lượt/SQLoracle21bảng32FK. Cảnh kỹ năng hiếm, queue-release, unable/reassign, SLA/stale/restart và nghiên cứu có phần minh chứng bằng evidence lịch sử đã kiểm; full transition của review/reopen không được gọi là live mới chỉ từ ảnh trạng thái. Thời gian thực trong JSON là automation hoặc artifact review, không là thời gian nói của con người.

Muốn chạy lại phải dùng RuntimeRoot/run-id mới và điều phối riêng trong vùng P10-04 được cho phép, giữ guard/no-overwrite/ownership/exact schema/network fence. Không chạy lại script hồ sơ vào runtime01/02 hoặc sửa marker để reuse datadir. Credential ở private bản cài, không đưa vào CLI/report; main DB chỉ đọc, cleanup cả setupfail và chỉ stop process thuộc run. Wrapper stop là cooperative request với đúng RuntimeRoot, chờ finally/receipt. Không reset showcase hoặc DB chính để tái tạo trạng thái.

Deck20slide v3/11native table/20notes đã xem toàn bộ, finalizer0warning và numericCSVcheck. Không có native Office/projector test; tập nói/thiết bị trình chiếu vẫn cần người trình bày thực hiện. Giữ NLP-QUAL-01/ENGINE-QUAL-01 OPEN, RQ-04 thiếu ablation, INV-02/ARCH-01 và test-schema guard. G6 trình riêng, chưa tự đóng, không Git commit/push hoặc CodeGraph.

## D-50 — bản rehearsal structured intake, 02/12/2026

Bản mới đang được kiểm trên bản sao dữ liệu chính tại cổng5175; chưa thay main5173
hoặc trial5174. Hai câu hỏi thiết bị/dịch vụ và hiện tượng luôn hiện/bắt buộc ở
form tạo/OPEN; API v1 cũ vẫn tương thích. Ticket cũ giữ policy, owner và hạn gốc.

Từ D:\test\official project\helpdesk, chạy `./scripts/start-main-intake.ps1 -Rehearsal`,
mở http://127.0.0.1:5175 và dừng bằng `./scripts/stop-main-intake.ps1 -Rehearsal`.
Cần runtime đã chuẩn bị trên D:, model11file đúng revision và dependency/Node pin;
không tải/nâng package hoặc chạy prepare lại để ghi đè. Model cold warmup có thể
mất khoảng1–3phút; chờ worker ready, không mở đồng thời hai worker.

Dùng tài khoản hiện hành của bản sao: requester@helpdesk.demo, tech@helpdesk.demo,
supervisor@helpdesk.demo, manager@helpdesk.demo, admin@helpdesk.demo. Credential
ở private local, không chép vào báo cáo/source. DB main dùng tech tại user101;
không giả định tài khoản/requester2 của trial có cùng ID/quyền. Hướng dẫn này
không reset mật khẩu hoặc seed lại tài khoản/ticket đã có.

Thử Wi-Fi rõ → thấy Đã giao → technician accept/start/resolve → requester close;
thử câu hỏi/giả định hoặc Critical → Supervisor xem xét. Đã phân tích chưa đồng
nghĩa AUTO: nguồn lực/skill/ca/capacity/SLA vẫn được kiểm. Chưa rõ thì chọn lựa
chọn tương ứng và mô tả điều quan sát được. Mọi thao tác thử được giữ có audit.

Nếu port bận: không tắt process lạ; kiểm ownership của runtime. Nếu MODEL/CANDIDATE
DRIFT: đối chiếu manifest/cache, không sửa hash để chạy. Nếu QUEUED: xem resource
và reason; nếu REVIEW_REQUIRED: xem blocker/đầu vào/policy, không nâng score giả.
Không thấy ticket cũ thay đổi theo form mới là đúng khi ticket còn policy-v1;
không tự chuyển policy hàng loạt. Không restore backup cũ đè lên dữ liệu mới.

Xem [hồ sơ D-50](implementation/intake-promotion.md) và
[phụ lục giới hạn](report/appendix-structured-intake.md). Cutover, rollback sau
write mới và nghiệm thu cuối phải dựa trên receipt; task vẫn50/51, G6/quality OPEN.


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


## D-52 — câu hỏi về công việc và phạm vi ảnh hưởng, 03/12/2026

Form Requester trên main5173 thay “Mức ảnh hưởng / Độ khẩn cấp” bằng:

1. **Hiện bạn có tiếp tục làm công việc này được không?** Làm được bình thường /
   Có cách làm tạm / Đang bị gián đoạn hoàn toàn.
2. **Bạn biết những ai cũng gặp tình trạng này?** Chỉ biết trường hợp của tôi /
   Có người khác đã xác nhận cùng gặp lỗi / Nhiều người đã xác nhận hoặc dịch vụ
   chung bị gián đoạn / Tôi chưa rõ ai khác bị.

Khi tạo mới, người dùng phải tự chọn cả hai; không tự điền câu trả lời. Chỉ báo
điều quan sát được, không suy ra cả phòng lỗi từ hai máy gặp lỗi. Chưa rõ phạm vi
được tạm tính ảnh hưởng MEDIUM theo phê duyệt riêng của người dùng và có thông
báo ngay trên form. Đây là giá trị tạm để tiếp nhận, không khẳng định có nhiều
người bị. IT giữ quyền xác minh/correction hiện hành.

Quy đổi đầu vào giữ contract impact/urgency và ma trận/SLA server hiện hành:

| Câu trả lời | Giá trị gửi API |
| --- | --- |
| Làm được bình thường | urgency LOW |
| Có cách làm tạm | urgency MEDIUM |
| Gián đoạn hoàn toàn | urgency HIGH |
| Chỉ biết trường hợp của tôi | impact LOW; nếu công việc bị chặn hoàn toàn thì MEDIUM vì ảnh hưởng công việc đáng kể |
| Có người khác đã xác nhận | impact MEDIUM |
| Nhiều người / dịch vụ chung bị gián đoạn | impact HIGH |
| Tôi chưa rõ ai khác bị | impact MEDIUM tạm tính, có giải thích trên form |

Ticket cũ có lựa chọn “Giữ mức đã lưu”; không suy ngược câu trả lời thực tế từ
mức cũ. Bổ sung không đổi vẫn giữ impact/urgency, mode, expected_version và lý do.
Gửi lại sau lỗi giữ nguyên payload/Idempotency-Key; màn hình dùng nhãn “Giữ mức
đã gửi” để không bịa câu trả lời gốc. Chỉ impact/urgency đã quy đổi được gửi/lưu;
các lựa chọn workStatus/affectedScope/UNKNOWN chưa lưu thành trường riêng trong
DB. Không tuyên bố Supervisor thấy riêng cờ “chưa rõ” trong API hiện hành.

Kiểm mới:7 Node tests PASS (12 tổ hợp mới,9 tổ hợp giữ mức cũ, payload allowlist,
giữ Critical cell và dữ liệu cũ); build Node pin PASS. Browser fixture5180/mockAPI
53920 kiểm bắt buộc/UNKNOWN/503→retry cùng body-key/bổ sung cũ giữ LOW-HIGH;
main5173 đã thấy câu hỏi mới, không gửi business command vào main. Không tạo
ticket thật, chạy model, migration, seed hoặc dừng main. Fixture được đóng trước
seal. Lượt build đầu lỗi Node NewSpace allocation được giữ log; lượt2 tăng heap
chỉ cho tiến trình build, không đổi dependency/lock/script.

Evidence: `evidence/2026-12-03/REQUESTER-PRIORITY-QUESTIONS-20261203-01/`.
NLP candidate/runtime hashes, backend/policy/SLA/DB contract/client và5174 giữ
nguyên. Đây là thay UX nhập liệu, không phải số đo chất lượng NLP mới. P10-04
vẫn IN_PROGRESS50/51, quality/G6 OPEN.
