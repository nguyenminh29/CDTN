# P10-03 — Archive source và bàn giao offline

**Run:** P10-03-20261120-01. **Phê duyệt:** D-42,21/11/2026. **Trạng thái:** DONE —50/51 sau kiểm bản giải nén/cài/demo/restore và archive cuối;G6 riêng. [File10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) là nguồn trạng thái duy nhất.

## 1. Dependency, căn cứ và phạm vi

P10-01/P10-02 DONE theo D-39/D-40/D-41, [hồ sơ cài](p10-install.md)§8–9 và seal nghiệm thu resume-03. P10-03 được duyệt archive thay commit/tag; tạo staging/archive/manifest tại outputs/P10-03-20261120-01, hồ sơ này, bổ sung demo/runbook và đúng dòng điều hành/task/log/decision file10. Evidence mới ngày21/11/P10-03; backup/runtime P10-03 riêng trên D. Không thêm refactor D-01/ARCH-01, không sửa source/config/lock/migration/candidate/frozen gốc, không P10-04/G6/Git/CodeGraph.

Đã đọc AGENTS workspace/mirror, skill tiền kiểm/kiểm chứng, research00/01 invariants/02 persistence/05 bàn giao/09 và file10, báo cáo kiến trúc§7–9, source/fixtures/runner/manifest đúng version. Hiện trạng còn compatibility modules/nlp/assignment theo ARCH-01 IN_PROGRESS; không nhận chuyển đổi đã hoàn tất từ việc đóng gói.

## 2. Integrity và drift sau seal

[Baseline](../../evidence/2026-11-21/P10-03/baseline.json):214artifact nghiệm thu/4docs/261source cài/244frozen/13candidate/11model khớp;5682protected chỉ lệch4showcase. Source inventory đủ kể cả untracked đã nghiệm thu, không đổi chưa giải thích. Main251→252file,25file đổi/thêm binlog.000029;4showcase api.stderr.log/api.stdout.log/frontend.stdout.log/session.json đổi sau seal. Có old/current SHA256 và backup bytes; không gán nguyên nhân ngoài quan sát, không restore đè hoặc sửa manifest P10-02.

Snapshot hiện tại:PID showcase1468/15184 không hiện diện;3307/8000/5173/9225 rảnh. MySQL ngoài run6136/7328 được giữ, không dừng hoặc suy ownership khi ExecutablePath không nhìn thấy. Cold backup mới dùng exclusive READ/no-sharing handles trước copy, bảo toàn toàn bytes hiện tại; bản backup private không vào archive. DB chính gốc không start, migrate/seed/reset/restore, chỉ hash/cold read.

## 3. Thành phần và tính di động

Source hiện hành/backend/frontend/tests/scripts/configs/datasets/migrations, research baseline, báo cáo Markdown5chương/references/10Mermaid+10SVG, evidence/public experiment đã nghiệm thu. Demo10/prepare-demo-resume-03.py/test_demo-resume-03.py nguyên bytes parent seal. Wrapper riêng trong package/ nhận thư mục giải nén, offline-root/runtime-root/run-id mới; không dùng runtime P10-02 cố định.

Offline archive riêng:71wheel đã duyệt/hash,91npm tarball từ cache đã xác minh theo lock,11model pin,2archive tool Node/MySQL. Cache không được đóng gói; wrapper tạo cache mới trong runtime. Manifest SHA256 bao phủ mọi file, archive hash bên ngoài pin manifest. Model revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42/Apache-2.0; notices/license catalog và texts nguyên bản đi kèm. CPython3.12.14 là prerequisite riêng đã kiểm, không phân phối thêm binary hoặc tải mới. Source/dataset không được tự gán license công khai mới.

Loại credential/raw DBdump/.local/venv/node_modules/cache/CodeGraph DB/profile/log runtime cá nhân. Evidence lịch sử công khai được giữ vì provenance; quét known private values và credential patterns trước archive. Credential demo/root/JWT sinh mới ở runtime private, không nằm trong lệnh/log/source; tài khoản theo năm role có hướng dẫn trong package/HUONG_DAN.md. Literal owner created_for=P10-02 là compatibility contract của demo03 nguyên bản; actual_task/run_id thực và process identity mới được ghi riêng.

## 4. Nghiệm thu phải thực hiện

Giải nén archive sang đường D khác, xác minh inventory/bytes/hash/link/secret và mọi thành phần. Chạy chính wrapper từ bản giải nén:venv mới/offline71versions/pip check/Node pin/npmci/build/model11; MySQL datadir mới/two exact schemas, migration/metadata/seed-reseed/demo10/10test0skip mỗi lượt/normal AUTO/live UI5role và oracle SQL độc lập. Logic dump private→schema restore mới, row-DDL-FK-index-generated-unique-dedupe-audit bằng nhau;setup fault cleanup/owned process shutdown/unknown MySQL giữ/main gốc hashes trước-sau giữ. Đóng writers trước seal mới, giữ mọi lỗi/attempt và không reseal lịch sử.

Kết quả thực chạy và archive hashes sẽ bổ sung sau; phần này chưa phải nghiệm thu. Bộ lệnh portable nằm trong README/package/HUONG_DAN.md của archive; không chạy harness lịch sử theo đường cố định để ghi đè evidence.

## 5. Giới hạn và bước kế tiếp

NLP-QUAL-01/ENGINE-QUAL-01 OPEN; INV-02/ARCH-01 và thiếu ablation RQ-04 giữ. Demo synthetic/manual information validation không nhận chất lượng NLP vận hành. G6/P10-04 cần scope riêng; chưa slide/diễn tập cuối/commit/push/CodeGraph. Khôi phục tài liệu chỉ từ backup bytes mới sau kiểm current diff; runtime lỗi giữ riêng, thử lại bằng runtime/run-id mới, không reset DB hay Git.


## 6. Nghiệm thu từ bản giải nén và bản bàn giao cuối

[Verification](../../evidence/2026-11-21/P10-03/acceptance-verification.json), [runtime summary](../../evidence/2026-11-21/P10-03/runtime-result-summary.json), [writers](../../evidence/2026-11-21/P10-03/writers-final.json), [error ledger](../../evidence/2026-11-21/P10-03/errors-final.json). Seal bàn giao mới nằm ngoài archive tại `helpdesk/evidence/2026-11-21/P10-03/manifest.json`, pin archive hashes, mọi evidence và tài liệu cuối;không sửa seal P10-02.

| Kiểm thực chạy | Kết quả |
| --- | --- |
|Archive giải nén D khác/CRC/inventory/SHA256/components/secret|PASS;candidate06 đủ1542local links,0missing component;source cuối được giải nén và kiểm lại trước promote metadata/DONE|
|Cài sạch từ wrapper trong bản giải nén|PASS runtime03 mới;venv bootstrap mới/offline71versions/publishedpip/pipcheck,91npm tarball→cache mới/npmci/Node24.22.2/npm11.19.1/build/model11|
|MySQL mới/guard/provision|PASS;datadir mới,private bootstrap loopback,INI/bootstrap/datadir initial hashes và path không reparse;hai exact schema theo run-id mới,p4_002/metadata/seed-reseed|
|Demo03 và quyền/reentry/audit|10PASS/0SKIP sạch +10PASS/0SKIP restore;đủ4caMySQL mỗi lượt,giữcomment người chấm vàpartial setup fail closed;JSON/script/test nguyên parenthash|
|NormalAUTO/worker/model/CP-SAT|PASS ở sạch vàrestore,NLP1analysis mỗi ticket,AUTO/COMMITTED→CLOSED,khôngmanual information validation;model warm1/failure0|
|UI thật|5role mỗi lượt/16PNG/DOM vàAPI trace,0JSexception hoặc4xx/5xx tronglượt browser;visual review ghi đúng số ảnh đã xem|
|Logic backup/restore vàSQL độc lập|21bảng/32FK,row-count/canonicalSHA/DDL/index/generated/unique owner/dedupe/audit bằng nhau trước smoke restore;oracle PyMySQL không import app/solver/demo helper|
|Setup lỗi vàcleanup|4fault created/migrated/seeded/API-started đều sạch;2schema drop/owned writers0/ports3307-8000-5173-9225rảnh/unknown MySQL giữ|
|Integrity sau runtime|Original source261/frozen244/candidate13/model11/parent214 khớp;datadir gốc252file và4showcase giữ đúng bytes đầu P10-03;backup riêngkhôngrestoređè|

Lượt runtime01 lỗi bootstrap root@localhost/skip-name-resolve(1130),chưa tạo app schema;giữdatadir/log/full traceback và fallback cleanup owned tree. Runtime03 là cài mới từ đầu với credential mới,không reset hoặc ghi đè lượt01. Lỗi directory license trong wheel,scan lịch sử và7link đến4filethamchiếu đã giữ receipt;không sửa source hoặc nới guard để nhận PASS. Cảnh báofrontend/esbuild/Starlette giữ,không nâng dependency.

Một rawlog lỗi lịch sử P7-03 có bearer bị loại khỏi archive;gốc cònnguyên trongworkspace và hash đốichiếu,bản XML mới chetoken giữ đầyđủ error text trong package/. Hai hằngtest côngkhai vàhai ví dụdoctest thưviện được phânloại bằngexact hashes trong credential-review.json. Không gọi chúng là credential demo mới. Link lịch sử/template/snapshot đã hỏng trong bản gốc được liệt kê riêng,không sửa research/nhật ký ngoài scope;local links mới và thành phần còn thiếu phải0trước bàn giao.

Archive source cuối bổ sung kết quả/metadata hướngdẫn vàevidence;261source/11model vàmọi executable wrapper được so cùngSHA với bản đã chạy từ archive. Đây là kiểm đónggói P10-03,không là diễn tậpP10-04 hoặc nghiệmthuG6/chấtlượngvậnhành. Giữ NLP-QUAL-01/ENGINE-QUAL-01 OPEN,INV-02/ARCH-01/RQ-04 vàtoàn bộhạnchế P9.
