# Nghiệp vụ, Use Case và phạm vi UI/UX

**Bộ tài liệu:** IT Helpdesk — Nghiệp vụ và thiết kế kỹ thuật  
**Đề tài:** Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc  
**Sinh viên:** Nguyễn Quang Minh — A44189  
**Giảng viên hướng dẫn:** Nguyễn Trung Thực  
**Phiên bản:** 1.0 — DOCSET-20261014-v1  
**Ngày, giờ tạo nội dung file:** 14/10/2026, 21:14:12 (UTC+07:00; Asia/Barnaul)  
**Timestamp ISO 8601:** `2026-10-14T21:14:12+07:00`  
**Trạng thái:** Thiết kế để triển khai, chưa phải kết quả đã cài đặt/thực nghiệm.  
**Căn cứ:** BM02 bản cập nhật 14/10/2026, version 1; kế hoạch đã chuẩn bị và các điều chỉnh mới nhất.

[Mục lục và nguồn nghiên cứu](00_Muc_luc_va_Doi_chieu_BM02.md) · [BM02 nguyên văn đối chiếu](06_BM02_Nguyen_van_Doi_chieu.md)

**Bổ sung BA ngày 17/10/2026 — BA-20261017-v1:** Làm rõ bài toán, căn cứ, quyết định nghiệp vụ và tiêu chí chứng minh. Đây là đề xuất hoàn thiện thiết kế; chưa phải quy trình được doanh nghiệp xác nhận hoặc chức năng đã cài đặt. Giữ các số mục 3–6 và 14 để không làm lệch tham chiếu. Xem thêm [09 — Thiết kế kỹ thuật PoC](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md).

## 2A. Phân tích bài toán dưới góc độ BA

### 2A.1. Căn cứ và giới hạn của nhận định

Đối chiếu các file 00–05 trong thư mục này; không sử dụng file 07 làm căn cứ vì chưa chốt. Bộ lab 08 chỉ minh họa khái niệm OR-Tools, không thay yêu cầu nghiệp vụ. Riêng lab 10 tự ghi constraint deadline mới là “CHỜ DUYỆT”, nên không nhập constraint đó vào mô hình v1.

Trong bản thư mục được kiểm tra, chưa có file 06 và hai file DOCX gốc được file 00 dẫn lại; chưa có biên bản khảo sát, số liệu vận hành hay mã nguồn ứng dụng Helpdesk/DB để kiểm tra hiện trạng. Vì vậy, thông tin BM02 dưới đây được đối chiếu qua bộ Markdown hiện có, chưa xác minh độc lập với bản gốc. Các nhận định về vận hành thủ công là **mô hình hiện trạng giả định để nghiên cứu**, không phải kết luận khảo sát tại một doanh nghiệp cụ thể.

| Loại thông tin | Có thể kết luận | Chưa thể kết luận |
| --- | --- | --- |
| Thiết kế hiện có | Đã mô tả năm vai trò, tự phân công ticket thường, ngoại lệ có Supervisor, NLP + CP-SAT, capacity theo phút, audit | Hệ thống thực tế đã hoạt động hoặc doanh nghiệp đã áp dụng quy tắc này |
| Bối cảnh nghiên cứu | Nhiều yêu cầu có thể cạnh tranh nguồn lực với năng lực và tải khác nhau; file 00 mục 1, file 04 mục 9 | Số ticket/ngày, tỷ lệ giao sai, mức quá tải và mức trễ hiện tại |
| Cấu hình mẫu | Có taxonomy, SLA, duration, skill rubric và trọng số để dựng PoC | Đây là chính sách hoặc thời lượng đo tại doanh nghiệp |
| Lab OR-Tools | Có ví dụ nhỏ và bản kết quả lưu trong 08 | Tính đúng của tích hợp API/MySQL hoặc hiệu quả kinh doanh toàn hệ thống |

### 2A.2. Vấn đề kinh doanh và nguyên nhân

**Phát biểu vấn đề:** Trong phạm vi một bộ phận hỗ trợ CNTT nội bộ có số nhân sự và năng lực hữu hạn, cần chuyển các yêu cầu tiếng Việt chưa đồng nhất thành thông tin đủ dùng, rồi quyết định giao một nhóm yêu cầu cho người nào, yêu cầu nào phải chờ hoặc cần con người can thiệp. Quyết định phải xét đồng thời năng lực tối thiểu, khả dụng, lượng việc đã cam kết và mức ưu tiên; đồng thời giữ rõ trách nhiệm khi có ngoại lệ. Đây là vấn đề hỗ trợ quyết định điều phối, không phải tự động chẩn đoán và khắc phục sự cố CNTT.

| Mã | Vấn đề cần kiểm chứng trong bối cảnh nghiên cứu | Nguyên nhân/giới hạn | Ảnh hưởng có thể xảy ra | Phần giải pháp tương ứng |
| --- | --- | --- | --- | --- |
| BP-01 | Thông tin tiếp nhận chưa đủ nhất quán để giao việc | Mô tả tự do, thuật ngữ khác nhau, thiếu impact hoặc chưa rõ kỹ năng cần thiết | Hỏi lại, phân loại nhầm, chọn người không phù hợp | Form có cấu trúc + NLP tham chiếu + taxonomy + review gate; FR-02–04 |
| BP-02 | Chọn người tốt cho từng ticket riêng lẻ có thể làm mất cơ hội giao ticket khác | Kỹ năng chồng lấn, người có kỹ năng hiếm và capacity hữu hạn | Một ticket bị chờ dù tồn tại phương án giao cả nhóm | CP-SAT theo batch; FR-05, kịch bản kỹ năng hiếm |
| BP-03 | Đếm số ticket chưa phản ánh lượng việc đã cam kết | Một ticket có thể cần 15 phút, ticket khác cần 120 phút; con số này chỉ là ví dụ | Phân công lệch tải hoặc nhận quá sức xử lý trong horizon | Remaining minutes + active slots + kiểm tra tổng tải; FR-05–07 |
| BP-04 | Chưa rõ cách tiếp tục khi không đủ dữ liệu hoặc không đủ người | Đồng nhất “chưa giao” với lỗi; thiếu phân biệt trách nhiệm giám sát và người xử lý | Ticket mắc kẹt, mất owner khi giao lại, không biết ai phải can thiệp | Queue có reason, Supervisor chịu trách nhiệm ngoại lệ, reassign nguyên tử; FR-08–11 |
| BP-05 | Khó đánh giá quyết định có ích hay chỉ chạy được thuật toán | Chưa tách chất lượng NLP, chất lượng phân bổ và kết quả SLA; thiếu đối chứng chung điều kiện | Kết luận vượt bằng chứng hoặc che ticket chưa được xử lý | Ba tầng đánh giá + bốn baseline + raw outcomes; FR-12, file 05 |

Không mặc định BP-01–05 đều đang gây thiệt hại tại doanh nghiệp. Khi có khảo sát, bổ sung bằng chứng vào từng dòng; nếu vấn đề không xuất hiện, thu hẹp tuyên bố tương ứng. OR-Tools không tạo thêm người hoặc kỹ năng; NLP không bù được thông tin thực sự chưa được cung cấp.

### 2A.3. Hiện trạng giả định và quy trình đích

Hiện trạng giả định để xây đối chứng: requester gửi nội dung; người điều phối đọc và hỏi lại nếu cần; tìm nhân viên theo hiểu biết về kỹ năng/tải; giao từng yêu cầu; theo dõi và can thiệp khi vướng. Bộ tài liệu chưa chứng minh các bước này đang diễn ra qua điện thoại, email, Excel hay phần mềm nào, nên không gán một kênh cụ thể vào AS-IS. Bốn baseline trong file 05 là đối chứng thuật toán, không mặc định là quy trình thủ công thật.

| Bước | Đầu vào và quyết định của quy trình đích | Kết quả và trách nhiệm |
| --- | --- | --- |
| 1. Tiếp nhận | Requester nêu một vấn đề chính, impact và urgency; hệ thống lưu trước khi phân tích | Ticket có mã; requester theo dõi được; Supervisor giám sát nếu chưa có technician |
| 2. Chuẩn hóa | NLP gợi ý category; policy/rule xác định skill, estimate, priority và SLA | Lưu cả đầu ra gốc và dữ liệu hiệu lực, có nguồn/version |
| 3. Kiểm tra thông tin | Dữ liệu đủ và gate đạt thì READY; mơ hồ/Critical thì review | Supervisor chỉ can thiệp ngoại lệ; không duyệt ticket thường |
| 4. Phân bổ | Xét cả batch và nguồn lực hiện hành; cho phép giữ chưa giao | Tự lưu assignment hợp lệ hoặc queue có lý do; không báo đã giao khi mới có proposal |
| 5. Xử lý | Technician accept/start, cập nhật remaining, hỏi thêm, ghi solution | Có một người phụ trách chính; Supervisor xử lý unable/reassign |
| 6. Xác nhận | Requester xác nhận kết quả hoặc yêu cầu xử lý lại | Close kết thúc assignment; reopen kiểm tra estimate và nguồn lực lại |
| 7. Đánh giá | Lưu quyết định, ngoại lệ và số đo cùng điều kiện đối chứng | Manager xem kết quả; sinh viên phân tích giả thuyết và giới hạn |

Một ticket là một đơn vị điều phối với một bộ requirement và một estimate. Nhiều vấn đề độc lập trong cùng mô tả phải được Supervisor làm rõ; có thể tạo ticket liên kết bằng thao tác hiện có, không xây workflow ticket cha–con hoặc nhiều công đoạn. Với việc cần phê duyệt nghiệp vụ như cấp quyền mới, PoC chỉ nhận việc đã có đủ căn cứ thực hiện hoặc ghi nhận chuyển xử lý ngoài phạm vi; không bổ sung approval engine.

### 2A.4. Mục tiêu và bằng chứng để chấp nhận hoặc bác bỏ

| Mã | Mục tiêu nghiệp vụ | Bằng chứng/đo lường | Giới hạn kết luận |
| --- | --- | --- | --- |
| BG-01 | Giảm thao tác phân loại thường lệ khi thông tin đủ | Information auto coverage, selective error, unsafe gate pass; demo không có bước duyệt thường | Chưa có thời gian lao động trước/sau thì chưa kết luận tiết kiệm bao nhiêu giờ |
| BG-02 | Giao việc trong giới hạn năng lực và tải | Hard violations = 0 trên assignment được commit; kiểm thử skill, ca, tổng phút và slots | Không bảo đảm technician sẽ giải quyết đúng mọi sự cố thực tế |
| BG-03 | Sử dụng nguồn lực theo cả nhóm và mức ưu tiên | Assigned rate, weighted coverage, theo từng priority, so bốn baseline cùng snapshot | Không yêu cầu OR-Tools thắng mọi baseline hoặc mọi metric |
| BG-04 | Ngoại lệ không làm mất trách nhiệm hoặc mất dấu ticket | Mỗi ticket chờ có reason, mốc chờ, tuyến xử lý; reassign thất bại giữ owner cũ | Giữ owner không có nghĩa người đó đang làm hoặc còn đủ năng lực |
| BG-05 | Nhìn thấy nguy cơ và kết quả SLA | Warning, quá hạn, resolution attempts, pending reopen và mẫu số đầy đủ | Risk là proxy; chỉ gọi breach là số đo thật hoặc mô phỏng đúng nguồn |

Không tự đặt chỉ tiêu “giảm 30% trễ hạn”, “NLP đúng 90%” hoặc “cân bằng tuyệt đối” khi chưa có dữ liệu. Điều kiện đúng đắn bắt buộc là không vi phạm hard constraints và có luồng xử lý ngoại lệ. Chất lượng tự động hóa là kết quả phải đo: nếu coverage gần 0, hoặc OR-Tools không cải thiện tình huống cạnh tranh nguồn lực, phải báo giới hạn đó thay vì chỉ dùng gate để chứng minh thành công.

### 2A.5. Nhận xét BA và điều chỉnh cần thiết

| Mã | Nhận xét khi đối chiếu | Mức độ | Cách hoàn thiện trong phạm vi cũ |
| --- | --- | --- | --- |
| BA-01 | File 01 đi thẳng vào chức năng; thiếu phát biểu vấn đề, AS-IS có nhãn và mục tiêu kinh doanh | Thiếu căn cứ giải thích | Bổ sung mục 2A; không dựng số liệu khảo sát |
| BA-02 | File 01 cấm auto nếu có blocker, nhưng queue thiếu nguồn lực cũng mở review; chưa nói review nào chặn retry | Dễ mắc kẹt queue | Phân loại blocker và review giám sát tại 5.4; resource review không tự chặn retry |
| BA-03 | Request-info trước giao có thể bị nhầm với WAITING_REQUESTER vốn giữ workload | Dễ sai trạng thái/tải | Trước giao giữ OPEN/REVIEW_REQUIRED; sau start dùng WAITING_REQUESTER |
| BA-04 | Resolve đưa remaining về 0; mô tả reopen chưa nêu nguồn estimate mới | Thiếu tiền điều kiện | Requester gửi lý do; phía IT xác nhận remaining dương trước khi khôi phục reservation |
| BA-05 | Manual validation có thể bị hiểu là bỏ qua mọi cờ NLP | Dễ giao thiếu dữ liệu | Chỉ thay đánh giá độ tin cậy sau khi đã xử lý từng blocker; không sửa score, không vượt skill/capacity |
| BA-06 | “Đang có owner” chưa phân biệt với “đang có khả năng xử lý” | Dễ báo cáo sai | Unable/off-shift giữ owner và tải theo policy, mở review; không tự hứa sẽ hoàn thành |
| BA-07 | Priority theo trọng số và risk ước lượng dễ bị diễn giải thành ưu tiên tuyệt đối hoặc bảo đảm SLA | Rủi ro diễn giải; file 04 đã nêu giới hạn đúng | Giữ mô hình cũ; viết rõ thứ tự mục tiêu và giới hạn, không thêm deadline hard constraint |
| BA-08 | Capacity/estimate/skill/SLA mẫu chưa có nguồn nghiệp vụ thật | Giả định chưa xác nhận | Ghi source, người xác nhận hoặc rubric giả lập; thử độ nhạy estimate, không học duration trong v1 |

Các điểm đã chặt chẽ và được giữ: năm actor; NLP tách policy/solver; normal auto không chờ duyệt; một owner; assignment cũ cố định; workload theo phút; override không vượt hard constraints; audit và test không leakage. Không cần thay thiết kế chỉ để tạo thêm “vấn đề”.

### 2A.6. Các giả định phải công khai trong báo cáo

| Nội dung | Mặc định PoC để tiếp tục triển khai | Cách xác nhận hoặc kiểm tra |
| --- | --- | --- |
| Tổ chức | Một bộ phận, 5–10 technician, taxonomy hiện có | Xác nhận quy mô nếu có đơn vị khảo sát; không mở multi-tenant |
| Kỹ năng | Manager hoặc người đóng vai Manager xác nhận mức 1–5 | Lưu rubric, người gán và nguồn giả lập; không suy năng lực từ chức danh |
| Duration | Policy cho từng task/category, IT sửa có lý do | So kết quả khi estimate tăng/giảm trên dev; giữ cùng dữ liệu cho baseline |
| Horizon | Tổng phút cam kết trong cửa sổ hiện tại, chặn cuối ca | Trình bày rõ không lập lịch nhiều ca; việc dài hơn mọi capacity phải queue/review |
| Priority | Ma trận 4.3 và trọng số P2=9, P3=3, P4=1 là cấu hình thử | Xác nhận tradeoff; không tuyên bố strict priority |
| SLA | Phút liên tục 24/7, không pause; các số ở 4.5 là mẫu | Dùng cùng policy cho mọi phép so; ghi rõ ca làm và SLA clock khác nhau |
| Người dùng không phản hồi hoặc không có người đủ skill | Giữ chờ, warning/escalate; không tự hủy/đóng hay ép giao | Kiểm thử trường hợp chờ kéo dài; báo tồn đọng thay vì loại khỏi mẫu số |

Các giá trị này cho phép dựng và đánh giá prototype mà không cần thêm hạ tầng. Chúng vẫn là giả định; không ghi thành quyết định đã được doanh nghiệp phê duyệt.

## 3. Phạm vi nghiệp vụ, actor và phân quyền

### 3.1. Phạm vi phiên bản đầu

| Nhóm | Lõi bắt buộc | Phần bổ trợ sau lõi ổn định | Ngoài phạm vi bắt buộc |
| --- | --- | --- | --- |
| Tiếp nhận | Tạo ticket, impact/urgency, theo dõi, bổ sung thông tin | Attachment giới hạn nếu còn thời gian | Tiếp nhận đa kênh, đồng bộ mailbox |
| Hiểu ticket | Model thật, category, skills, urgency suggestion, review gate | Thử một model thay thế trong thời gian giới hạn | Fine-tune, tự huấn luyện, LLM/RAG/chatbot |
| Điều phối | Batch CP-SAT, eligibility, capacity, priority, load, SLA risk, lưu an toàn | Fairness nâng cao, cấu hình báo cáo | Lịch nhiều ca, nhiều công đoạn, lập tuyến field service |
| Xử lý | Accept, in progress, comment, solution, resolve, confirm close | Trải nghiệm UI, báo cáo mở rộng | Problem/change management đầy đủ |
| Giám sát | Queue ngoại lệ, sửa thông tin, override/reassign/escalate, SLA warning | Tự escalation theo thời gian nếu policy rõ | Duyệt mọi assignment, approval nhiều cấp |
| KB | Chưa là điều kiện đạt 70% | Đọc/tìm kiếm, nháp từ solution, liên kết ticket, duyệt xuất bản một cấp | Semantic search KB, tự sinh bài, tự đưa KB vào corpus NLP |
| Vendor | Ghi chú liên hệ ngoài trong ticket nếu cần | Danh bạ liên hệ tối giản | Portal Vendor, hợp đồng, procurement, email hai chiều |
| Quản trị | Tài khoản/role, category/skill, availability/capacity, policy phiên bản | Dashboard và form cấu hình tiện dụng | HRM, payroll, attendance, CRM/ERP, asset management toàn doanh nghiệp |

Quy mô dữ liệu demo khởi đầu: một bộ phận IT, khoảng 5–10 technician, 5 nhóm category chuyên môn và `OTHER`, khoảng 10–15 skill. Đây là giới hạn thử nghiệm, không phải số lượng thật đã thu thập.

### 3.2. Actor và trách nhiệm

| Actor | Trách nhiệm chính | Phạm vi tài nguyên |
| --- | --- | --- |
| Requester | Tạo, xem, bổ sung, trao đổi, phản hồi, xác nhận kết quả | Ticket của chính mình; KB được phép xem |
| Technician | Nhận và xử lý; cập nhật remaining minutes; báo không thể xử lý | Ticket đang phụ trách; lịch sử được phép xem; availability bản thân |
| Helpdesk/Supervisor | Giám sát điều phối, xử lý ngoại lệ, override/reassign/escalate | Ticket trong bộ phận; thông tin phục vụ chọn người; audit |
| IT Manager | Xem hiệu quả, workload, SLA, policy và thực nghiệm | Báo cáo bộ phận; policy theo quyền được cấp |
| System Administrator | Tài khoản, role, taxonomy, cấu hình hệ thống/capacity | Cấu hình kỹ thuật; không tự có quyền can thiệp ticket nghiệp vụ |

Một người có thể mang nhiều role. Quyền là hợp của các role đang hiệu lực, còn điều kiện theo tài nguyên vẫn phải kiểm tra. NLP, OR-Tools, worker và MySQL là thành phần nội bộ, không phải actor nghiệp vụ trong Use Case Diagram.

### 3.3. Ma trận quyền tối thiểu

`Own`: ticket của requester; `Assigned`: ticket technician đang phụ trách; `Dept`: toàn bộ bộ phận thử nghiệm; `Config`: cấu hình. Không có quyền mặc định nếu ô ghi “—”.

| Hành động | Requester | Technician | Supervisor | Manager | Admin |
| --- | --- | --- | --- | --- | --- |
| Tạo và xem ticket | Own | Assigned, hoặc Own nếu kiêm requester | Dept | Báo cáo; không mặc định đọc trao đổi chi tiết | — |
| Bổ sung mô tả/impact/urgency | Own theo trạng thái | Đề nghị hoặc comment | Dept, phải có lý do khi sửa dữ liệu điều phối | — | — |
| Accept/start/progress/resolve | — | Assigned | — nếu không kiêm technician | — | — |
| Xác nhận close/reopen kết quả | Own | — | Đóng thay chỉ khi có quyền riêng và lý do | — | — |
| Review/override/reassign/escalate | — | Chỉ gửi yêu cầu không thể xử lý | Dept | — nếu không kiêm Supervisor | — |
| Cập nhật availability | — | Bản thân | Dept | Theo quyền quản lý nguồn lực | Config |
| Sửa skill level/capacity | — | Đề nghị cập nhật | Theo quyền được cấp | Xác nhận nghiệp vụ | Ghi cấu hình theo quyền; có audit |
| Xem workload/SLA/tổng hợp | Own | Bản thân | Dept | Dept | Health kỹ thuật |
| Policy điều phối | — | — | Đọc | Tạo/kích hoạt version | Hỗ trợ cấu hình; không tự đổi quyết định nghiệp vụ |
| Tài khoản, role, taxonomy | — | — | Đọc phần cần thiết | Đọc | Config |
| KB nháp/đọc/xuất bản | Public nội bộ | Đọc; tạo nháp | Đọc; duyệt một cấp | Thống kê | Cấu hình; không mặc định duyệt |

Phân quyền cụ thể nên biểu diễn bằng các permission như `ticket.read_own`, `ticket.process_assigned`, `dispatch.review`, `dispatch.reassign`, `policy.manage`, `user.manage`. V1 có thể ánh xạ role sang permission trong code/config; chưa cần màn hình quản trị permission tổng quát.

### 3.4. Yêu cầu chức năng và quy tắc nghiệp vụ

| Mã | Yêu cầu | Mức |
| --- | --- | --- |
| FR-01 | Đăng nhập, thông tin người dùng và kiểm tra RBAC/resource scope | Lõi |
| FR-02 | Tạo ticket tiếng Việt, nhập impact/urgency, xem tiến độ và bổ sung thông tin | Lõi |
| FR-03 | NLP phân tích và lưu version đầu vào/model/reference/rule | Lõi |
| FR-04 | Policy tính priority, required skills, estimate và deadline; gate quyết định route | Lõi |
| FR-05 | Gom ready tickets, lọc technician, giải CP-SAT theo batch | Lõi |
| FR-06 | Tự lưu assignment hợp lệ và thông báo trong ứng dụng | Lõi |
| FR-07 | Technician accept/start/progress/comment/resolve; requester confirm close | Lõi |
| FR-08 | Supervisor review/correct/request info/override/reassign/escalate có audit | Lõi |
| FR-09 | SLA warning và queue tài nguyên thiếu, solver lỗi, technician không thể xử lý | Lõi |
| FR-10 | Quản lý dữ liệu skill/availability/capacity/policy tối thiểu | Lõi |
| FR-11 | Audit, chống gọi lặp, chống assignment trùng, phục hồi job | Lõi |
| FR-12 | Baseline, dataset, chạy đánh giá và xuất số đo thật | Bắt buộc để hoàn thành chuyên đề; sau mốc chức năng 70% |
| FR-13 | Knowledge Base cơ bản và duyệt xuất bản một cấp | Bổ trợ |
| FR-14 | Danh bạ Vendor tối giản | Tùy chọn; không đưa vào rubric lõi |

| Mã | Quy tắc bất biến |
| --- | --- |
| BR-01 | Tối đa một assignment đang hiệu lực cho mỗi ticket |
| BR-02 | Assignment mới phải thỏa mọi skill bắt buộc, availability, capacity phút và active count |
| BR-03 | Assignment hiệu lực được giữ nguyên khi đợt điều phối mới chạy |
| BR-04 | Input không đủ tin cậy/đầy đủ không được auto assign trước review hoặc manual validation hợp lệ |
| BR-05 | Critical được cảnh báo và chuyển Supervisor ngay khi phát hiện, không chờ batch thường |
| BR-06 | Override là đổi lựa chọn trong tập hợp lệ; không được bỏ qua hard constraint |
| BR-07 | Reassign đóng assignment cũ và mở assignment mới trong cùng transaction |
| BR-08 | Không có nguồn lực thì ticket được giữ có lý do; không ép giao cho người thiếu skill |
| BR-09 | Mọi thay đổi điều phối lưu actor/source/reason/version/event; không ghi đè kết quả NLP gốc |
| BR-10 | NLP chỉ trả skill có trong danh mục; không sinh tên technician hoặc skill tùy ý |
| BR-11 | Sửa đầu vào title/description/impact/urgency làm input revision tăng; correction dữ liệu suy ra làm row version tăng và vô hiệu validation cũ nếu chưa xác thực lại; proposal cũ không được commit |
| BR-12 | Deadline không tự được kéo dài chỉ vì thay priority, reassign hoặc job chạy lại |
| BR-13 | Quyền backend quyết định được thao tác; UI chỉ thể hiện quyền tương ứng |
| BR-14 | Dữ liệu test và solution của ticket cần đánh giá không được dùng làm tham chiếu đầu vào |

## 4. Taxonomy, mức kỹ năng, priority, workload và SLA

### 4.1. Category và skill mẫu

Category là nhóm định tuyến chính, chưa phải nguyên nhân gốc chắc chắn của sự cố. Đặt tên rõ để tránh `Account Access` bị hiểu thành mọi trường hợp “không truy cập được”.

| Category code | Phạm vi | Skill mẫu, không mặc định tất cả đều bắt buộc |
| --- | --- | --- |
| NETWORK | LAN/Wi-Fi/VPN/DNS, kết nối tài nguyên nội bộ | NET_BASIC, LAN_TCPIP, WIFI_VPN, DNS_CONNECTIVITY |
| HARDWARE | Máy trạm, ngoại vi, máy in, kiểm tra linh kiện | PC_HARDWARE, PRINTER_SUPPORT |
| SOFTWARE | OS, cài đặt và lỗi ứng dụng | OS_SUPPORT, APP_SUPPORT |
| ACCOUNT_ACCESS | Đăng nhập, reset, quyền truy cập và tài khoản | IDENTITY_ACCESS, PERMISSION_SUPPORT |
| EMAIL_COLLAB | Gửi/nhận email, cấu hình client, cộng tác | EMAIL_SUPPORT, COLLAB_SUPPORT |
| OTHER | Nội dung chưa rõ hoặc ngoài taxonomy | Không tự sinh bộ skill để giao; phải review |

Ví dụ không được gán cứng “máy không vào được server” = Network với score 0.91. Nếu không có impact rõ hoặc câu có thể là lỗi quyền truy cập, gate cần xem margin và thông tin bổ sung. Mọi score ví dụ là minh họa, không phải output đã suy luận.

### 4.2. Required skills

Mỗi requirement có `skill_id`, `min_level`, `mandatory`, `importance`, `source`, `evidence`. Dùng mức 1–5; absence tương đương level 0. `importance` chỉ phục vụ score trong các ứng viên đủ điều kiện, không biến skill bắt buộc thành tùy chọn.

| Level | Rubric đề xuất |
| --- | --- |
| 1 | Hiểu thao tác cơ bản; thường cần hướng dẫn |
| 2 | Xử lý tác vụ đơn giản theo hướng dẫn chuẩn |
| 3 | Xử lý độc lập vấn đề thông thường của nhóm kỹ năng |
| 4 | Xử lý tình huống phức tạp và hỗ trợ người khác |
| 5 | Chuyên sâu, xử lý ngoại lệ khó và định hướng giải pháp |

Manager xác nhận level theo rubric; lưu người xác nhận và ngày đánh giá. Lịch sử ticket ở v1 là dữ liệu audit/phân tích, chưa tự quy đổi thành năng lực. Một nhóm việc chỉ nên yêu cầu bộ kỹ năng tối thiểu cần thiết: tránh làm mọi ticket Network cần LAN, VPN, DNS và server cùng lúc.

### 4.3. Impact, urgency và priority

Requester nhập impact và urgency có mô tả dễ hiểu. NLP gợi ý urgency và Critical signals; không tự suy ra số người bị ảnh hưởng khi mô tả không đủ.

| Trường | Giá trị v1 |
| --- | --- |
| Impact | LOW: một người, có workaround; MEDIUM: một nhóm hoặc ảnh hưởng công việc đáng kể; HIGH: nhiều người hoặc dịch vụ thiết yếu |
| Urgency | LOW: có thể chờ; MEDIUM: cần xử lý trong ngày; HIGH: công việc đang bị chặn hoặc cần xử lý ngay |
| Priority | P1_CRITICAL, P2_HIGH, P3_MEDIUM, P4_LOW |

Ma trận **mẫu để thử**, cần xác nhận nếu có nghiệp vụ thực:

| Impact / Urgency | LOW | MEDIUM | HIGH |
| --- | --- | --- | --- |
| LOW | P4_LOW | P3_MEDIUM | P2_HIGH |
| MEDIUM | P3_MEDIUM | P2_HIGH | P2_HIGH |
| HIGH | P2_HIGH | P2_HIGH | P1_CRITICAL |

Nếu urgency người dùng và dấu hiệu NLP mâu thuẫn đáng kể, tạo `URGENCY_CONFLICT` để review. Không âm thầm hạ mức do người dùng khai báo. Supervisor có thể sửa priority theo quyền, nhưng phải lưu impact/urgency trước/sau, lý do và policy version.

P1 hoặc dấu hiệu nghiêm trọng chưa được xác minh đều tạo alert ngay. Dấu hiệu như “toàn công ty”, “ngừng dịch vụ”, “nghi mất dữ liệu” là rule cảnh báo đề xuất; phải xét ngữ cảnh và phủ định. Rule không phải bằng chứng xác nhận sự cố an ninh. Nếu cần đội khác, ghi escalation ngoài hệ thống và giữ người chịu trách nhiệm nội bộ.

### 4.4. Thời lượng và tải công việc

- `estimated_minutes`: thời lượng cấu hình theo loại việc/category hoặc sửa thủ công có lý do; số nguyên dương.
- `remaining_minutes`: ước lượng phần việc còn lại; khởi tạo bằng estimate khi giao, technician cập nhật, không được âm.
- `workload_minutes`: tổng remaining của các ticket đang giữ nguồn lực, gồm ASSIGNED, IN_PROGRESS, WAITING_REQUESTER. V1 vẫn giữ reservation trong WAITING_REQUESTER để tránh vượt tải khi người dùng phản hồi.
- RESOLVED giữ lịch sử và người phụ trách nhưng không chiếm workload/active processing count. CLOSED kết thúc assignment đang hiệu lực.
- `active_ticket_count`: số ticket đang giữ nguồn lực theo ba trạng thái trên; không lấy tổng ticket lịch sử.
- `horizon_capacity_minutes`: lượng công việc technician có thể nhận trong khoảng điều phối hiện tại, kết hợp cấu hình capacity và số phút ca còn lại.
- `residual_capacity_minutes = max(0, horizon_capacity_minutes - workload_minutes)`; giới hạn số ticket còn lại cũng clamp về 0.

Đề xuất horizon cố định theo thời gian, ví dụ từ thời điểm chụp snapshot đến cuối một cửa sổ làm việc đã cấu hình, chặn ở cuối ca. Không dùng horizon mới để xóa workload cũ: remaining của ticket trước vẫn phải được trừ. Nếu workload hiện có vượt capacity do đổi ca hoặc cập nhật estimate, không giao thêm; tạo cảnh báo. Capacity ở v1 là giới hạn tổng lượng việc đang cam kết, chưa phải bảo đảm lịch thực hiện.

### 4.5. SLA

| Priority | Resolution SLA mẫu theo phút liên tục | Route |
| --- | --- | --- |
| P1_CRITICAL | 120 | Alert + Supervisor |
| P2_HIGH | 480 | Auto nếu qua gate và nguồn lực/risk cho phép |
| P3_MEDIUM | 1440 | Auto nếu qua gate |
| P4_LOW | 2880 | Auto nếu qua gate |

Các giá trị này chỉ phục vụ demo. V1 theo dõi **resolution SLA**; response SLA, lịch nghỉ lễ và pause phức tạp là phần mở rộng.

`due_at = created_at + resolution_sla_minutes` theo policy version của ticket. Dùng UTC trong DB/API, hiển thị múi giờ tổ chức cấu hình. Khi policy được chọn sau phân tích, SLA vẫn tính từ lúc tạo ticket, không tính từ lúc giao. Thiếu priority thì đánh dấu deadline chưa xác định và review; không gán mặc định để che dữ liệu thiếu.

Supervisor đổi priority trước resolve: tính hạn theo cùng `created_at`, ghi hạn cũ/mới và lý do. Mặc định v1 chọn hạn sớm hơn giữa hạn đã có và hạn theo mức mới; gia hạn chỉ qua quyền riêng, lý do riêng và event `SLA_DEADLINE_EXTENDED`. Policy mới chỉ áp dụng cho ticket mới nếu không có yêu cầu chuyển đổi có audit.

`resolved_at` dừng đo resolution SLA trong lượt xử lý đó; `closed_at` là lúc requester xác nhận, không phải mốc SLA resolution. Reopen trước close giữ deadline gốc và thêm resolution attempt; không tự reset SLA. V1 không auto pause SLA khi chờ requester và không tự đóng ticket theo thời gian.

Risk trước khi giải dựa trên queue và estimate, có thể sai khi batch lớn, đổi thứ tự hoặc estimate sai. Warning phải hiển thị “nguy cơ trễ” hoặc “đã quá hạn”; không hiển thị dự báo như thời điểm hoàn thành chắc chắn.

## 5. Vòng đời ticket và trạng thái điều phối

### 5.1. Tách hai chiều trạng thái

| Trường | Giá trị | Mục đích |
| --- | --- | --- |
| `ticket_status` | OPEN, ASSIGNED, IN_PROGRESS, WAITING_REQUESTER, RESOLVED, CLOSED | Vòng đời xử lý nghiệp vụ |
| `dispatch_status` | PENDING_ANALYSIS, ANALYZING, REVIEW_REQUIRED, READY, QUEUED, ASSIGNED, FINISHED | Tình trạng phân tích/điều phối |
| `review_case.status` | OPEN, IN_REVIEW, RESOLVED | Tiến trình ngoại lệ, có thể tồn tại khi đã có technician |

Ticket đã IN_PROGRESS nhưng có SLA warning không nên quay về OPEN. Sau khi giao, `dispatch_status=ASSIGNED` và review case SLA có thể còn OPEN. Với ticket chưa giao cần chặn tự động, dùng REVIEW_REQUIRED. QUEUED dành cho ticket đủ thông tin nhưng đang chờ nguồn lực hoặc lượt giải.

```mermaid
stateDiagram-v2
    [*] --> OPEN
    OPEN --> ASSIGNED: assignment được lưu
    ASSIGNED --> IN_PROGRESS: accept và start
    IN_PROGRESS --> WAITING_REQUESTER: cần bổ sung
    WAITING_REQUESTER --> IN_PROGRESS: technician xác nhận đủ thông tin
    IN_PROGRESS --> RESOLVED: ghi solution
    RESOLVED --> CLOSED: requester xác nhận
    RESOLVED --> IN_PROGRESS: xử lý lại cùng owner sau kiểm tra
    RESOLVED --> ASSIGNED: xử lý lại và reassign hợp lệ
    CLOSED --> [*]
```

V1 không cho reopen CLOSED: tạo ticket mới liên kết ticket cũ nếu cần. Accept lưu `accepted_at`; có thể accept rồi start riêng, nên ticket vẫn ASSIGNED sau accept. Giao lại khi chưa start giữ ASSIGNED; giao lại khi đã xử lý chuyển ASSIGNED để người mới nhận, giữ toàn bộ event và solution history.

### 5.2. Quy tắc thay đổi dữ liệu

| Tình huống | Cách xử lý |
| --- | --- |
| Requester bổ sung trước giao | Tăng `input_revision`, tạo job NLP mới, vô hiệu manual validation cũ |
| Bổ sung sau giao | Comment là mặc định; nếu thay đổi dữ liệu điều phối thì mở review, giữ chủ sở hữu đến quyết định hợp lệ |
| Supervisor sửa category/skills/impact/urgency | Lưu effective data có source MANUAL, reason; giữ output NLP gốc |
| NLP chạy lại | Chỉ áp dụng nếu input revision còn đúng; không ghi đè correction của Supervisor trong cùng revision |
| Technician báo không thể xử lý | Mở review case; không tự kết thúc ownership trước khi có quyết định của Supervisor |
| Resolve | Bắt buộc solution; remaining=0; giải phóng tải nhưng giữ ownership đến close |
| Reopen RESOLVED | Kiểm tra nguồn lực lại; nếu không thể nhận tiếp, mở review và chờ reassign, không âm thầm vượt capacity |
| Close | Kiểm tra quyền requester hoặc quyền đóng thay; kết thúc assignment; lưu event |

Sửa category/required skills/estimate là correction dữ liệu suy ra, không phải sửa mô tả gốc: giữ analysis cũ, tăng `row_version`, lưu source/reason và xóa hiệu lực validation trước đó. `CORRECT_AND_VALIDATE` xác thực lại toàn bộ effective data trong cùng command. Nếu sửa title/description/impact/urgency thì tăng cả `input_revision`, vô hiệu analysis/validation hiện hành; chỉ chạy NLP lại với đầu vào mới hoặc xác thực thủ công cho revision mới. Mọi thay đổi nguồn lực còn phải tăng dispatch version theo file 02.

### 5.3. Điều kiện auto assignment

Ticket vào batch tự động khi đồng thời:

1. OPEN, chưa có assignment đang hiệu lực; input revision đã được phân tích hoặc xác thực thủ công.
2. Category xác định trong taxonomy; mandatory skills hợp lệ; estimate dương; priority và deadline đã tính.
3. Gate NLP đạt score/margin và completeness, **hoặc** Supervisor đã manual validate dữ liệu cho đúng revision. Với policy intake được kích hoạt theo D-50, có thể dùng nguồn `STRUCTURED_INTAKE` có bằng chứng tiếp nhận hợp lệ như phần bổ sung dưới đây.
4. Không phải P1; không có Critical signal chưa giải quyết; không có review blocker còn mở.
5. Không có SLA risk blocker theo policy đã chọn.
6. Được đưa vào batch nguồn lực hiện hành; chỉ thực sự giao nếu solver tìm được phương án hợp lệ và commit revalidation thành công.

Manual validation thay phần kiểm tra độ tin cậy thông tin bằng quyết định có trách nhiệm của Supervisor, không sửa score lên 1.0. P1 được giao thủ công có kiểm tra nguồn lực; không dùng manual validation để cho P1 vào luồng auto thông thường.

**Bổ sung D-50 — 02/12/2026, trước hết nghiệm thu trên bản sao DB chính:** `STRUCTURED_INTAKE` dùng thiết bị/dịch vụ và hiện tượng gắn với đúng input revision để xác định task/skill tiếp nhận theo policy immutable. Phải kiểm candidate/config/input/policy/effective hashes và tái kiểm proof tại snapshot/commit; không sửa cosine hoặc giả nhãn manual validation. Inquiry/giả định, đã hết lỗi, mâu thuẫn/đa vấn đề và thông tin chưa rõ tiếp tục review. Các điều kiện 1–2 và 4–6 vẫn bắt buộc. Policy v1 và ticket cũ giữ hành vi/fingerprint cũ; không chuyển policy hay reanalyze hàng loạt. Đây chưa phải quyết định cutover bản chính hoặc đóng quality gate.

### 5.4. Review blocker và queue có thể thử lại

| Nhóm review | Chặn tự giao? | Điều kiện để tiếp tục |
| --- | --- | --- |
| Thông tin: thiếu/mơ hồ/OTHER/đa vấn đề/unknown skill/urgency conflict | Có | Supervisor làm rõ từng reason và xác thực effective data đầy đủ; hoặc đầu vào mới qua gate |
| Critical/P1 và dấu hiệu Critical chưa giải quyết | Có đối với luồng thường | Supervisor quyết định và giao thủ công hợp lệ; tín hiệu sai phải được bác bỏ có lý do trước khi xét auto |
| Thiếu nguồn lực: NO_SKILL_CANDIDATE, NO_AVAILABLE_TECH, NO_CAPACITY, DEFERRED_BY_BATCH | Không, nếu thông tin vẫn hợp lệ | Giữ OPEN/QUEUED; thử lại khi nguồn lực đổi hoặc lượt retry đến hạn; không cần Supervisor đóng review trước |
| SLA_RISK/SLA_BREACHED của ticket chưa giao, khi policy bật chặn | Có | Review ngoại lệ; giao thủ công sau khi ghi nhận rủi ro và kiểm tra hard constraints, hoặc gỡ blocker khi đánh giá mới hết rủi ro |
| Unable, sửa dữ liệu sau giao hoặc yêu cầu reopen | Chặn thao tác tự điều phối liên quan | Giữ owner hiện tại; Supervisor quyết định resume/reassign với dữ liệu và nguồn lực hợp lệ |
| Warning SLA/overload trên ticket đang có owner | Không tự đổi owner | Thông báo và review giám sát; không tự kết thúc assignment |

`review_case.blocker` phải theo nhóm này, không suy từ việc review còn OPEN. Review thiếu nguồn lực tự kết thúc với action `AUTO_ASSIGNED` khi assignment được commit; nếu phát sinh blocker khác thì tiếp tục review blocker đó. READY/QUEUED được quét lại định kỳ và khi có nguồn lực thay đổi để tránh mất tín hiệu wakeup. Retry hữu hạn áp dụng cho một job/lượt xung đột, không có nghĩa hết ba lần thì bỏ vĩnh viễn ticket đang chờ.

Supervisor yêu cầu thông tin khi chưa giao: giữ OPEN/REVIEW_REQUIRED, ghi câu hỏi công khai và reason, không tạo reservation. Technician yêu cầu khi đang xử lý: chuyển WAITING_REQUESTER, giữ reservation; phản hồi của requester là comment, technician xác nhận đủ thông tin rồi tiếp tục IN_PROGRESS. Không tự chuyển sang xử lý chỉ vì nhận một comment.

### 5.5. Xử lý lại sau resolve

Requester gọi reopen kèm lý do, không tự khai số phút còn lại. Hệ thống tạo `REOPEN_REQUEST`, lưu `requested_at`, giữ owner và trạng thái lưu trữ RESOLVED trong khi chờ xác minh; UI hiển thị “Chờ xử lý lại”, tạm chặn confirm-close và không tính ticket này là hoàn tất hiện tại. Không đặt lại remaining bằng 0 rồi coi là đã kiểm tra capacity.

Supervisor xác minh cùng technician nếu cần và xác nhận `remaining_minutes > 0`. Nếu tiếp tục với owner cũ còn hợp lệ, dùng quyết định `RESUME_REOPEN`, kiểm tra và đặt reservation trong cùng transaction rồi chuyển IN_PROGRESS. Nếu cần người khác, dùng reassign với remaining mới, chuyển ASSIGNED để người mới accept/start. Thất bại kiểm tra thì giữ pending review và owner cũ, không tăng tải. Hạn SLA gốc giữ nguyên; lưu attempt trước và thời điểm yêu cầu reopen để không che thời gian chờ. V1 chỉ áp dụng trước CLOSED như quy tắc hiện có.

## 6. Use Case và xử lý ngoại lệ

### 6.1. Danh mục Use Case

| Mã | Use Case | Actor chính |
| --- | --- | --- |
| UC-01 | Đăng nhập và xem workspace theo quyền | Tất cả |
| UC-02 | Tạo/theo dõi/bổ sung ticket | Requester |
| UC-03 | Phân tích ticket và quyết định route | Worker là tác nhân kích hoạt kỹ thuật; hỗ trợ UC-02 |
| UC-04 | Tự phân công theo nhóm | Worker; kết quả phục vụ Technician/Supervisor |
| UC-05 | Review và sửa thông tin | Supervisor |
| UC-06 | Override hoặc reassign | Supervisor |
| UC-07 | Accept/start/cập nhật/resolve | Technician |
| UC-08 | Xác nhận close hoặc phản hồi chưa đạt | Requester |
| UC-09 | Báo không thể xử lý và escalation | Technician, Supervisor |
| UC-10 | Theo dõi SLA, queue, workload | Supervisor, Manager |
| UC-11 | Quản lý tài khoản và dữ liệu điều phối | Admin, Manager theo quyền |
| UC-12 | Xem kết quả thực nghiệm và báo cáo | Manager; sinh viên chạy script đánh giá |
| UC-13 | Đọc/tạo nháp/liên kết/duyệt KB | Requester, Technician, Supervisor; bổ trợ |

Khi vẽ Use Case Diagram, đặt auto analysis/assignment là hành vi bên trong hệ thống hoặc use case hỗ trợ luồng tiếp nhận; không vẽ NLP và OR-Tools như người dùng bên ngoài. Có thể mô tả Scheduler là external technical trigger nếu tách deployment, phải phân biệt với business actors.

### 6.2. UC-02 — Tạo ticket

**Tiền điều kiện:** Người dùng đang hoạt động, có quyền tạo.  
**Input:** title, description, impact, urgency; category người dùng chọn nếu có chỉ là gợi ý.  
**Hậu điều kiện thành công:** Ticket và job phân tích được lưu bền vững; requester thấy trạng thái và không phải chờ NLP/solver trong HTTP request.

1. Requester điền mô tả, impact và urgency; frontend kiểm tra trường bắt buộc.
2. Backend kiểm tra quyền, dữ liệu, Idempotency-Key; tự lấy requester từ token.
3. Policy sơ bộ kiểm tra P1/critical hint từ dữ liệu có sẵn để tạo alert ngay nếu cần.
4. Transaction lưu ticket OPEN/PENDING_ANALYSIS, event CREATED, job NLP cho revision 1 và notification cần thiết.
5. Trả ticket code và thông tin tiến trình. Worker tiếp tục UC-03.

**Ngoại lệ:** Dữ liệu không hợp lệ trả 422; không có quyền 403; key lặp cùng payload trả kết quả trước; key lặp khác payload trả 409. Không trả “đã phân công” chỉ vì đã tạo job.

### 6.3. UC-03 — NLP và route

**Bổ sung D-50:** Form mới/OPEN luôn hiện hai câu hỏi thiết bị/dịch vụ và hiện tượng, có lựa chọn chưa rõ; API cũ vẫn nhận payload không có `intake_answers`. Với policy intake, lưu câu trả lời/proof immutable và source `STRUCTURED_INTAKE` riêng, vẫn giữ raw NLP/model metadata. Khi đầu vào mới có proof hợp lệ, chỉ tự kết thúc review thông tin ở revision cũ chưa được Supervisor nhận xử lý, thuộc tập reason được version hóa (AMBIGUOUS, LOW_SCORE, LOW_MARGIN, OTHER, INCOMPLETE_INFO, UNKNOWN_SKILL, POSSIBLE_MULTI_ISSUE), trong cùng transaction có audit. Không tự đóng inquiry/Critical/SLA/exception hoặc review có người phụ trách.

**Tiền điều kiện:** Có job NLP chưa xử lý cho đúng input revision.  
**Hậu điều kiện:** Lưu analysis, effective structured ticket data và route; hoặc review case lỗi phân tích.

1. Worker claim job, đọc nội dung và version; thực hiện inference ngoài transaction ghi ticket.
2. NLP trả category ranking, score/margin, skill evidence, urgency suggestion, flags.
3. Policy lấy required skills/estimate, hợp nhất impact/urgency và tính priority/deadline; gate tổng hợp review reasons.
4. Transaction kiểm tra revision và manual correction; lưu analysis gốc, cập nhật effective data hợp lệ, event ANALYZED.
5. Ticket đạt gate → READY; không đạt → REVIEW_REQUIRED và review case/notification.

**Ngoại lệ:** Model chưa sẵn sàng, lỗi inference, nội dung quá dài, category ngoài taxonomy, input đã thay đổi. Job stale được bỏ có audit và job mới xử lý revision mới. Lỗi NLP không làm mất ticket.

### 6.4. UC-04 — Tự phân công theo batch

**Tiền điều kiện:** Có ticket READY/QUEUED chưa có owner, policy active và snapshot hợp lệ.  
**Hậu điều kiện:** Một lượt giải được ghi; các assignment hợp lệ được commit cùng event/notification; ticket chưa giao còn trong queue có lý do.

1. Worker lấy tối đa batch size ticket theo priority, deadline, created_at, id.
2. Chụp snapshot ticket, technician, workload/capacity, policy và dispatch version.
3. Lọc ứng viên; dựng CP-SAT với lựa chọn chưa giao; giải ngoài transaction commit.
4. Nếu OPTIMAL/FEASIBLE, kiểm tra nghiệm độc lập với hàm eligibility dùng chung.
5. Transaction lock dispatch state, so version, kiểm tra từng ticket/technician và tổng tải sau giao.
6. Thành công: lưu toàn batch được giao; ticket không giao tạo/update queue reason; ghi run status COMMITTED. Nếu snapshot stale: không lưu assignment từ kết quả cũ, lên lịch retry.

**Ngoại lệ:** Không có ứng viên, thiếu capacity, UNKNOWN, INFEASIBLE, MODEL_INVALID, DB conflict. Run không có assignment không đồng nghĩa lỗi solver: nghiệm “tất cả chưa giao” có thể hoàn toàn hợp lệ.

### 6.5. UC-05/06 — Review, override, reassign

**Tiền điều kiện:** Supervisor có permission, ticket/review case còn hiệu lực; có lý do hành động.  
**Hậu điều kiện:** Dữ liệu được xác thực hoặc assignment thay đổi nhất quán; audit đầy đủ.

1. Supervisor đọc ticket, output NLP, reason, SLA và danh sách ứng viên với nguyên nhân loại.
2. Chọn yêu cầu thêm thông tin, sửa dữ liệu, xác thực cho engine chọn, giao thủ công hoặc escalation.
3. Backend kiểm tra expected ticket version, quyền và payload; tính lại policy khi sửa dữ liệu.
4. Với manual assign/reassign: kiểm tra ứng viên và capacity mới trong transaction, có tính việc giải phóng tải cũ khi cùng technician.
5. Reassign đóng assignment cũ, tạo assignment mới, cập nhật status, version, review case, event, notification trong cùng transaction.

**Ngoại lệ:** Người mới không hợp lệ hoặc version đổi → trả 409/422 với lý do; giữ assignment cũ. Không xóa owner rồi mới thử tìm người thay. Override không có quyền “force vượt hard constraint” trong v1.

### 6.6. UC-07/08 — Xử lý đến đóng

**Tiền điều kiện:** Technician đang là owner; requester đúng tài nguyên.  
**Hậu điều kiện:** Ticket có solution, resolution attempt và close event.

1. Technician accept, sau đó start; backend lưu timestamp và event riêng.
2. Cập nhật tiến độ, remaining minutes và comment; comment INTERNAL chỉ người IT có quyền đọc.
3. Nếu cần thông tin, chuyển WAITING_REQUESTER và gửi notification; v1 vẫn giữ capacity reservation và SLA clock.
4. Technician ghi solution và resolve; remaining=0, released load, `resolved_at` được lưu.
5. Requester xác nhận close hoặc phản hồi chưa đạt. Close kết thúc assignment nếu không có reopen đang chờ. Reopen thực hiện theo 5.5, có estimate mới từ phía IT, kiểm tra lại nguồn lực và giữ hạn gốc.

**Ngoại lệ:** Người không phụ trách thao tác → 403; không có solution → 422; gọi resolve lần nữa cùng idempotency key → trả kết quả cũ; gọi start từ CLOSED → 409.

### 6.7. Ma trận ngoại lệ

| Reason code | Phát hiện ở đâu | Hành vi | Helpdesk xử lý |
| --- | --- | --- | --- |
| LOW_SCORE / LOW_MARGIN | NLP gate | REVIEW_REQUIRED | Đọc, sửa, validate hoặc yêu cầu thông tin |
| INCOMPLETE_INFO / OTHER_CATEGORY / POSSIBLE_MULTI_ISSUE | Gate | Chặn auto; giữ ticket | Hỏi thêm; nếu cần tách thành ticket liên kết |
| TEXT_TOO_LONG / NLP_ERROR | NLP | Giữ analysis flag/lỗi; retry có giới hạn hoặc review | Sửa mô tả/tóm tắt thủ công, không che lỗi |
| URGENCY_CONFLICT | Policy | Review impact/urgency | Xác nhận mức phù hợp và lý do |
| CRITICAL / CRITICAL_SIGNAL | API, NLP, policy | Alert ngay; chặn auto thường | Kiểm tra tác động, manual assign/escalate |
| NO_SKILL_CANDIDATE / NO_AVAILABLE_TECH | Filter | QUEUED, review case, notification dedupe | Bố trí người hợp lệ hoặc escalation |
| NO_CAPACITY / DEFERRED_BY_BATCH | Engine | QUEUED; lịch retry; lý do khác nhau | Giảm tải, thay horizon/policy hợp lệ, theo dõi |
| SOLVER_UNKNOWN | Solver | Không dùng nghiệm; retry có giới hạn | Theo dõi, chạy lại hoặc manual assign |
| SOLVER_INFEASIBLE / MODEL_INVALID | Solver | Không commit; ghi lỗi và alert | Kiểm tra dữ liệu/mô hình; không chỉ kết luận thiếu technician |
| SNAPSHOT_STALE | Commit | Bỏ kết quả cũ, retry | Không cần duyệt từng lần retry |
| TECH_UNABLE | Technician | Giữ owner, mở review blocker, reason | Reassign hợp lệ hoặc escalation |
| SLA_RISK / SLA_BREACHED | Monitor, risk check | Warning; nếu chưa giao và policy chặn thì review | Ưu tiên can thiệp; không reset deadline |
| EXISTING_OVERLOAD | Resource update | Không giao thêm, alert | Rà soát estimate/capacity hoặc phân công lại |

Một ticket có nhiều reasons nhưng không cần nhiều notification giống nhau. Review case quản lý theo ticket + reason family + input revision; warning có thể cập nhật mức nghiêm trọng. Escalation là tăng mức xử lý/trách nhiệm giám sát, **không nhất thiết** thay technician; phải ghi action, target và owner hiện tại.

## 14. Phạm vi UI/UX, Knowledge Base, My Approvals và Vendor

### 14.1. Cách dùng platform tham khảo

ManageEngine là platform tham khảo ITSM [T22], không phải phạm vi phải sao chép. Trang KB và approval [T23], [T24] cho thấy các nghiệp vụ có thể tổ chức riêng. Áp dụng vào dự án là lựa chọn thiết kế: dùng queue/list/detail nhất quán, lấy chức năng cần cho luồng điều phối, không thêm toàn bộ catalog/assets/contracts/change/project.

Video HaloITSM do người thực hiện cung cấp được giữ như nguồn gợi ý UI/UX: https://www.youtube.com/watch?v=GautaIkb_lo. Nghiên cứu trước đó đã tham khảo nội dung transcript về portal, queue, KB, approvals và trao đổi Vendor; tài liệu này **không khẳng định đã kiểm chứng hình ảnh từng màn hình video**. Thiết kế dưới đây là đề xuất độc lập, chưa phải mockup Figma hoặc UI đã cài.

### 14.2. Workspace và màn hình

| Workspace | Màn hình lõi | Nội dung và thao tác |
| --- | --- | --- |
| Requester | Tạo ticket, yêu cầu của tôi, chi tiết | Impact/urgency có giải thích; trạng thái, trao đổi công khai, bổ sung, confirm/reopen |
| Technician | Công việc được giao, chi tiết | Priority/SLA/skill cần thiết; accept/start, remaining minutes, comment, solution, unable |
| Supervisor | Queue, review, chi tiết điều phối | Reason chips, evidence NLP, candidates, workload, manual validation, override/reassign/escalate |
| Manager | Tổng hợp tối thiểu, policy | Workload/SLA/run summary; kích hoạt policy version theo quyền |
| Admin | Form/danh sách tối thiểu | User/role/category/skill/capacity/availability config |

Tái sử dụng TicketTable, TicketDetail, CommentPanel, EventTimeline và StatusBadge. Ant Design Table/Form là lựa chọn component [T20], [T21]; chưa cần component library lớn. Năm role không bắt buộc năm dashboard khác nhau.

### 14.3. UI Supervisor

| Queue/tab | Các cột trọng tâm | Action |
| --- | --- | --- |
| Chờ phân công | Priority, deadline, tuổi chờ, candidate count, reason | Xem nguồn lực, điều phối lại, manual assign |
| Ticket cần xem xét | Reason, category suggestion, score/margin, completeness | Xem evidence, sửa/validate, yêu cầu thông tin, escalation |
| Critical và SLA | Impact, mức cảnh báo, owner, due_at | Manual assign/reassign/escalate có reason |
| Lịch sử điều phối | Source, người can thiệp, run status, thời điểm | Xem audit và giải thích |
| Bài viết chờ xuất bản | Tác giả, category, visibility, submitted_at | Xuất bản, yêu cầu sửa, từ chối có lý do; chỉ khi KB đã triển khai |

Chi tiết ticket có khu vực “Thông tin phục vụ điều phối”: output NLP gốc cạnh effective data, source và actor sửa; không ghi score = xác suất. Candidate list ghi rõ người đủ/không đủ điều kiện; nút giao chỉ hoạt động khi đủ điều kiện hiện tại nhưng backend vẫn revalidate.

Không dùng một nút “Approve ticket” cho mọi tình huống. Các action phải thể hiện quyết định: “Xác thực thông tin để hệ thống điều phối”, “Giao cho nhân viên”, “Phân công lại”, “Yêu cầu bổ sung”, “Chuyển cấp xử lý”. Một request có business approval thực sự có thể là phạm vi tương lai; không đồng nhất với review NLP.

### 14.4. Knowledge Base bổ trợ

| Chức năng | V1 bổ trợ | Chưa triển khai |
| --- | --- | --- |
| Tìm kiếm | Title/body keyword đơn giản, category filter; chỉ bài được quyền xem | RAG, chatbot, vector search |
| Đọc | PUBLISHED + visibility cho role tương ứng | Portal công khai Internet |
| Liên kết ticket | Technician gắn bài hướng dẫn đã được phép dùng | Tự lấy mọi bài KB làm evidence NLP |
| Tạo nháp | Copy có chọn lọc từ solution, xóa thông tin người dùng nhạy cảm | Tự viết nội dung bằng LLM |
| Xuất bản | Một cấp Supervisor duyệt; lưu actor/reason | Approval nhiều cấp, workflow designer |
| Visibility | REQUESTER_VISIBLE hoặc IT_INTERNAL; enforce backend | Chỉ ẩn trên UI rồi vẫn trả nội dung API |

Trạng thái bài: DRAFT → PENDING_REVIEW → PUBLISHED; có REJECTED/REVISION_REQUIRED và ARCHIVED nếu cần. Sửa bài published trong v1 có thể chuyển lại draft/pending review, giữ version cũ nếu đã có article_versions. Không để draft hoặc internal solution lọt vào search của requester.

Trong menu, “My Approvals” nếu giữ tên chỉ dành cho công việc phê duyệt thật như KB publication. Queue ngoại lệ nên gọi “Review tickets” hoặc “Ticket cần xem xét”. Các số thống kê không gộp hai queue thành “ticket chưa được duyệt”.

### 14.5. Vendor

Vendor không có account/role/portal trong lõi. Nếu một sự cố cần hỗ trợ ngoài, technician nội bộ vẫn là owner; ghi note liên hệ, mốc chờ và escalation. Danh bạ bổ trợ có thể gồm name, support email/phone, service scope, note. Không tạo module mua sắm, quản lý giá, warranty, contract hay đồng bộ email.

Không chuyển assignment từ technician sang vendor_contact_id: hai loại trách nhiệm khác nhau. V1 chưa có SLA riêng của vendor và không tự pause SLA nội bộ vì chờ vendor.

### 14.6. Acceptance UI

- Requester gửi ticket thật và nhìn trạng thái worker/assignment/review; không chỉ mock dữ liệu.
- Technician nhìn đúng công việc mình, có accept/start/resolve/unable và các trạng thái không thể thao tác.
- Supervisor xem reason, sửa và giao lại có audit; normal ticket không xuất hiện như bắt buộc chờ duyệt.
- Hiển thị loading, empty state, error và version conflict; refetch khi 409.
- Remaining minutes và SLA có đơn vị/múi giờ; màu Critical đi cùng chữ, không chỉ dựa màu.
- Tab/nút theo role; API bảo vệ independently. Không lộ INTERNAL comment qua requester response.
- Pending reopen hiển thị “Chờ xử lý lại”, chặn confirm-close; queue thiếu nguồn lực có lý do và thời điểm cập nhật, không yêu cầu bấm duyệt để worker thử lại.

## Ghi nhận xuất bản tài liệu

- Phiên bản nội dung: `DOCSET-20261014-v1`.
- Ngày/giờ tạo file được ghi ở đầu tài liệu theo UTC+07:00.
- Chưa có số đo thực nghiệm hoặc bằng chứng phần mềm đã chạy trong lần nghiên cứu tài liệu này.

[T01]: https://developers.google.com/optimization/cp/cp_solver "Google OR-Tools — CP-SAT Solver"
[T02]: https://developers.google.com/optimization/assignment/assignment_cp "Google OR-Tools — Assignment with Task Sizes"
[T03]: https://developers.google.com/optimization/cp/cp_tasks "Google OR-Tools — Setting solver limits"
[T04]: https://aclanthology.org/D19-1410/ "Reimers & Gurevych, Sentence-BERT, EMNLP-IJCNLP 2019"
[T05]: https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 "Sentence Transformers — MiniLM multilingual model card"
[T06]: https://www.sbert.net/docs/sentence_transformer/pretrained_models.html "Sentence Transformers — Pretrained Models"
[T07]: https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html "Sentence Transformers — Semantic Textual Similarity"
[T08]: https://fastapi.tiangolo.com/advanced/events/ "FastAPI — Lifespan Events"
[T09]: https://fastapi.tiangolo.com/tutorial/background-tasks/ "FastAPI — Background Tasks"
[T10]: https://docs.sqlalchemy.org/en/20/orm/session_basics.html "SQLAlchemy 2.0 — Session Basics"
[T11]: https://docs.sqlalchemy.org/en/20/orm/session_transaction.html "SQLAlchemy 2.0 — Transactions and Connection Management"
[T12]: https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html "MySQL 8.4 — Locking Reads"
[T13]: https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html "MySQL 8.4 — Transaction Isolation Levels"
[T14]: https://dev.mysql.com/doc/refman/8.4/en/create-table-generated-columns.html "MySQL 8.4 — CREATE TABLE and Generated Columns"
[T15]: https://dev.mysql.com/doc/refman/8.4/en/create-index.html "MySQL 8.4 — CREATE INDEX"
[T16]: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/ "FastAPI — OAuth2, password hashing and JWT"
[T17]: https://alembic.sqlalchemy.org/en/latest/tutorial.html "Alembic — Tutorial"
[T18]: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html "scikit-learn — GroupShuffleSplit"
[T19]: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html "scikit-learn — f1_score"
[T20]: https://ant.design/components/table/ "Ant Design — Table"
[T21]: https://ant.design/components/form/ "Ant Design — Form"
[T22]: https://www.manageengine.com/products/service-desk/itsm/itsm-software.html "ManageEngine — ITSM platform"
[T23]: https://www.manageengine.com/products/service-desk/self-service/it-knowledge-base-software.html "ManageEngine — IT knowledge base software"
[T24]: https://help.servicedeskplus.com/requests/submit-for-approval.html "ManageEngine — Submit for Approval"
