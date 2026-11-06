# Kiểm tra trình duyệt P0-03

**Evidence:** SCAFFOLD-20261105-v1 — 05/11/2026 (Asia/Barnaul). Trình duyệt in-app, URL `http://127.0.0.1:5173/`, API Uvicorn thật tại cổng 8000, DB MySQL thật cổng 3307. Không mock response hoặc sửa state UI trong trình duyệt.

| Thao tác | Kết quả quan sát | Kết luận |
| --- | --- | --- |
| Mở UI khi API/DB đang chạy | Tiêu đề IT Helpdesk / Không gian làm việc; “Kết nối thành công”; vùng “Chưa có nội dung” | PASS — UI React/Ant Design tải và gọi health thật qua Vite proxy |
| Dừng đúng API vừa tạo trong task, giữ UI/DB; reload | “Chưa kết nối được hệ thống”, “Vui lòng thử lại sau.”, nút “Thử lại” | PASS — không hiển thị thành công cũ/fake. [Ảnh](ui-unavailable.jpg) |
| Khởi động lại cùng API; bấm “Thử lại” | “Đang kiểm tra kết nối…” sau đó “Kết nối thành công”; empty workspace còn nguyên | PASS — phục hồi qua request thật, không cần reload để reset state |

Ảnh cuối được xem trực tiếp qua công cụ screenshot; ảnh lưu local là trạng thái lỗi ở trên. Response HTTP/DB được lưu riêng trong [integration-results.json](integration-results.json). Không dùng kiểm tra này để nghiệm thu chức năng ticket, auth, worker hay toàn bộ pipeline. Chưa nghiệm thu responsive nhiều viewport.
