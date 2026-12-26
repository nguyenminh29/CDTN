# Mở và tắt demo bằng nhấp đúp

Trong thư mục `D:\CDTN\official project\helpdesk\scripts`, nhấp đúp file tương ứng:

| File | Chức năng |
| --- | --- |
| `MO-DEMO-5173.cmd` | Mở bản chính structured intake, API 8000, MySQL 3307 |
| `TAT-DEMO-5173.cmd` | Dừng bản chính do bộ nút này mở |
| `MO-DEMO-5174.cmd` | Mở bản thử intake độc lập, API 53898, MySQL 50273 |
| `TAT-DEMO-5174.cmd` | Dừng bản thử do bộ nút này mở |

Đây là cấu hình sau cutover D-51 ngày 03/12/2026. Bản 5174 ở đây là bản
trial đã có tại `.local/intent-integration-20261129-01/app`, không phải
launcher showcase lịch sử `start-demo.ps1` dùng API 8002.

Nút mở tự kiểm tra cấu hình/candidate hash, bật database có sẵn nếu cần,
API, giao diện và đúng một worker cho database đó. Chờ `DEMO READY` và
trình duyệt tự mở. Lần nạp model có thể mất 1–5 phút; không đóng cửa sổ
hoặc nhấp nút khác khi đang mở/tắt. Khi thành công, cửa sổ tự đóng.
Nhấp mở lại một phiên do bộ nút quản lý sẽ kiểm tra và mở lại trình duyệt.

Hai bản dùng dữ liệu độc lập, mỗi bản có worker riêng. Để tiết kiệm RAM,
nên mở một bản mỗi lần. Tài khoản/mật khẩu hiện hữu giữ nguyên.

Nút tắt yêu cầu worker kết thúc công việc đang làm trước khi dừng API và UI.
Database chỉ được tắt nếu bộ nút đã bật nó, còn đúng danh tính và không có
kết nối khác đang dùng cổng đó. Database đã chạy từ trước được giữ nguyên.
Tab trình duyệt không bị tự đóng; bạn có thể đóng tab sau khi tắt.

Nếu demo đang chạy bằng lệnh/controller cũ, bộ nút từ chối nhận quyền dừng
phiên đó. Hãy dừng bằng đúng lệnh cũ, rồi dùng bộ nút cho các lần tiếp theo.
Không dừng tất cả Node/Python/MySQL bằng Task Manager.

Lỗi sẽ giữ cửa sổ để đọc mã lỗi và đường dẫn log. Log/trạng thái mới nằm ở
`.local/demo-launcher/5173` hoặc `5174`. Worker cũ đã dừng được lưu vào
`worker-closed-*` trước lần mở mới; không xóa log lịch sử, không seed/reset,
migrate hoặc thay model/hash. Nếu worker bận quá thời gian chờ tắt, đợi
công việc hoàn tất rồi nhấp tắt lại; không cưỡng bức dừng worker.

Có thể tạo shortcut Windows tới bốn file CMD để đặt trên Desktop.
Các nút xác định đường dẫn từ vị trí file, không cần mở terminal hoặc chạy
với quyền Administrator. CMD chỉ đặt ExecutionPolicy Bypass cho tiến trình
PowerShell hiện tại, không thay thiết lập toàn máy.

Kiểm tra chỉ đọc từ PowerShell tại `helpdesk/`:

```powershell
./scripts/demo-control.ps1 -Action check -Port 5173
./scripts/demo-control.ps1 -Action check -Port 5174
./scripts/demo-control.ps1 -Action status -Port 5173
./scripts/demo-control.ps1 -Action status -Port 5174
```

### Phục hồi PID cũ sau khi tắt đột ngột

Khi mở demo, launcher kiểm tra worker và cổng đang dùng trước khi xử lý
`worker.pid`. Nếu file chứa PID hợp lệ và tiến trình đó không còn tồn tại,
launcher tự đổi tên thành `worker.pid.stale-<timestamp>` rồi tiếp tục mở.
File này được giữ cùng thư mục worker đã lưu trong log lịch sử.

Nếu PID vẫn tồn tại (kể cả PID được Windows cấp lại cho ứng dụng khác),
file không hợp lệ hoặc không kiểm tra được tiến trình, launcher giữ nguyên
và báo lỗi. Không tự xóa PID hoặc dừng ứng dụng khác. Phiên mở dở vẫn cần
bấm nút tắt đúng bản trước khi mở lại.
