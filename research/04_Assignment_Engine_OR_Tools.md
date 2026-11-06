# Assignment Engine và mô hình OR-Tools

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

## 9. Mô hình Assignment Engine và Google OR-Tools

### 9.1. Bài toán v1

Trong mỗi lượt, phân công một nhóm ticket chưa có owner cho technician có năng lực và nguồn lực phù hợp. Không lập lịch start/end từng công việc. Việc để lại ticket trong queue là quyết định hợp lệ cần có lý do, không phải tự động lỗi hệ thống.

Engine nhận DTO snapshot, không query DB trong hàm dựng solver. Module persistence chịu trách nhiệm commit. Cách tách này cho phép dùng cùng input để đánh giá engine và baseline.

### 9.2. Tập hợp và tham số

| Ký hiệu | Ý nghĩa và đơn vị |
| --- | --- |
| I | Ticket trong batch, đã qua information gate, chưa có assignment |
| J | Technician thuộc bộ phận đang xét |
| K_i | Requirements của ticket i |
| d_i | Estimated processing time, phút nguyên dương |
| p_i | Trọng số ưu tiên chưa giao; mẫu P2=9, P3=3, P4=1 |
| l_j | Workload remaining đã cam kết trước lượt giải, phút |
| h_j | Capacity horizon hiện tại, phút, có thể bằng 0 |
| c_j | Residual capacity = max(0, h_j − l_j) |
| n_j / N_j | Active processing count hiện có / giới hạn |
| b_j | Residual active slots = max(0, N_j − n_j) |
| a_ij | Eligibility 0/1 về role, active account, availability, mandatory skills |
| s_ij | Skill match cost trong các ứng viên hợp lệ, số nguyên 0–1000 |
| r_ij | SLA risk cost ước lượng, số nguyên 0–1000 |
| A_ij | Số phút làm việc của j có thể có từ snapshot đến due_at của i trong lịch đơn giản |
| Q | Thang ratio nguyên, mẫu 1000 |

`p_i` là policy thử nghiệm, không phải NLP score. Với {9,3,1}, một P2 có giá trị chưa giao bằng chín P4; đây là tradeoff trọng số, **không phải ưu tiên tuyệt đối** P2 trước mọi số P4. Nếu cần ưu tiên tuyệt đối theo từng tier, triển khai lexicographic stages sau khi có yêu cầu và kiểm thử; không khẳng định trọng số nhỏ bảo đảm điều đó.

### 9.3. Lọc ứng viên

Ứng viên hợp lệ khi tài khoản hoạt động, có role technician, cùng bộ phận, manual availability bật, không nghỉ phép, đang trong ca và có đủ mọi mandatory skill level. Sau đó loại cặp không đủ `c_j >= d_i` hoặc `b_j >= 1`. Nếu không có requirement xác định, không xem là mọi technician đều đủ điều kiện: ticket phải review trước engine.

Ghi nguyên nhân loại theo từng lớp: skill, off shift/leave/unavailable, không đủ phút, không đủ active slots. Lưu summary phục vụ explanation, không cần copy toàn bộ nội dung nhạy cảm. Capacity sau khi giao cả batch vẫn phải kiểm tra bằng constraint, không chỉ lọc từng cặp.

### 9.4. Biến quyết định và hard constraints

\[
x_{ij}\in\{0,1\},\qquad u_i\in\{0,1\}
\]

`x_ij=1` nếu ticket i giao cho j; `u_i=1` nếu giữ chưa giao. Chỉ tạo x cho cặp có thể hợp lệ hoặc thêm `x_ij <= a_ij` nếu tạo đầy đủ.

**Một người hoặc chưa giao:**

\[
\sum_{j\in J}x_{ij}+u_i=1\quad\forall i\in I
\]

**Giới hạn lượng việc mới:**

\[
\sum_{i\in I}d_ix_{ij}\le c_j\quad\forall j\in J
\]

**Giới hạn active tickets mới:**

\[
\sum_{i\in I}x_{ij}\le b_j\quad\forall j\in J
\]

**Assignment đang hiệu lực:** không thuộc I; tải của chúng đã nằm trong `l_j`, `n_j`. Không tối ưu lại ownership cũ. Availability kiểm tra tại snapshot và tại commit.

Dùng residual đã clamp để một technician vốn đang overload không làm cả model INFEASIBLE. Nếu viết `l_j + new_load <= h_j` trong mọi trường hợp, dữ liệu hiện có `l_j > h_j` sẽ làm model vô nghiệm dù không giao thêm. Trong v1, overload tồn tại được cảnh báo riêng và capacity mới bằng 0.

Vì có `u_i`, tất cả ticket có thể chưa giao; với dữ liệu hợp lệ và constraints trên, model luôn có phương án all-unassigned. Vì vậy INFEASIBLE thường gợi ý lỗi dữ liệu hoặc ràng buộc bổ sung mâu thuẫn; không được mặc định báo “không có technician”.

### 9.5. Skill match cost

Với skill level `level_jk` 0–5, importance `w_ik > 0`, sau khi lọc minimum:

\[
fit_{ij}=\frac{\sum_{k\in K_i}w_{ik}(level_{jk}/5)}{\sum_{k\in K_i}w_{ik}}
\]

\[
s_{ij}=round(1000(1-fit_{ij}))
\]

V1 có thể chỉ chấm các mandatory skills; nếu thêm optional skills phải định nghĩa rõ thang và missing level. Mức cao hơn giúp giảm cost nhưng không quyết định một mình; workload và SLA cùng tác động. Không lấy ticket NLP score làm skill level technician.

### 9.6. Tải sau giao và SLA risk proxy

Tải sau giao:

\[
L_j=l_j+\sum_i d_ix_{ij}
\]

Đưa biến nguyên `z` đại diện tải tương đối lớn nhất, cho những technician đang hợp lệ về availability và có `h_j>0`:

\[
Q L_j \le h_j z
\]

Khi minimize z, nó gần `ceil(Q × max_j(L_j/h_j))`. Miền z phải bao phủ overload cũ, tính bằng `ceil(Q × (l_j+c_j)/h_j)`, không mặc định chỉ 0–1000. Không có technician eligible thì không dựng ratio cho h=0, để z=0 và mọi u=1.

Tập technician cho z và metric balance v1 được cố định: account/role hoạt động, thuộc bộ phận, available trong ca và h>0; kể cả người không có skill phù hợp batch hiện tại. Dùng cùng tập cho mọi baseline, tránh đổi denominator theo phương án được chọn.

**Không dùng riêng tổng workload tuyến tính để tuyên bố cân bằng tải.** Khi mọi ticket đều giao, duration không phụ thuộc technician, tổng L_j là hằng số. Maximum normalized load thay đổi theo cách chia việc nên có tác dụng điều phối. Nó vẫn có thể ít tác động khi một overload cũ chi phối; cần phân tích trường hợp này. Fairness nâng cao như độ lệch tổng khỏi target ratio là phần bổ trợ.

Đề xuất risk pairwise:

\[
r_{ij}=\min\left(1000,round\left(1000\frac{\max(0,l_j+d_i-A_{ij})}{H}\right)\right)
\]

`H` là thang chuẩn hóa phút chung được cấu hình, ví dụ 240 phút. `A_ij` tính từ lịch đơn giản đến deadline; khi đã quá hạn thì A=0. Proxy giả định ticket mới đứng sau backlog đang cam kết, chưa xét cạnh tranh các ticket khác trong cùng batch hoặc thứ tự priority. Đây là lựa chọn thiết kế, không phải xác suất SLA breach.

Gate SLA trước giải: nếu deadline đã quá hạn hoặc mọi cặp khả dụng dự kiến đều vượt ngưỡng risk cấu hình thì mở review blocker và tách ticket khỏi batch thường. Sau đề xuất: chạy một queue projection theo cùng thứ tự xử lý dùng trong mô phỏng; nếu phát hiện risk chặn mới, không commit batch cũ, đưa ticket có risk vào review và dựng batch lại có giới hạn số lần. Warning sau giao giữ owner và giúp Supervisor can thiệp.

### 9.7. Objective có priority tác động thực sự

Định nghĩa:

\[
U=\sum_i p_i u_i
\]

\[
V=\alpha\sum_{ij}s_{ij}x_{ij}+\beta z+\gamma\sum_{ij}p_i r_{ij}x_{ij}
\]

\[
\min F=M U+V
\]

Các hệ số là số nguyên không âm; mẫu ban đầu `alpha=1, beta=2, gamma=2`. Tính upper bound an toàn:

\[
V_{max}=\alpha |I|1000+\beta z_{max}+\gamma\left(\sum_i p_i\right)1000,\quad
M=V_{max}+1
\]

Với V không âm và miền như trên, nghiệm tối ưu của F ưu tiên giảm U trước việc cải thiện V. Đây là cách biểu diễn hai mức bằng một objective có bound, không chọn một “số M thật lớn” tùy ý. Cần kiểm tra overflow miền số nguyên của solver khi scale; batch nhỏ và hệ số có kiểm soát giúp giảm rủi ro.

Trong nghiệm FEASIBLE do hết thời gian, solver chỉ tìm được nghiệm hợp lệ; chưa chứng minh U hoặc V tối ưu. Không gọi kết quả đó là “Optimal Technician”. UI nên dùng “Người được hệ thống phân công” và solver status chỉ ở khu vực kỹ thuật/giám sát.

Ví dụ kiểm tra objective không hằng số: hai người có h=120, tải ban đầu (60,0), một ticket 60 phút đủ skill ngang nhau và risk bằng nhau. Giao người thứ nhất tạo ratio (1,0), giao người thứ hai tạo (0.5,0.5); z tương ứng 1000 và 500 nên thành phần tải ưu tiên người thứ hai. Nếu chỉ minimize tổng tải, cả hai đều có tổng 120 và không phân biệt được.

Priority phải đi vào u_i hoặc chi phí/cấu trúc quyết định. Cộng `sum(priority_i)` vào objective là hằng số và không thay đổi nghiệm. Mẫu objective trên có thể hy sinh nhiều ticket thấp để phục vụ ticket cao, vì vậy phải báo cả raw assigned rate và weighted coverage, không chỉ một chỉ số.

### 9.8. Contract snapshot và proposal

```json
{
  "snapshot_id": "snap-demo-01",
  "dispatch_version": 42,
  "as_of": "2026-10-14T14:10:00Z",
  "horizon_end": "2026-10-14T17:00:00Z",
  "policy_version": "dispatch-v1",
  "tickets": [
    {"id": 101, "input_revision": 1, "row_version": 3,
     "priority": "P2_HIGH", "estimated_minutes": 60,
     "due_at": "2026-10-14T16:00:00Z",
     "required_skills": [{"skill_id": 11, "min_level": 3,
                          "mandatory": true, "importance": 1.0}]}
  ],
  "technicians": [
    {"id": 7, "resource_version": 4, "available": true,
     "workload_minutes": 90, "horizon_capacity_minutes": 240,
     "active_ticket_count": 2, "max_active_tickets": 5,
     "skills": [{"skill_id": 11, "level": 4}]}
  ]
}
```

```json
{
  "run_id": "run-demo-01",
  "snapshot_id": "snap-demo-01",
  "dispatch_version": 42,
  "solver_status": "FEASIBLE",
  "run_status": "COMPUTED",
  "has_solution": true,
  "assignments": [{"ticket_id": 101, "technician_id": 7,
                   "skill_cost": 200, "sla_risk_cost": 0}],
  "unassigned": [],
  "objective_value": 1900,
  "best_bound": 1500,
  "solve_seconds": 2.0,
  "policy_version": "dispatch-v1",
  "engine_version": "engine-v1"
}
```

Các số trong JSON chỉ minh họa cấu trúc, không biểu diễn một nghiệm được tính từ snapshot ví dụ. Proposal chưa phải assignment đã lưu. `run_status=COMMITTED` chỉ sau transaction thành công. Lưu package version thực của OR-Tools, parameters, input hash, snapshot, objective components và best bound nếu có.

### 9.9. Pseudocode CP-SAT

```python
def propose(snapshot, config):
    validate_snapshot(snapshot)
    pairs, exclusion_reasons = filter_candidates(snapshot)
    model = cp_model.CpModel()
    x = {(i, j): model.new_bool_var(f"x_{i}_{j}") for i, j in pairs}
    u = {i: model.new_bool_var(f"u_{i}") for i in ticket_ids(snapshot)}

    for i in ticket_ids(snapshot):
        model.add(sum(x[i, j] for j in candidates_of(i)) + u[i] == 1)
    for j in technician_ids(snapshot):
        model.add(sum(duration[i] * x[i, j] for i in tickets_of(j)) <= residual[j])
        model.add(sum(x[i, j] for i in tickets_of(j)) <= active_slots[j])

    z = model.new_int_var(0, z_max, "max_load_ratio")
    for j in ratio_eligible_technicians(snapshot):
        projected = workload[j] + sum(duration[i] * x[i, j] for i in tickets_of(j))
        model.add(Q * projected <= capacity[j] * z)

    U = sum(priority_weight[i] * u[i] for i in ticket_ids(snapshot))
    V = alpha * sum(skill_cost[i, j] * x[i, j] for i, j in pairs)
    V += beta * z
    V += gamma * sum(priority_weight[i] * risk[i, j] * x[i, j] for i, j in pairs)
    model.minimize((V_max + 1) * U + V)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = config.time_limit_seconds
    solver.parameters.num_search_workers = 1  # Khởi đầu để giảm biến động thử nghiệm
    solver.parameters.random_seed = config.seed
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return no_solution_proposal(status, exclusion_reasons)
    proposal = extract_proposal(solver, x, u, snapshot)
    validate_proposal_independently(proposal, snapshot)
    return proposal
```

Các hàm helper/biến cần hiện thực, đây không phải script copy chạy nguyên trạng. Các tập rỗng phải xử lý hợp lệ; snapshot rỗng nên trả NO_WORK ở tầng run, không tạo một run “giao thành công” giả. Không đọc `solver.value()` khi không có nghiệm.

### 9.10. Trạng thái solver và explanation

| Solver status [T01] | Cách dùng |
| --- | --- |
| OPTIMAL | Có nghiệm và chứng minh tối ưu theo model; vẫn revalidate trước commit |
| FEASIBLE | Có nghiệm hợp lệ, chưa chứng minh tối ưu; dùng được sau revalidation |
| UNKNOWN | Chưa có nghiệm đủ để dùng khi dừng; retry/manual review, không gọi là vô nghiệm |
| INFEASIBLE | Model được chứng minh không khả thi; kiểm tra dữ liệu/ràng buộc |
| MODEL_INVALID | Lỗi validation model; ghi lỗi kỹ thuật, không giao |

Explanation hiển thị các yếu tố đã dùng: đạt required skills, remaining/capacity trước và sau, active count, ưu tiên và warning SLA. Không tuyên bố “đây chắc chắn là người tốt nhất thực tế”. Với unassigned, phân biệt không có skill/availability, thiếu capacity và ticket hợp lệ nhưng bị để lại do cạnh tranh trong batch.

### 9.11. PoC bắt buộc trước khi làm UI rộng

| Nguồn lực | Skills | Residual capacity |
| --- | --- | --- |
| A | Network và Hardware đạt minimum | 60 phút |
| B | Network đạt minimum | 60 phút |

| Ticket | Requirement | Duration | Priority |
| --- | --- | --- | --- |
| T1 | Network | 60 | Cùng mức với T2 |
| T2 | Hardware | 60 | Cùng mức với T1 |

Kết quả mong đợi với objective ưu tiên coverage: T1→B, T2→A, hard violation=0. Đây là kịch bản nghiệm thu, không phải kết quả đã chạy. Một greedy chọn A cho T1 có thể mất T2; baseline có thể vẫn đạt đủ nếu tie/order khác, nên phải ghi rule rõ.

Các kịch bản thêm: một ticket không ai đủ skill nhưng các ticket khác vẫn giao; capacity chỉ đủ một ticket và priority quyết định; technician ngoài ca; existing assignment bị khóa; workload cũ vượt capacity; time limit không có nghiệm; snapshot đổi trước commit.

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
