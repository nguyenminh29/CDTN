# Chương 2. Cơ sở lý thuyết và công nghệ

## 2.1. Điều phối hỗ trợ CNTT và vai trò con người

Trong mô hình của chuyên đề, tiếp nhận, phân loại, phân công, xử lý, xác nhận và giám sát là các trách nhiệm khác nhau. Requester cung cấp vấn đề và ảnh hưởng; technician xử lý công việc được giao; Supervisor giải ngoại lệ; Manager xác nhận nguồn lực/policy và xem tổng hợp; Administrator quản trị kỹ thuật. Phân công tự động giảm nhu cầu ra quyết định thường lệ khi đủ dữ liệu, nhưng không loại bỏ trách nhiệm xử lý thông tin mơ hồ hoặc sự cố Critical. Đây là lựa chọn thiết kế trong [research 01](../../../research/01_Nghiep_vu_Use_Case_UI_UX.md).

Review ticket là kiểm tra dữ liệu/ngoại lệ phục vụ điều phối. Nó không đồng nghĩa với business approval, duyệt bài KB hoặc quyền vượt constraint. Manual validation chỉ thay cách xác nhận thông tin của đúng revision/effective data; manual assign vẫn phải kiểm tra người nhận và nguồn lực. Chuyên đề chưa đo thời gian xử lý review của con người nên không gán lợi ích SLA cho cơ chế này chỉ từ việc có màn hình và test PASS.

ITIL 4 và ISO/IEC 20000-1:2018 từng xuất hiện trong định hướng BM02 qua bộ research, nhưng P10-01 không đọc toàn văn hai tài liệu đó. Báo cáo không suy diễn điều khoản hoặc tuyên bố chứng nhận/tuân thủ toàn diện. Căn cứ nghiệp vụ cụ thể của prototype là bộ research đã xác nhận, không phải một quy trình doanh nghiệp được khảo sát độc lập.

## 2.2. Sentence embedding và category matching

Sentence-BERT nghiên cứu biểu diễn câu thành vector để so sánh ngữ nghĩa bằng cosine. Đây là nền tảng phương pháp biểu diễn; kết quả của bài báo không phải accuracy cho ticket tiếng Việt của chuyên đề. [S01 — Reimers và Gurevych, 2019](https://aclanthology.org/D19-1410/).

Ứng viên được pin là `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. Model card công bố embedding 384 chiều, max sequence 128 token và license Apache-2.0. Nó là mô hình embedding, không phải bộ phân loại Helpdesk đã huấn luyện sẵn. [S02 — Model card chính thức](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).

Tài liệu Sentence Transformers mô tả quy trình encode rồi tính similarity giữa các biểu diễn. [S03 — Semantic Textual Similarity](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html). Chuyên đề cụ thể hóa thành max-reference theo [research 03, mục 8](../../../research/03_NLP_Service.md): với vector chuẩn hóa, điểm của category là tích vô hướng lớn nhất tới các reference thuộc category đó.

\[
q_c(t)=\max_{r\in R_c}e(t)^Te(r),\qquad c_1=\arg\max_c q_c(t),\qquad m=s_1-s_2.
\]

`s2` là điểm category chuyên môn đứng thứ hai; hai reference cùng category không được dùng để tạo margin. Reference lấy từ dev, cache theo model/reference/preprocess. Chuyên đề không fine-tune model và không gọi dev là tập huấn luyện trọng số. `OTHER` là route fallback khi không đủ bằng chứng; một score cosine cao cũng không chứng minh ticket nằm trong taxonomy. Score và margin không phải xác suất đúng đã hiệu chuẩn.

Preprocessing giữ dấu tiếng Việt, phủ định, mã lỗi và thuật ngữ. Input là title/description tại thời điểm tiếp nhận, không gồm solution hoặc comment tương lai. Token được đếm bằng tokenizer của revision đã pin. Nội dung quá dài có flag/review; encode phần rút gọn để gợi ý không được dùng để âm thầm cho auto.

## 2.3. Skill, policy và information gate

Required skill phải thuộc catalog và có `min_level`, `mandatory`, `importance`, `source`, `evidence`. Requirement đến từ category/task policy và rule có ngữ cảnh, không phải mọi skill của category đều bắt buộc. Mức kỹ năng technician theo rubric 1–5, thiếu kỹ năng tương đương mức 0. Không dùng similarity của ticket để suy ra năng lực con người.

Policy version xác định priority từ impact/urgency, requirement, estimate và SLA. Urgency suggestion có evidence từ rule, còn impact do người khai báo/xác minh; không suy ảnh hưởng chỉ từ chức danh. SLA tính từ `created_at`, không từ lúc giao. Số phút SLA/estimate và trọng số là cấu hình prototype, chưa phải thống kê doanh nghiệp.

Gate theo [research 03/09](../../../research/09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) yêu cầu score/margin, completeness, policy hợp lệ và không còn blocker. Xác thực thủ công hợp lệ cho effective data hiện hành có thể thay phần tin cậy NLP; Critical/P1 vẫn khỏi auto thường. Ngưỡng `0,75/0,12` được chọn trong validation rồi khóa. Nhận nhiều hơn có thể tăng coverage nhưng tăng lỗi; nhận rất ít tạo chi phí review và điểm nghẽn downstream. Cần báo cả hai phía thay vì chỉ đọc tỷ lệ lỗi trong tập được chọn.

## 2.4. Phân công theo batch bằng CP-SAT

OR-Tools CP-SAT sử dụng mô hình số nguyên và trả các trạng thái phân biệt nghiệm hợp lệ, nghiệm tối ưu, vô nghiệm được chứng minh, model lỗi và trạng thái chưa xác định. `FEASIBLE` không được gọi là tối ưu. [S04 — CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver). Ví dụ assignment with task sizes của Google giới hạn tổng kích thước việc mỗi người nhận; đây là cơ sở đối chiếu capacity. [S05 — Assignment with Task Sizes](https://developers.google.com/optimization/assignment/assignment_cp).

Mô hình cụ thể sau thuộc thiết kế của dự án [research 04, mục 9](../../../research/04_Assignment_Engine_OR_Tools.md). Với ticket chưa có owner \(i\), technician \(j\), duration \(d_i\), residual minutes \(c_j\) và slots \(b_j\), dùng biến nhị phân giao việc \(x_{ij}\) và chưa giao \(u_i\):

\[
\sum_jx_{ij}+u_i=1;\qquad \sum_id_ix_{ij}\le c_j;\qquad \sum_ix_{ij}\le b_j.
\]

Chỉ tạo cặp đủ tài khoản/role, bộ phận, skill bắt buộc và availability. Phải kiểm tổng batch dù từng cặp riêng lẻ đủ phút. Existing assignments không nằm trong tập quyết định, nhưng remaining và active count của chúng vẫn trừ vào nguồn lực. Residual clamp bằng 0 khi overload để dữ liệu cũ vượt tải không làm cả mô hình vô nghiệm vô lý. Vì có `u_i`, all-unassigned là phương án hợp lệ; không dùng `INFEASIBLE` làm tên gọi chung cho thiếu người.

Với fit kỹ năng có trọng số, skill cost là `round(1000*(1-fit))`. Tải sau giao \(L_j=l_j+\sum_i d_ix_{ij}\), còn \(z\) chặn trên tỷ lệ tải lớn nhất qua `Q*L_j <= h_j*z`, với `Q=1000`. Dùng tổng tải đơn thuần không đủ mô tả cân bằng vì tổng duration có thể là hằng số giữa các phương án giao hết việc.

\[
U=\sum_i p_i u_i;\quad
V=\alpha\sum_{ij}s_{ij}x_{ij}+\beta z+\gamma\sum_{ij}p_i r_{ij}x_{ij};\quad
\min F=(V_{max}+1)U+V.
\]

`Vmax` được tính từ bound miền, không chọn một M lớn tùy ý. Cấu hình frozen dùng alpha/beta/gamma = 1/2/2; P2/P3/P4 = 9/3/1. Điều này ưu tiên giảm weighted unassigned trong nghiệm tối ưu, chưa bảo đảm raw assigned cao nhất hoặc ưu tiên tuyệt đối theo tier. Cần kiểm overflow, bound và optimum với oracle độc lập trên case đủ nhỏ.

Risk pairwise so backlog/duration với phút khả dụng đến deadline, được scale về cost; nó là proxy. Queue projection sau solve có thể phát hiện rủi ro mới, đưa ticket review rồi rebuild tối đa hai lần. Đó là hậu kiểm của pipeline, không phải deadline hard constraint. Vì vậy `OPTIMAL` của mỗi lần solve không chứng minh coverage sau projection/rebuild tốt nhất; phản ví dụ ở Chương 4 minh họa giới hạn này.

## 2.5. Transaction, idempotency và công việc bền vững

MySQL locking reads giữ lock trong transaction; commit hoặc rollback giải phóng lock. [S06 — MySQL 8.4 Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html). SQLAlchemy cung cấp context `Engine.begin()` cho một connection/transaction, commit khi block hoàn tất và rollback khi lỗi. [S07 — Engines and Connections](https://docs.sqlalchemy.org/en/20/core/connections.html). Source hiện hành sử dụng SQLAlchemy Core/Connection, không mô tả thành ORM Session đang được dùng ở mọi nơi.

Protocol dự án lock state chung, ticket ID tăng, technician ID tăng rồi assignment rows. Snapshot đọc ngắn kết thúc trước NLP/solver; commit dùng locking read và dữ liệu mới. Global dispatch version chặn stale do dữ liệu đổi; thời gian trôi không tăng version nên còn phải tính lại ca/capacity/SLA sau lock. Mutation, event, notification, receipt và version cùng transaction tránh thông báo “đã giao” khi assignment chưa commit.

Generated column của MySQL có biểu thức tính từ cột khác. [S08 — Generated Columns](https://dev.mysql.com/doc/refman/8.4/en/create-table-generated-columns.html). Thiết kế dự án dùng `active_ticket_id = CASE WHEN ended_at IS NULL THEN ticket_id ELSE NULL END` cùng UNIQUE để bảo vệ một assignment hiệu lực; lịch sử assignment vẫn giữ. Alembic quản lý chuỗi migration quan hệ; [S09 — Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html). Bản này đối chiếu `schema_v1 → p4_001 → p4_002`, không sửa migration lịch sử.

FastAPI `BackgroundTasks` thực hiện việc sau response; tài liệu nêu riêng các cân nhắc khi tính toán nặng. [S10 — Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/). Quyết định lưu job trong MySQL là thiết kế riêng để ticket và job commit cùng nhau, có lease/retry/ACK. Tài liệu FastAPI không được viện dẫn như bằng chứng rằng queue dự án tự bền vững hoặc phải bổ sung broker.

## 2.6. Đối chứng và phương pháp đo

Bốn baseline là Random, Round-Robin, Least-Workload theo phút và Skill-Greedy. Chúng dùng cùng snapshot, information gate hoặc gold, policy, skill/ca, residual minutes/slots, order và validator. Thứ tự ticket là priority, deadline, created, ID; tie/PRNG/cursor được pin và giữ qua batch trong một simulation. Random seeds 0–9 đo biến thiên lựa chọn trên cùng dữ liệu, không thay dữ liệu độc lập.

F1 là `2TP/(2TP+FP+FN)`; micro gộp các count, macro lấy trung bình không trọng số theo lớp. [S11 — f1_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html). Báo cáo dùng sáu lớp đã khóa, giữ support, null-gold và count; không thay routed category bằng raw ranking để làm đẹp accuracy. Precision skill cao trên ít prediction phải được đọc cùng recall và số gold skills.

Chia theo nhóm cần tránh paraphrase cùng incident xuất hiện ở nhiều split. Tài liệu GroupShuffleSplit lưu ý tỷ lệ nhóm khác tỷ lệ mẫu, và các lần split ngẫu nhiên có thể overlap. [S12 — GroupShuffleSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html). Dataset của dự án có manifest/assertion nhóm riêng; không nhận việc biết tên công cụ là bằng chứng đã hết leakage.

Engine báo raw/weighted coverage, fit trên assigned, util max/std/range cùng eligible population, runtime/status và mọi unassigned reason. SLA mô phỏng dùng finish/deadline và tất cả due ticket còn nhu cầu, kể cả review/queued/chưa xong. `0/0` là null; waiting của assigned và tuổi chờ censored của pending tách riêng. Mean/population std theo đúng scenario/suite/simulation, không coi std qua seed là confidence interval. Các định nghĩa này theo [research 05, mục 15–16](../../../research/05_Kiem_thu_Thuc_nghiem_Tien_do.md).

Các nguồn web trong chương được kiểm lại ngày 20/11/2026; revision/package thực của ứng dụng theo manifest/lock, không suy từ phiên bản hiện tại của website. Danh mục và giới hạn đọc nguồn ở [References](references.md).
