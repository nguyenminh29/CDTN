# Phụ lục D-50: tiếp nhận có cấu trúc, không thay kết quả NLP v1

Ngày02/12/2026, người dùng duyệt rehearsal trên bản sao DB chính trước cutover.
Phần mở rộng nhận thiết bị/dịch vụ và hiện tượng, kiểm ngữ cảnh rồi map task/skill
theo policy immutable. Nếu đủ bằng chứng, source STRUCTURED_INTAKE có proof gắn
revision được kiểm lại trước commit. OR-Tools vẫn chọn technician theo hard
constraints, capacity/slots và SLA gate; đạt tiếp nhận không đồng nghĩa đã AUTO.

NLP v1 vẫn suy luận model thật/lưu raw cosine, ranking và metadata. Nguồn mới
không được gọi là xác suất hoặc manual validation. Model/reference/threshold và
số đo P9/v1 không thay. Các mẫu inquiry/giả định/đã hết lỗi/mâu thuẫn/đa vấn đề,
Critical/P1 và ngoại lệ vẫn có đường review riêng.

Test chức năng, smoke hoặc rule trên synthetic không thay đánh giá chất lượng
mù độc lập. Không cộng số PASS vào denominator accuracy hoặc kết luận đã khắc
phục NLP-QUAL-01/ENGINE-QUAL-01. Giữ nguyên kết quả thấp/tốt/kém và giới hạn P9,
v2/A/B/v4 cùng archive lịch sử. Bản sản phẩm5173 chưa được thay trong rehearsal.

Hồ sơ thực thi, command và evidence: `../implementation/intake-promotion.md`.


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
