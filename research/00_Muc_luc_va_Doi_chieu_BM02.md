# Mục lục, đối chiếu BM02 và căn cứ nghiên cứu

**Bộ tài liệu:** IT Helpdesk — Nghiệp vụ và thiết kế kỹ thuật  
**Đề tài:** Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc  
**Sinh viên:** Nguyễn Quang Minh — A44189  
**Giảng viên hướng dẫn:** Nguyễn Trung Thực  
**Phiên bản:** 1.0 — DOCSET-20261014-v1  
**Ngày, giờ tạo nội dung file:** 14/10/2026, 21:14:12 (UTC+07:00; Asia/Barnaul)  
**Timestamp ISO 8601:** `2026-10-14T21:14:12+07:00`  
**Trạng thái:** Thiết kế để triển khai, chưa phải kết quả đã cài đặt/thực nghiệm.  
**Căn cứ:** BM02 bản cập nhật 14/10/2026, version 1; kế hoạch đã chuẩn bị và các điều chỉnh mới nhất.

**Bổ sung chỉ dẫn ngày 17/10/2026:** File 01 được bổ sung phân tích BA; file 02/05 đồng bộ queue, correction, reopen và acceptance. [File 09](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) cụ thể hóa công nghệ/thiết kế PoC trên cùng scope. Đây là đề xuất triển khai, không phải kết quả cài đặt. File 07 chưa chốt nên không được dùng làm căn cứ. Bộ lab 08 không thay thế thiết kế chính; constraint mới chờ duyệt trong lab 10 không được đưa vào v1.

**Giới hạn đối chiếu hiện tại:** Bản thư mục kiểm tra ngày 17/10/2026 chưa có file 06 và hai DOCX gốc nêu ở mục 0. Những câu ghi nhận đã đọc BM02/nghiên cứu ở bản ngày 14/10 bên dưới là lịch sử của bộ tài liệu, không phải bằng chứng đã đọc lại nguồn gốc trong lần bổ sung này.

## Danh mục các file

Mỗi file có ngày/giờ tạo nội dung riêng. Cùng mã DOCSET bảo đảm đây là một bộ thiết kế; mốc giờ ở header là thời điểm tạo từng file trong lần xuất này, không phải ngày tạo đề cương gốc hoặc thời điểm hoàn thành phần mềm. Các số mục kỹ thuật được giữ xuyên suốt để đối chiếu giữa file.

| Số | File Markdown | Nội dung |
| --- | --- | --- |
| 0 | [00_Muc_luc_va_Doi_chieu_BM02.md](00_Muc_luc_va_Doi_chieu_BM02.md) | Mục lục, đối chiếu BM02 và căn cứ nghiên cứu |
| 1 | [01_Nghiep_vu_Use_Case_UI_UX.md](01_Nghiep_vu_Use_Case_UI_UX.md) | Nghiệp vụ, Use Case và phạm vi UI/UX |
| 2 | [02_Kien_truc_Du_lieu_API.md](02_Kien_truc_Du_lieu_API.md) | Kiến trúc, worker, dữ liệu, transaction và API |
| 3 | [03_NLP_Service.md](03_NLP_Service.md) | Thiết kế NLP Service |
| 4 | [04_Assignment_Engine_OR_Tools.md](04_Assignment_Engine_OR_Tools.md) | Assignment Engine và mô hình OR-Tools |
| 5 | [05_Kiem_thu_Thuc_nghiem_Tien_do.md](05_Kiem_thu_Thuc_nghiem_Tien_do.md) | Baseline, kiểm thử, thực nghiệm, timeline và bàn giao |
| 6 | [06_BM02_Nguyen_van_Doi_chieu.md](06_BM02_Nguyen_van_Doi_chieu.md) | BM02 nguyên văn trích xuất để đối chiếu |
| 9 | [09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) | Stack, deployment local, contract, worker, persistence và nghiệm thu PoC; bổ sung 17/10/2026 |

**Thứ tự đọc:** 00 → 01 → 03 và 04 → 02 → 05; dùng 06 để kiểm tra BM02. Người triển khai backend nên đọc đồng thời contract NLP/engine và transaction trong 02. Source references [T01]–[T24] mở trực tiếp nguồn chính thức; bản danh mục đầy đủ ở mục 20 của file này.

**Điểm cần chú ý:** Giữ timeline 12 tuần như BM02; mốc chức năng tối thiểu cuối tuần 9. Rubric trước có lỗi cộng: các phần lõi cộng thành 75/100, vẫn đáp ứng yêu cầu ≥70%; xem mục 17 trong file 05. Ngưỡng, trọng số, SLA và duration là đề xuất cần validation; schema chưa được audit với DB thực.

## 0. Cách sử dụng và căn cứ thống nhất

Tài liệu này cụ thể hóa BM02 vừa cập nhật và kế hoạch triển khai đã chuẩn bị thành yêu cầu nghiệp vụ, hợp đồng dữ liệu, mô hình phân công, thiết kế tích hợp và bộ tiêu chí kiểm tra. Có thể dùng làm căn cứ viết đặc tả Use Case, UML, ERD, migration, backend, frontend và chương thực nghiệm.

Hai tài liệu đầu vào đã được đọc đầy đủ:

1. `BM-02_De_cuong_chi_tiet_A44189_v2.docx`, bản cập nhật ngày 14/10/2026, phiên bản 1: căn cứ chính về tên đề tài, mục tiêu, phạm vi, phương pháp, sản phẩm và timeline.
2. `Ke_hoach_IT_Helpdesk_NLP_OR_Tools_8_tuan.docx`: kế thừa thứ tự ưu tiên hai prototype khó, rubric 70%, các kịch bản và nguyên tắc thu hẹp phạm vi. **Timeline trong tài liệu này dùng khung 12 tuần của BM02, giữ nguyên các nhóm 1-2, 3-4, 5-6, 7-8, 9, 10, 11, 12 theo yêu cầu mới nhất.** Không đổi thành lịch 8 tuần còn lại và không tự suy ra ngày bắt đầu tuần 1.

File `06_BM02_Nguyen_van_Doi_chieu.md` giữ nguyên nội dung văn bản trích xuất của BM02 để tra cứu. Các phần thiết kế bên dưới giải thích cách hiện thực hóa nội dung đó, không sửa BM02.

### 0.1. Ba mức thông tin

| Nhãn | Ý nghĩa |
| --- | --- |
| Đã thống nhất | Có trong BM02 hoặc quyết định của người thực hiện: NLP + OR-Tools, auto assignment, năm vai trò, ngoại lệ do Helpdesk xử lý |
| Đề xuất triển khai v1 | Quyết định kỹ thuật cụ thể để bắt đầu: tên enum, API, bảng dữ liệu, cách gom batch, đơn vị phút, worker đọc MySQL |
| Cần đo hoặc xác nhận | Ngưỡng NLP, trọng số, SLA, thời lượng từng loại việc, mức kỹ năng và dữ liệu nghiệp vụ thực tế |

Mọi con số cấu hình mẫu trong tài liệu là **giá trị khởi đầu cho prototype**, không phải số đo thật hay quy định của doanh nghiệp. Schema là thiết kế mục tiêu cần đối chiếu cơ sở dữ liệu hiện có trước migration; chưa có bằng chứng đã kiểm tra schema thực đang chạy. Các ví dụ JSON, SQL và pseudocode minh họa hợp đồng thiết kế, chưa phải phần mềm đã được kiểm thử.

### 0.2. Nguyên tắc không được thay đổi khi viết tài liệu hoặc code

- NLP hiểu ticket; Assignment Engine và OR-Tools chọn technician.
- OR-Tools là bộ giải tối ưu hóa có ràng buộc, không phải mô hình học máy. Tên đề tài đã bỏ cụm “tối ưu hóa”, nhưng nội dung kỹ thuật vẫn dùng đúng thuật ngữ này.
- Ticket bình thường được tự giao khi đủ điều kiện. Helpdesk không duyệt từng assignment thông thường.
- Kỹ năng tối thiểu, availability, capacity và một người phụ trách chính là điều kiện bắt buộc; điểm số tốt không bù được vi phạm điều kiện.
- Priority cuối cùng do policy kết hợp impact và urgency; NLP chỉ gợi ý urgency và dấu hiệu cần kiểm tra.
- Điểm tương đồng không phải xác suất phân loại đúng. Mốc 70% chức năng không phải accuracy 70%.
- Lập mô hình cho một nhóm ticket. Các assignment đang hiệu lực không bị tự động đổi mỗi lần chạy.
- SLA risk là ước lượng trong v1; chưa có bộ lập lịch chi tiết để bảo đảm thời điểm hoàn thành.
- Knowledge Base là phần bổ trợ; review ngoại lệ và phê duyệt bài viết là hai nghiệp vụ khác nhau. Vendor không thuộc phần lõi bắt buộc.

## 1. Ma trận bám sát BM02 và định hướng nghiên cứu

| Nội dung BM02 | Cụ thể hóa trong tài liệu này | Bằng chứng cần có khi hoàn thành |
| --- | --- | --- |
| Lý do chọn đề tài: yêu cầu đồng thời, năng lực và tải khác nhau | Bài toán batch assignment; workload theo phút; một bộ phận IT nội bộ | Demo kỹ năng hiếm và hai ticket cạnh tranh nguồn lực |
| Năm vai trò, quyền kiểm tra tại backend | Mục 3, 6, 13 và 14 | Tài khoản demo theo vai trò; kiểm tra quyền và phạm vi ticket |
| NLP pretrained tiếng Việt, không bắt buộc huấn luyện | Mục 8; embedding + tập tham chiếu + skill mapping + gate | Model revision, reference set, đầu ra thật và phép đo NLP |
| Priority kết hợp impact/urgency | Mục 4 và 8 | Ma trận policy có version, dấu vết sửa thủ công |
| OR-Tools, biến quyết định, constraint, objective | Mục 9 | Code CP-SAT, snapshot, solver status, nghiệm và kiểm tra lại |
| Auto assignment và human-in-the-loop | Mục 5, 6 và 10 | Normal case không cần duyệt; exception queue có lý do và audit |
| MySQL, SQLAlchemy, transaction, gọi lặp | Mục 10, 11 và 13 | Một assignment hiệu lực; không vượt capacity khi cạnh tranh |
| SLA cảnh báo và giới hạn lập lịch | Mục 4, 9, 12 và 16 | Deadline, warning; kết quả SLA được ghi là mô phỏng nếu dùng dữ liệu giả lập |
| Knowledge Base cơ bản, duyệt một cấp sau lõi | Mục 14 | Bài nháp, visibility, liên kết ticket; tách queue xuất bản |
| Đối chứng bốn baseline | Mục 15 và 16 | Cùng policy, seed, snapshot, thứ tự xử lý, kết quả có thể tái lập |
| Bộ dữ liệu tách biệt, tránh leakage | Mục 8 và 16 | Group split, manifest và bộ test khóa trước đánh giá |
| Timeline 12 tuần; ≥70% cuối tuần 9 | Mục 17 và 18 | Checklist có bằng chứng; không chỉ tính số màn hình hoặc số dòng code |
| Cấu trúc năm chương, bàn giao | Mục 19 và file 06 | Báo cáo, source, migration, dữ liệu, hướng dẫn, slide, demo |

### 1.1. Câu hỏi nghiên cứu và giả thuyết kiểm chứng

| Mã | Câu hỏi | Cách kiểm chứng |
| --- | --- | --- |
| RQ-01 | NLP pretrained có chuyển mô tả tiếng Việt thành category và skill đủ dùng cho điều phối không? | Accuracy, macro-F1, skill precision/recall và phân tích lỗi trên test tách biệt |
| RQ-02 | Gate chọn score và margin tạo ra quan hệ thế nào giữa coverage tự động và lỗi đầu vào? | Thử ngưỡng trên validation; giữ cố định trước test; báo coverage và selective error |
| RQ-03 | Phân công theo batch có lợi trong tình huống kỹ năng chồng lấn và capacity hữu hạn không? | So với bốn baseline, đặc biệt kịch bản kỹ năng hiếm; đo coverage theo priority và tính hợp lệ |
| RQ-04 | Xét skill, tải sau giao và SLA risk thay đổi phương án thế nào? | Thử cấu hình và ablation có kiểm soát trên tập phát triển; đánh giá cấu hình đã khóa |
| RQ-05 | Can thiệp của Helpdesk có giải quyết được ngoại lệ mà vẫn giữ tính nhất quán không? | Kiểm thử review, override, reassign, nguồn lực đổi và gọi lặp |

Giả thuyết là OR-Tools **có thể** tốt hơn một số baseline ở một số điều kiện nguồn lực, không giả định luôn thắng mọi chỉ số. Phần nghiên cứu gồm mô hình hóa, thử nghiệm và phân tích giới hạn; việc sử dụng một thư viện chưa tự chứng minh hiệu quả.

## 2. Kết quả nghiên cứu kỹ thuật và quyết định thiết kế

Các nguồn [T01]–[T24] ở mục 20 đã được kiểm tra ngày 14/10/2026. Cột quyết định là thiết kế đề xuất của dự án, không phải tính năng được các nguồn bảo đảm cho bài toán này.

| Chủ đề | Kết luận từ nguồn chính thức | Quyết định cho dự án |
| --- | --- | --- |
| CP-SAT [T01] | Ràng buộc dùng số nguyên; phân biệt OPTIMAL, FEASIBLE, INFEASIBLE, MODEL_INVALID, UNKNOWN | Thời lượng theo phút nguyên; scale hệ số; chỉ đọc nghiệm ở hai trạng thái có nghiệm |
| Assignment with Task Sizes [T02] | Ví dụ phân công có kích thước công việc và giới hạn nguồn lực | Mở rộng thêm skill, availability, active count, queue chưa giao và penalty theo priority |
| Solver limit [T03] | Có thể giới hạn thời gian giải | Cấu hình time limit, ghi status và thời gian; chưa yêu cầu luôn chứng minh tối ưu |
| Sentence-BERT [T04] | Embedding câu có thể được so sánh bằng cosine | Dùng embedding cho category matching, xây pipeline phân loại riêng |
| Model card [T05] | MiniLM đa ngôn ngữ nêu license Apache 2.0, vector 384 chiều, cấu hình max sequence 128 token | Ứng viên ban đầu; kiểm tra token bằng tokenizer, không cắt thầm nội dung |
| Multilingual models [T06] | Danh sách ngôn ngữ có `vi` | Cần đánh giá ticket tiếng Việt của đề tài; hỗ trợ ngôn ngữ không đồng nghĩa accuracy tốt trong IT Helpdesk |
| Similarity API [T07] | Thư viện hỗ trợ tính tương đồng embedding | Cache embedding câu tham chiếu; dùng NumPy cho tập nhỏ, chưa cần vector DB |
| FastAPI lifespan [T08] | Có cơ chế nạp và giải phóng tài nguyên quanh vòng đời ứng dụng | Nạp model một lần ở tiến trình thực hiện NLP, không tải lại theo từng request |
| BackgroundTasks [T09] | Task chạy sau phản hồi; tài liệu đề cập công cụ khác cho tính toán nặng | Job nghiệp vụ lưu trong MySQL; một worker xử lý tuần tự; BackgroundTasks chỉ là tiện ích, không làm nguồn queue bền vững |
| SQLAlchemy [T10], [T11] | Session có phạm vi transaction; Session per thread, AsyncSession per task | Session riêng cho API/worker; transaction ngắn; không chia sẻ Session giữa các thread |
| MySQL locking [T12], [T13] | InnoDB hỗ trợ locking read và transaction isolation | `FOR UPDATE` khi lưu; một dispatch state row để tuần tự hóa thay đổi tài nguyên v1 |
| Generated column và UNIQUE [T14], [T15] | Có thể index generated column; UNIQUE cho phép nhiều NULL | Chốt unique guard cho assignment đang hiệu lực; kiểm tra migration trên đúng MySQL đã chọn |
| JWT [T16] | JWT là token ký, có thời hạn; ví dụ kết hợp password hashing | JWT + RBAC và quyền theo tài nguyên; không coi việc ẩn nút UI là phân quyền |
| Alembic [T17] | Migration phiên bản hóa schema | Rà soát DB cũ rồi thêm migration có kiểm tra, không ghi đè schema theo suy đoán |
| scikit-learn [T18], [T19] | Có group-based split và F1 multiclass/multilabel | Tách nhóm sự cố; dùng macro-F1 category, micro/macro-F1 skills; ghi support |
| Ant Design [T20], [T21] | Có Table, Form, validation và cơ chế UI tương ứng | Tái sử dụng list/detail và form theo quyền; backend vẫn kiểm tra mọi dữ liệu |
| ManageEngine [T22], [T23], [T24] | Platform có phạm vi ITSM rộng; KB và approval được mô tả riêng | Học cách tổ chức queue và KB; chỉ chọn chức năng phục vụ điều phối nội bộ |

### 2.1. Các quyết định kiến trúc cần giữ trong repository

| Mã | Quyết định | Lý do | Khi nào xem xét lại |
| --- | --- | --- | --- |
| ADR-01 | Modular monolith FastAPI, NLP và engine tách interface | Một người triển khai; dễ kiểm thử, ít hạ tầng | Có nhu cầu scale hoặc vòng đời triển khai độc lập |
| ADR-02 | Một worker điều phối đọc job MySQL | Có queue bền vững, dễ phục hồi và giảm giải trùng | Cần nhiều worker và đã có kiểm thử lease/concurrency |
| ADR-03 | CP-SAT theo nhóm ready tickets, assignment cũ cố định | Thể hiện bài toán phân bổ nguồn lực thực sự | Nghiên cứu lịch xử lý chi tiết ở giai đoạn sau |
| ADR-04 | Workload theo phút còn lại; active count là giới hạn phụ | Hai ticket không nhất thiết cùng lượng việc | Có đủ dữ liệu để ước lượng thời lượng tốt hơn |
| ADR-05 | Skill do quản lý xác nhận, required skill từ taxonomy/rule | Không để NLP tự đánh giá năng lực con người | Có rubric lịch sử đủ tin cậy và mục tiêu nghiên cứu bổ sung |
| ADR-06 | Priority theo impact × urgency, gate có manual validation | Tránh suy ra tác động chỉ từ câu mô tả | Có policy thực tế khác được xác nhận |
| ADR-07 | SLA clock liên tục 24/7 trong v1, không tự pause | Tính deadline rõ, dễ tái lập | Cần SLA theo lịch làm việc, ngày nghỉ, pause có policy |
| ADR-08 | Global dispatch version + transaction + unique assignment guard | Ưu tiên tính đúng trong quy mô nhỏ | Khi điểm nghẽn thật xuất hiện và có phép đo |
| ADR-09 | KB bổ trợ, Vendor không nằm trong lõi | Giữ thời gian cho NLP, engine và thực nghiệm | Sau khi đạt các gate 70% |

ADR-07 là **giả định triển khai**, chưa phải chính sách đã được một doanh nghiệp xác nhận. Availability của technician theo ca và SLA clock là hai khái niệm độc lập; ticket ngoài ca vẫn có thể đến hạn.

## 20. Nguồn tham khảo đã kiểm tra

Ngày truy cập nghiên cứu: **14/10/2026**. Tài liệu kỹ thuật dựa trên nguồn chính thức và bài báo gốc. Version trên website có thể thay đổi; lúc triển khai ghi package versions thực trong lockfile/environment, không suy ra “latest” từ ngày truy cập.

| Mã | Nguồn | Dùng cho |
| --- | --- | --- |
| T01 | [Google OR-Tools — CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver) | Integer constraints và solver status |
| T02 | [Google OR-Tools — Assignment with Task Sizes](https://developers.google.com/optimization/assignment/assignment_cp) | Phân công và capacity theo lượng việc |
| T03 | [Google OR-Tools — Setting solver limits](https://developers.google.com/optimization/cp/cp_tasks) | Time limit |
| T04 | [Reimers & Gurevych, Sentence-BERT, EMNLP-IJCNLP 2019](https://aclanthology.org/D19-1410/) | Cơ sở sentence embeddings; pp. 3982–3992 |
| T05 | [Sentence Transformers — MiniLM multilingual model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | License, architecture, vector size và max sequence |
| T06 | [Sentence Transformers — Pretrained Models](https://www.sbert.net/docs/sentence_transformer/pretrained_models.html) | Multilingual và vi |
| T07 | [Sentence Transformers — Semantic Textual Similarity](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html) | Similarity usage |
| T08 | [FastAPI — Lifespan Events](https://fastapi.tiangolo.com/advanced/events/) | Model/resource lifecycle |
| T09 | [FastAPI — Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) | Task sau response và giới hạn triển khai |
| T10 | [SQLAlchemy 2.0 — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) | Session scope và concurrency |
| T11 | [SQLAlchemy 2.0 — Transactions and Connection Management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html) | Transaction patterns |
| T12 | [MySQL 8.4 — Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html) | FOR UPDATE và queue claim |
| T13 | [MySQL 8.4 — Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html) | Snapshot và locking read |
| T14 | [MySQL 8.4 — CREATE TABLE and Generated Columns](https://dev.mysql.com/doc/refman/8.4/en/create-table-generated-columns.html) | Generated key |
| T15 | [MySQL 8.4 — CREATE INDEX](https://dev.mysql.com/doc/refman/8.4/en/create-index.html) | UNIQUE và NULL semantics |
| T16 | [FastAPI — OAuth2, password hashing and JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) | Authentication |
| T17 | [Alembic — Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | Versioned migrations |
| T18 | [scikit-learn — GroupShuffleSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html) | Group split và seed |
| T19 | [scikit-learn — f1_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html) | Multiclass/multilabel F1 |
| T20 | [Ant Design — Table](https://ant.design/components/table/) | Ticket/queue list |
| T21 | [Ant Design — Form](https://ant.design/components/form/) | Data entry/validation UX |
| T22 | [ManageEngine — ITSM platform](https://www.manageengine.com/products/service-desk/itsm/itsm-software.html) | Platform tham khảo, phạm vi ITSM rộng |
| T23 | [ManageEngine — IT knowledge base software](https://www.manageengine.com/products/service-desk/self-service/it-knowledge-base-software.html) | KB scope tham khảo |
| T24 | [ManageEngine — Submit for Approval](https://help.servicedeskplus.com/requests/submit-for-approval.html) | Phân biệt approval với review |

BM02 còn có ITIL 4 (AXELOS, 2019) và ISO/IEC 20000-1:2018 làm nền tảng dự kiến. Nhiệm vụ này chưa đọc toàn bộ hai tài liệu đó; không đưa các yêu cầu chuẩn chi tiết hoặc tuyên bố hệ thống đã đạt chứng nhận/tuân thủ toàn diện. Danh sách tham khảo gốc của BM02 được giữ trong file căn cứ.

## Các mục được tham chiếu ở file khác

- Mục 3: [01_Nghiep_vu_Use_Case_UI_UX.md](01_Nghiep_vu_Use_Case_UI_UX.md)
- Mục 4: [01_Nghiep_vu_Use_Case_UI_UX.md](01_Nghiep_vu_Use_Case_UI_UX.md)
- Mục 5: [01_Nghiep_vu_Use_Case_UI_UX.md](01_Nghiep_vu_Use_Case_UI_UX.md)
- Mục 8: [03_NLP_Service.md](03_NLP_Service.md)
- Mục 9: [04_Assignment_Engine_OR_Tools.md](04_Assignment_Engine_OR_Tools.md)
- Mục 10: [02_Kien_truc_Du_lieu_API.md](02_Kien_truc_Du_lieu_API.md)
- Mục 14: [01_Nghiep_vu_Use_Case_UI_UX.md](01_Nghiep_vu_Use_Case_UI_UX.md)
- Mục 15: [05_Kiem_thu_Thuc_nghiem_Tien_do.md](05_Kiem_thu_Thuc_nghiem_Tien_do.md)
- Mục 17: [05_Kiem_thu_Thuc_nghiem_Tien_do.md](05_Kiem_thu_Thuc_nghiem_Tien_do.md)
- Mục 19: [05_Kiem_thu_Thuc_nghiem_Tien_do.md](05_Kiem_thu_Thuc_nghiem_Tien_do.md)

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
