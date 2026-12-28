# CDTN — IT Helpdesk

Ứng dụng quản lý yêu cầu hỗ trợ IT, phân tích nội dung yêu cầu và hỗ trợ phân công kỹ thuật viên. Backend dùng FastAPI/SQLAlchemy/MySQL; frontend dùng React/TypeScript/Vite; worker xử lý phân tích và phân công.

## Clone và chạy

Bản cấu hình hiện tại dành cho **Windows x64**, đặt repository tại **`D:\CDTN\official project`**. Đây là đường dẫn duy nhất dùng cho clone và chạy bản hiện hành; không cần tạo hoặc dùng junction/đường dẫn tương thích của máy phát triển. Candidate đã khóa đường dẫn, schema và phiên bản runtime; chưa hỗ trợ đổi thư mục tùy ý. Đường dẫn khác trong hồ sơ theo mốc lịch sử chỉ phục vụ đối chiếu.

```powershell
git clone https://github.com/nguyenminh29/CDTN.git 'D:\CDTN\official project'
Set-Location 'D:\CDTN\official project\helpdesk'
```

Làm tiếp theo [hướng dẫn cài mới](helpdesk/docs/clone-setup.md): kiểm tra môi trường → cài dependency theo lock → tải model theo hash → sinh cấu hình riêng và khởi tạo DB mới → mở ứng dụng.

Để thầy/người xem có sẵn **10 ticket giả lập** trên bản 5173, chọn `-WithDemoTickets` ở bước cấu hình mới. Gói [demo-5173-v1](helpdesk/datasets/demo-5173-v1/README.md) tạo ticket qua service nghiệp vụ hiện hữu, không lấy dữ liệu từ DB đang dùng. Mật khẩu vẫn được sinh riêng trên máy cài.

Runtime được khóa: Python **3.12.14 x64**, Node **24.22.2**, npm **11.19.1**, MySQL **8.4.13**. Runtime, thư viện và model binary không nằm trong Git; cần tải riêng hoặc chuẩn bị bộ cài offline đúng hash.

[Hướng dẫn cài mới](helpdesk/docs/clone-setup.md#12-cài-python-31214-x64-có-checksum) đã pin nguồn Python portable của Astral, release `20260901`, kèm SHA-256 và lệnh kiểm tra trước khi giải nén. Nếu PowerShell chặn `.ps1`, xem [cách xử lý trong phiên hiện tại](helpdesk/docs/clone-setup.md#11-nếu-powershell-chặn-script); không cần đổi policy toàn máy.

Windows cần [Microsoft Visual C++ Redistributable x64](helpdesk/docs/clone-setup.md#13-cài-microsoft-visual-c-redistributable-x64) để chạy MySQL. Hướng dẫn có nguồn tải chính thức của Microsoft, cách kiểm tra chữ ký và cài đặt; hoàn tất trước khi khởi tạo DB demo.

**Máy đã có dữ liệu/cấu hình:** không chạy lại bước khởi tạo. Script mới từ chối ghi đè instance hiện hữu. Dùng [runbook vận hành](helpdesk/docs/runbook.md) và launcher đang có.

## Cấu hình và dữ liệu riêng

- Cấu hình công khai không chứa mật khẩu nằm trong `helpdesk/configs/`.
- Cài mới sinh mật khẩu DB, mật khẩu tài khoản demo và JWT ngẫu nhiên trong `helpdesk/.local/`; không có mật khẩu mặc định công khai.
- `.local/`, `.env`, runtime, dependency và model cache được Git bỏ qua. Không đưa credential, log chứa token hoặc bản sao DB lên GitHub.
- DB mới có tài khoản/taxonomy/tài nguyên mẫu và policy; lựa chọn `-WithDemoTickets` bổ sung 10 ticket giả lập. Không sao chép ticket, credential hoặc dữ liệu riêng từ máy phát triển.

## Tài liệu và source

| Đường dẫn | Nội dung |
| --- | --- |
| [Hướng dẫn cài mới](helpdesk/docs/clone-setup.md) | Cấu hình từ một bản clone sạch |
| [Runbook](helpdesk/docs/runbook.md) | Vận hành và kiểm chứng theo từng phạm vi |
| [Research](research/START_HERE.md) | Đặc tả và tài liệu thiết kế |
| [Kế hoạch triển khai](research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) | Trạng thái task, dependency và quyết định đã duyệt |
| [Backend](helpdesk/backend/) / [Frontend](helpdesk/frontend/) | Source ứng dụng |
| [Scripts](helpdesk/scripts/) | Launcher, cài đặt và kiểm tra |

Repository đang trong quá trình hoàn thiện/nghiệm thu theo kế hoạch nghiên cứu. Khởi động thành công không thay thế các gate nghiệm thu. Evidence và migration lịch sử được bảo toàn; hướng dẫn cài mới không yêu cầu chạy lại các script ghi evidence cũ.
