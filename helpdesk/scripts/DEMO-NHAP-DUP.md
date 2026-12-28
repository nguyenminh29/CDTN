# Mở và tắt bản chính 5173 bằng nhấp đúp

Sau khi hoàn tất [cài mới](../docs/clone-setup.md), trong thư mục `D:\CDTN\official project\helpdesk\scripts`, nhấp đúp file tương ứng:

| File | Chức năng |
| --- | --- |
| `MO-DEMO-5173.cmd` | Mở bản chính structured intake, API 8000, MySQL 3307 |
| `TAT-DEMO-5173.cmd` | Dừng bản chính do bộ nút này mở |

Hướng dẫn bàn giao này chỉ dùng bản chính 5173, API 8000 và MySQL 3307.
Các nút bản thử 5174 được giữ riêng trên máy phát triển, không nằm trong
repo bàn giao và không cần cho người clone. Controller dùng chung vẫn giữ
khả năng quản lý bản thử đã có; phần đó không thuộc quy trình cài mới.

Nút mở tự kiểm tra cấu hình/candidate hash, bật database có sẵn nếu cần,
API, giao diện và đúng một worker cho database đó. Chờ `DEMO READY` và
trình duyệt tự mở. Lần nạp model có thể mất 1–5 phút; không đóng cửa sổ
hoặc nhấp nút khác khi đang mở/tắt. Khi thành công, cửa sổ tự đóng.
Nhấp mở lại một phiên do bộ nút quản lý sẽ kiểm tra và mở lại trình duyệt.

Bản chính dùng database và worker đã cấu hình. Tài khoản/mật khẩu hiện hữu
giữ nguyên; máy clone mới dùng credential được sinh riêng khi cài mới.

Nút tắt yêu cầu worker kết thúc công việc đang làm trước khi dừng API và UI.
Database chỉ được tắt nếu bộ nút đã bật nó, còn đúng danh tính và không có
kết nối khác đang dùng cổng đó. Database đã chạy từ trước được giữ nguyên.
Tab trình duyệt không bị tự đóng; bạn có thể đóng tab sau khi tắt.

Nếu demo đang chạy bằng lệnh/controller cũ, bộ nút từ chối nhận quyền dừng
phiên đó. Hãy dừng bằng đúng lệnh cũ, rồi dùng bộ nút cho các lần tiếp theo.
Không dừng tất cả Node/Python/MySQL bằng Task Manager.

Lỗi sẽ giữ cửa sổ để đọc mã lỗi và đường dẫn log. Log/trạng thái mới nằm ở
`.local/demo-launcher/5173`. Worker cũ đã dừng được lưu vào
`worker-closed-*` trước lần mở mới; không xóa log lịch sử, không seed/reset,
migrate hoặc thay model/hash. Nếu worker bận quá thời gian chờ tắt, đợi
công việc hoàn tất rồi nhấp tắt lại; không cưỡng bức dừng worker.

Có thể tạo shortcut Windows tới hai file CMD của bản chính để đặt trên Desktop.
Các nút xác định đường dẫn từ vị trí file, không cần mở terminal hoặc chạy
với quyền Administrator. CMD chỉ đặt ExecutionPolicy Bypass cho tiến trình
PowerShell hiện tại, không thay thiết lập toàn máy.

Kiểm tra chỉ đọc từ PowerShell tại `helpdesk/`:

```powershell
./scripts/demo-control.ps1 -Action check -Port 5173
./scripts/demo-control.ps1 -Action status -Port 5173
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
