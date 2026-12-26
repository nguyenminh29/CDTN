> **Trạng thái mới nhất — D-51, 03/12/2026:** đã cutover structured intake vào main5173, API8000, DB3307/p4_003_intake. 12ticket gốc và trial5174 giữ nguyên; có thêm5ticket nghiệm thu. Xem mục D-51 cuối tài liệu và evidence INTAKE-MAIN-CUTOVER-20261203-01. Phần D-50 bên dưới là hồ sơ rehearsal ngày02/12, không phải trạng thái triển khai hiện tại. Task vẫn50/51, G6/quality OPEN.

# D-50 — rehearsal structured intake trên dữ liệu main

Người dùng duyệt ngày 02/12/2026, đúng mục4–8 của hồ sơ tiền kiểm
`evidence/2026-12-02/INTAKE-PROMOTION-PREFLIGHT-20261202-01/PROMOTION-PLAN.md`.
Run hiện tại: `INTAKE-PROMOTION-REHEARSAL-20261202-01`.

Phạm vi thực thi là bản sao tại `.local/intake-promotion-rehearsal-20261202-01/app`.
Main source, `.env`, schema/datadir chính và bản thử5174 giữ nguyên. Không gọi
launcher showcase cũ; không chép DB trial80 ticket hoặc seed/reset 12 ticket main.
P10-04 vẫn IN_PROGRESS, 50/51; G6, NLP/engine quality và ARCH-01 giữ trạng thái cũ.

## Thay đổi ứng viên

38 file đã trình được áp vào bản sao. Hash của policy v1 giữ đúng công thức cũ;
chỉ policy hash intake chính xác mới gắn candidate identity. Nhờ vậy, một job
được tạo trước khi kích hoạt intake vẫn có thể được worker mới xử lý.
Verifier khóa exact port50317/schema main sao chép/datadir/binary8.4.13 và
migrationp4_003_intake. Candidate `intake-promotion-rehearsal-20261202-01` khóa29
runtime hashes; draft10/v1 và evidence lịch sử không bị ghi lại.

Migration chỉ thêm hai bảng input/proof. Raw NLP vẫn chạy/lưu nguyên; nguồn mới
là STRUCTURED_INTAKE, không giả cosine hoặc manual validation. Form có hai câu
hỏi bắt buộc khi tạo/OPEN; API cũ vẫn nhận payload không có answers. Ticket main
cũ giữ policy/owner/revision/deadline và quy trình v1.

Candidate hiện pin riêng rehearsal, không phải manifest có thể chép nguyên sang
main3307. Chốt cutover cuối phải gồm pin/version/hashes đúng nơi triển khai và
kiểm lại compatibility; không tắt guard để đổi cổng.

## Môi trường và credential

UI5175, API53901, MySQL50317; tất cả loopback. Python71package/Node24.22.2/model
revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42 tái dùng artifact pin đã có,
không tải/nâng dependency. Model/dependency dùng chung chỉ đọc; cache/log/test
temp/dist thuộc runtime mới trên D:.

Không reset password. DB main thực tế dùng `tech@helpdesk.demo` tại user101,
không dùng requester2 tại ID đó như trial. Đã đăng nhập chín account hiện hữu
và kiểm năm role; một requester fixture bổ sung được tạo qua Admin API riêng
trong rehearsal để kiểm quyền Own. Credential và dump chỉ ở `.local/`.

Các thay đổi availability/capacity phục vụ test đi qua Manager API, có audit,
chỉ trên DB sao chép; không nâng skill hay sửa cấu hình nguồn thật.

## Bằng chứng và giới hạn

Xem các receipt trong thư mục evidence run: migration.json, unit.xml,
regression-02.xml, mysql.xml, smoke-live.json, ui-observation.json và các receipt
live/restore/rollback/final được tạo khi hoàn tất. Kết quả chưa có receipt PASS
không được coi là đã nghiệm thu. Các attempt lỗi được giữ nguyên.

Phân biệt test chức năng với chất lượng: dữ liệu synthetic cũ và smoke UI không
chứng minh accuracy NLP hoặc chất lượng doanh nghiệp. Không mở holdout, tune
reference/threshold/model hoặc thay số P9. Không sửa source ngoài38 file đã duyệt,
không refactor toàn repo, không Git/CodeGraph hoặc reseal archive lịch sử.

## Chạy và dừng rehearsal

Từ `D:\test\official project\helpdesk`:

```powershell
./scripts/start-main-intake.ps1 -Rehearsal
# Mở http://127.0.0.1:5175
./scripts/stop-main-intake.ps1 -Rehearsal
```

Wrapper từ chối dùng như lệnh triển khai main khi thiếu -Rehearsal. Start cần
ports rảnh; không thay listener không rõ chủ. Stop kiểm PID/creation/command
line và child của run, worker dừng hợp tác, MySQL dùng SQL SHUTDOWN sau khi đối
chiếu datadir/binary. Nếu nguồn chưa được chuẩn bị hoặc hash lệch thì dừng và
đối chiếu receipt, không chạy prepare.py lại để ghi đè.

## Rollback và cutover

Backup trước thay đổi ở `.local/backups/intake-promotion-rehearsal-20261202-01`.
Giữ checkpoint source/config/DB p4_002 đồng bộ và dữ liệu sau các write rehearsal
trước khi thử restore. Không downgrade phá dữ liệu; không chạy source v1 trên DB
có p4_003/STRUCTURED_INTAKE rồi gọi đó là rollback.

Sau cutover nếu đã có write mới, phải dừng writers và lưu toàn bộ DB/event/history
mới trước khi quyết định đối soát hoặc phục hồi. Restore checkpoint cũ đè lên DB
đang có ticket mới không phải phương án được phép. Nghiệm thu cuối và giới hạn
rollback phải dựa trên receipt thực chạy, không từ việc đã có backup.

## Kết quả rehearsal đã kiểm

- Focused25PASS; regression296PASS (đã bao gồm25focused), intake MySQL9PASS.
  Draft target main có thêm296unit/worker PASS, không phải MySQL main đã chạy.
- Node24.22.2/npm11.19.1 build PASS,1505module; giữ cảnh báo use-client/chunk lớn.
- Migration21→23bảng giữ toàn bộ12ticket;9account hiện hữu đăng nhập được,
  original account/role/password hashes giữ nguyên; một Requester fixture riêng.
- UI thật5role; form thiếu hai câu trả lời bị chặn; ticketWi-Fi từ UI được giao.
  API/model/worker/solver chạy AUTO→accept/start/resolve/close trước và sau restore.
- Queue→AUTO sau trả capacity, bổ sungrevision2, comment sau giao giữowner,
  inquiry/Critical/multi review; Supervisor VALIDATE/manual/reassign có audit,
  người thiếu điều kiện và Requester không được reassign. Job v1 cũ đã được xử lý.
- SQL độc lập13check/36FK PASS. Logical backup/restore23bảng và physical restore
  ở đúngpinpath giữ dữ liệu sau write. Source v1 nguyên340file +DBp4_002/21bảng
  khôi phục trên datadir riêng và chạy worker/model/API thật đếnCLOSED.
- Fault setup lần đầu bị WindowsPowerShell5.1 chặn parseUTF-8, receiptPASS ban đầu
  đã bị đính chính bằng fault-setup-attempt01-invalid.json. Wrapper đã sửaASCII;
  chỉ fault-setup-02.json với actual WORKER_CONFIG_INVALID mới được nghiệm thu.
  Ca lỗi, log và bản authoring chứa credential chỉ giữ private; source công khai
  đã bỏ literalcredential. Không dùng receipt sai để tính PASS.

Giới hạn còn giữ: một câuLAN đời thường ở ticket33 vẫn review; không sửa rule
để làm test xanh. Wi-Fi trên main không mặc định có hai technician đủ điều kiện;
manual/reassign khác người được kiểm bằng Ethernet và skill sẵn có. Không có
đánh giá NLP mù mới hoặc toàn bộ regressionMySQL lịch sử. Main mới yêu cầu DB
p4_003; không tuyên bố newsource chạy được trên p4_002 chưa migrate.

Bản review cutover đã chuẩn bị ở evidence run/CUTOVER-REVIEW.md, manifest38file,
diff/source và private pin/workerconfig riêng. Main worker hiện chỉ analysis;
đề nghị cutover sẽ bật dispatch+commit, giữ sla_enabled=false và resource main
hiện hành. Không đưa fixtureUTC24h hoặc DB rehearsal vào main. Chưa thực hiện
cutover5173; đọc final-verification/seal để biết integrity của lượt bàn giao.


## D-51 — cutover main5173 thực hiện ngày 03/12/2026

Người dùng đã duyệt CUTOVER-REVIEW.md mục1–8. Main5173 nay dùng candidate
`intake-main-20261202-01`, API8000, MySQL3307/schema helpdesk_p5_test_fa56dd5b850c,
migration p4_003_intake và policy-intake-v1. Đúng38file reviewed được áp nguyên
bytes; private pin/worker đúng hash target. Worker analysis/dispatch/atomic commit
bật, SLA scan vẫn tắt. Source/DB5174 không đổi và không đưa fixture24h vào main.

Backup mới trước cutover: `.local/backups/intake-main-cutover-20261203-01/main-cold`
kèm main-source/private-config. Backup sau write: cùng thư mục, `main-after-cold`
và postwrite-private. Không restore checkpoint cũ đè dữ liệu mới; khi rollback
phải chốt writers và giữ toàn bộ ticket/event/history mới trước đối soát.

Kiểm mới:327unit/worker PASS; Node24.22.2/npm11.19.1 build1505module PASS;
9account/5role API và UI5role PASS; form hai câu hỏi luôn hiện/bắt buộc. Ticket13
Wi-Fi create→worker/model→AUTO→accept/start/resolve/close PASS. Ticket14–16 hỏi/
giả định, Critical, nhiều vấn đề về review, không AUTO. Ticket17 Supervisor VALIDATE
→manual→reassign sang người đủ điều kiện→lifecycle CLOSED; Requester reassign403.
Nguồn lực không đổi. SQL độc lập13check/36FK PASS; không còn job pending/failed
hoặc orphan analysis tại checkpoint. 12ticket gốc cùng history, tài khoản/role/
password/resource giữ nguyên; DB cuối17ticket gồm5ticket nghiệm thu có audit.

Evidence mới `evidence/2026-12-03/INTAKE-MAIN-CUTOVER-20261203-01/` có migration,
smoke, manual/review, SQL, integrity, cold-backup receipts và seal. Các lỗi harness
được giữ trong attempts.json, không tính lượt lỗi là PASS. Đã đóng owned writers
trước seal; việc mở lại để phục vụ người dùng ghi receipt private sau checkpoint.

Không chạy lại full regression MySQL lịch sử hoặc đánh giá NLP mù. Giữ giới hạn
LAN đã công bố; thông tin rõ vẫn QUEUED nếu ngoài ca/thiếu skill/capacity. Ticket
cũ giữ policy cũ, không bulk reanalyze/chuyển policy. P10-04 IN_PROGRESS50/51,
G6/NLP-QUAL-01/ENGINE-QUAL-01 OPEN; không sửa archive, Git hoặc CodeGraph.
