# Bắt đầu một chat triển khai IT Helpdesk

**Cập nhật:** 05/11/2026.  
**Đường dẫn hiện hành cập nhật:** 23/12/2026 — `D:\CDTN\official project`.
**Mục đích:** Bàn giao ngữ cảnh cho chat mới trong dự án “Chuyên đề tốt nghiệp”, để không phải kể lại toàn bộ lịch sử thảo luận. Đây là chỉ dẫn đọc tài liệu; không thay thế đặc tả hoặc tạo thêm một bảng tiến độ.

## Quy ước lưu trữ bắt buộc từ 05/11/2026

Người dùng yêu cầu lưu công việc của dự án trên **ổ D** vì ổ C gần đầy. Thư mục làm việc chính hiện tại là `D:\CDTN\official project`; ứng dụng ở `helpdesk/`. Mở terminal tại `D:\CDTN\official project\helpdesk` trước khi chạy lệnh ứng dụng. Chỉ dùng đường dẫn vật lý này khi clone, mở VS Code, ghi hướng dẫn, tạo source/dữ liệu/model/runtime/venv/evidence/output; người clone không cần tạo hoặc dùng junction/đường dẫn tương thích. Cài mới theo [hướng dẫn clone](../helpdesk/docs/clone-setup.md). Đường dẫn mirror và đường dẫn cũ trong tài liệu/evidence chỉ phục vụ đối chiếu lịch sử, không dùng để chạy ứng dụng.

Riêng venv đã có trên máy phát triển nằm trên D nhưng vẫn dùng Python 3.12.14 gốc tại `C:\Users\AD\.cache\codex-runtimes\codex-primary-runtime\dependencies\python`. Giữ phụ thuộc này để chạy môi trường đã kiểm; cập nhật đường dẫn workspace không đồng nghĩa Python đã được chuyển sang D. Đây không phải yêu cầu cho người clone: cài mới dùng Python portable trên D theo hướng dẫn clone, không cần Codex hoặc thư mục Python của máy phát triển. Không sửa tay `pyvenv.cfg`, tải/nâng dependency hoặc tạo bản làm việc mới trên C trong đợt cập nhật đường dẫn.

Trước các lệnh cài dependency, tải model, build hoặc test trong một phiên PowerShell mới, dot-source [thiết lập lưu trữ](../helpdesk/scripts/use-project-storage.ps1) để TEMP/TMP và cache Python/pip/npm/Hugging Face/PyTorch của tiến trình trỏ về `helpdesk/.local/` trên D:

```powershell
# Chạy từ thư mục helpdesk trên D; thiết lập lại ở mỗi phiên lệnh mới.
. ./scripts/use-project-storage.ps1 | Out-Null
```

Thiết lập này không sửa biến môi trường toàn máy, không chuyển/xóa cache cũ và không thay thư mục hệ thống của Windows/Codex. Không tự dọn ổ C hoặc di chuyển thành phần hệ thống. Nếu công cụ bỏ qua cấu hình cache/temp, kiểm tra đường dẫn thực trước khi chạy tải lớn; không khẳng định toàn bộ ứng dụng máy tính sẽ ngừng ghi vào C.

## 1. Đọc gì trước khi bắt đầu

1. Đọc `AGENTS.md` đang áp dụng. Mọi file trong `sources/` là tài liệu đồng bộ chỉ đọc; không sửa, đổi tên, di chuyển hoặc xóa.
2. Đọc [10 — Kế hoạch triển khai và tiến độ](10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md), đặc biệt bảng điều hành, task được giao, phụ thuộc và nhật ký. Đây là nguồn trạng thái công việc chính.
3. Đọc các mục đặc tả liên quan trong bảng dưới; không cần đọc lại mọi chat cũ.
4. Kiểm tra source, schema, dependency, test và dữ liệu hiện tại trước khi kết luận phần nào đã hoàn thành. Báo cáo hoặc tin nhắn nói đã làm không thay bằng chứng kỹ thuật.

| Chặng được giao | Đặc tả cần đọc |
| --- | --- |
| P0–P1 — Kiểm kê, contract, policy, dữ liệu | [00](00_Muc_luc_va_Doi_chieu_BM02.md), [01](01_Nghiep_vu_Use_Case_UI_UX.md), [02](02_Kien_truc_Du_lieu_API.md), [03](03_NLP_Service.md), [05](05_Kiem_thu_Thuc_nghiem_Tien_do.md), [09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) theo task |
| P2 — NLP | [03](03_NLP_Service.md), mục policy/gate của [01](01_Nghiep_vu_Use_Case_UI_UX.md), contract và pipeline trong [09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) |
| P3 — Assignment Engine | [04](04_Assignment_Engine_OR_Tools.md), baseline/metrics trong [05](05_Kiem_thu_Thuc_nghiem_Tien_do.md), phần capacity/SLA trong [09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) |
| P4–P5 — Backend, DB, worker | [02](02_Kien_truc_Du_lieu_API.md), [09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md), các UC liên quan trong [01](01_Nghiep_vu_Use_Case_UI_UX.md) |
| P6–P7 — Lifecycle, UI, ngoại lệ | [01](01_Nghiep_vu_Use_Case_UI_UX.md), API/transaction trong [02](02_Kien_truc_Du_lieu_API.md), reopen/SLA trong [09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) |
| P8–P10 — Kiểm thử, thực nghiệm, bàn giao | [05](05_Kiem_thu_Thuc_nghiem_Tien_do.md), invariant trong [01](01_Nghiep_vu_Use_Case_UI_UX.md), persistence/API trong [02](02_Kien_truc_Du_lieu_API.md), [09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) và code thực |

Nếu chưa có task cụ thể, kiểm tra bước tiếp theo ở file 10. Tại lần lập kế hoạch, bước khởi đầu được đề nghị là P0-01; không mặc định nó vẫn chưa làm hoặc đã làm vào ngày mở chat mới.

### Kiểm tra phụ thuộc trước khi triển khai một chặng

Tên chat là cách sắp xếp trao đổi, không phải bằng chứng hoàn tất chặng. Đọc task ID, trạng thái và evidence trong file 10 trước khi suy ra đã xong P0, P1, P2 hoặc P3. Đặc biệt, P0-01 DONE chỉ là xong kiểm kê; không có nghĩa toàn bộ P0–P1 đã xong.

Ngay ở cập nhật đầu tiên, nêu rõ: task nào đã có bằng chứng DONE; task nào trong chặng được giao đủ đầu vào; artifact nào còn thiếu và thuộc task nào. Nếu chỉ làm được một phần chặng thì báo giới hạn đó trước khi code, không để đến cuối mới nói chưa thể hoàn thành cả chặng.

| Phần muốn làm | Phụ thuộc tối thiểu theo kế hoạch | Điều cần phân biệt |
| --- | --- | --- |
| P2-01 — nạp model/encoder | P0-02 | Có thể làm sớm; encode được tiếng Việt chưa phải NLP Service hoàn chỉnh |
| P2-02 — analyze/reference/ranking | P2-01, P0-04, P1-03 | Cần DTO/contract và dữ liệu dev/reference đã tách khỏi validation/test |
| P2-03 — rule/policy/gate | P2-02, P0-05 | Cần taxonomy, mapping skill, priority/estimate/SLA cấu hình thực trong ứng dụng |
| P2-04 — validation | P2-03 | Cần predictions/gate thật và validation split; không dùng mẫu smoke hoặc test pilot đã xem để thay |
| G0 — nền sẵn sàng | P0-01–05 và P1-01–04 | P1-01–03 đủ mở đường P2-02 nhưng chưa tự đóng G0 khi P1-04 chưa có |
| G1 — NLP có thể tích hợp | P2-01–04 | Không đóng chỉ từ kết quả P2-01 |

Tài liệu đã chốt mô tả contract/policy/dataset; các DTO, cấu hình và dữ liệu trong source vẫn phải được tạo bởi task tương ứng. Thiếu các artifact này là thiếu đầu ra triển khai, không tự phát sinh nhu cầu chốt lại nghiệp vụ hoặc công nghệ. Không làm lại task đã DONE nếu evidence hiện tại vẫn hợp lệ.

## 2. Phạm vi đã chốt

- Dùng bộ thiết kế 00–05 và 09 làm baseline, theo xác nhận ngày 28/10/2026; file 10 tổ chức thực hiện.
- Đề tài: “Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc”. Không thêm lại “Tối ưu hóa” vào tên đề tài đã cập nhật.
- Một bộ phận IT, năm role: Requester, Technician, Helpdesk/Supervisor, IT Manager, System Administrator. Một người có thể kiêm role; chưa gộp bỏ IT Manager.
- Stack theo file 09: FastAPI, React/TypeScript + Ant Design, MySQL/SQLAlchemy/Alembic, NLP pretrained local và Google OR-Tools CP-SAT; một ứng dụng, một API process, một worker cùng codebase.
- Tập trung chứng minh phương pháp; không yêu cầu Clean Architecture, DDD, CQRS hoặc hệ phân tán. Không thêm LLM/RAG, fine-tune, vector DB hoặc lập lịch nhiều ca.
- Ticket thường đủ điều kiện được tự giao; Supervisor xử lý ngoại lệ, không duyệt mọi assignment. NLP không chọn technician và không tự quyết định priority; priority theo policy impact/urgency.
- Một owner; đủ skill, availability, capacity phút và active slots. Assignment cũ giữ nguyên; manual assign/reassign không vượt hard constraints.
- Max-reference là phương án NLP hiện hành; cosine/margin không phải xác suất đúng. Weighted priority 9/3/1 là cấu hình khởi đầu, không phải ưu tiên tuyệt đối.
- Giữ quy tắc review blocker/resource retry, transaction/revision, reassign/reopen và SLA trong 01/02/09. Risk chỉ là ước lượng, không phải cam kết hoàn thành đúng hạn.
- Giữ ba tầng đánh giá và bốn baseline trong file 05; khung học phần 12 tuần, mốc chức năng cuối tuần 9. Kế hoạch công việc theo vài tuần tới hoặc biểu mẫu tiến độ không tự thay khung học phần.

## 3. Những gì chưa được nhập vào baseline

File 07 là báo cáo thử khả thi chờ duyệt; bộ lab 08 phục vụ học. Mean-top-3, deadline hard constraint theo queue ở lab 10 và đề xuất shadow/pilot trong file 07 chưa được tự thay vào thiết kế chính. Không lấy kết quả thử cũ làm kết quả thực nghiệm cuối hoặc mặc định được phép đổi mô hình.

Ngưỡng NLP, rule/reference cuối cùng, số mẫu/split thực tế, duration, skill level, capacity, SLA mẫu, hệ số/risk threshold và cấu hình worker/solver vẫn cần đo hoặc validation. Dùng cấu hình khởi đầu có version theo đặc tả; không cần chờ người dùng phê duyệt lại mọi tham số thử nghiệm trong phạm vi đã được giao.

KB, danh bạ Vendor và UI/attachment nâng cao là phần bổ trợ ở O-01–03 trong file 10. Không triển khai trước lõi và thực nghiệm nếu làm chậm các mốc chính.

## 4. Cách làm và bàn giao giữa các chat

- Khi nhận việc, nêu task ID và kết quả cụ thể sẽ thực hiện; tiếp tục đúng phụ thuộc. Không tự mở rộng sang toàn bộ dự án nếu chỉ được giao một phần.
- Chỉ cập nhật DONE khi có bằng chứng đúng phạm vi task. Mỗi cuối buổi, cập nhật trạng thái và nhật ký trong file 10: đã làm gì, evidence/version, lỗi còn mở, bước tiếp theo.
- Quyết định ảnh hưởng scope, actor, objective, hard constraints hoặc công nghệ phải được ghi nhận theo mục 13 của file 10 trước khi đổi baseline. Lịch sử chat cũ chỉ là tham khảo nếu khác tài liệu đã chốt.
- Không tự khởi động nhiều chat sửa cùng nhóm file. Không cần tạo thêm bảng tiến độ song song hoặc lặp lại nguyên bộ đặc tả vào mỗi chat.

Các file này đang nằm trong thư mục dự án local. Chat mới phải có quyền đọc thư mục đó; việc cùng tên project hoặc thấy lịch sử chat không tự chứng minh đã có quyền truy cập file. Nếu không đọc được, báo rõ file thiếu và cách cung cấp đúng tài liệu; không đoán nội dung.

## 5. Câu mở đầu có thể dùng cho chat mới

```text
Đọc research/START_HERE.md và file kế hoạch 10. Thực hiện P0-01 trong phạm vi đã chốt, kiểm tra source/DB thực tế, rồi cập nhật bằng chứng và bước tiếp theo vào file 10.
```

Đổi `P0-01` thành task được giao. Nếu giao cả chặng, cần kiểm tra phụ thuộc của từng task như trên. Khi chỉ được giao P2, hoàn thành phần đủ điều kiện và báo đầu vào còn thiếu, không tự hiểu thành đã được giao toàn bộ P0/P1. Nếu người dùng giao cả chặng kèm các phụ thuộc còn thiếu, thực hiện chuỗi phụ thuộc đó trong phạm vi đã chốt, không dừng để xin chốt lại các lựa chọn triển khai thường lệ.

Ví dụ tiếp tục phần nền còn thiếu:

```text
Đọc START_HERE và trạng thái/evidence mới nhất trong file 10. Tiếp tục hoàn thiện phần nền P0–P1: P0-04 → P0-05 → P1-01–03 và P1-04. Giữ các task đã DONE nếu bằng chứng vẫn hợp lệ, không làm lại môi trường hoặc encoder. Dùng baseline đã chốt, kiểm tra đầu ra và cập nhật trạng thái/evidence vào file 10. Chưa triển khai P2-02 trở đi trong chặng này.
```

Người dùng chỉ cần nêu phần muốn làm và các quyết định mới phát sinh; không cần chép lại toàn bộ cuộc trò chuyện điều phối. Sau khi phần nền đủ điều kiện, tiếp tục P2-02 → P2-03 → P2-04 trong chat NLP.
