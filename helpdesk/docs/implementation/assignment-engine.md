# Assignment Engine — P3-01–05 / G2

**Version:** ENGINE-P3-20261106-v1 (`assignment-p3-v1`), 06/11/2026.  
**Kết luận:** G2 đạt chức năng engine độc lập theo mục 4 kế hoạch 10. Engine nhận `DispatchSnapshot`, trả `DispatchResult` chứa `Proposal` contract-v1 và diagnostics; không query/ghi DB, gọi NLP, tạo assignment đã lưu hoặc triển khai P4+.

## Cách dùng và chạy lại

Chạy từ `D:\CodexData\.chatgpt-projects\g-p-6ac071b07cb88191927555708c8dd823\helpdesk`. Mỗi phiên PowerShell phải thiết lập storage trước:

```powershell
. ./scripts/use-project-storage.ps1 | Out-Null
./.venv/Scripts/python.exe -m pytest tests/test_assignment.py -q -o cache_dir=.local/cache/pytest --basetemp=.local/tmp/pytest-p3-rerun
./.venv/Scripts/python.exe scripts/check-assignment-stage.py --out evidence/2026-11-06/P3-01-05/dev-rerun-01
```

Lệnh evidence yêu cầu thư mục mới, không ghi đè kết quả cũ. Python API (đặt `PYTHONPATH=backend`):

```python
from pathlib import Path
from app.assignment.engine import AssignmentEngine
from app.assignment.baselines import BaselineState

engine = AssignmentEngine(Path('configs'))
result = engine.propose(snapshot)  # hoặc dict JSON snapshot
payload = result.to_dict()
rr_session = BaselineState(seed=20261105)  # giữ qua các batch cùng simulation
baseline = engine.propose(snapshot, 'ROUND_ROBIN', baseline_state=rr_session)
```

`result.has_solution` và `run_outcome` phải được kiểm tra trước khi dùng proposal. `COMPUTED` chỉ là đề xuất đã kiểm tra; P5 vẫn phải chụp lại nguồn lực/clock/revision và revalidate trong transaction trước commit. Baseline session tiến theo proposal được chấp nhận bởi gate; simulation giữ state, tự khôi phục checkpoint nếu hủy cả proposal ở tầng ngoài.

## Đầu vào và hard constraints (P3-01/02)

- Đọc START_HERE, 10, đặc tả 04, baseline/metric 05 và capacity/SLA 09; xác nhận lại hash config/DTO/dataset/source hiện có qua [input audit](../../evidence/2026-11-06/P3-01-05/input-audit.json). Giữ 13 DONE P0–P2. P0-05/P1-04 đủ đầu vào; không dùng pilot/lab thay triển khai.
- Reparse cả DTO instance để `model_copy(update=...)` không vượt validation. Kiểm policy version/hash, catalog ID/code, UTC/revision/effective hash, ID/owner trùng, assignment lifecycle, thời điểm input và lớp blocker.
- Gate thông tin/Critical/không mandatory skill trước batch. Chỉ READY/QUEUED không blocker được xét. Resource review không được đánh dấu thành information blocker.
- Availability: account active, role TECHNICIAN, cùng department, manual available, không leave, `shift_start <= as_of < shift_end`.
- `h=min(capacity, floor(phút ca trong horizon))`; `l/n` từ ASSIGNED/IN_PROGRESS/WAITING_REQUESTER; RESOLVED không giữ reservation. `c=max(0,h-l)`, `b=max(0,max_active-n)`. Overload cũ giữ owner, residual 0 và warning riêng.
- CP-SAT chỉ tạo x cho cặp đủ mọi mandatory skill/phút/slot; u cho từng ticket batch. `sum(x)+u=1`; tổng phút mới <= c; tổng assignment mới <= b. Assignment cũ không nằm trong biến quyết định. Tập rỗng/all-unassigned hợp lệ.
- [Validator độc lập](../../backend/app/assignment/validator.py) không import solver/filter/resource arithmetic; tự tính lại skill, availability, one-owner/partition, tổng phút/slots, snapshot binding. Chỉ cho phép output ticket chưa có owner; owner cũ không có thao tác sửa.

## Objective và số học (P3-03)

Mandatory-only fit đúng công thức 04; importance dùng Fraction từ số thập phân, cost làm tròn gần nhất, ties-to-even. Không chấm optional skill/NLP score.

`U=sum(p*u)`, `V=alpha*skill_sum + beta*z + gamma*weighted_risk`, `F=M*U+V`. Policy-v1 giữ alpha/beta/gamma=1/2/2, Q=1000, H=240, priority 9/3/1. z dùng **toàn bộ** technician account/role/department/availability hợp lệ có h>0, kể cả không phù hợp skill batch. `z_max` bao phủ overload cũ; `V_max` và `M=V_max+1` theo 04. Kiểm bound biểu thức và domain với giới hạn bảo thủ `2^53-1` để giữ headroom int64 và precision báo cáo; reject trước solve nếu unsafe. Model validation failure trả MODEL_INVALID.

Proposal lưu U/V/M/F, best bound và solve_ms; diagnostics lưu package OR-Tools **9.15.6755**, parameters, hash input/config, z/bounds, objective ticket IDs từng lần dựng. Sau gate, U/V chỉ tính batch còn lại; metric coverage dùng toàn input, gồm review/unassigned. FEASIBLE lưu objective incumbent thực (z có thể có slack) và diagnostics có thêm cost tính lại với z nhỏ nhất từ assignment. Chỉ OPTIMAL chứng minh tối ưu. Sai số float rất nhỏ ở best bound được kiểm bằng tolerance 1e-6, không ép sửa best bound thành số nguyên.

## SLA và solver status (P3-04)

- A là phút làm việc tới due trong **ca duy nhất đã biết**, không vượt shift end, không giả lập ca tương lai. Pair risk theo backlog + duration so với A, clamp 0–1000; không phải xác suất breach.
- Deadline `<=as_of` mở SLA_BREACHED, kể cả không có skill. Gate risk chỉ khi có ít nhất một cặp đủ hard constraints và mọi risk cost **>250** (policy). Không `all(empty)`.
- Projection: IN_PROGRESS trước; sau đó priority → due_at → assigned_at → ticket_id. Mọi ticket mới dùng `proposed_at=as_of` chung; WAITING_REQUESTER giữ reservation bảo thủ. Projection hoàn tất sau due là warning/risk, kể cả pair cost dưới 250. Ngoài ca chưa biết finish thì finish_at=null, vẫn so phút reservation với ngân sách tới hạn.
- Khi block_sla_risk bật, ticket mới có risk được đưa review, hủy proposal cũ và dựng lại, tối đa hai lần. Hết giới hạn trả `REBUILD_LIMIT`, proposal=null, has_solution=false; không trả assignment chưa qua projection. Warning owner cũ giữ owner. Policy tắt chặn risk giữ proposal và báo warning, hard constraints vẫn áp dụng.
- OPTIMAL/FEASIBLE mới đọc solver values. UNKNOWN không gọi vô nghiệm; INFEASIBLE là lỗi dữ liệu/model cần điều tra (vì all-unassigned vốn khả thi); MODEL_INVALID là lỗi kỹ thuật. Cả ba có has_solution=false, assignments/objective/best_bound trống và reason riêng. Snapshot không có ticket trả NO_WORK, không giả lập một solve thành công.
- Test có UNKNOWN thật với time limit cực nhỏ; FEASIBLE thật qua callback dừng incumbent đầu; INFEASIBLE/MODEL_INVALID thật trên control model riêng. Fault injection kiểm nhánh engine không được đọc value/objective/bound trên ba trạng thái không có nghiệm. Đây không phải khẳng định model sản xuất có INFEASIBLE tự nhiên.

## Baseline công bằng (P3-05)

Cả bốn dùng cùng snapshot/gold, information/SLA gate, projection/rebuild và validator. Ticket order: priority, due, created, ID. Sau từng assignment trừ phút/slots và tăng tải trong bản sao.

- Random: candidate IDs tăng, PRNG có seed và state liên batch; evidence chạy seeds 0–9.
- Round-robin: danh sách ID tăng, cursor tiến sau người chọn, bỏ người không hợp lệ; giữ `BaselineState` liên batch.
- Least workload: remaining phút thấp nhất → utilization → ID.
- Skill first: fit mandatory cao nhất → remaining phút → ID.

Rebuild khôi phục PRNG/cursor trước lượt, chỉ giữ state của proposal cuối qua gate. Timing `total_propose_ms` đo toàn hàm giống nhau cho mọi algorithm, gồm validation/filter/solve/projection/rebuild; `selection_solver_ms` chỉ là thời gian solve hoặc greedy riêng, không đem thay cho tổng runtime.

## Kết quả và bằng chứng

Bộ chính [dev-final](../../evidence/2026-11-06/P3-01-05/dev-final/summary.json) dùng **16/24** scenario P1 thuộc dispatch/review, gold giữ nguyên. Tám case command/commit/reopen liệt kê riêng chưa nghiệm thu, không báo 24 AT PASS. Có **224 lượt**, **0 hard violations**, **17** lần giải (gồm rebuild) khớp oracle liệt kê độc lập tự tính eligibility/capacity/U/V/M/risk; projection cũng được tính lại bằng một implementation khác. Oracle độc lập về code, chưa có reviewer chuyên môn độc lập.

| Kiểm tra | Kết quả |
| --- | --- |
| Kỹ năng hiếm F-S02 | CP-SAT giao 2/2: T1→B, T2→A; RR/Least/Skill giao 1/2; Random mean 1,4, std 0,490 trên 10 seed |
| So sánh 16 case × 4 baseline | CP coverage/weighted coverage hơn 4, bằng 60; bốn so sánh hơn đều ở kỹ năng hiếm, không phải 4 scenario khác nhau |
| Runtime toàn propose, median trên batch rất nhỏ | CP 1,837 ms; baseline 0,854 ms (số đo một lượt môi trường local, không phải benchmark vận hành) |
| Độ nhạy estimate dev | 60 lượt: 4 scenario × 3 hệ số 0,75/1/1,25 × 5 algorithm; input/estimate/hash/outcome lưu đầy đủ; không thay gold gốc |
| Hồi quy toàn bộ | [196 PASS](../../evidence/2026-11-06/P3-01-05/pytest-final.log), 93,87 s trước bổ sung timing diagnostics cuối |
| Source P3 cuối | [132 PASS](../../evidence/2026-11-06/P3-01-05/pytest-p3-final-source.log), 2,07 s; gồm 40 batch nhỏ ngẫu nhiên so với oracle; hai test biên thêm sau lượt full |

[Hai phản ví dụ dev](../../evidence/2026-11-06/P3-01-05/dev-final/development-counterexamples.json) được dẫn xuất riêng từ snapshot P1, không sửa fixture/expected P1:

| Phản ví dụ | OR-Tools | RR/Least workload | Giải thích |
| --- | --- | --- | --- |
| DEV-weighted-vs-raw-count | 2/5 ticket, weight 18/21 | 4/5 ticket, weight 12/21 | Weighted coverage tăng nhưng số ticket giao giảm; Skill first cũng giao 4 |
| DEV-soft-objective-projection-loss | 1/2 ticket, weight 3/6 | 2/2 ticket, weight 6/6 | Soft skill/load objective gom hai ticket lên người giỏi; projection loại ticket có risk rồi rebuild. Skill first cũng chỉ giao 1. Pipeline hậu kiểm không bảo đảm global optimum sau projection |

Giữ mô hình đã chốt: không thêm deadline hard constraint, lexicographic priority hoặc thuật toán mới để che phản ví dụ. Giới hạn thứ hai được ghi ENGINE-QUAL-01 trong kế hoạch 10; không vi phạm hard constraints/tiêu chí chức năng G2, nhưng phải mang vào P9 và báo cáo.

Đây là kiểm chứng triển khai trên dữ liệu giả lập phát triển, chưa phải thực nghiệm cuối P9, đo SLA breach thực hay bằng chứng cải thiện doanh nghiệp. Không mở/parse test cuối, không sửa NLP, policy gốc, schema/lock/dependency hoặc DB. Xem [verification/hash](../../evidence/2026-11-06/P3-01-05/verification.json). Bước tiếp theo khi được giao: P4-01 theo kế hoạch, rồi tích hợp P5 khi đủ DB/API/worker; không tự triển khai trong P3.
