# Kiểm tra luồng demo trước bảo vệ — 17/12/2026

## Kết quả

Đã chạy API thật trên main5173/API8000/MySQL3307, đăng nhập tài khoản
hiện hữu, model/worker/solver thật. Hai ticket mới29 và30 đều AUTO giao
cho technician5 và đã CLOSED; không còn owner assignment/reopen review mở.
Trạng thái nghiệp vụ các ticket có trước lần kiểm tra không đổi.
Không seed/reset/migrate hoặc nâng dependency. Main đang chạy từ trước nên
giữ chạy sau kiểm tra. Chưa kiểm tra thao tác trực quan: helperUI lỗi267.

Đã kiểm: tạo và gửi lại cùng idempotency key không nhân đôi; tài khoản
ngoài scope bị từ chối; accept/start riêng; version cũ bị409; progress;
hỏi thêm→Requester trả lời→confirm-information; ghi solution và giải phóng
remaining; gửi lại resolve không nhân đôi; close kết thúc assignment;
reopen RESOLVED tạo pending/chặn close; Supervisor validate→resume với
remaining dương; lưu attempt cũ/solution và giữ deadline; resolve lần2→close;
reopen/validate CLOSED đều bị từ chối. 370 unit/worker-runtime tests PASS,
bao gồm13test mới bảo vệ phạm vi validation cho pending reopen.

## Lỗi đã sửa

Ticket AUTO khi RESOLVED yêu cầu reopen bị kẹt: resume yêu cầu
MANUAL_VALIDATED nhưng service và UI không cho validate RESOLVED.
Bản sửa chỉ cho VALIDATE dữ liệu hiện có khi RESOLVED+pending reopen+owner,
không cho CORRECT/changes/đóng review qua bước này, không cho CLOSED.
Không thay skill/solver/NLP/policy. Cập nhật đúng runtime hash review service
và guard module transitions mới; giá trị cũ/mới và backup giữ tại run folder.

## Kịch bản trình diễn hiện tại

1. Tại D:\CDTN\official project\helpdesk mở scripts/MO-DEMO-5173.cmd,
   chờ DEMO READY; vào http://127.0.0.1:5173.
2. Requester tạo ticket đủ thông tin. Ca đã kiểm: Wi-Fi, máy không tìm thấy
   tên Wi-Fi văn phòng; impact LOW, urgency MEDIUM. Không gọi mọi nội dung
   đều AUTO: ca thiếu thông tin/không chắc hoặc thiếu nguồn lực phải qua review.
3. Chờ tự phân công; dùng đúng Technician trong assignment, Nhận việc rồi
   Bắt đầu. Có thể cập nhật phần việc còn lại hoặc hỏi thêm/nhận câu trả lời.
4. Technician ghi giải pháp→RESOLVED (chưa CLOSED). Requester có hai nhánh:
   xác nhận đóng, hoặc yêu cầu xử lý lại kèm lý do.
5. Với pending reopen: Supervisor mở Xem xét và xác thực dữ liệu→VALIDATE
   thông tin hiện có; sau đó mở Tiếp tục xử lý lại→xác nhận remaining dương
   và lý do. Hệ thống kiểm owner/skill/capacity/slots/ca lại; nếu không đủ thì
   giữ pending để xử lý đúng nguồn lực, không ép qua.
6. Technician xử lý lần2, resolve; Requester xác nhận đóng. Ticket CLOSED
   không được reopen theo thiết kế v1; tạo yêu cầu mới khi phát sinh lỗi sau đóng.

## Việc cần chuẩn bị

Mật khẩu demo đã lưu đăng nhập được8/9 tài khoản mẫu; requester2 không khớp.
Không tự reset. Khi bảo vệ dùng requester + đúng tech được giao + supervisor;
manager/admin cũng đăng nhập được. Nếu cần dùng requester2 phải xác nhận lại
mật khẩu thực trước buổi trình diễn. Không đưa mật khẩu/token vào tài liệu.
Các bản hướng dẫn showcase cũ/API8002/worker tĩnh là lịch sử, không dùng cho
main5173 hiện tại.

Evidence: .local/defense-flow-20261217-092855/result.json; lần lỗi giữ ở
result-attempt1.json/result-attempt2.json; runtime hashes ở
reopen-fix-runtime-hashes.json; kiểm tài khoản ở demo-account-check.json.
Giới hạn: hai ca Wi-Fi synthetic, không nghiệm thu mọi loại sự cố, tải đồng
thời, lỗi phần cứng thật hoặc chất lượng NLP trên dữ liệu vận hành.
