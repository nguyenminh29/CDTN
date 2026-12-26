# Tài liệu chuyên đề tốt nghiệp

Thư mục tập trung các tài liệu thiết kế và kế hoạch triển khai của dự án. Bộ lab học riêng không thuộc phần bàn giao. Giữ nguyên tên và số thứ tự các tài liệu còn lại để duy trì các liên kết hiện có; không đánh số lại sau khi loại mục học riêng.

**Lưu trữ hiện hành — cập nhật 23/12/2026:** Chỉ dùng thư mục vật lý `D:\CDTN\official project`; ứng dụng ở `D:\CDTN\official project\helpdesk`. Người clone không cần tạo hoặc dùng junction/đường dẫn tương thích; cài mới theo [hướng dẫn clone](../helpdesk/docs/clone-setup.md). Code, output, model, runtime và cache/file tạm đặt trên D theo [START_HERE](START_HERE.md). Mirror và đường dẫn cũ trong evidence/nhật ký được giữ để đối chiếu lịch sử. Thông tin venv/Python gốc trên C trong START_HERE chỉ mô tả môi trường đã có trên máy phát triển; không phải yêu cầu cho máy clone và không tạo bản làm việc mới trên C.

**Mở chat triển khai mới:** Đọc [START_HERE — Bàn giao ngữ cảnh và phạm vi đã chốt](START_HERE.md), rồi giao task/chặng cụ thể. Chat mới đọc tài liệu và trạng thái code hiện tại; không cần chép lại toàn bộ lịch sử chat cũ.

**Bắt đầu triển khai tại đây:** [10 — Kế hoạch triển khai, workflow và theo dõi tiến độ](10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). File này là sổ công việc chính: bảng điều hành, 51 đầu việc lõi, phụ thuộc, điều kiện hoàn thành, workflow, mốc nghiệm thu và nhật ký bằng chứng.

## Danh mục

- [00 — Mục lục và đối chiếu BM02](00_Muc_luc_va_Doi_chieu_BM02.md)
- [01 — Nghiệp vụ, Use Case, UI/UX](01_Nghiep_vu_Use_Case_UI_UX.md)
- [02 — Kiến trúc, dữ liệu, API](02_Kien_truc_Du_lieu_API.md)
- [03 — NLP Service](03_NLP_Service.md)
- [04 — Assignment Engine, OR-Tools](04_Assignment_Engine_OR_Tools.md)
- [05 — Kiểm thử, thực nghiệm, tiến độ](05_Kiem_thu_Thuc_nghiem_Tien_do.md)
- `07` — Phân tích khả thi chờ duyệt; không dùng làm căn cứ cho lần bổ sung BA/kỹ thuật ngày 17/10/2026.
- [09 — Thiết kế kỹ thuật chi tiết PoC](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md)
- [10 — Kế hoạch triển khai, workflow và theo dõi tiến độ](10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md)

## Baseline triển khai ngày 28/10/2026

Người thực hiện đã chốt bộ tài liệu nghiệp vụ/kỹ thuật 00–05 và 09 theo phạm vi đã trao đổi. Dùng file 10 để chọn việc, ghi tiến độ và kiểm tra mốc; giữ file đặc tả làm căn cứ hành vi. Các đề xuất riêng trong 07/lab 10 tiếp tục ở ngoài mô hình chính nếu chưa có quyết định thay đổi rõ ràng. Tham số chưa đo vẫn phải validation; xác nhận thiết kế không đồng nghĩa ứng dụng đã cài đặt hoặc đạt nghiệm thu.

## Bổ sung BA và kỹ thuật ngày 17/10/2026

File 01 có mục 2A về vấn đề kinh doanh, hiện trạng giả định, mục tiêu và bảng nhận xét BA; mục 5.4–5.5 làm rõ blocker/retry/reopen. File 02 và 05 đồng bộ contract và ca nghiệm thu. File 09 cụ thể hóa stack và cách triển khai một ứng dụng + một worker + MySQL, không yêu cầu Clean Architecture hoặc hệ phân tán. Các bổ sung là đề xuất thiết kế, chưa phải phần mềm đã chạy hay policy doanh nghiệp đã duyệt.

File 06 và hai DOCX gốc được bộ tài liệu cũ dẫn lại chưa có trong bản thư mục được kiểm tra; chưa thể xác minh độc lập BM02 gốc. Không diễn giải thông tin vận hành giả định thành kết quả khảo sát.

## Quản lý lâu dài

- Chỉnh sửa tài liệu trong thư mục này để tránh nhiều bản làm việc khác nhau.
- Giữ tên file ổn định; khi thêm tài liệu, tiếp tục đánh số và cập nhật danh mục này.
- Nên lưu thư mục cùng mã nguồn bằng Git và ghi rõ nội dung mỗi lần cập nhật.
- Sao lưu định kỳ toàn bộ dự án sang nơi lưu trữ thứ hai.

## Nguồn

Sao chép ngày 2026-10-17 từ `D:\file md cđtn`. Các file gốc được giữ nguyên tại nguồn.
