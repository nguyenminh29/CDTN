# P9-04 — Pipeline và SLA mô phỏng trên synthetic holdout

20/11/2026 — **P9-04 DONE —46/51**, `PIPELINE-P9-04-20261120-v1`, run `P9-04-20261120-01`, decision D-36. Người dùng duyệt [phạm vi P9-04](p9-engine.md) và cấp quyền đọc/parse đúng hai file holdout trong yêu cầu hiện tại. Evidence đã được kiểm và seal trước khi ghi DONE; manifest bàn giao pin thêm tài liệu/trạng thái cuối.

## Căn cứ, quyền ghi và dependency

AGENTS workspace/mirror và hai skill preflight/verify đã đọc; không có AGENTS con. Căn cứ research 00–05/09 theo các phần invariant, snapshot/workload/persistence, ba tầng đánh giá, baseline/metric và simulator 05 §16.6; file10 điều hành/task/dependency/gate/ARCH-01/nhật ký/blocker/quyết định; D-00/D-01/D-02/D-33–35, kiến trúc mục7–9. Các phần chuẩn đã đọc trong phiên được đối chiếu bằng inventory/hash, không tự thay baseline từ code.

P9-02 DONE với predictions đã seal và P9-03 DONE có artifact đúng version; dependency kỹ thuật đủ. Frozen parent SHA256 `3e9ab6b7a71586cb8bf49963856af4059e8f4e67396d2ec2d1f770a1781e61c8`, lock_id `53900ea750d3d41bf43b9a25dfac844204807d570799f5d80e21e100f171727b`. Prediction SHA256 `e35906746c0801f7cfa0f03a196c9a05afe0bd460cd54985b0be5cf1dd6cacc0`. Inputs SHA256 `ffa231a20051e64e3a03c68c5c9c5d9516a227425c74c0e0ab8534247db52225`; labels SHA256 `f4d7f2e98ee7bb49f3f914acc0bf98ebd85feebc7f841a9c3781fc541c4cdf53`. Kiểm hashes trước đọc schema/parse và trước chạy; không thiếu đầu vào.

Tạo hồ sơ này và `evidence/2026-11-20/P9-04/{prepare.ps1,invoke.ps1,execute.py,run-pipeline-holdout.py,test_pipeline_holdout.py,review.py,seal.ps1}` cùng manifest adapter/cohort/ID mapping, raw jobs/events/dispatch outcomes, metrics/comparisons/errors/environment, audit/commands/source snapshots/JUnit/replay/seal mới. Sửa runbook/file10 chỉ phần P9-04/bảng điều hành/quality/nhật ký11.2/D-36. Backup hai tài liệu tại `.local/backups/p9-04-20261120-01`, runtime/cache/temp/basetemp mới `.local/p9-04-20261120-01`, trên D. Inventory bảo vệ **4454 file**, gồm frozen experiment và evidence/runtime P9-01–03. Không ghi đè chỉnh sửa sẵn có hoặc artifact lịch sử.

Engine/NLP vẫn ở vị trí compatibility cũ; simulator ở experiment frozen. Adapter nằm trong evidence để không thêm source vào frozen inventory. Common bootstrap chỉ ensure thư mục P9-01 đã tồn tại; cache/temp được remap sang P9-04 trước application import. Không patch frozen function/global/source, không API/DB/worker/model inference, dependency upgrade, migration, Git hoặc CodeGraph.

## Adapter, cohort và cấu hình đã duyệt

Đúng 60 ID trong original input line order → numeric ticket_id 1–60, khớp sealed prediction.ticket_id; input/prediction/label IDs unique và cùng tập, group khớp. Giữ mọi mẫu review/unassigned/pending. Category/requirements/priority/estimate/dispatch deadline và auto-ready/reasons lấy nguyên predictions P9-02. Không fallback priority/requirements/gate từ gold, kể cả prediction lỗi hoặc review. Gold chỉ dùng synthetic actual duration, evaluation deadline và metric/stratification. Không chạy hoặc tune NLP lần nữa.

Ready time = created_at nếu sealed gate auto_ready, theo frozen pipeline: giả định NLP không có delay trong simulator, không phải thời gian xử lý thật. Foundation cohort không có existing jobs; owner/remaining cũ được giữ và có kiểm synthetic. Missing duration/deadline/priority vẫn trong cohort, báo riêng; không tự bịa giá trị để hoàn thành hoặc vào mẫu số SLA.

Manifest P9-04 pin adapter bytes/authorization, parent, predictions, hai holdout hashes, cohort và mapping hashes, toàn protocol/resources. UTC window `[2026-11-05T02:00,2026-11-08T02:00]`, arrivals gồm hai biên; batch boundary start+5+30k giây, max20; SLA scan60 giây. Ca resources-v1 lặp86400 giây; horizon240 phút, OR2 giây/1 worker/seed20261105, trọng số9/3/1, risk250/rebuild≤2. Bốn baseline và Random seeds0–9 dùng cùng điều kiện; một PRNG/cursor xuyên suốt mỗi simulation, reset giữa các simulation.

Tái dùng nguyên `simulate_sla.simulate` và `run_pipeline.snapshot_data`; adapter mới chỉ nối dữ liệu được duyệt. Event order completion→availability/shift→arrival→SLA scan→batch dispatch→start; một job/technician, non-preemptive, pause ngoài ca rồi tiếp tục cùng owner. Review policy NO_MANUAL_INTERVENTION; không sửa blocker để mở gate; resource shortage retry theo engine. Predicted estimate giữ reservation; synthetic actual duration quyết định finish; reservation có thể về0 trước finish khi underestimate nhưng active slot giữ tới completion.

## Metric, oracle và giới hạn

SLA missed / toàn cohort có evaluation due≤end, gồm review/unassigned/chưa hoàn thành; finish>due hoặc chưa finish tại end là missed, equality đúng hạn. Future deadline>end censored, missing deadline riêng, không gán N/A thành0. Due subgroups review/assigned nonreview/unassigned nonreview rời nhau; review và pending cũng có count/reasons/age. Assigned/weighted coverage toàn arrivals, weighted theo gold priority9/3/1 để đánh giá; P1/missing priority báo riêng, không tham gia điều phối.

Waiting created→assigned/ready→assigned trên assigned và pending wait censored tới end; fit trên assigned kèm support; load max/std/range trên cùng eligible technicians,h>0, lưu từng snapshot/existing workload. Runtime full snapshot/propose/filter/build/solve/projection/validator/oracle constraints, solve/greedy riêng; simulation wall/import/hash riêng, không model latency hoặc cold-disk claim. Giữ mọi run/attempt status/failure/hard violation và count/denominator/null. Random mean/population std/p95/support qua10simulation, không coi60mẫu tương quan là60sự cố độc lập.

Oracle riêng không gọi simulator/solver/filter để tự xác nhận. Nó dựng event calendar và tích phân thời gian làm việc qua ca, phát lại accepted decisions đã kiểm constraint, tự kiểm snapshot pending/order/batch/resource/reservation, toàn trace và final jobs, non-preemption/owner/pause/completion. SLA/waiting/count/fit/util tính lại bằng số học riêng; PRNG/cursor/tie/order replay độc lập và objective/bound kiểm từ independent arithmetic. Synthetic negative controls không parse holdout. Đây là implementation kiểm độc lập, chưa có người thẩm định chuyên môn độc lập.

Đây là **mô phỏng trên synthetic holdout đã xem ở P9-02**, dùng thời lượng/nhãn tự xây và tài nguyên giả lập; không dữ liệu vận hành, không đo causal improvement hoặc khả năng tổng quát trên doanh nghiệp. NLP-QUAL-01/ENGINE-QUAL-01 giữ OPEN theo evidence; G5/G6 không đóng riêng từ task này.

## Lệnh, kiểm chứng và kết quả

Chạy tại `D:\test\official project\helpdesk`; `invoke.ps1` dot-source storage rồi remap runtime mới, offline và exclusive-create Name/output. `run-pipeline-holdout.py check --out <new.json>` kiểm hashes/environment; `pin --out <adapter-manifest-new.json>` parse đúng hai file để pin cohort/mapping/config trước chạy; `evaluate --manifest <pinned> --out evidence/2026-11-20/P9-04/runs/<new>` mô phỏng; `replay --manifest <pinned> --evaluation <run> --out <new.json>` tái tổng hợp SLA từ raw jobs; `drift --manifest <pinned> --out <new.json>` thử tamper bản sao trong bộ nhớ. `review.py --manifest <pinned> --evaluation <run> --out <new.json>` kiểm jobs/events độc lập. Không chạy đè manifest/log/run-id cũ; code adapter đổi sau pin phải tạo pin/run mới.

Preparation PASS: parent/frozen, P9-01/P9-02/P9-03 artifacts, current docs và13candidate runtime hashes khớp;4454protected files/2backup. Tests-01 **17PASS** trên synthetic reader/ID/provenance/timeline/owner/pause/SLA denominator/censor/null. Sau thêm test priority arrival không preempt, regression-01 và **regression-02 cuối181PASS** gồm18harness +132assignment +31protocol tests. Không cộng focused hoặc lượt lặp/test lịch sử thành số test distinct mới. Hai warning dependency bool inversion giữ, không nâng package; không có failed Python command trong task này.

### Pin và kết quả thực chạy

[Adapter manifest](../../evidence/2026-11-20/P9-04/adapter-manifest-01.json) được tạo trước evaluation, adapter_lock_id `0b89a0d45b2d53308f928c95aa58d12f57b6b3669ed3da194e59933dbdc1b4af`. [Cohort60](../../evidence/2026-11-20/P9-04/adapter-manifest-01-cohort.json) và [ID mapping](../../evidence/2026-11-20/P9-04/adapter-manifest-01-id-mapping.json) giữ đủ60ID/30nhóm;55review/5auto-ready từ predictions nguyên vẹn. Hai file holdout được reader hash-bound parse khi pin và verifier kiểm provenance; evaluation đọc cohort đã pin, không inference lại model. Mọi run kiểm lại parent/prediction/holdout hashes trước dùng.

Evaluation-01 có **14 simulation**, mỗi simulation cùng60mẫu; **1190dispatch runs=85×14**, **3402trace events=243×14**. Mỗi dispatch một attempt:85OPTIMAL của OR,1105NOT_APPLICABLE của baseline;1190COMPUTED,0exception/NO_SOLUTION/REBUILD_LIMIT/hard violation quan sát. Trong85dispatch/simulation có5assignment và80lượt giữ unassigned hợp lệ khi chờ nguồn lực; không tính all-unassigned thành solver failure. Trạng thái FEASIBLE/UNKNOWN/INFEASIBLE/MODEL_INVALID/NO_WORK/REBUILD_LIMIT được regression kiểm riêng, không giả là đã quan sát trong cohort.

| Metric mỗi simulation | OR, RR, Least, Skill và từng Random seed |
| --- | --- |
| Arrivals / assigned / finished | 60 /5 /5 |
| Raw assigned coverage | 5/60=8,3333% |
| Weighted coverage gold noncritical | 29/324=8,9506% |
| Initial/final review | 55/60=91,6667% |
| Unassigned/pending/unfinished tại end | 55; giữ đủ55IDs và reasons |
| SLA missed mô phỏng | **53/58=91,3793%** |
| Due review / missed review | 53 /53=100% |
| Due assigned nonreview / missed | 5 /0=0% |
| Due unassigned nonreview | 0; rate=N/A |
| Missing deadline / future-censored | 2 /0 |
| Missing synthetic duration | 6; không tự hoàn thành, vẫn xét SLA nếu có deadline |
| Missing gold priority / P1 ngoài weighted | 2 /2; cả hai nhóm giữ trong raw cohort |
| Override / reassign | 0/60; policy không can thiệp |
| Completed lateness | 0phút mean/p95,std0,support5 |

58đến hạn gồm5finished đúng hạn và53review/unassigned chưa hoàn thành;2missing deadline không được coi là đúng hạn hoặc gán deadline giả. Future-censored0 do cửa sổ đã khóa; test riêng kiểm future-censored>0 và mẫu số0→null. Nhãn category null, priority null, missing duration và missing deadline là các tập khác nhau, không đồng nhất số lượng hoặc bỏ mẫu vì nhãn không đầy đủ.

| Gold priority, chỉ metric | Assigned/total | Weighted numerator/denominator |
| --- | --- | --- |
| P1_CRITICAL | 0/2 | Ngoài9/3/1; N/A |
| P2_HIGH | 3/30 | 27/270 |
| P3_MEDIUM | 0/14 | 0/42 |
| P4_LOW | 2/12 | 2/12 |
| Missing | 0/2 | Không gán trọng số; N/A |

Waiting created→assigned và ready→assigned: support5, mean8,283333phút, population std16,4, p95nearest-rank41,083333phút. Một mẫu `FND-016-1` đến02:16, chờ capacity tới02:57:05; bốn mẫu khác được giao sau5giây. Pending wait censored55mẫu: mean4261,672727phút,min4220,max4308, giữ từng ID; không cộng những age này vào completed waiting hoặc thay bằng0. Assignment khác start: `FND-014-2` giao02:14:05 nhưng bắt đầu02:59:05 sau job đang chạy cùng owner, đúng non-preemption.

### Fit/load/runtime và tradeoff

Fit assigned mean0,6,std0,support5 cho mọi simulation. Mean trên85dispatch snapshot của max util=0,442254902;std util=0,186729940;range util=0,442254902, giống nhau giữa các phương pháp. Từng snapshot lưu đủ eligible utilization và existing loads; đây là committed load/capacity, không busy-time utilization. Ví dụ snapshot đầu có5eligible tech, load trước0, util sau(0,75;0;0;0;0),std0,3; không bỏ người không có skill batch khỏi mẫu số balance.

| Phương pháp | Simulation wall ms | Full dispatch mean ms | Solve/selection mean ms | Support dispatch |
| --- | --- | --- | --- | --- |
| OR | 2174,4763 | 6,157371 | 0,977847 | 85 |
| Round-robin | 1780,3309 | 3,364644 | 0,168473 | 85 |
| Least workload | 2052,7993 | 4,149119 | 0,197468 | 85 |
| Skill first | 2035,7192 | 4,864152 | 0,233021 | 85 |
| Random mean±population std qua10simulation | 1848,7003±265,2030 | 3,674267±0,485959 | 0,186986±0,025748 | 850,từng seed85 |

Random simulation wall p95=2510,5778ms; p95 của10seed-mean dispatch=4,630086ms và selection=0,240944ms. Mỗi raw run còn giữ full per-dispatch distribution/p95 và mọi timings; không nhầm p95 của10mean với p95 của850dispatch. Deterministic chỉ1simulation, variance seed không có ý nghĩa ước lượng; số0std trong helper là mô tả support1. Không failure hoặc missing runtime bị loại; fresh process hash/import/environment và command elapsed tách trong environment/command JSON; không nạp model nên không đo lại NLP latency/cold load. Simulation wall gồm event loop vàdispatch, không phải72giờ thời gian thật hoặc SLA kỹ thuật.

Random0–9 có mean±std: rawcoverage8,3333%±0điểm%,weighted8,9506%±0,SLA missed91,3793%±0,review91,6667%±0,fit0,6±0. Support10complete simulation,không missing; cùng kết quả trên seed hiện tại không chứng minh luôn tương đương khi dữ liệu/nguồn lực thay đổi.

**Bằng:** toàn bộ coverage/weighted/SLA/review/waiting/fit/load của OR bằng bốn baseline và từng Random seed. **Kém về thời gian quan sát:** OR full dispatch mean và selection mean cao hơn mọi baseline mean; simulation wall cao hơn bốn baseline mean. **Tốt:** không quan sát lợi ích OR về coverage/SLA/fit/load trên cohort này; so từng Random seed có chênh lệch wall time hai chiều trong [comparisons](../../evidence/2026-11-20/P9-04/report-01/comparisons.json), không dùng biến động timing để kết luận chất lượng điều phối tốt hơn. Mọi delta/relation theo metric và từng Random seed được giữ, không gộp một winner score.

**NLP-QUAL-01 tiếp tục OPEN:**5/60qua gate tạo mức điều phối thấp,55review không có human intervention nên53due vẫn missed trong mô phỏng. Đây là hệ quả của cấu hình/gate đã khóa cùng giả định NO_MANUAL_INTERVENTION; không dự báo tỷ lệ trễ thực tế tại doanh nghiệp. **ENGINE-QUAL-01 tiếp tục OPEN:** P9-04 không cho thấy ưu thế coverage/SLA; counterexamples weighted/raw và projection loss P9-03 vẫn là evidence riêng, không bị cohort này vô hiệu. Không chỉnh model/threshold/reference/policy/solver để cải thiện số đo sau khi xem holdout.

### Kiểm độc lập và artifacts

[Summary và14raw gzip](../../evidence/2026-11-20/P9-04/runs/P9-04-20261120-evaluation-01/summary.json),[environment](../../evidence/2026-11-20/P9-04/runs/P9-04-20261120-evaluation-01/environment.json),[metrics đủ count/support/denominator](../../evidence/2026-11-20/P9-04/report-01/metrics.json),[CSV14rows](../../evidence/2026-11-20/P9-04/report-01/metrics.csv),[errors ledger](../../evidence/2026-11-20/P9-04/report-01/errors.json),[181PASS JUnit cuối](../../evidence/2026-11-20/P9-04/regression-02.xml),[independent review cuối](../../evidence/2026-11-20/P9-04/independent-review-02.json),[replay](../../evidence/2026-11-20/P9-04/replay-01.json),[drift](../../evidence/2026-11-20/P9-04/drift-01.json).

Independent-review-01 và02 PASS mọi60IDs/provenance,14event calendars/toàn3402events/final jobs,1190snapshots/resource/reservation/owner/order/batch/hard constraints,85ORcost/bound và baseline choices/persistent state. SLA/waiting/null/count/fit/util được tính lại bằng arithmetic riêng; review02 thêm JSON/CSV/Random stats/comparison relations.4454protected hashes/additions-removals0,2backup nguyên;preflight-final parent/prediction/holdout/environment PASS. Chưa có lỗi Python; giữ toàn logs/source snapshots và warning. PowerShell harness syntax PASS; same adapter bytes giữa pin/evaluation/final, same runner/review/test bytes của regression cuối. Python writers đã exit, PID/creation kiểm và read handles chặn ghi logs/JSONL trước [evidence seal trướcDONE](../../evidence/2026-11-20/P9-04/evidence-seal.json); [manifest bàn giao](../../evidence/2026-11-20/P9-04/manifest.json) pin artifacts cùng ba tài liệu cuối. Audit giới hạn Python thuộc run; mọi decode event chỉ đúng hai path/hash được duyệt, không audit toàn máy. Runbook append-only và file10 chỉ control/P9-04/quality/log/D-36; frozen/source/candidate/old evidence nguyên, không DB/API/worker/model/Git/CodeGraph. Giữ ARCH-01 IN_PROGRESS/INV-02 và G5/G6 chưa nghiệm thu.

## Phạm vi P9-05 để bàn giao

Sau P9-04 đủ seal, đề nghị **P9-05** chỉ tổng hợp bằng chứng đã seal; chưa thực hiện. Các file/thao tác đề nghị:

- Tạo `docs/implementation/p9-results.md` và harness/evidence mới `evidence/<ngày-run>/P9-05/{prepare.ps1,invoke.ps1,execute.py,aggregate-results.py,test_results_aggregation.py,review.py,seal.ps1}`; bảngCSV/JSON, figuresSVG/PNG, metric/error/RQ crosswalk, commands/source snapshots/audit/replay/manifest riêng; backup/runtime/cache/temp mới trênD.
- Đọc derived artifacts đã seal của P9-02 (predictions/metrics/confusion/errors/latency), P9-03 (development gold outcomes/oracle/metrics/comparisons) và P9-04 (cohort mapping/raw jobs-events/metrics/comparisons). Kiểm hashes trước dùng, giữ provenance source-run/denominator/support; không cần decode lại holdout, không inference/solve/simulation mới hoặc tuning.
- Tổng hợp ba tầng riêng; bảng/hình từ raw số đo, Random mean/population std/support rõ; phân tích tốt/bằng/kém và lỗi đại diện. RQ-01/02 theo routed NLP/gate, RQ-03 theo development gold, RQ-04 tradeoff fit/load/risk của cấu hình đã khóa, không tự thêm ablation; RQ-05 phân biệt evidence chức năng can thiệp với simulation NO_MANUAL_INTERVENTION. Không lấy precision/selective0trên5mẫu hoặc0hard violations làm chất lượng vận hành, không gọi development gold là independent test.
- Dùng công cụ vẽ tiêu chuẩn đã có, không nâng/cài package làm drift frozen environment; nếu thiếu dependency hoặc cần thêm thí nghiệm/baseline thì trình diff riêng. Oracle aggregation/figure values/replay, link/scope/hashes/writers/seal; giữ mọi lỗi/lịch sử.
- Sửa runbook/file10 chỉ P9-05/bảng điều hành/ảnh hưởng quality/nhật ký11.2/quyết định. Chỉ đề nghị DONE47/51 khi đủ bảng/hình/phân tích/RQ và kiểm chứng/seal. **G5 cần phê duyệt/nghiệm thu riêng** theo yêu cầu hiện tại; G6/P10, Git commit/push và CodeGraph không mở theo scope này.
