# Baseline, kiểm thử, thực nghiệm, timeline và bàn giao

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

**Bổ sung ngày 17/10/2026 — BA-20261017-v1:** Thêm ca nghiệm thu cho queue/review, request-info và reopen; giữ rubric, bốn baseline và timeline 12 tuần. Các ca vẫn là kế hoạch, chưa đánh dấu pass. Xem [09 — Thiết kế kỹ thuật PoC](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md).

## 15. Baseline algorithms

### 15.1. Điều kiện so sánh công bằng

Mọi algorithm dùng cùng snapshot, information gate hoặc gold labels trong thí nghiệm engine, required skills, availability, residual capacity, active slots và duration. Cùng tập ticket/batch window, horizon, deadline và quy tắc mô phỏng. Không cho baseline chọn người thiếu skill rồi dùng tỷ lệ giao cao để kết luận tốt hơn.

Thứ tự ticket của baseline: priority tăng mức khẩn trước, due_at sớm trước, created_at trước, id tăng dần. Sau mỗi assignment, cập nhật residual minutes và active slots trong bản sao snapshot. OR-Tools nhìn cả batch, đây là khác biệt chính cần nghiên cứu. Nếu baseline dùng thứ tự khác, phải coi là biến thể riêng.

| Algorithm | Rule chọn trong candidates còn hợp lệ | Tie/seed |
| --- | --- | --- |
| Random | Chọn ngẫu nhiên một candidate | PRNG seed được ghi, chạy nhiều seed |
| Round-robin | Duyệt danh sách technician cố định từ cursor, bỏ người không hợp lệ | Danh sách id tăng; cursor tiến sau người được chọn, giữ qua các batch trong một simulation |
| Least workload | Chọn workload remaining phút nhỏ nhất | Sau đó utilization thấp, rồi technician id |
| Skill first | Chọn fit_ij cao nhất trong ứng viên đủ skill | Sau đó workload remaining thấp, rồi technician id |
| OR-Tools | Objective và constraints mục 9 | Config/seed/search workers/package version/time limit được ghi |

Least workload chính thức dùng phút; biến thể ít ticket hoặc ít utilization có thể bổ sung nhưng không đổi tên baseline âm thầm. Skill first dùng cùng rubric fit với engine. Không dùng lịch sử đã resolve của chính ticket để giúp một thuật toán.

### 15.2. Interface và validator chung

```python
class AssignmentAlgorithm:
    def propose(self, snapshot: DispatchSnapshot, config: AlgorithmConfig) -> Proposal:
        ...

def greedy_baseline(snapshot, chooser):
    state = copy_resource_state(snapshot)
    outcomes = []
    for ticket in ordered_tickets(snapshot):
        candidates = eligible_candidates(ticket, state)
        if not candidates:
            outcomes.append(unassigned(ticket, explain_exclusions(ticket, state)))
            continue
        technician = chooser(ticket, candidates, state)
        reserve(state, ticket, technician)
        outcomes.append(assignment(ticket, technician))
    return outcomes
```

Tất cả output qua `validate_proposal_independently`: one-owner, all mandatory skills, availability, sum minutes, active slots, existing assignments unchanged. Nếu có hard violation, đánh giá đó là lỗi thuật toán/cài đặt, không tính như phân công hợp lệ.

## 16. Dữ liệu, kiểm thử và thiết kế thực nghiệm

### 16.1. Ba tầng đánh giá

| Tầng | Input | Câu hỏi |
| --- | --- | --- |
| NLP độc lập | Description + impact/urgency tại thời điểm tạo | Hiểu và gate tốt đến mức nào? |
| Engine độc lập | Gold category/requirements/priority/estimate, cùng nguồn lực | OR-Tools phân bổ có lợi trong điều kiện nào? |
| Pipeline end-to-end | Output NLP/policy/gate + nguồn lực | Lỗi hiểu ticket và review ảnh hưởng điều phối thế nào? |

Manual validation/override chỉ đưa vào experiment nếu có một policy can thiệp xác định và cùng áp dụng cho các phương pháp. Không cho OR-Tools được người sửa trước còn baseline dùng nhãn sai. Có thể báo riêng experiment tự động không có can thiệp và demo can thiệp chức năng.

### 16.2. Dataset manifest và rubric

Manifest tối thiểu: dataset_version, source (tự viết/giả lập/dữ liệu thực được phép dùng), created_by/at, license/permission nếu có, sample_count, incident_group_count, distribution, split seed, file hash, label rubric, reviewers, known limitations.

| Field mẫu | Vai trò |
| --- | --- |
| ticket_sample_id / incident_group_id | Định danh sample và nhóm paraphrase |
| title / description / created_at | Input sẵn có tại thời điểm điều phối |
| impact / urgency_reported | Dữ liệu người dùng cung cấp |
| gold_category / gold_required_skills | Nhãn chuẩn; skill có min_level/mandatory |
| gold_review_reasons / critical_label | Trường hợp không nên auto |
| estimated_minutes / due_at | Gold hoặc policy-generated, nguồn được ghi |
| split / source / annotator / rubric_version | Tránh leakage và tái lập |

Tách nhóm chứ không chỉ shuffle các câu. Có thể dùng GroupShuffleSplit [T18], nhưng nó chia theo tỷ lệ nhóm, không bảo đảm chính xác số câu hay đủ từng category. Tách dev/validation/test thành các nhóm rời nhau và kiểm tra assertion không trùng. Không dùng các fold có test overlap để gọi đó là ba tập độc lập.

Rubric: category theo vấn đề chính và thông tin có thật; mandatory skill tối thiểu cần để xử lý; impact không suy từ chức danh; ambiguity/multi-issue/OOD phải có review label. Những nhãn tự xây được ghi là nhãn prototype, không phải ground truth doanh nghiệp được xác thực rộng rãi.

### 16.3. Kịch bản điều phối

| Mã | Kịch bản | Điều cần thấy |
| --- | --- | --- |
| S-01 | Nguồn lực bình thường, nhiều ứng viên | Giao hợp lệ và chạy hết vòng đời |
| S-02 | Kỹ năng hiếm, chuyên môn chồng lấn | Batch không dùng hết người duy nhất xử lý việc hiếm một cách không cần thiết |
| S-03 | Capacity thiếu, priority khác | Weighted coverage và raw coverage thể hiện tradeoff |
| S-04 | Một ticket không có người đủ skill | Ticket khác vẫn được giao |
| S-05 | Nghỉ phép, ngoài ca, manual unavailable | Không có assignment mới cho người không available |
| S-06 | Deadline gần/quá hạn, estimate khác nhau | Risk/review/warning, không tuyên bố bảo đảm SLA |
| S-07 | Nội dung mơ hồ, Other, urgency conflict | Gate chặn và reason rõ |
| S-08 | Critical | Alert và review ngay, không normal auto |
| S-09 | Technician không thể xử lý | Owner giữ tới reassign, audit đủ |
| S-10 | Snapshot đổi, request/job lặp | Không trùng owner/capacity; retry đúng |
| S-11 | Existing overload và remaining tăng | Không giao thêm; không làm cả model lỗi vô lý |
| S-12 | Reopen khi owner không đủ nguồn lực | Pending review, không âm thầm vượt capacity |

Khởi đầu khoảng 20–25 test cases có expected outcome rõ, nhiều case biến thể trong các scenario trên. Đây là kế hoạch chuẩn bị dataset/test, chưa phải đã có hoặc đã pass.

### 16.4. Metrics NLP

**Bổ sung D-50 — 02/12/2026:** Khi thử structured intake, báo riêng source/policy/candidate, số tiếp nhận thông tin đúng, số đủ điều kiện tự động, số AUTO đã commit và lỗi trong từng nhóm. Không gọi coverage của rule/câu hỏi là accuracy embedding, không cộng test chức năng vào mẫu đánh giá chất lượng. Giữ nguyên số đo P9/v1 và các kết quả synthetic đã công bố; chưa có nhãn mù độc lập nên NLP-QUAL-01/ENGINE-QUAL-01 tiếp tục OPEN. Lượt rehearsal không mở holdout hoặc tune model/reference/threshold.

| Metric | Định nghĩa/denominator |
| --- | --- |
| Category accuracy | Số category đúng / toàn bộ test samples; nêu cách tính OTHER/abstain |
| Category macro-F1 | Trung bình F1 các category đã chọn, kèm support và confusion matrix [T19] |
| Skill exact match | Số sample có đúng bộ mandatory skill và minimum level / samples có gold requirement xác định |
| Skill precision/recall/F1 | Multi-label skill_id; báo riêng min_level mismatch, không chỉ ID đúng |
| Information auto coverage | Số sample qua information gate / số sample có input hợp lệ để thử |
| Manual-review rate | Số sample gate yêu cầu review / cùng tập mẫu hợp lệ |
| Selective category error | Category sai trong nhóm qua gate / số qua gate |
| Unsafe gate pass rate | Gold yêu cầu review/Critical nhưng gate cho auto / số gold yêu cầu review, kèm count |
| Inference latency | Thời gian preprocessing/encode/rule/gate; cold load tách warm inference |

Không có sample qua gate thì selective error là N/A, không phải 0%. Báo n và denominator; test nhỏ có nhiều biến động. Có thể thêm confidence interval nếu đủ thời gian, không cần để đạt lõi chức năng.

### 16.5. Metrics assignment

\[
assigned\_rate=\frac{\#\{i:assigned\}}{|I|}
\]

\[
weighted\_coverage=\frac{\sum_{i:assigned}p_i}{\sum_{i\in I}p_i}
\]

\[
util_j=\frac{l_j+new\_load_j}{h_j}\quad(h_j>0)
\]

| Metric | Cách báo cáo |
| --- | --- |
| Assigned rate | Toàn batch và theo priority; cả ticket chưa giao có reason |
| Weighted coverage | Theo trọng số policy đã khóa, đi cùng raw assigned rate |
| Hard constraint violations | Count từng loại; kỳ vọng 0 trong các assignment được dùng |
| Skill matching score | Mean fit_ij trên ticket được giao; đi cùng coverage để tránh thiên lệch chọn ít ticket dễ |
| Workload balance | Max util, standard deviation util, range; cùng tập technician eligible và h>0 |
| Technician utilization | Projected committed load/capacity; không đồng nhất với thời gian thực làm việc |
| Assignment time | Tổng snapshot/filter/build/solve/validate; solve time tách riêng; mean/p95 khi đủ số lần |
| Queue waiting | created/ready đến assigned; mẫu chưa giao ghi pending/censored |
| SLA violation | Từ finish time mô phỏng hoặc log vận hành thật; risk proxy không thay metric này |
| Review/override/reassign | Count và rate với denominator rõ; reason và nguồn AUTO/MANUAL |

Nếu I rỗng, assigned rate và weighted coverage là N/A. Không tính utilization bằng h=0. Không gộp technician ngoài ca vào balance để tạo kết quả đẹp. Lưu cả existing workload distribution vì nó ảnh hưởng mức cân bằng có thể đạt.

### 16.6. Mô phỏng SLA nhất quán

Khi chưa có dữ liệu vận hành, mô phỏng là lựa chọn phù hợp nhưng phải ghi **SLA violation mô phỏng**. Đề xuất simulator sự kiện rời rạc đơn giản:

1. Dùng cùng lịch arrival, technician skills/shifts/availability, capacity, duration và SLA policy cho mọi algorithm.
2. Mỗi technician xử lý tuần tự một ticket tại một thời điểm, không preempt trong v1; các job chờ xếp priority → due_at → assigned_at → ticket_id. Assignment không phải start processing.
3. Existing assignments trước experiment có owner và remaining cố định giống nhau. Workload giảm khi công việc thực hiện; chỉ giảm trong simulator, không thay estimate trong thí nghiệm tĩnh.
4. Ngoài ca không thực hiện công việc; phần việc còn lại tiếp tục ca sau. Đây là rule simulator đơn giản, không biến engine thành bộ lập lịch nhiều ca.
5. Tại cùng timestamp, thứ tự sự kiện được khóa: hoàn thành → cập nhật availability/ca → arrival → SLA scan → batch dispatch → chọn việc bắt đầu. Không để thuật toán có thứ tự event khác nhau.
6. Công việc non-preemptive đang chạy giữ owner; batch chỉ xem ticket chưa giao, giữ assignment cũ.
7. Trễ hạn nếu finish_at > due_at. Ticket chưa hoàn thành tại cuối simulation có deadline <= end_at được tính missed deadline; ticket due_at > end_at được đánh dấu censored, không tính như đúng hạn.
8. Review tickets được báo riêng. Nếu mô phỏng manual review delay thì cùng delay/policy cho mọi algorithm; không bỏ ticket review để làm giảm breach rate.

Báo denominator SLA toàn bộ ticket đến hạn trong cửa sổ, chia assigned/unassigned/review nếu cần; thêm lateness minutes của ticket đã xong. Không dùng only-assigned breach rate để kết luận tổng hệ thống tốt hơn khi nhiều ticket bị bỏ queue.

### 16.7. Quy trình experiment

| Bước | Việc làm |
| --- | --- |
| E-01 | Khóa dataset version và nhóm split, ghi hashes/source |
| E-02 | Dùng dev/reference xây taxonomy/ref/rule; PoC NLP và engine |
| E-03 | Validation chọn ngưỡng, trọng số và gate SLA; không xem test để chỉnh |
| E-04 | Khóa model revision, reference/rule/policy, OR parameters và simulator rules |
| E-05 | Chạy NLP độc lập và engine với gold labels; chạy tất cả baseline |
| E-06 | Random tối thiểu 10 seeds cho bản đánh giá nhỏ; nếu đủ thời gian 20–30, báo mean/std và số lượt |
| E-07 | Chạy end-to-end với output NLP trên cùng scenarios và policy |
| E-08 | Tổng hợp count/denominator, failure statuses, errors và trường hợp OR kém/tương đương |
| E-09 | Lưu raw outcomes/metrics/configs; lập bảng và hình từ số đo thật |

Time-limited CP-SAT có thể thay đổi giữa phiên bản/hardware; seed và một search worker giúp hạn chế biến động, không bảo đảm kết quả bit-for-bit trên mọi môi trường. Ghi OS, CPU/RAM, Python và package versions, warm/cold measurement, số lần chạy. Không loại solver failure khỏi bảng runtime/outcome mà không báo.

Các output đề xuất: `manifest.json`, `config.json`, `nlp_predictions.jsonl`, `assignment_outcomes.jsonl`, `metrics.csv`, `errors.md`, `environment.txt`. Các tên là thiết kế artifact thực nghiệm, chưa phải file đã tạo. Chưa điền bảng kết quả bằng số ước đoán.

### 16.8. Bộ kiểm thử tích hợp và nghiệm thu

| Test ID | Trường hợp | Kết quả bắt buộc |
| --- | --- | --- |
| AT-01 | Tạo ticket rõ → NLP thật → auto → accept/start/resolve/close | End-to-end, không Supervisor duyệt normal assignment |
| AT-02 | NLP score/margin thấp | Review có reason; không auto trước xác thực |
| AT-03 | Impact thiếu/mâu thuẫn; multi-issue; text quá dài | Blocker rõ; không dùng score cao để vượt gate |
| AT-04 | Critical từ form hoặc NLP | Alert, review; không normal auto |
| AT-05 | Hai ticket cạnh tranh kỹ năng hiếm | PoC T1→B, T2→A với priority/capacity như mục 9 |
| AT-06 | Một ticket không ứng viên | Các ticket khác vẫn giao; all-unassigned có thể là nghiệm hợp lệ |
| AT-07 | Ngoài ca/nghỉ/unavailable/thiếu skill | Không được giao mới |
| AT-08 | Phút hoặc active count thiếu | Không vượt tổng capacity/slots trong cả batch |
| AT-09 | Existing assignment và overload | Không tự đổi owner; không giao thêm cho overload |
| AT-10 | Supervisor correct/validate/manual assign | Effective data tách output NLP gốc; actor/reason/version đủ |
| AT-11 | Override người không hợp lệ | API từ chối, trạng thái cũ giữ nguyên |
| AT-12 | Reassign khi người mới hợp lệ hoặc thất bại | Một owner; old/new atomic; failure giữ old |
| AT-13 | Hai command/run cạnh tranh hoặc cùng key | Không duplicate assignment/ticket; không vượt tải |
| AT-14 | Availability/capacity/input revision đổi trước commit | Bỏ proposal stale; retry trên dữ liệu mới |
| AT-15 | Ca kết thúc trong khi giải | Recheck thời gian, không giao ngoài ca dù version không đổi |
| AT-16 | Worker/API restart sau commit trước ack | Queue phục hồi; không giao lặp |
| AT-17 | Requester đọc ticket khác, tech resolve sau reassign | Backend 403/404; không lộ INTERNAL content |
| AT-18 | SLA warning/breach scan lặp | Notification/review dedupe; không reset hạn |
| AT-19 | Reopen RESOLVED thiếu nguồn lực | Pending review, không tăng tải sai; hạn gốc và thời gian chờ được ghi |
| AT-20 | UNKNOWN/INFEASIBLE/MODEL_INVALID | Không đọc/lưu nghiệm không tồn tại; reason/status đúng |
| AT-21 | Tất cả baseline cùng policy | Validator pass, seed/tie/order/capacity rõ |
| AT-22 | Dataset leakage check | Group rời nhau, không solution/test references |
| AT-23 | Clean install và migration DB clone | App chạy, data/constraint giữ đúng |
| AT-24 | NO_CAPACITY review còn OPEN; sau đó nguồn lực đủ | Review không blocker; worker tự thử lại và kết thúc resource review khi commit, không cần bấm duyệt |
| AT-25 | Request-info trước giao và khi đang xử lý; requester gửi comment | Trước giao không giữ tải; sau giao giữ reservation; comment không tự start/resume |
| AT-26 | Reopen sau resolve còn remaining=0 | Requester chỉ gửi reason, tạo pending; IT xác nhận remaining dương rồi mới resume/reassign; thất bại giữ owner/tải cũ |
| AT-27 | Confirm-close và báo cáo khi có pending reopen | Từ chối close; UI chờ xử lý lại; không tính hoàn tất hiện tại; giữ attempt và hạn gốc |
| AT-28 | Correction category/skills/estimate; correction impact/urgency; NLP đến muộn | Row/dispatch version tăng, validation cũ vô hiệu; sửa đầu vào tăng input_revision; không ghi đè correction |
| AT-29 | Manual validation khi còn blocker hoặc manual assign ticket có risk | Từng blocker thông tin được xử lý; Critical không vào auto thường; risk phải được ghi nhận, skill/availability/phút/slots vẫn bắt buộc |

Unit test tập trung policy/eligibility/cost/gate và logic transaction; integration test dùng MySQL cho locking/unique guard. Không cần test mọi thành phần UI tĩnh ở mốc này. Các test trên là kế hoạch nghiệm thu, phải ghi kết quả thật vào checklist sau triển khai.

## 17. Tiêu chí mốc 70% chức năng

Kế thừa rubric kế hoạch, đặt vào **cuối tuần 9 của khung BM02**. Tổng điểm là công cụ quản lý tiến độ, không phải phép đo accuracy, tối ưu hay hiệu suất.

| Nhóm | Tổng điểm | Phần lõi cần đạt | Điều kiện chấm |
| --- | --- | --- | --- |
| NLP và auto information gate | 25 | 25 | Model/classification 10; skill catalog 5; priority policy 5; gate 5 |
| Assignment Engine/OR-Tools | 30 | 25 | Filtering 5; batch solve 5; capacity 5; priority/SLA risk 5; commit an toàn 5; nâng cao 5 sau lõi |
| Vòng đời ticket | 15 | 10 | Tạo/theo dõi 5; nhận/xử lý/đóng 5; trải nghiệm mở rộng 5 |
| Helpdesk ngoại lệ | 15 | 10 | Queue 5; sửa/override/reassign có audit 5; tự escalation nâng cao 5 |
| UI và quyền | 10 | 5 | Ba workspace thật và RBAC backend 5; UI/dashboard nâng cao 5 |
| Evaluation/export | 5 | 0 ở mốc 70 | Sau đó phải hoàn thành thực nghiệm để hoàn thành chuyên đề |
| Tổng | 100 | 75 theo các dòng trên | Xem giải thích dưới |

**Làm rõ phép tính kế hoạch:** Các mức lõi kế thừa là 25 + 25 + 10 + 10 + 5 = **75 điểm**, không phải 70. Bảng kế hoạch trước ghi tổng 70 dù các dòng cộng thành 75. Tài liệu này sửa phép cộng, giữ nguyên tiêu chí từng nhóm và giữ mục tiêu BM02 “ít nhất 70%”. Không hạ tiêu chí NLP/engine để làm tổng vừa 70. Mốc hoàn thành các nhóm lõi sẽ đạt 75/100 theo rubric này, đáp ứng yêu cầu ≥70%.

Các gate bắt buộc vẫn phải đủ dù tổng điểm đã qua 70:

1. Model NLP chạy thật và phân tích tiếng Việt ra dữ liệu hợp lệ; gate/priority không hardcode cho demo.
2. OR-Tools chạy thật theo batch cạnh tranh nguồn lực, thỏa skill/availability/minutes/active count; giữ assignment cũ.
3. Normal case auto lưu MySQL rồi technician xử lý đến requester confirm close.
4. Low score, Critical, thiếu người/capacity và technician unable được xử lý bằng queue/review/reassign có audit; SLA warning tối thiểu hoạt động.
5. Một owner; idempotency/stale snapshot/restart không làm trùng assignment hoặc vượt nguồn lực.
6. Ba workspace tối thiểu và backend permission/resource checks có bằng chứng kiểm tra.

Chỉ nhận điểm khi mục đã chạy và có evidence. Sơ đồ, screen mock, JSON giả hoặc script solver chưa tích hợp không thay toàn bộ gate. Khả năng solver trả FEASIBLE được chấp nhận nếu hợp lệ; không yêu cầu tải lớn hay chứng minh tối ưu mọi lượt.

## 18. Timeline giữ nguyên khung BM02

| Tuần | Nội dung giữ theo BM02, bổ sung đầu ra kỹ thuật | Gate/đầu ra |
| --- | --- | --- |
| 1-2 | Khảo sát Helpdesk, dữ liệu/phạm vi, NLP pretrained và OR-Tools | Scope, taxonomy sơ bộ, nguồn dữ liệu hoặc giả lập, tiêu chí |
| 3-4 | Năm actor, Use Case, auto/exception, skill/policy và dataset | Business rules, UC lõi, rubric nhãn, split, acceptance cases |
| 5-6 | Kiến trúc/ERD/schema/contracts; ưu tiên NLP tiếng Việt và OR batch cạnh tranh nguồn lực | Hai PoC thật, model/config version, objective/constraints/gate, mapping DB cần migration |
| 7-8 | FastAPI/React/MySQL/RBAC/lifecycle; tích hợp NLP, engine, worker và persistence | Normal pipeline chạy qua UI; assignment và history nhất quán |
| 9 | Review/override/reassign/Critical/nguồn lực/SLA; idempotency và capacity | Các gate chức năng lõi; rubric đủ ≥70%; baseline sẵn sàng chạy |
| 10 | NLP + bốn baseline; khóa ngưỡng/trọng số trước test; KB nếu lõi ổn định | Kết quả thật có thể tái lập; phân tích lỗi và giới hạn |
| 11 | Kiểm thử toàn hệ thống, sửa lỗi chặn demo; UML/ERD đồng bộ, báo cáo/UI | App ổn định và bản thảo đầy đủ |
| 12 | Cài mới, backup, source/data/report/guide/slides, diễn tập | Bản bàn giao và demo hoàn chỉnh |

Không tự ánh xạ tuần 1–12 sang ngày lịch vì chưa có ngày bắt đầu học phần được xác nhận. Hạn 25/12 đã được người thực hiện nêu trong ngữ cảnh; không đổi số tuần trong biểu mẫu để khớp lại lịch còn lại.

### 18.1. Thứ tự công việc nên bắt đầu ngay

Đây là checklist ưu tiên, không thay timeline 12 tuần:

1. Đọc source/schema hiện hành; xác định phần tái sử dụng và mapping migration, không mở rộng UI trước.
2. Chốt taxonomy khoảng 5 nhóm + OTHER, skill rubric, input impact/urgency và policy mẫu.
3. Chạy PoC CP-SAT kỹ năng hiếm; xác nhận u_i, capacity, status và validator.
4. Tải model/revision; thử mô tả tiếng Việt, token limit và reference matching; lưu output thật.
5. Khóa contract NLP/Policy/Snapshot/Proposal; chuẩn bị group-split dataset.
6. Tích hợp create ticket + job → NLP → gate → batch → transaction assignment.
7. Thêm lifecycle và ba workspace; sau đó exception/concurrency/SLA warning.
8. Nghiệm thu gate lõi; chạy baseline và test khóa cấu hình; viết chương thực nghiệm từ số đo.

Giả định một người có 20–24 giờ/tuần từ kế hoạch là tham chiếu, không cam kết đã có thời gian đó. Mỗi tuần dành khoảng 2 giờ cập nhật docs và evidence. Không quy đổi số giờ thành “đã hoàn thành” khi chưa chạy chức năng.

### 18.2. Quy tắc thu hẹp khi chậm

| Vấn đề | Ưu tiên xử lý | Cắt trước |
| --- | --- | --- |
| NLP chưa tải/chạy được | Runtime/model/local cache, một ứng viên thay thế có giới hạn | Model comparison rộng, KB, UI nâng cao |
| NLP sai nhiều | Taxonomy/ref/rule dev, validation, tăng review và báo coverage | RAG/fine-tune; không chỉnh theo test |
| Engine chưa có ý nghĩa batch | Kịch bản kỹ năng hiếm, u_i/capacity, objective không hằng số | Fairness nâng cao, chi tiết lịch nhiều ca |
| Persistence chưa nhất quán | Transaction, ownership guard, stale/version/idempotency | Biểu đồ, attachment, email |
| End-to-end chưa chạy | Normal pipeline thật qua API/UI tối thiểu | Các dashboard riêng từng role, Vendor |
| Tuần 9 thiếu gate lõi | Hoàn thành gate trước phần bổ trợ | KB publication nâng cao, tự escalation |
| Đánh giá thiếu dữ liệu | Bộ test nhỏ độc lập, count/denominator và giới hạn rõ | Tuyên bố hiệu quả doanh nghiệp hoặc giả lập số đo |

## 19. Tài liệu bàn giao và đồng bộ báo cáo

### 19.1. Mapping theo chương BM02

| Chương | Nội dung dùng từ bộ docs | Phần phải bổ sung sau cài đặt |
| --- | --- | --- |
| 1. Mở đầu | Bối cảnh, mục tiêu, phạm vi, RQ và phương pháp | Nguồn khảo sát/dữ liệu thực tế nếu có |
| 2. Cơ sở lý thuyết và công nghệ | ITSM chọn lọc, pretrained embedding, CP-SAT, human-in-loop, baseline | Trích dẫn đầy đủ; không trình bày thư viện là đóng góp mới |
| 3. Phân tích và thiết kế | Actor/UC/rules/states, architecture, contracts/schema, NLP/engine, KB scope | UML/ERD vật lý khớp code/migration |
| 4. Cài đặt và thực nghiệm | Worker/persistence/UI, test protocol, dataset/metrics/baseline/simulation | Screenshots đúng phần đã cài, environment và số đo thật |
| 5. Kết luận và hướng phát triển | Rubric, giới hạn NLP/estimate/skill/simulation, phần ngoài lõi | Kết quả đạt/chưa đạt, nguyên nhân, hướng phát triển có căn cứ |

### 19.2. Danh mục deliverables

- Source backend/frontend và commit/tag bản nộp.
- Schema thực, ERD, migration từ DB cũ nếu có, seed demo và backup đã thử restore.
- Model id/revision/license/cache setup, reference/taxonomy/rule/policy versions.
- Mô hình OR-Tools, parameter file, baseline scripts, validator và simulator.
- Dataset manifest/split/rubric/nguồn dữ liệu; raw outcomes và metrics thật.
- Bộ docs nghiệp vụ/kỹ thuật, UML cần thiết: phân rã chức năng, Use Case, Activity normal/exception, Sequence create/auto/reassign, ERD và kiến trúc.
- Test checklist có expected/actual/evidence, không chỉ đánh dấu “xong”.
- Hướng dẫn clean install/run/reset/demo/backup/restore; role accounts không dùng password production.
- Báo cáo năm chương, slide và kịch bản demo normal + low confidence + scarce skill + reassign + SLA warning.

### 19.3. Những việc chưa được xác nhận trong tài liệu này

| Nội dung | Trạng thái cần giữ trung thực | Việc tiếp theo |
| --- | --- | --- |
| Schema/repository đang chạy | Chưa audit trong nhiệm vụ nghiên cứu tài liệu | Đọc source/schema thực trước migration |
| Model chạy trên máy demo | Chưa thử inference trong nhiệm vụ này | PoC tải, pin revision, token check và đo warm/cold |
| Threshold/weights/SLA/duration/skill | Cấu hình và rubric đề xuất | Xác nhận nghiệp vụ hoặc chọn trên dev/validation |
| Dataset khoảng 200 tickets | Quy mô mục tiêu, chưa phải số mẫu đã có | Tạo/thu thập và gán nhãn theo manifest |
| NLP accuracy và OR baseline | Chưa đo | Chạy experiment, thay bảng trống bằng kết quả thật |
| Giảng viên thông qua đề cương | BM02 có ghi chú cần thông qua; chưa có bằng chứng trạng thái phê duyệt | Theo dõi trong quy trình học phần; nghiên cứu/tài liệu vẫn tiếp tục |

### 19.4. Checklist chống lệch docs và code

- [ ] Tên đề tài đúng BM02, không thêm lại “Tối ưu hóa” vào tên đã nộp.
- [ ] Timeline vẫn đúng 1-2, 3-4, 5-6, 7-8, 9, 10, 11, 12; mốc ≥70% ở cuối tuần 9.
- [ ] Tất cả tài liệu dùng đúng năm actor; NLP/solver là nội bộ.
- [ ] Normal auto không có bước Supervisor approve bắt buộc.
- [ ] Priority impact/urgency, score không phải probability; version/ID/enum cùng định nghĩa.
- [ ] Constraints có skill/availability/minutes/slots/one-owner; existing assignments locked; u_i tồn tại.
- [ ] Objective priority tác động vào quyết định, cân bằng không chỉ dùng một hằng số tổng tải.
- [ ] API/DB/UI dùng một nguồn ownership/workload và protocol transaction.
- [ ] KB approval tách ticket review; Vendor không mở rộng ngoài scope.
- [ ] Kết quả thật tách cấu hình đề xuất, PoC expectation và mô phỏng.
- [ ] Thay đổi scope/rule/schema được ghi ADR/changelog, chỉnh đồng thời UC/API/ERD/test.

## Các mục được tham chiếu ở file khác

- Mục 9: [04_Assignment_Engine_OR_Tools.md](04_Assignment_Engine_OR_Tools.md)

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
