# P9-03 — Engine trên development gold

20/11/2026 — **P9-03 DONE —45/51**, `ENGINE-P9-03-20261120-v1`, run `P9-03-20261120-01`, decision D-35. Người dùng duyệt trực tiếp đúng [phạm vi P9-03](p9-nlp.md) trong yêu cầu hiện tại. Evidence được kiểm và seal trước khi cập nhật DONE; manifest cuối pin thêm tài liệu/trạng thái bàn giao.

## Căn cứ và phạm vi

Đã đọc AGENTS workspace/mirror, không có AGENTS con; skill preflight/verify; START_HERE/README/00; file10 mục1–5, ARCH-01, nhật ký/blocker mới và toàn mục13; research01 invariant,02 snapshot/workload/persistence,04 engine,05 §15–16,09 contract/capacity/SLA và báo cáo kiến trúc §7–9. Giữ D-00/D-01/D-02/D-33; P9-01 DONE và P3-05 có artifact đúng version. P9-02 được bảo toàn và chỉ là evidence NLP, không cấp quyền dùng holdout cho engine. Không thiếu đầu vào P9-03.

Tạo hồ sơ này, harness `evidence/2026-11-20/P9-03/{prepare.ps1,invoke.ps1,execute.py,run-engine-gold.py,test_engine_gold.py,review.py,seal.ps1}` và các snapshots/outcomes/metrics/comparisons/errors/environment/commands/audit/JUnit/replay/drift/manifest mới. Sửa runbook/file10 đúng P9-03/bảng điều hành/ENGINE-QUAL-01/nhật ký11.2/D-35. Backup hai tài liệu tại `.local/backups/p9-03-20261120-01`; runtime/cache/temp/basetemp mới `.local/p9-03-20261120-01`, trên D. Inventory bảo vệ 4288 file, gồm experiment frozen, evidence và runtime P9-01/P9-02, candidate và source/config/data. Không move/delete, không sửa production/frozen/baseline/dependency/AGENTS/skill, không DB/API/worker/model/Git/CodeGraph.

Source engine vẫn ở `app/assignment`, theo compatibility đã giữ trong ARCH-01; harness evidence không thêm source vào tập frozen hoặc chuyển module. Frozen common bootstrap chỉ ensure các thư mục P9-01 đã tồn tại; adapter remap toàn bộ cache/temp sang P9-03 trước application import. Không patch frozen function/global/source.

## Cohort, cấu hình và giới hạn

Đây là **development gold/scenario đã dùng trong phát triển**, không phải engine holdout độc lập mới hay ground truth doanh nghiệp. Đúng16 dispatch/review scenarios trong `datasets/scenarios-v1/scenarios.json` và2counterexample P3 đã pin;8command/commit cases ngoài phạm vi engine được liệt kê trong summary. Không đọc/parse foundation holdout hoặc dùng nhãn NLP để dựng batch engine.

Frozen SHA256 `3e9ab6b7a71586cb8bf49963856af4059e8f4e67396d2ec2d1f770a1781e61c8`, lock_id `53900ea750d3d41bf43b9a25dfac844204807d570799f5d80e21e100f171727b`. `AssignmentEngine`, bốn baseline và production validator dùng nguyên version frozen. Cùng snapshot/gold requirement/priority/estimate/resources/gate/policy/horizon/risk/projection/rebuild; baseline priority→due→created→id. Random0–9/candidates id tăng; RR id tăng/cursor; Least workload phút→util→id; Skill fit mandatory→phút→id. Mỗi gold scenario là một snapshot độc lập, reset state theo scenario/seed; không ghép thành chuỗi nguồn lực giả. State được giữ trong các SLA rebuild theo production rollback, cùng kiểm trace; multi-batch PRNG/cursor có regression riêng.

Horizon240phút;α1/β2/γ2,Q1000,H240,priority9/3/1;M=Vmax+1;2giây/1worker/seed20261105. Block SLA risk=true,threshold250,rebuild≤2; không deadline hard constraint hoặc strict priority. Oracle frozen không import production helpers: tự tính eligibility/owner/phút/slots/fit/cost/objective và liệt kê≤200000lựa chọn. Verifier mới tự dựng gate/pairs/PRNG/order/queue projection, kiểm lại raw counts/weighted coverage/fit/util. Reviewer là implementation độc lập, chưa có người thẩm định chuyên môn độc lập.

Assigned/weighted coverage gồm mọi decision ticket trong snapshot, kể cả review; weighted chỉ9/3/1, P1 được báo raw riêng. By-priority có count/denominator/null; fit trên assigned kèm support; balance chỉ cùng tập account-role/department/available/on-shift,h>0 kể cả không có skill batch. Existing overload giữ trong util và không nhận mới. Runtime gồm snapshot+full propose/filter/build/solve/projection/production validator+oracle constraint metric; enumeration/cost verification tách riêng, solve/selection từng attempt và tổng giữ raw. Random mean/population std/p95/support/missing theo từng scenario, không coi18scenario là18seed lặp.

Waiting chỉ đo created→**proposed assignment** tại snapshot; không có commit hoặc diễn biến queue. `ready_at` vắng nên ready→assigned=N/A; pending count/age tại snapshot giữ riêng, không gán0 thành đã giao hoặc gọi age đó là completed wait. SLA projection là risk proxy, không SLA violation thực/mô phỏng. So sánh tốt/bằng/kém theo từng metric, không suy một winner chung hoặc chỉ lấy assigned rate.

## Lệnh và kiểm chứng

Từ `D:\test\official project\helpdesk`, mỗi PowerShell dot-source storage qua `invoke.ps1`, dùng Name/output **mới**; scripts giữ exclusive-create/log/source snapshot và offline/audit boundary. `run-engine-gold.py check --out <new.json>` kiểm frozen code/data/model bytes/environment trước engine import; `evaluate --out evidence/2026-11-20/P9-03/runs/<new>` đánh giá; `replay --evaluation <run> --out <new.json>` tái tổng hợp; `drift --out <new.json>` đổi bản sao inventory trong bộ nhớ để xác nhận guard, không sửa frozen. `review.py --evaluation <run> --out <new.json>` kiểm raw/gate/oracle/metric/integrity độc lập. Lệnh thực/exit/PID/elapsed ở command JSON; không chạy đè attempt cũ.

Preparation PASS:244frozen file,500P9-01sealed artifacts, P9-02 artifacts/documents và13candidate runtime hashes khớp trước ghi. Tests-01:18PASS/1FAIL do harness so float solver-objective tuyệt đối; giữ source/log/XML. Tests-02:19PASS sau tolerance abs1e-7/rel1e-10 chỉ trường float; U/V/M/F và nghiệm oracle nguyên kiểm chính xác. Warning dependency bool inversion giữ; không nâng package. Các kết quả lịch sử P9-01/P9-02 không cộng vào số test mới.

## Kết quả và seal

Evaluation-01 hoàn tất **252outcomes=18scenario×(OR+RR+Least+Skill+10Random)**, **274attempts** gồm20OPTIMAL của OR và254NOT_APPLICABLE của baseline. Không exception,NO_SOLUTION,REBUILD_LIMIT hoặc hard violation quan sát. Hai attempt OR thêm là rebuild SLA ở near-deadline và counterexample projection. Mọi16expected outcome OR khớp;2counterexample giữ làm phân tích tradeoff. Oracle liệt kê20/20attempt OR PASS, gồm F/U/V/M và bound; OPTIMAL áp dụng model của từng attempt, không chứng minh tối ưu kết quả sau gate/rebuild.

Các trạng thái FEASIBLE/UNKNOWN/INFEASIBLE/MODEL_INVALID/NO_WORK/REBUILD_LIMIT **không xuất hiện trong gold run**; hồi quy mới kiểm nhánh không đọc nghiệm/bound khi không có nghiệm, real FEASIBLE/UNKNOWN và solver controls. Không đổi config frozen để ép những trạng thái này vào lượt gold. Hard violation theo partition/binding/gate/account-role-department-availability/mandatory skill/phút/slots/owner/status đều0; giữ đủ numerator, reason và raw input/output. Existing overload1,5 không phải assignment mới vi phạm: residual0 của người overload, owner cũ giữ nguyên.

### Coverage, fit và priority

Bảng gộp **26ticket instances/18scenario khác nhau**, gồm1P1 trong raw và85đơn vị trọng số noncritical. Đây chỉ là mô tả bộ scenario; không suy thành tỷ lệ tổng quát của ticket thực. Random gộp mỗi seed trước rồi báo mean/population std; hàng tổng120/260 là180lượt scenario, không phải260sự cố độc lập. Deterministic chỉ1lượt/scenario, không gán ý nghĩa variance seed=0 cho chúng.

| Phương pháp | Assigned raw | Weighted coverage | Fit mean/support | P1;P2;P3;P4 assigned/total |
| --- | --- | --- | --- | --- |
| OR-Tools | 11/26=42,3077% | 51/85=60% | 0,672727/11 | 0/1;3/3;8/18;0/4 |
| Round-robin | 13/26=50% | 45/85=52,9412% | 0,630769/13 | 0/1;2/3;8/18;3/4 |
| Least workload | 13/26=50% | 45/85=52,9412% | 0,630769/13 | 0/1;2/3;8/18;3/4 |
| Skill first | 12/26=46,1538% | 42/85=49,4118% | 0,633333/12 | 0/1;2/3;7/18;3/4 |
| Random0–9 | 120/260; seed mean46,1538%±2,9792điểm% | 468/850; seed mean55,0588%±5,0410điểm% | pooled0,636667/120 | 0/10;24/30;78/180;18/40 |

P1 có weighted denominator0 ở scenario Critical nên weighted coverage=N/A, không ghi0%. Theo priority, numerator/denominator/value đầy đủ trong raw metrics; weighted của mỗi tier noncritical tương đương raw trong tier vì cùng trọng số. Fit chỉ trên assigned, luôn đọc cùng coverage và support.

| Scenario | OR assigned/total | RR | Least | Skill | Random mean assigned/total |
| --- | --- | --- | --- | --- | --- |
| F-S01-normal | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| F-S01-existing-fixed | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| F-S02-rare-skill | 2/2 | 1/2 | 1/2 | 1/2 | 1,4/2 |
| F-S03-priority-capacity | 1/2 | 1/2 | 1/2 | 1/2 | 1/2 |
| F-S04-one-no-skill | 1/2 | 1/2 | 1/2 | 1/2 | 1/2 |
| F-S04-no-resources | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S05-off-shift | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S05-leave-unavailable | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-minutes-short | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-slots-full | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S06-near-deadline | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S06-breached-no-skill | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S07-information-review | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S08-critical | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| F-S11-existing-overload | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| F-S11-waiting-reservation | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| DEV-weighted-vs-raw-count | 2/5 | 4/5 | 4/5 | 4/5 | 3,2/5 |
| DEV-soft-objective-projection-loss | 1/2 | 2/2 | 2/2 | 1/2 | 1,4/2 |

### Load, runtime và các trường hợp tốt/bằng/kém

| Phương pháp | Mean scenario max/std/range util | Support/N/A | Full runtime mean±std;p95 ms | Solve/selection mean;p95 ms |
| --- | --- | --- | --- | --- |
| OR-Tools | 0,476111/0,087500/0,175000 | 15/3 | 7,5365±5,7417;25,2426 | 2,9858;19,3701 |
| Round-robin | 0,476111/0,116667/0,233333 | 15/3 | 3,1524±1,2118;5,9472 | 0,1815;0,3602 |
| Least workload | 0,476111/0,116667/0,233333 | 15/3 | 3,3683±1,6275;7,3815 | 0,1752;0,2767 |
| Skill first | 0,476111/0,120833/0,241667 | 15/3 | 3,6551±1,8135;8,7378 | 0,2719;0,8110 |
| Random | 0,476111/0,105833/0,211667 | 150/30 | 3,2023±1,7072;7,2512 | 0,1979;0,4679 |

Util là projected committed load/capacity; bảng lấy mean của15max/std/range theo scenario, không trộn thành một phân bố technician chung. Ba scenario không có eligible technician là N/A. Mọi technician/existing load và support giữ trong raw; max1,5 ở existing-overload giữ cùng mẫu số cho mọi phương pháp. Runtime support18/deterministic và180Random,0missing; p95 nearest-rank, std population. Solve của baseline là greedy selection, không CP-SAT. Enumeration/cost verification có timing riêng trong CSV/raw, không gộp vào full assignment runtime.

Máy Windows11 Pro10.0.26200,Intel i7-8850H6core/12logical,16.480.316KiB visible RAM,Python3.12.14; package/executable hash theo frozen environment. Fresh-process frozen hash/environment check4226,413ms và application import4148,170ms tách khỏi per-proposal runtime. Engine/config initialization ngoài timer mỗi proposal; command elapsed giữ toàn lượt. Không cold-disk claim; không flush OS cache, không deterministic runtime repeat hoặc latency vận hành. Tất cả phương pháp dùng cùng timer boundary; phép so runtime từng scenario chỉ mô tả lượt thực đo.

| OR so với baseline | Raw tốt/bằng/kém | Weighted tốt/bằng/kém/N/A | Fit tốt/bằng/kém/N/A |
| --- | --- | --- | --- |
| Round-robin | 1/15/2 | 2/14/1/1 | 3/6/0/9 |
| Least workload | 1/15/2 | 2/14/1/1 | 3/6/0/9 |
| Skill first | 1/16/1 | 2/15/0/1 | 2/7/0/9 |
| Random mean/scenario | 1/15/2 | 2/14/1/1 | 3/6/0/9 |

Max utilization bằng ở15scenario có mẫu;3N/A. Std/range OR tốt1/bằng13/kém1/N/A3 so RR/Least/Random mean; soSkill tốt1/bằng14/kém0/N/A3. Runtime OR chậm hơn RR16/18,Least15/18,Skill15/18,Random mean17/18; không diễn giải những chênh lệch nhỏ như benchmark chắc chắn. `comparisons.json` giữ từng metric/delta/relation và `metrics.json` giữ thêm180so sánh từng Random seed, không chỉ mean.

- **Tốt:** rare-skill OR giaoT1→B,T2→A,2/2 và6/6weighted; RR/Least/Skill1/2,3/6; Random4/10seed giao đủ,mean1,4/2 và4,2/6. ORfit0,7,std-util0 so deterministic baselinefit0,6,std0,5.
- **Bằng:** priority-capacity mọi phương pháp1/2,weighted9/10; information/Critical/thiếu nguồn lực đều giữ unassigned đúng reason. Bằng0assigned trong các case này là tuân gate/hard constraint, không chứng minh chất lượng phục vụ.
- **Tradeoff trọng số:** DEV-weighted-vs-raw-count OR2/5 nhưng18/21weighted; RR/Least/Skill4/5 nhưng12/21. Random mean3,2/5 và14,4/21. Objective ưu tiên weighted coverage, không tối đa raw count hoặc strict priority theo tier.
- **Kém sau projection:** DEV-soft-objective-projection-loss OR1/2,3/6 sau2attempt; RR/Least2/2,6/6 sau1attempt. Skill1/2,3/6; Randommean1,4/2,4,2/6. ORfit1,0 cao hơnRR/Least0,8 nhưngstd-util0,0625 kém0 vàcoverage thấp hơn; nghiệm tối ưu từng attempt không tối ưu toàn bộ heuristic hậu kiểm.

**ENGINE-QUAL-01 tiếp tục OPEN theo evidence mới.** Bộ development nhỏ đã dùng thiết kế không chứng minh ưu thế tổng quát hoặc chất lượng vận hành. NLP-QUAL-01 OPEN và kết quả NLP holdout giữ nguyên; INV-02 legacy DB limitation/ARCH-01 IN_PROGRESS giữ. G5/G6 chưa đóng từ riêng engine.

### Artifact và kiểm chứng cuối

[Raw snapshots](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/snapshots.json),[outcomes](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/outcomes.json),[20oracle checks](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/oracle-checks.json),[summary/support/status](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/summary.json),[comparisons](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/comparisons.json),[metrics JSON](../../evidence/2026-11-20/P9-03/metrics.json),[CSV252rows](../../evidence/2026-11-20/P9-03/metrics.csv),[environment](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/environment.json),[errors ledger](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/errors.json),[final182PASS JUnit](../../evidence/2026-11-20/P9-03/regression-02.xml),[independent review cuối](../../evidence/2026-11-20/P9-03/independent-review-02.json),[evidence seal trướcDONE](../../evidence/2026-11-20/P9-03/evidence-seal.json),[manifest bàn giao](../../evidence/2026-11-20/P9-03/manifest.json).

Independent-review-01 và02 PASS252outcomes/274attempts: gate/hard candidates/baseline trace/PRNG/cursor/SLA projection/rebuild/objective/bound/enumeration/metric count-fit-util/runtime/receipt;review02 thêm pooled/per-seed/by-priority/CSV252rows/comparison relation.4288protected files,không additions/removals,2backup nguyên. Regression-01 và **regression-02 cuối182PASS** gồm19harness+132assignment+31protocol,khôngDB; không cộng19focused hoặc lượt lặp/test lịch sử thành số test distinct mới. Replay-01/drift-01/preflight-final-01 PASS; drift chỉ thay inventory bản sao trong bộ nhớ. Giữ toàn bộ tests-01 lỗi và source snapshot,2warning bool inversion. PowerShell harness syntax PASS. Sealer kiểm same adapter bytes của evaluation và same runner/review/test bytes của final regression,receipt/hardware/protected/backup;Python writers/PID-creation đã exit,giữ read handles chặn ghi log/JSONL trước seal. Audit chỉ run-owned Python,0holdout decode;không nhận là audit toànmáy. Frozen protocol/candidate/source và toàn artifact NLP holdout giữ nguyên;runbook append-only/file10 chỉcontrol-P9-03-ENGINE-QUAL-01-log-D35 được kiểm scope. Evidence seal trướcDONE và manifest cuối pin artifacts/tài liệu/trạng thái45/51.

## Phạm vi P9-04 đề nghị để duyệt riêng

Chưa thực hiện. Sau P9-03 đủ seal, đề nghị tạo `docs/implementation/p9-pipeline.md`, harness/evidence mới `evidence/<ngày-run>/P9-04/{prepare.ps1,invoke.ps1,execute.py,run-pipeline-holdout.py,test_pipeline_holdout.py,review.py,seal.ps1}` cùng raw jobs/dispatch outcomes/metrics/SLA/waiting/status/comparisons/errors/environment/commands/audit/replay/manifest; backup/runtime/cache/temp riêng trênD. Sửa runbook/file10 chỉ P9-04/bảng điều hành/quality/log/decision.

Đề nghị tái dùng **predictions P9-02 đã seal** tại `evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/predictions.json` làm đầu vào NLP, kiểm hash/schema/đủ60ID, không chạy/tune lại model. Cần duyệt riêng quyền đọc/parse đúng `datasets/foundation-v1/test/inputs.jsonl` (SHA256 `ffa231a20051e64e3a03c68c5c9c5d9516a227425c74c0e0ab8534247db52225`) và `labels.locked.jsonl` (SHA256 `f4d7f2e98ee7bb49f3f914acc0bf98ebd85feebc7f841a9c3781fc541c4cdf53`) cho adapter/cohort/truth mapping; ID/order/input-time-only, gold chỉ synthetic duration/deadline/common SLA denominator, không sửa NLP/gate/requirement cho phương pháp nào. Trước chạy phải pin adapter, batch/window/cohort/manifest mới riêng P9-04, dẫn frozen parent nguyên bytes; không sửa frozen-v1 hoặc tự mở rộng engine gold.

Giữ nguyên simulator frozen: UTC `[2026-11-05T02:00,2026-11-08T02:00]`, cùng arrival/resource/ca/duration/deadline/review no-intervention; completion→availability/shift→arrival→SLA scan→dispatch→start; một job/tech, không preempt, pause ngoài ca, owner cũ cố định, pending/censored/missing deadline tách. Chạy OR/bốn baseline/Random0–9 với persistent PRNG/cursor qua batches; SLA missed gồm mọi ticket due≤end kể cả review/unassigned/chưa finish, future due censored. Báo count/denominator/support/null, cold/runtime/attempt statuses, waiting created-ready→assigned/pending, fit/util/hard violations và tradeoff; oracle độc lập/replay/drift/writers/integrity/seal. Đây là mô phỏng trên synthetic holdout đã xem trong P9-02, không phép đo vận hành hoặc engine test mới. Ngoài scope/baseline/production cần diff và duyệt riêng; P9-05/G5/G6/Git/CodeGraph không mở theo đề nghị này.
