# Dữ liệu trình diễn 5173 v1

10 tình huống viết mới, hoàn toàn giả lập: sáu sự cố, hai mô tả thiếu thông tin, một câu hỏi và một ca ảnh hưởng/khẩn cấp HIGH. Không lấy ticket, nội dung trao đổi, credential hoặc bản dump từ DB đang dùng. Các tên DEMO-* là nhãn thiết bị giả.

Đây là dữ liệu trình diễn do một người soạn, không phải gold label, holdout, benchmark hoặc bằng chứng chất lượng NLP/engine. `purpose` chỉ mô tả ý định soạn tình huống, không được dùng để đặt kết quả phân tích/phân công.

`manifest.json` khóa byte SHA-256 của `tickets.json`. Bộ cài chỉ nạp qua `-Action configure -InitializeNewInstance -WithDemoTickets` vào instance mới do chính bộ cài sở hữu. Không chạy script nạp trực tiếp vào DB hiện hữu.

Ticket được tạo cho tài khoản demo `requester@helpdesk.demo` qua cùng transaction/service mà API dùng; có event, notification và job phân tích thật. Ban đầu ticket OPEN/PENDING_ANALYSIS. Khi mở bản 5173, worker xử lý theo policy, lịch làm việc và capacity hiện tại; không bảo đảm mọi ca được auto-assign. Không ép trạng thái hoặc sửa policy để làm đẹp demo.

Không có mật khẩu công khai trong gói này. Mật khẩu/JWT vẫn được sinh riêng trong `.local/`. Lần nạp đã bắt đầu, đã hoàn tất hoặc gặp dữ liệu có sẵn đều không được chạy đè; nếu lỗi, giữ DB và log riêng để chẩn đoán, không reset/xóa ticket.
