# P9-01 — Protocol đánh giá và khóa phiên bản

19/11/2026 — `p9-evaluation-v1`. **P9-01 DONE —43/51**, protocol/config/manifest đã khóa và CLI có bằng chứng cùng source cuối. Phạm vi được người dùng duyệt từ [P8-04](p8-acceptance.md) cùng yêu cầu triển khai P9-01; ghi D-33 tại file 10. Chỉ khóa protocol và kiểm dev/validation; chưa mở nội dung holdout/P9-02–04. Không thay candidate, production, baseline, dependency, DB/API/worker, Git hoặc CodeGraph.

## Tiền kiểm và phạm vi

AGENTS workspace/mirror, hai skill preflight/verify, START_HERE/README/00; file10 §1–5/ARCH-01/nhật ký mới/blocker/§13; research01 invariant/policy/lifecycle,02 workload/persistence,05 §15–16.7,09 §5–8/11/14; báo cáo kiến trúc §7–9 đã đối chiếu. D-00/D-01/D-02 giữ. Thư mục experiment mới theo D-01; NLP/assignment ở vị trí compatibility cũ, chưa di chuyển để đóng ARCH-01.

Dependency P8-04 DONE/G4 75/100,6/6 gate,42/51; P3-05 DONE/bốn baseline. 293 checksum P8-04 source/document/artifact và bảy source engine P3 khớp trước ghi; 13 candidate runtime hashes khớp. Không thiếu đầu vào P9-01. Nội dung holdout và kết quả nghiên cứu cuối thuộc P9-02–05, chưa được thực hiện. Evidence dependency là lịch sử, không được cộng vào test mới.

Tạo hồ sơ này, `experiments/p9-evaluation-v1/README.md`, `src/{common,freeze,check_leakage,run_nlp,run_engine,run_pipeline,simulate_sla,summarize,oracle}.py`, `config/protocol-v1.json`, `manifests/frozen-v1.json` sau nghiệm thu, test `backend/tests/unit/test_p9_protocol.py`. Sửa runbook và file10 chỉ bảng điều hành/P9-01/log11.2/D-33. Draft manifests và raw runs có tên riêng trong experiment; evidence/harness tại `evidence/2026-11-19/P9-01`, backup hai tài liệu `.local/backups/p9-01-20261119-01`, runtime `.local/p9-01-20261119-01`; inventory bảo vệ 3579 file. Không move/delete. Đối chiếu/khôi phục dùng backup trước ghi, không reset/clean dirty workspace.

## Ba tầng và điều kiện so sánh

| Tầng | Đầu vào và tập kiểm P9-01 | Ranh giới |
| --- | --- | --- |
| NLP độc lập | 100 dev/40 validation, title/description/impact/urgency tại tạo | Không dùng solution/future comment/gold làm đầu vào. Gold chỉ metric |
| Engine-gold | 16 scenario dispatch/review P1 + hai counterexample P3 đã có | Gold category/requirements/priority/estimate; cùng snapshot/policy/gate/resources cho năm phương pháp. Tám command/commit case không nhận là nghiệm thu engine |
| Pipeline | Cùng toàn bộ arrival cohort dev/validation; output NLP/policy/gate thật | Engine chỉ nhận effective data do NLP; gold duration/deadline là synthetic simulator truth chung. Review không bị loại khỏi cohort/SLA |

Tái dùng nguyên `app.nlp.service.NLPService`, `app.assignment.engine.AssignmentEngine`, `BaselineState` và validator production hiện hành. Oracle experiment không import filter/cost/solver/validator production; tự tính skill/account/role/department/ca/phút/slots/partition/owner, objective và liệt kê batch nhỏ≤200000 lựa chọn. Đây là implementation độc lập, chưa có reviewer chuyên môn độc lập. Enum/DTO được runner dùng để kiểm cấu trúc, không thay oracle số học.

Baseline chung ticket order priority rank → due_at → created_at → id. Random chọn candidate id tăng với seeds **0,1,2,3,4,5,6,7,8,9**. RR id tăng/cursor tiến sau chọn; Least phút remaining thấp → utilization → id; Skill fit mandatory cao → phút remaining → id. PRNG/cursor giữ qua batch cùng simulation và khôi phục khi SLA rebuild bỏ proposal; mỗi scenario/simulation mới reset state. Cùng thông tin gate/policy/risk/projection/rebuild/horizon/resources/order/tie. OR nhìn cả batch; baseline cập nhật phút/slots sau mỗi chọn. Không dùng manual intervention trong lượt tự động; override/reassign count=0 với denominator cohort công bố. Demo can thiệp chức năng P8 là evidence khác.

## Giá trị protocol

| Nhóm | Giá trị khóa | Căn cứ |
| --- | --- | --- |
| Model | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, PyTorch CPU/4 threads,384 chiều,128 token gồm special | model-lock/P2-01 |
| NLP | max-reference; references-v1/nlp-rule-v1/taxonomy-v1; nfc-whitespace-v1/title-description-v1; τscore=.75/τmargin=.12 | candidate/config giữ nguyên |
| Policy | policy-v1; priority9/3/1 cho P2/P3/P4; P1 khỏi auto và khỏi weighted denominator, vẫn trong raw/SLA | policy-v1/05 §15/09 §8 |
| Solver | M=bounded Vmax+1; α=1 β=2 γ=2; Q=1000; H=240; risk threshold250; block=true; rebuild≤2; seed20261105;2s;1 search worker; horizon240m | policy-v1, không deadline hard constraint/strict priority |
| Simulator window | UTC `[2026-11-05T02:00,2026-11-08T02:00]`,72h; arrivals gồm biên; due≤end vào SLA | 05 §16.6, tham số experiment mới trong phạm vi duyệt |
| Ca | resources-v1 02:00–10:00 UTC, lặp86400s; nguyên skills/availability/capacity/max_active | Giả định simulator, không đổi engine thành lịch nhiều ca |
| Dispatch | boundary start+5+30k giây; gom5s,resource retry30s,max20; SLA scan60s | 09 §11, common experiment cadence |
| Review | NO_MANUAL_INTERVENTION; giữ thông tin thiếu/Critical, risk re-evaluate theo engine; quá hạn chưa owner chuyển review; không tự clear blocker để ép giao | 05 §16.1/16.6,09 §8 |
| Environment | Python executable/hash/version, OS/CPU/RAM, toàn bộ installed package versions, requirements lock/model11file | Frozen manifest + hardware evidence |

Config JSON là cấu hình chạy; frozen manifest pin bytes/code/data/environment. Candidate giữ cả status lịch sử `VALIDATION_CANDIDATE_NOT_P9_FROZEN`; frozen trạng thái ở manifest experiment, không viết lại candidate/hash. Nếu drift: dừng trước model/solve, trình diff version/revalidation riêng, không sửa hash vượt guard.

## Metric và mẫu số

Mọi rate lưu `{count,denominator,value}`; mẫu số0→JSON null/N/A. Không giả 0% khi không có mẫu. Không bỏ failure khỏi runtime/cohort. Support/missing/count được lưu cùng giá trị.

| Metric | Định nghĩa |
| --- | --- |
| Category accuracy | Primary conservative: category đúng gold xác định / **toàn input**. Gold null là unadjudicable, không được credit đúng; báo riêng support null và accuracy có điều kiện trên gold xác định. OTHER đúng chỉ khi gold OTHER; OTHER trên specialist là sai |
| Macro-F1/confusion | Sáu class cố định NETWORK/HARDWARE/SOFTWARE/ACCOUNT_ACCESS/EMAIL_COLLAB/OTHER; support/TP/FP/FN từng class, ERROR column; gold null không ép thành class. Class vắng góp0 vào fixed macro, F1 riêng null nếu không có TP/FP/FN; denominator macro=6 |
| Skill exact | Đúng toàn bộ mandatory skill_id+min_level / gold category xác định; gồm known OTHER với bộ rỗng, gold null loại vì requirement chưa xác định và báo count |
| Skill micro P/R/F1 | TP/(TP+FP),TP/(TP+FN),2TP/(2TP+FP+FN) theo mandatory skill_id; per-skill support/count; min-level mismatch / số ID chung báo riêng |
| Information coverage/review | Information gate pass / toàn input hợp lệ thử; auto_ready coverage báo riêng. Review rate=(không auto_ready)/toàn input; runtime failure đếm riêng. Critical có thể information_pass nhưng vẫn review/không auto_ready |
| Selective category error | Category không đúng hoặc unadjudicable trong gate-pass / số gate-pass;0pass→null |
| Unsafe gate pass | Gold review_required hoặc Critical nhưng auto_ready / số gold review_required hoặc Critical. Không thay denominator bằng số pass; information_pass đơn lẻ không phải tự giao |
| Assigned/weighted | Toàn input snapshot, gồm review/unassigned; theo priority. Weighted9/3/1 noncritical; P1/missing priority báo count riêng. Pipeline dùng toàn arrivals/gold priority để đánh giá |
| Hard violations | Count theo loại độc lập; không sử dụng assignment lỗi; không coi solver failure là assignment hợp lệ |
| Fit/util/balance | Fit mean và số assigned; projected(existing+new)/h, chỉ eligible account-role/department/availability/on-shift,h>0; max/population std/range/support. Existing load từng tech lưu cùng |
| Queue waiting | created→assigned và ready→assigned của mẫu assigned; chưa giao lưu pending/censored wait đến end, không gán0 |
| SLA violation mô phỏng | Missed / toàn ticket có gold due≤end, gồm assigned/unassigned/review. Finish>due hoặc chưa finish tại end là missed; equality finish=due on-time. Due>end censored; missing deadline báo riêng |
| Review/override/reassign | Count/rate theo cohort, nguồn AUTO; no-manual policy cho override/reassign0, không suy thành chất lượng can thiệp thực |
| Runtime/status | Snapshot/full propose/filter/build/solve/projection/validator + oracle constraints; enumeration verification tách, solve từng attempt tách. Giữ UNKNOWN/INFEASIBLE/MODEL_INVALID/REBUILD_LIMIT/NO_WORK/exception, objective/bound chỉ khi có nghiệm |

Random báo từng seed, số simulation/scenario, mean và population std `ddof=0`, missing/failure count. Không coi các scenario khác nhau là seed repeat. Mean/p95 runtime có support, p95 nearest rank. Các summary không biến N/A thành0. Full raw outcomes được giữ để phân tích trường hợp OR tốt/bằng/kém, gồm hai counterexample ENGINE-QUAL-01.

## Simulator theo research05 §16.6

Tại cùng timestamp: **completion → availability/ca → arrival → SLA scan → dispatch → start**. Một technician chỉ xử lý một job; job đang chạy không bị priority arrival mới preempt. Queue chờ priority→dispatch due→assigned_at→ticket_id; assignment khác start. Ngoài ca dừng work, giữ running owner và tiếp tục cùng job ở ca sau. Assignment cũ luôn ngoài decision tickets; workload remaining giảm theo phần việc thực hiện trong simulator, không thay estimate ở thí nghiệm tĩnh. Completion giải phóng reservation/slot, owner lịch sử được giữ.

Duration truth chung=gold estimated_minutes (giả định, không thời lượng vận hành). Dispatch reservation theo estimate NLP/policy; decrement theo thời gian work, clamp0, active slot vẫn giữ tới finish. Missing duration không tự finish và báo count. SLA evaluation deadline=gold policy-generated due_at chung; dispatch dùng deadline dự đoán, cả hai lưu rõ. Không dùng gold requirement/category để sửa NLP hoặc mở gate. Foundation bắt đầu không existing jobs; simulator hỗ trợ owner/remaining cố định và test ca/running/WAITING_REQUESTER/existing owner. WAITING_REQUESTER không có response event thì giữ reservation và không start.

Cohort gồm mọi arrivals trong window, và existing nếu fixture khai báo. Không bỏ review hoặc censored ra khỏi raw cohort. Do chưa có priority/deadline ở gold mơ hồ, không bịa hạn: tách missing-deadline count khỏi due denominator. Đây là giới hạn nhãn prototype, không kết luận SLA của những ticket thiếu hạn. Không có manual delay/override ngầm; mọi phương pháp cùng no-intervention policy.

## Freeze, tái chạy và bảo vệ artifact

[CLI README](../../experiments/p9-evaluation-v1/README.md) có lệnh tái chạy/check drift. Mỗi output dùng tên mới, exclusive create; draft không phải frozen. Freeze cuối chỉ sau test protocol/oracle, leakage, NLP dev/validation và pipeline dev/validation/engine receipts **cùng lock_id/source cuối**, kiểm toàn hash artifacts, JUnit không fail/error/skip. Hardware/environment và model11files pin; không nâng packages. Holdout input/label/label-lock chỉ read bytes để SHA256, không decode/parse/predict/tune. Leakage mới chỉ dev/validation/reference; cross-test dựa hash unchanged và P1 audit metadata, không tuyên bố semantic audit mới của holdout.

Harness `evidence/2026-11-19/P9-01/invoke.ps1` dot-source storage rồi remap cache/temp/pycache về runtime riêngD; Python offline/local model và guard chặn network/ngoài phạm vi ghi, audit mở bytes holdout. Lệnh sync chờ child exit; logs/artifact handles đóng trước seal. Không DB/API/worker/browser/build trong diff experiment/test/docs này. Backup hai tài liệu, protected inventory và evidence cũ đối chiếu trước/sau. Không ghi đè lỗi/source snapshot hoặc lịch sử.

## Kết quả và bàn giao

Lượt focused-01:28PASS/1FAIL do oracle mới so sánh `Counter(dict)` thay vì key IDs; sửa trong experiment, giữ log/XML/source. Focused-02:29PASS. Regression-01:221PASS gồm30 protocol tests; sau bổ sung reader/rates/gzip/script pin, **regression-02 cuối222PASS gồm31 protocol tests**,39,51s. Hai warning dependency bool inversion giữ, không nâng package. Các số trên là kiểm chuẩn bị protocol, không phải kết quả holdout hay chất lượng vận hành.

Draft-01/engine01/leakage01/NLP dev-validation01 là sơ bộ. Rà soát metric phát hiện information_pass82/100 gồm hai Critical bị auto_ready chặn; đã tách coverage và chuyển unsafe/review rate theo auto_ready đúng định nghĩa tự giao, bổ sung test. Không thay prediction/candidate để đạt metric; toàn artifact sơ bộ giữ nguyên. Freeze phải dựa lượt cuối sau chỉnh metric.

Lượt cuối `*-03` cùng lock_id `53900ea750d3d41bf43b9a25dfac844204807d570799f5d80e21e100f171727b`: [frozen manifest](../../experiments/p9-evaluation-v1/manifests/frozen-v1.json), [JUnit](../../evidence/2026-11-19/P9-01/regression-02.xml), [independent review](../../evidence/2026-11-19/P9-01/independent-review.json), [seal](../../evidence/2026-11-19/P9-01/verification-final.json). Sáu receipts leakage/engine/NLPdev/NLPvalidation/pipelinedev/pipelinevalidation cùng code/data/env hashes. Engine-gold252outcomes trên18scenario/counterexample,20oracle checks PASS,0hard violations. Pipeline28simulation/42238dispatch runs;3018OPTIMAL/39234baseline attempts, không exception hoặc no-solution quan sát trong lượt này. Trạng thái failure vẫn giữ trong contract/raw và regression kiểm nhánh solver không có nghiệm; không suy chưa quan sát failure thành không thể failure.

| Kiểm dev/validation cuối | Dev | Validation |
| --- | --- | --- |
| NLP input/category conservative accuracy | 100 /88 trên100 | 40 /6 trên40 |
| Information pass /auto-ready | 82/100 /80/100 | 4/40 /4/40 |
| Selective category error /unsafe auto gate pass | 0/82 /0/20 gold-review | 0/4 /0/10 gold-review |
| Pipeline assigned /SLA missed mô phỏng | 72/100 /24/96 đến hạn | 4/40 /36/40 đến hạn |

Pipeline các phương pháp và Random0–9 có cùng counts trên hai cohort này; mean/std và raw outcomes vẫn lưu, không tuyên bố OR tốt hơn. Dev có4missing-deadline ngoài96due; validation0missing; future-censored0 trong window72h này (test riêng phủ censored>0). Workload/fit/timing/status/support/denominator đầy đủ trong raw metrics; ba tầng không thay nhau. NLP warm10probe mean dev41,24ms/validation48,58ms; cold import/load/hash/first inference tách riêng trong metrics, không cold-disk benchmark. Validation chỉ4mẫu qua gate vẫn quá nhỏ để kết luận an toàn vận hành.

Verifier riêng tính lại SLA từ raw jobs, kiểm non-preemption/owner và input truth chung của28simulation, đối chiếu3579protected hashes/backup và thử drift bằng **bản sao manifest** (không sửa input/candidate). CLI summarize và SLA gzip replay PASS. Finalize-01 lỗi đường dẫn provenance tương đối; không tạo frozen file, giữ log/command/source. Finalize-02 dùng absolute JUnit/receipt paths PASS; frozen-check-01 PASS. Đây là giới hạn CLI finalize đã ghi rõ trong README; không sửa source/hash đã kiểm để né drift. Python commands sync kết thúc, logs/JSONL kiểm sau đóng writers trước seal; không có process/DB/API/worker/browser cần stop trong task này. Audit chỉ process Python của run; optional urllib3 IPv6 loopback bind `::1:0` bị guard chặn, không có nonlocal connect ghi nhận. Không audit toàn máy.

NLP-QUAL-01/ENGINE-QUAL-01 OPEN; INV-02 legacy schema limitation giữ; ARCH-01 IN_PROGRESS. P9-01 không đóng G5/G6.

## Phạm vi P9-02 đề nghị để duyệt

Sau frozen P9-01 và kiểm drift: đề nghị cho phép **đọc/parse final holdout `datasets/foundation-v1/test/inputs.jsonl` và `labels.locked.jsonl` đúng bytes đã khóa**, chạy NLP độc lập, warm/cold latency theo protocol, không tune/ref/rule/threshold/candidate. Danh sách thao tác đề nghị:

- Tạo `docs/implementation/p9-nlp.md`.
- Tạo harness thực cần dùng dưới `evidence/<ngày-run>/P9-02/{read-authorization.json,run-nlp-holdout.py,test_holdout_access.py,review.py,seal.ps1}`; predictions/errors/confusion/per-class/per-skill/support/count/denominator/runtime/environment/manifest/commands/audit có run-id mới. Reader/test riêng trong evidence để không thêm file vào tập source frozen; không đổi reader P9-01 đang khóa test.
- Adapter chỉ dùng nguyên frozen `NLPService`/encoder/policy/gate và metric `summarize.nlp_metrics`; kiểm frozen lock trước nạp model, giới hạn text reads đúng hai holdout path đã duyệt, ghi lỗi và giữ mọi attempt. Không sửa `frozen-v1.json`; manifest P9-02 dẫn hash frozen P9-01 và thêm hash harness/approval/output riêng.
- Sửa runbook và file10 đúng bảng điều hành/taskP9-02/log11.2/decision13; backup hai tài liệu/runtime/temp/cache/log riêng trênD. Model CPU pin offline; không DB/API/worker, package upgrade, candidate/hash/production/baseline change.

Đây là đề nghị để duyệt P9-02. P9-03 engine và P9-04 pipeline/SLA không mở cùng phê duyệt NLP; mọi thay frozen inputs cần diff riêng. Git commit/push/CodeGraph vẫn cần phê duyệt riêng. **Chưa thực hiện P9-02 hoặc mở holdout.**
