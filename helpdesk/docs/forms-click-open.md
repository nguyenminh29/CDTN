# Hiển thị biểu mẫu theo thao tác

Các màn hình đã rà: đăng nhập; Requester (danh sách/tạo/bổ sung/trao đổi/
xử lý lại); Technician (nhận/bắt đầu/remaining/resolve/unable/tra cứu/gợi ý);
Supervisor (review/manual/reassign/resume/escalate); quản lý tài khoản,
danh mục, nguồn lực, policy, workload, báo cáo.

- Tài khoản/danh mục: ban đầu chỉ có danh sách. Bấm Tạo hoặc Sửa mới mở
  editor. Có Đóng biểu mẫu; chuyển trang/danh mục đóng editor.
- Policy: bấm Xem policy hoặc Tạo policy mới mới hiện JSON và thao tác.
- Nguồn lực đã có điều kiện chọn kỹ thuật viên; bổ sung Đóng cấu hình.
- Requester: Viết trao đổi và Yêu cầu xử lý lại chỉ mở form sau khi bấm.
  Tạo ticket/bổ sung vốn qua nút/tab riêng, giữ cơ chế đó.
- Technician: remaining/giải pháp/báo không thể xử lý có nút mở riêng.
- Supervisor: các form review/manual/reassign/resume/escalate có nút mở.
- Đăng nhập là màn hình nhập liệu chính; danh sách, báo cáo và dữ liệu
  tham khảo giữ nguyên. Các nút thao tác tức thời không tạo thêm form.

ActionPanel mặc định thu gọn, hỗ trợ aria-expanded/aria-controls, vùng
ẩn không hiển thị và không tham gia điều hướng bàn phím. Giữ mounted
để thu gọn không mất nội dung, state version hay yêu cầu chưa xác nhận.
Form của đúng pending command được giữ mở để xử lý lỗi/retry; không
mở đồng thời các form Supervisor khác. Không tự submit khi mở/đóng.
Không thay API/DB/quyền/hashes. Chưa kiểm tra tương tác bằng công cụ UI
vì helper hiện lỗi đường dẫn267; đã rà luồng source và build TypeScript.
