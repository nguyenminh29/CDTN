# Tiền kiểm P4–P5 trên source và DB thực tế

**Ngày:** 05/11/2026 — Asia/Barnaul.  
**Evidence:** P4-P5-PREFLIGHT-20261105-v1.  
**Phạm vi:** Kiểm tra điều kiện tiếp tục sau thông tin “đã làm P3”; không thay baseline hoặc tạo bảng tiến độ khác. Trạng thái task vẫn theo [kế hoạch 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md).

## Kết luận đã kiểm chứng

Bản local có bằng chứng đến **P0-03**, không phải P3-01–05. Kế hoạch và verification P0-03 cùng ghi 3/51 task DONE (P0-01–03). Kiểm tra source và metadata DB mới phù hợp với trạng thái này. Chưa tìm thấy bản ứng dụng hoàn tất P3 trong các vị trí được kiểm tra; không kết luận source không thể tồn tại ở nơi khác.

| Kiểm tra | Kết quả thực tế | Hệ quả |
| --- | --- | --- |
| Backend/OpenAPI từ source hiện tại | Chỉ `/health/live`, `/health/ready`; live/ready đều 200; scope `api_database`; worker/model/policy `not_implemented` | Health không chứng minh pipeline hoạt động |
| API nghiệp vụ | OpenAPI không có route auth/ticket; kiểm tra GET hai đường dẫn trả 404 | Chưa có nền P4-02–05 |
| Contract/policy | Không có `contracts.md`, `configs/`, `app/schemas/` | P0-04–05 chưa có đầu ra; P4-01 thiếu phụ thuộc trực tiếp |
| NLP/engine ứng dụng | Không có `app/nlp/`, `app/assignment/`, dataset ứng dụng hoặc evidence P1/P2/P3 | Chưa nối P5-02–04; không dùng pilot thay module đã nghiệm thu |
| Persistence/worker | Không có `app/models/`, migrations, Alembic config, services hoặc worker | Chưa triển khai P4/P5 |
| Git local | Không có `.git` trong `helpdesk/` | Không có nhánh/commit ứng dụng để kiểm tra trong thư mục này |
| DB đã đăng nhập | MySQL **8.4.13**, `127.0.0.1:3307`, `helpdesk_dev`, `helpdesk_app@127.0.0.1`; datadir khớp DB riêng của dự án; timezone `+00:00`, isolation `REPEATABLE-READ` | Đã kiểm tra đúng DB mới, không suy từ phiên bản binary |
| Schema DB mới | `information_schema`: tables `[]`, constraints `[]`, indexes `[]` | Chưa có migration, unique active assignment hoặc worker_jobs trên DB này |
| DB cũ MySQL80 | Chưa có connection/schema được cung cấp để audit | INV-02 còn giới hạn; không suy DB cũ rỗng, không thay cấu hình hoặc đoán mật khẩu |

API được gọi qua ASGI từ source hiện tại, kết nối DB thật; không xác nhận một API server bên ngoài đang chạy. Truy vấn metadata dùng `START TRANSACTION READ ONLY` và rollback. Không chạy migration, seed, inference, solver hoặc worker; không sửa dữ liệu DB.

## Đã tìm lại source ở đâu

- Workspace hiện tại: 210 file được liệt kê sau khi loại runtime, môi trường ảo, dependencies, cache và dữ liệu local. Đường dẫn C của workspace đi qua junction đến `D:\CodexData\.chatgpt-projects\g-p-6ac071b07cb88191927555708c8dd823`; đây là cùng một bản vật lý, không phải một repo P3 khác.
- `D:\cđtn`: 63 file; thấy tài liệu/lab, không thấy bản ứng dụng P3 qua tên file/marker đã kiểm tra.
- `C:\Users\AD\source\repos`: không có file được liệt kê.
- `C:\Users\AD\Documents\Codex`: 108 file; các marker assignment tìm được thuộc sandbox ngày 17/10/2026.
- `C:\Users\AD\.codex\worktrees`: không tồn tại tại lần kiểm tra.

Đây là tìm kiếm source tại các vị trí đã ghi trong inventory và vị trí worktree mặc định, không quét toàn ổ đĩa, cloud/Git remote, nội dung file nén hoặc kho credential. Chi tiết trạng thái tìm kiếm và tên file nằm trong [readiness-audit.json](../../evidence/2026-11-05/P4-P5-preflight-verified/readiness-audit.json). Những script `assignment_experiment.py`, `guard_experiment.py`, lab và smoke P0-02 vẫn chỉ là tài liệu/thử nghiệm đã phân loại ở inventory; không chuyển chúng thành bằng chứng G2.

## Điều kiện để bắt đầu triển khai P4–P5

| Điểm nối | Việc phải có trước | Kiểm chứng khi thực hiện |
| --- | --- | --- |
| P4-01 | P0-04: DTO/enum/revision/reason/blocker; P0-05: taxonomy/policy và seed nguồn lực có version | Alembic clean install MySQL; ERD theo migration thật; FK/dedupe và generated unique active owner; seed lặp an toàn. Chưa có DB cũ thì dùng đường cài mới đã chốt |
| P4-02–03 | Schema đã kiểm tra | Năm role và quyền tài nguyên; hash/JWT; idempotency/request hash/response cùng transaction; expected_version; lock state → ticket → technician → assignment; audit/notification không tồn tại khi rollback |
| P4-04–05 | Nền command và quyền | Tải lấy từ assignment + ticket state + remaining; cấu hình policy immutable; tạo ticket/CREATED/job nguyên tử, 201 sau commit; lọc INTERNAL tại backend |
| P5-01 | P4-05 và bảng job bền vững | Claim/lease/retry/last_error; model warm-up một lần; timer batch/SLA không bị backlog chặn mãi |
| P5-02 | P2-04 và P5-01 | Analysis gốc bất biến; stale revision không ghi đè correction; gate/review có reason; lỗi không mất ticket |
| P5-03–04 | P3-04, contract snapshot/proposal và P4-03 | Snapshot nhất quán; solve ngoài transaction ghi; revalidate version/ca/SLA/tổng batch; all-or-nothing commit assignment/event/notification/run |
| P5-05 | P5-04 | Resource review không blocker; rescan/wakeup lâu dài; dedupe thông báo; giao thành công tự đóng resource review |

Bước đủ phụ thuộc gần nhất vẫn là **P0-04 → P0-05**. P4 có thể tiếp tục sau hai task này mà không cần đợi hoàn tất toàn bộ P3; P5 tích hợp NLP/engine phải có bằng chứng P2/P3 đúng dòng phụ thuộc. Chưa đóng task P4/P5 hoặc G0/G1/G2/G3 bằng lần tiền kiểm này. Nếu người thực hiện có bản source P3 khác, cần nhận đúng đường dẫn/nhánh rồi audit lại trước khi nối; không tự port toàn bộ pilot hoặc mở rộng phạm vi để bù phần chưa tìm thấy.

## Tái kiểm và giới hạn thực thi

Từ `helpdesk/`, chạy script với thư mục evidence **mới** để không ghi đè lịch sử:

```powershell
./.venv/Scripts/python.exe scripts/audit-p4-p5-readiness.py --output evidence/2026-11-05/P4-P5-preflight-recheck-01
```

Script chỉ đọc source/DB và ghi artifact vào evidence. Phiên hạn chế ban đầu không truy cập được DB và không hoàn tất kiểm tra ASGI; lần chạy lại với quyền thực thi phù hợp hoàn tất trong khoảng 3 giây, DB CONNECTED và các kết quả ở trên. Lần thử thứ hai gặp lỗi encoding console tiếng Việt đã được sửa bằng UTF-8 trong script; các thư mục lần thử chưa hoàn tất chỉ có hash đầu vào, không phải bằng chứng PASS. Evidence chính là thư mục `P4-P5-preflight-verified`.

Hash tham chiếu trước kiểm tra: [reference-hashes-before.json](../../evidence/2026-11-05/P4-P5-preflight-verified/reference-hashes-before.json). Kết quả bảo toàn source/tham chiếu và kiểm tra cập nhật kế hoạch được lưu ở [verification.json](../../evidence/2026-11-05/P4-P5-preflight-verified/verification.json).
