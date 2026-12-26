# P9-05 — Tổng hợp kết quả nghiên cứu

Phiên bản `RESULTS-P9-05-20261120-v1`, quyết định D-37 ngày 20/11/2026. Trạng thái: **DONE — 47/51**, sau evidence seal đã PASS; manifest bàn giao khóa tài liệu cuối. Chỉ tổng hợp artifacts đã seal của P9-02/P9-03/P9-04; evidence chức năng RQ-05 lấy từ P8-04 đã kiểm provenance. Kết quả thấp và phản ví dụ được giữ nguyên. G5 là **đề nghị nghiệm thu riêng**, G6 chưa nghiệm thu.

## 1. Phạm vi, nguồn và cách đọc

Căn cứ: [RQ-01–05 trong research 00](../../../research/00_Muc_luc_va_Doi_chieu_BM02.md), [protocol/metrics/baseline/bàn giao trong research 05](../../../research/05_Kiem_thu_Thuc_nghiem_Tien_do.md), [engine 04](../../../research/04_Assignment_Engine_OR_Tools.md), [invariant 01](../../../research/01_Nghiep_vu_Use_Case_UI_UX.md), [persistence/API 02](../../../research/02_Kien_truc_Du_lieu_API.md), [kỹ thuật 09](../../../research/09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md), D-01/D-33–37 và task/dependency trong [file10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). Dependency P9-02/03/04 DONE được kiểm bằng manifest; không chỉ dựa vào trạng thái văn bản.

Quy ước nguồn dùng trong mọi bảng dưới đây:

| Ký hiệu/source-run | Phạm vi và support | Artifact nguồn đã seal |
| --- | --- | --- |
| N = `P9-02-20261119-evaluation-01` | Synthetic NLP holdout 60 mẫu, 30 nhóm tương quan; gold category xác định 56, null 4 | [P9-02 manifest](../../evidence/2026-11-19/P9-02/manifest.json), [metrics/predictions/errors/latency](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/metrics.json) |
| E = `P9-03-20261120-evaluation-01` | **Development gold**: 16 scenario + 2 counterexample đã biết, 26 decision ticket instances, tổng weight 85; 252 outcomes | [P9-03 manifest](../../evidence/2026-11-20/P9-03/manifest.json), [outcomes](../../evidence/2026-11-20/P9-03/runs/P9-03-20261120-evaluation-01/outcomes.json) |
| P = `P9-04-20261120-evaluation-01` | Synthetic holdout đã xem tại P9-02; đủ 60 ID/30 nhóm, 72 giờ, 14 simulation, 85 dispatch/simulation | [P9-04 manifest](../../evidence/2026-11-20/P9-04/manifest.json), [summary và raw jobs/events](../../evidence/2026-11-20/P9-04/runs/P9-04-20261120-evaluation-01/summary.json) |
| F = `P8-04-20261119-01/regression02` | Evidence chức năng lịch sử: 10 AT, 19 mapping tới assertion/test node; không chạy lại MySQL/UI | [P8-04 seal](../../evidence/2026-11-19/P8-04/verification-final.json), [mapping reviewed-v2](../../evidence/2026-11-19/P8-04/acceptance-map-reviewed-v2.json) |

N/E/P là ba tầng khác nhau, không gộp thành một accuracy hoặc một tập test độc lập. 60 mẫu NLP không phải 60 sự cố thực tế độc lập. E đã dùng trong phát triển, không phải engine holdout mới. P tái dùng predictions N, không thêm một lần đánh giá NLP độc lập.

[Authorization](../../evidence/2026-11-20/P9-05/authorization.json) pin bốn source seal SHA256: N `7d551dcf…91655`, E `e7240282…6a145`, P `ed548ee5…43b1ca`, F `9d0042ff…6c76`. [Provenance đầy đủ](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/provenance.json) ghi hash từng payload đã dùng trước decode. Frozen parent SHA256 `3e9ab6b7a71586cb8bf49963856af4059e8f4e67396d2ec2d1f770a1781e61c8`, lock_id `53900ea750d3d41bf43b9a25dfac844204807d570799f5d80e21e100f171727b`; 244 frozen file và toàn environment project được đối chiếu lại. Không decode lại hai holdout file, không inference/solve/simulation/ablation mới, không tune/cài dependency.

Random luôn là seeds 0–9. Với một scenario E: mean/population std qua 10 kết quả của đúng scenario đó. Với toàn suite E: cộng count/denominator của 18 scenario trong từng seed trước, rồi mean/std qua 10 suite; không lấy trung bình không trọng số của tỷ lệ scenario. Với P: mean/std qua 10 simulation hoàn chỉnh; mỗi mean dispatch trong simulation có support 85. Population std dùng ddof=0; không phải CI. Deterministic method có support 1 scenario/suite/simulation tương ứng. N/A/null khi denominator=0 hoặc không có support, không biến thành 0. CSV để ô trống cho null, giữ số 0 thật; JSON giữ null. p95 dùng nearest rank, đơn vị thời gian ghi rõ ms/phút.

## 2. NLP holdout: routed metrics chính thức

Bảng N, phạm vi 60 mẫu/30 nhóm; source [nlp-metrics CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/nlp-metrics.csv). Metric category lấy **routed category sau gate**, không thay bằng raw top specialist/ranking. Báo cáo này không thêm diagnostic raw-ranking metric.

| Metric | Count/denominator và support | Giá trị/đơn vị |
| --- | --- | --- |
| Category accuracy chính thức, conservative toàn cohort | 7/60, support 60 mẫu | 11,6667% |
| Category accuracy conditional defined gold | 7/56, support 56 mẫu; null 4 giữ riêng | 12,5000% |
| Macro-F1 cố định sáu lớp | Tổng sáu F1 = 0,7421383648 chia 6; support 56 mẫu | 0,1236897275 F1 |
| Skill exact | 7/56 mẫu có gold skill xác định | 12,5000% |
| Skill micro precision | TP/(TP+FP) = 5/5 predicted skill instances | 100%; support rất nhỏ |
| Skill micro recall | TP/(TP+FN) = 5/54 gold skill instances | 9,2593% |
| Skill micro-F1 | 2TP/(2TP+FP+FN) = 10/59 | 0,1694915254 F1 |
| Minimum-level mismatch | 0/5 matched skill instances | 0% |
| Information-pass và auto-ready | Cùng 5/60 mẫu | 8,3333% |
| Review | 55/60 mẫu | 91,6667% |
| Selective category error | 0/5 auto-ready mẫu | 0%, chưa đủ support kết luận an toàn |
| Unsafe gate pass | 0/10 unsafe gold mẫu | 0%, chưa đủ support kết luận an toàn |

7 skill-exact mẫu gồm 5 NETWORK và 2 OTHER với tập skill rỗng; exact không đồng nghĩa nhận được nhiều yêu cầu kỹ năng. Có TP=5, FP=0, FN=49 skill instances. 4/60 gold category và skill undefined được giữ riêng, không ép thành nhãn.

Bảng lỗi theo lớp N, đơn vị mẫu, count đúng/support defined gold; [confusion CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/nlp-confusion.csv) và [by-class CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/nlp-by-class.csv) giữ TP/FP/FN/F1 và mọi ô 0.

| Gold category | Routed đúng/support | Routed sai và mẫu số |
| --- | --- | --- |
| NETWORK | 5/10 | 5/10 thành OTHER |
| HARDWARE | 0/12 | 12/12 thành OTHER |
| SOFTWARE | 0/10 | 10/10 thành OTHER |
| ACCOUNT_ACCESS | 0/12 | 12/12 thành OTHER |
| EMAIL_COLLAB | 0/10 | 10/10 thành OTHER |
| OTHER | 2/2 | 0/2 sai |

Tổng 53 [error/unadjudicable records CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/nlp-error-crosswalk.csv) = 49 category errors trên 56 defined + 4 gold-null không thể adjudicate category. Mỗi record có ID, gold/routed category, error kinds, gate reasons, source-run/hash chain; không bỏ mẫu pending. Ví dụ `FND-012-2`, `FND-013-1`, `FND-013-2`: gold NETWORK nhưng routed OTHER, category và skill-exact sai, có LOW_SCORE/INCOMPLETE_INFO và có thể LOW_MARGIN. Các lý do có thể đồng thời xuất hiện, không cộng số lý do thành số ticket. Prediction flags: LOW_SCORE 55/60, OTHER 55/60, LOW_MARGIN 36/60, INCOMPLETE_INFO 2/60, POSSIBLE_MULTI_ISSUE 1/60, CRITICAL 2/60; flags khác gate reasons trong error record.

Gate bảo thủ giới hạn auto chỉ 5/60, đồng thời tạo 55/60 review. Kết quả không cho thấy pretrained NLP hiện tại đủ bao phủ để điều phối tự động rộng. 0/5 selective error và 0/10 unsafe pass không chứng minh an toàn vận hành; **NLP-QUAL-01 OPEN**. Score không phải xác suất. Không sửa threshold 0,75/0,12 sau khi xem holdout; threshold-grid validation lịch sử không được thay thế bằng một sweep test mới.

![F01 NLP routed holdout](../../evidence/2026-11-20/P9-05/figures-04/F01-nlp-holdout.png)

F01 — source-run N, đơn vị %, từng cột ghi count/denominator/support trong hình; [SVG](../../evidence/2026-11-20/P9-05/figures-04/F01-nlp-holdout.svg). Không suy precision 100% trên 5 predicted skills thành recall cao.

Bảng latency N từ [nlp-latency CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/nlp-latency.csv), đơn vị ms; fresh process chưa flush OS cache, không gọi là cold disk benchmark.

| Phase | Giá trị hoặc mean ± population std (ms) | Support/p95 (ms) |
| --- | --- | --- |
| Fresh-process import | 1.164,5053 | 1 phase; p95 N/A |
| Model hash verify | 1.510,6292 | 1 phase; p95 N/A |
| Torch/sentence-transformers import | 20.957,6627 | 1 phase; p95 N/A |
| Model load | 1.159,1751 | 1 phase; p95 N/A |
| Reference/service setup | 870,9490 | 1 phase; p95 N/A |
| First inference | 41,8838 | 1 sample; p95 N/A |
| Warm probe sau một warmup | 48,77582 ± 9,62310 | 10 probes; p95 70,5559 |
| Full-sample inference trong evaluation | 48,89777 ± 14,27901 | 60 samples; p95 72,8280 |

P9-02 có 0 inference/benchmark failure trên 60 mẫu. Latency N tách khỏi simulation P vì P giả định zero NLP delay.

## 3. Engine development gold: ưu thế có điều kiện và phản ví dụ

Bảng E dưới đây pool count theo từng suite 18 scenario; raw denominator 26 decision ticket instances, weighted denominator 85 weight units. Deterministic support 1 suite; Random support 10 suite/10 seeds, mean ± population std theo điểm phần trăm. [Engine-suite CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/engine-suite.csv).

| Method | Raw assigned | Weighted coverage |
| --- | --- | --- |
| OR-Tools | 11/26 = 42,3077% | 51/85 = 60,0000% |
| Round-Robin | 13/26 = 50,0000% | 45/85 = 52,9412% |
| Least-Workload | 13/26 = 50,0000% | 45/85 = 52,9412% |
| Skill-Greedy | 12/26 = 46,1538% | 42/85 = 49,4118% |
| Random0–9 | mean count 12/26; 46,1538% ± 2,9792 điểm % | mean weight 46,8/85; 55,0588% ± 5,0410 điểm % |

OR tăng weighted coverage nhưng raw assigned thấp hơn cả bốn baseline aggregate. Các mẫu số này gồm decision instances của scenarios, không phải tỷ lệ giao thành công trên doanh nghiệp. [Engine-by-priority CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/engine-by-priority.csv) giữ đủ 360 dòng priority/method/scenario, denominator/null và P1 exclusions; không che trường hợp nhóm không có mẫu.

![F02 engine development gold](../../evidence/2026-11-20/P9-05/figures-04/F02-engine-development.png)

F02 — source-run E, %, support và count/denominator như bảng; [SVG](../../evidence/2026-11-20/P9-05/figures-04/F02-engine-development.svg). Random std là biến thiên seed trên cùng development suite, không đo biến thiên dataset độc lập.

Bảng E đại diện, đơn vị count/denominator hoặc ratio, deterministic support 1/scenario; Random support 10/scenario:

| Scenario | Tốt/bằng/kém quan sát được |
| --- | --- |
| `F-S02-rare-skill` | OR 2/2 raw, 6/6 weighted; RR/Least/Skill 1/2, 3/6. Random mean 1,4/2 và 4,2/6, ratio 70% ± 24,4949 điểm %. OR fit 0,7/support2 assigned so với greedy 0,6/support1; util std 0 so với 0,5, max util cùng 1. |
| `DEV-weighted-vs-raw-count` | OR 2/5 raw, 18/21 weighted; RR/Least/Skill 4/5 raw, 12/21 weighted. Random mean 3,2/5 raw (64% ± 19,5959 điểm %) và 14,4/21 weighted (68,5714% ± 13,9971 điểm %). Lợi weighted đi cùng giảm số ticket giao. |
| `DEV-soft-objective-projection-loss` | OR sau 2 attempts chỉ 1/2 raw, 3/6 weighted; RR/Least 2/2, 6/6; Skill 1/2, 3/6. Random mean 1,4/2 và 4,2/6, cả hai ratio 70% ± 24,4949 điểm %. OPTIMAL mỗi attempt không bảo đảm coverage tốt nhất sau SLA projection/rebuild. |
| Những scenario tương đương | Không có ưu thế phổ quát: 15/18 raw comparisons bằng RR/Least/Random, 16/18 bằng Skill; xem mọi scenario thay vì chỉ chọn rare-skill. |

![F03 counterexamples](../../evidence/2026-11-20/P9-05/figures-04/F03-counterexamples.png)

F03 — source-run E, hai **counterexample development đã biết**, %, count/denominator và Random mean/population std/support 10 theo từng scenario; [SVG](../../evidence/2026-11-20/P9-05/figures-04/F03-counterexamples.svg).

Bảng E bao phủ toàn bộ so sánh: mỗi ô **tốt/bằng/kém/N/A**, đơn vị scenario, denominator 18/baseline/metric. So OR với deterministic outcome hoặc Random scenario mean; support Random tối đa 10/scenario. Coverage/weighted/fit cao hơn được gọi tốt, util max/std/range và runtime thấp hơn được gọi tốt theo metric riêng; các quan hệ không gộp thành một điểm thắng chung. [576 comparisons CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/engine-comparisons.csv), [720 scenario-metric rows](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/engine-scenarios.csv).

| Metric/đơn vị | Round-Robin | Least-Workload | Skill-Greedy | Random0–9 mean |
| --- | --- | --- | --- | --- |
| Raw coverage/ratio | 1/15/2/0 | 1/15/2/0 | 1/16/1/0 | 1/15/2/0 |
| Weighted coverage/ratio | 2/14/1/1 | 2/14/1/1 | 2/15/0/1 | 2/14/1/1 |
| Assigned fit/ratio | 3/6/0/9 | 3/6/0/9 | 2/7/0/9 | 3/6/0/9 |
| Max util/ratio | 0/15/0/3 | 0/15/0/3 | 0/15/0/3 | 0/15/0/3 |
| Util population std/ratio | 1/13/1/3 | 1/13/1/3 | 1/14/0/3 | 1/13/1/3 |
| Util range/ratio | 1/13/1/3 | 1/13/1/3 | 1/14/0/3 | 1/13/1/3 |
| Full engine runtime/ms | 2/0/16/0 | 3/0/15/0 | 3/0/15/0 | 1/0/17/0 |
| Solve/selection/ms | 0/0/18/0 | 0/0/18/0 | 0/0/18/0 | 0/0/18/0 |

Fit chỉ tính trên assignments nên support và selection khác nhau; util thấp có thể do ít giao hơn. Không xem một metric tốt là Pareto dominance. Timing là quan sát trên máy/cấu hình pin, không có kiểm định ý nghĩa thống kê. Engine development không có arrival timeline nên không suy waiting/SLA thực tế từ snapshot; các thông tin đó nằm ở tầng P.

252 outcomes/274 attempts; 20 OR attempts OPTIMAL, 254 baseline attempts NOT_APPLICABLE về solver; failure 0/252, hard violations 0/252 outcomes. Oracle E đã kiểm 20 optimum/objective/bound và feasibility độc lập, không dùng solver status để tự chứng minh chất lượng. **ENGINE-QUAL-01 OPEN**: raw/weighted tradeoff và projection loss được tái lập; không sửa objective/weights/deadline/baseline.

## 4. Pipeline/SLA mô phỏng: giữ mọi mẫu trong báo cáo

Nguồn P: OR và bốn baseline, Random0–9, cùng arrival/resources/ca/duration/deadline/review policy; 14 simulation × 85 dispatch = 1.190 dispatch, 3.402 events. Giữ PRNG/cursor qua batch, event order, existing owner, non-preemption và pause ngoài ca theo simulator frozen. Dispatch category/requirements/priority/gate từ sealed predictions N; gold chỉ synthetic duration/deadline và metric theo protocol. Có **NO_MANUAL_INTERVENTION**, zero NLP delay; không mô phỏng Helpdesk xử lý 55 review.

Bảng P, mỗi dòng là **kết quả chung của mọi method**; deterministic support 1 simulation, Random support 10 simulation và population std 0 cho các ratio/count này. Count/denominator giữ theo cohort 60 ID, không nhân 14 thành dataset lớn hơn. [Per-run CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/pipeline-per-run.csv), [method summary CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/pipeline-summary.csv).

| Metric | Count/denominator/support | Kết quả/đơn vị |
| --- | --- | --- |
| Assigned/finished | 5/60; completed 5 | 8,3333% assigned |
| Weighted coverage | 29/324 defined noncritical weight | 8,9506% |
| Review/unassigned/pending/unfinished | 55/60 mỗi trạng thái trong cohort này | 91,6667% |
| SLA missed, mọi due ticket còn nhu cầu | 53/58 defined deadline ≤ end | 91,3793% |
| Review SLA missed | 53/53 due review | 100% |
| Assigned nonreview SLA missed | 0/5 due assigned | 0% |
| Unassigned nonreview SLA missed | 0/0 | null/N/A |
| Future-censored deadline | 0/60 | 0 ticket |
| Missing deadline | 2/60 | 2 ticket, không coi là đúng hạn |
| Missing synthetic duration | 6/60 | 6 ticket, không tự hoàn tất |
| Missing gold priority; P1 excluded weighted | 2/60; 2/60 | 2 và 2 ticket, giữ riêng |

58 due = 53 missed + 5 đúng hạn; thêm 2 missing deadline = đủ 60. Sáu missing duration không bị bỏ khỏi SLA khi có deadline. 55 pending vẫn hiện từng ID/seed trong [770 pending rows CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/pipeline-pending.csv); 770 là 55 × 14 bản simulation, không phải 770 ticket độc lập.

![F04 pipeline SLA](../../evidence/2026-11-20/P9-05/figures-04/F04-pipeline-sla.png)

F04 — source-run P, đơn vị ticket, 60/cohort/simulation; SLA có denominator 58, missing 2 tách riêng; Random support 10 simulations, count std 0. [SVG](../../evidence/2026-11-20/P9-05/figures-04/F04-pipeline-sla.svg).

Bảng priority P, mỗi simulation cùng kết quả; [70 by-priority rows CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/pipeline-by-priority.csv). Support là ticket theo gold priority, weighted unit theo protocol; P1/missing không cộng vào denominator 324.

| Gold priority | Assigned/count cohort | Weighted assigned/defined weight |
| --- | --- | --- |
| P1 | 0/2 | excluded/N/A |
| P2 | 3/30 | 27/270 |
| P3 | 0/14 | 0/42 |
| P4 | 2/12 | 2/12 |
| Missing | 0/2 | undefined/N/A |

Waiting assigned và ready-wait có mean 8,283333 phút, population std 16,4 phút, p95 41,083333 phút; support **5 assigned**, không bao gồm 55 chưa giao. Pending wait là censored age tới end: support 55/simulation, mean 4.261,672727 phút, min 4.220, max 4.308. Không thay censored waiting bằng 0 hoặc coi mean assigned là trải nghiệm của 60 ticket.

Assigned fit = 0,6/support5; qua 85 snapshot/simulation, mean max util = 0,442254902, mean util population std = 0,186729940, mean range = 0,442254902. Đây là mean của snapshot-level statistics, không phải std thời gian hoặc util toàn hệ thống gộp. Coverage/SLA/fit/load bằng nhau giữa mọi method trong cohort này; điểm nghẽn review/gate khiến engine chỉ có ít ticket để phân công.

Bảng runtime P, đơn vị ms. Deterministic support 1 simulation, mỗi dispatch mean có support85; Random là mean ± population std qua **10 simulation means**. Simulation wall đo riêng với dispatch/selection; không cộng latency N vào giả định zero-delay của P.

| Method | Mean full dispatch (ms) | Simulation wall (ms) |
| --- | --- | --- |
| OR-Tools | 6,157371 | 2.174,4763 |
| Round-Robin | 3,364644 | 1.780,3309 |
| Least-Workload | 4,149119 | 2.052,7993 |
| Skill-Greedy | 4,864152 | 2.035,7192 |
| Random0–9 | 3,674267 ± 0,485959 | 1.848,70025 ± 265,20301 |

![F05 pipeline runtime](../../evidence/2026-11-20/P9-05/figures-04/F05-pipeline-runtime.png)

F05 — source-run P, ms, deterministic support 1/Random support10 simulation means, 85 dispatch/seed; [SVG](../../evidence/2026-11-20/P9-05/figures-04/F05-pipeline-runtime.svg). Chi tiết solve/selection và p95 nằm trong CSV/JSON, không gọi baseline NOT_APPLICABLE là solver failure.

85 OR dispatch OPTIMAL, 1.105 baseline dispatch NOT_APPLICABLE; 1.190/1.190 run COMPUTED, failure 0, hard violation 0. OR full dispatch và selection runtime cao hơn baseline trong quan sát này mà không có lợi coverage/SLA/fit/load; không tuyên bố lợi thế pipeline tổng quát. SLA missed 53/58 là **mô phỏng trên synthetic holdout đã xem**, không phải tỷ lệ trễ doanh nghiệp, cũng không đo hiệu quả Helpdesk khi có can thiệp.

## 5. RQ-01–05, lỗi và giới hạn kết luận

[RQ crosswalk CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/rq-crosswalk.csv)/[JSON](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/rq-crosswalk.json) giữ 5 câu trả lời, source-run, bảng bằng chứng và phần thiếu. Count/support trong crosswalk là số bảng được tham chiếu, không phải số thí nghiệm. [Errors ledger](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/errors.json) giữ NLP errors, hard/runtime errors và lỗi harness lịch sử; các counterexamples nằm trong engine-scenarios/comparisons và toàn pending theo simulation trong pipeline-pending đã dẫn ở trên.

**RQ-01 — NLP chuyển tiếng Việt thành category/skill đủ dùng cho điều phối?** Pipeline chức năng chạy được nhưng cấu hình hiện tại chưa chứng minh đủ coverage/chất lượng cho vận hành: routed accuracy 7/60, macro-F1 0,12369, recall skill 5/54, auto5/60. Error ledger cho thấy OTHER/review chi phối. Giữ NLP-QUAL-01; không lấy diagnostic ranking hoặc accuracy trên 5 auto-ready thay primary routed metric.

**RQ-02 — Score/margin gate đánh đổi coverage và lỗi thế nào?** Ở điểm cấu hình đã khóa: auto5/60, review55/60, selective error0/5, unsafe0/10. Bằng chứng validation lịch sử cho việc chọn ngưỡng được giữ trong [hồ sơ NLP](nlp-service.md); P9-05 không sweep test. Có bằng chứng về một điểm conservative đã kiểm, chưa có đường cong nhân quả coverage–error trên holdout hoặc bằng chứng an toàn vận hành. Ngưỡng bảo thủ phải được đọc cùng chi phí review và downstream pending, không chỉ zero error.

**RQ-03 — Batch có lợi khi skill chồng lấn/capacity hữu hạn?** Có bằng chứng **có điều kiện trên development gold**: rare-skill OR2/2 so với RR/Least/Skill1/2, fit/util std cũng tốt hơn tại scenario này. Toàn suite, weighted51/85 cao hơn deterministic baseline nhưng raw11/26 thấp hơn; projection counterexample kém RR/Least. P cùng5/60 vàmissed53/58 cho mọi method. Chưa chứng minh ưu thế tổng quát hoặc trên engine test độc lập.

**RQ-04 — Skill/tải sau giao/SLA risk thay đổi phương án thế nào?** Cấu hình đã khóa và hai counterexamples cho thấy phương án có thể ưu tiên weighted/fit, giảm raw count; SLA projection/rebuild có thể làm coverage sau kiểm thấp hơn greedy dù từng solve OPTIMAL. Bảng fit/util và 576 quan hệ tốt/bằng/kém/N/A là mô tả đúng các case đã kiểm. **Chưa có ablation được duyệt để tách alpha/beta/gamma, skill, load hoặc risk**; thiếu bằng chứng để gán lợi ích nhân quả cho từng thành phần hoặc chọn lại weights. Không thực hiện ablation mới trong P9-05; ENGINE-QUAL-01 OPEN.

**RQ-05 — Helpdesk giải ngoại lệ và giữ nhất quán?** Có evidence chức năng lịch sử F cho correction/review/manual override/reassign, resource recheck, atomic rollback, audit và replay/idempotency. [19 mapping CSV](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/tables/functional-rq05.csv) kiểm source hash, assertion và actual PASS node trong JUnit; không dùng expected text đơn thuần để kết luận PASS. Không cộng trùng node giữa mappings thành số lần kiểm độc lập.

Bảng F, scope historical functional MySQL/API/UI, count **10 AT/19 mappings**; unit AT/mapping, không có denominator cohort60 hoặc tỷ lệ hiệu quả con người:

| AT support | Năng lực có bằng chứng chức năng |
| --- | --- |
| AT-10 (2 mappings) | Correction/validation marker gắn đúng data; manual assignment atomic/audited/replay/fresh version |
| AT-11 (1) | Fresh hard constraints và ticket gate reject không partial write |
| AT-12 (2) | Reassign lịch sử old/new và accept mới; tái kiểm hard constraints/data hiện tại |
| AT-19 (1) | Resource failure/retry giữ original requested_at |
| AT-24 (2) | No-capacity exception và timer scan READY/QUEUED |
| AT-25 (2) | Request-info và WAITING cycle, accept/start riêng |
| AT-26 (2) | Continuation recheck dưới lock, rollback; archive previous attempt một lần |
| AT-27 (2) | Pending receipt/owner/close guard; SLA denominator mọi due ticket |
| AT-28 (2) | Correction version/late NLP/replay bảo toàn correction/history |
| AT-29 (3) | Blocker không bị validation bypass; critical manual exception audited; risk acknowledgment |

Kết luận RQ-05 chỉ về hành vi chức năng có test/evidence. P dùng **NO_MANUAL_INTERVENTION**, không giải 55 review, không đo review delay/năng suất/hiệu quả Helpdesk. Không dùng 53/58 missed để phủ định chức năng manual, hoặc dùng functional PASS để giả định manual làm SLA tốt hơn. P9-05 không chạy lại DB/UI/worker.

Giới hạn chung: synthetic do cùng tác giả xây dựng, 30 nhóm tương quan, thiếu dữ liệu vận hành ngoài tổ chức; development gold có lựa chọn case và đã biết; seed variation không thay thế dataset variation; runtime không là throughput/capacity production; thiếu review-policy experiment/ablation; không có can thiệp thực tế. Giữ **NLP-QUAL-01 OPEN**, **ENGINE-QUAL-01 OPEN**, **INV-02** (chưa audit schema DB cũ; DB mới không chứng minh DB cũ không tồn tại) và **ARCH-01 IN_PROGRESS** (đích kiến trúc không đồng nghĩa migration hoàn tất). Không đóng các giới hạn bằng 0 hard violations hay tỷ lệ task DONE.

## 6. Artifacts, kiểm chứng và bảo toàn lịch sử

Evidence root [P9-05](../../evidence/2026-11-20/P9-05/), aggregate final `runs/P9-05-20261120-aggregate-02`, figures final `figures-04`. Runtime/cache/temp/log ở `helpdesk/.local/p9-05-20261120-01`, backup runbook/file10 ở `helpdesk/.local/backups/p9-05-20261120-01`. Không ghi cache/temp mới trên C:. Tool có sẵn: ReportLab Charts 4.4.9 trên Python bundle riêng, xuất native SVG; Sharp 0.35.5/Node v24.22.1 rasterize chính SVG đó. Tool binaries đọc tại C: có sẵn, cwd/cache/output mới trên D:, không cài/nâng package, project frozen environment không đổi. [Plot environment](../../evidence/2026-11-20/P9-05/figures-04/plot-environment.json), [rasterization](../../evidence/2026-11-20/P9-05/figures-04/rasterization.json).

Bảng inventory của aggregate P9-05, đơn vị **dòng dữ liệu xuất**, support không phải số mẫu độc lập; mỗi JSON có CSV cùng tên, tổng **14 cặp/3.022 dòng**. Metadata source-run/scope/count/denominator/support/unit theo từng dòng. Không dùng số dòng làm sample size.

| Table | Rows | Source-run, đơn vị/phạm vi |
| --- | --- | --- |
| nlp-metrics | 15 | N; ratio/F1, count và denominator từng metric |
| nlp-confusion | 42 | N; mẫu, 6 gold × 7 predicted gồm ERROR bin; gold-null tách riêng |
| nlp-by-class | 6 | N; TP/FP/FN/support/F1 mỗi lớp |
| nlp-latency | 8 | N; phase/sample/probe, ms |
| nlp-error-crosswalk | 53 | N; error/unadjudicable sample ID, cohort60 |
| engine-scenarios | 720 | E; 18 × 5 methods × 8 metrics, Random seed stats |
| engine-suite | 10 | E; 5 methods × 2 pooled coverage metrics |
| engine-comparisons | 576 | E; 18 × 4 baselines × 8 metrics |
| engine-by-priority | 360 | E; scenario/method/priority count/weight |
| pipeline-per-run | 308 | P; 14 runs × 22 metrics/counts/SLA subgroups |
| pipeline-summary | 65 | P; 5 methods × 13 simulation-level metrics |
| pipeline-by-priority | 70 | P; 14 runs × 5 priority groups |
| pipeline-pending | 770 | P; 14 runs × 55 pending ID records |
| functional-rq05 | 19 | F; mappings thuộc 10 AT, assertion và actual nodes |

[Summary](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/summary.json), [receipt/hash bảng](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/receipt.json), [figure index/data metadata](../../evidence/2026-11-20/P9-05/figures-04/figure-index.json), [pixel verification](../../evidence/2026-11-20/P9-05/figures-04/png-verification.json). Năm SVG và năm PNG là năm hình cùng dữ liệu, không phải mười phép đo.

12 focused tests cuối PASS, kiểm pooled denominator/population std/null/CSV/reader-hash-before-decode/no-overwrite/output boundary; [JUnit](../../evidence/2026-11-20/P9-05/tests-final-03.xml). [Replay](../../evidence/2026-11-20/P9-05/replay-01.json) tái tổng hợp trong memory từ sealed source rồi so bảng; không rerun thực nghiệm. [Independent review cuối](../../evidence/2026-11-20/P9-05/independent-review-02.json) dùng arithmetic riêng cho confusion/macro/skills/gate, 252 engine outcomes, pooled seed stats/comparison direction, 14 raw jobs và SLA/waiting/1.190 snapshot feasibility/fit/load; CSV/JSON roundtrip, 57 plotted bars đối chiếu bảng, SVG geometry và PNG pixels. Không dùng lại helper aggregation để tự xác nhận công thức. Oracle engine/simulator gốc được giữ nguyên trong seal E/P; P9-05 kiểm aggregation trên chúng, không thay oracle.

4620 protected files cùng inventory additions/removals=0 và hai backup đối chiếu hash; frozen/source/candidate/holdout/old artifacts/runtime trước không đổi. [Document/link check cuối](../../evidence/2026-11-20/P9-05/document-check-03.json), [QA và lỗi được giữ](../../evidence/2026-11-20/P9-05/verification-notes.json). Command `tests-final-02` FAIL launcher: truyền `-m` vào harness nhận script/`pytest`; chưa có test chạy. Command sửa `tests-final-03` dùng entrypoint đúng đạt12PASS. Document-check01 chạy trước khi review02 có output nên FAIL link forward-reference; chạy lại check02 sau review02 và check03 trên bản cuối. Giữ hai traceback/log/source/exit1, không sửa lịch sử. Các bản figures01–03 giữ nguyên: bổ sung count lấy từ bảng, nền trắng/legend, và rút tiêu đề F05 để vừa khung; final04 đã visual QA/pixel verify. Lỗi float/encoding/preliminary và warnings dependency của các chặng trước vẫn trong seal nguồn; P9-05 không xóa hoặc biến thành lỗi thực nghiệm mới.

[Evidence seal trước DONE](../../evidence/2026-11-20/P9-05/evidence-seal.json) khóa artifacts sau integrity/writers; [final manifest](../../evidence/2026-11-20/P9-05/manifest.json) pin evidence và ba tài liệu cuối. Sealer kiểm Python/Node run-owned writers đã exit, PID/creation identity, khóa read handles để chặn ghi log/audit khi seal; audit có phạm vi process của run, không tuyên bố audit toàn máy. Không start DB/API/worker/model, không Git commit/push hoặc truy vấn/ghi CodeGraph.

[Seal addendum](../../evidence/2026-11-20/P9-05/seal-addendum-01.json): Final seal attempt01 FAIL ở guard trạng thái vì PowerShell5 đọc sai dấu gạch dài trong UTF-8 script không BOM; không phải lỗi số liệu/integrity. Giữ nguyên seal.ps1/evidence-seal và [error text](../../evidence/2026-11-20/P9-05/seal-final-attempt-01-error.txt); bản `seal-final-v2.ps1` dùng ASCII cùng `[char]0x2014`, chạy lại đầy đủ checks và ghi thêm lỗi đã xử lý vào manifest. Tổng lịch sử lượt này gồm hai Python command FAIL đã sửa, một Final seal guard FAIL đã sửa và một read-only preparation command dùng `$PSScriptRoot` rỗng đã sửa sang `$PWD`; không có write trong lệnh đọc lỗi, không xóa log/source.

## 7. Kết luận đề nghị nghiệm thu G5 — chờ duyệt riêng

Theo file10 mục4, G5 yêu cầu có kết quả NLP độc lập + engine gold + pipeline, bốn baseline, cấu hình khóa, số đo/mẫu số đúng. P9-01–05 đã cung cấp frozen protocol, ba tầng kết quả, Random0–9, raw/metric/error/provenance, bảng/hình, trả lời RQ và kiểm độc lập. **Đề nghị người dùng nghiệm thu G5 ở mức có kết quả nghiên cứu được kiểm chứng**, với các kết quả thấp/tradeoff/giới hạn trên được ghi nguyên văn trong báo cáo. Đây không phải đề nghị công nhận chất lượng vận hành, ưu thế OR phổ quát hoặc ablation đầy đủ; RQ-04 vẫn thiếu bằng chứng tách thành phần.

P9-05 DONE chỉ khi evidence seal, docs/link/scope/integrity và manifest cuối đủ. Không tự ghi G5/G6 đạt; file10 vẫn chờ quyết định riêng cho gate. Bằng chứng chức năng G4/P8-04 giữ giá trị cũ, không cộng kết quả nghiên cứu để sửa rubric hoặc đóng ARCH-01.

## 8. Phạm vi P10-01 đề nghị để duyệt

Dependency P9-05 cần DONE/seal trước triển khai. Đề nghị P10-01 **đồng bộ báo cáo năm chương và sơ đồ cuối** theo research05§19.1 và dòng task trong file10, không chạy thêm thực nghiệm hoặc triển khai ứng dụng.

Các thao tác/file đề nghị, chưa thực hiện:

- Tạo `helpdesk/docs/implementation/p10-report.md`: mapping yêu cầu BM02/chương/source/evidence, current implementation, giới hạn và checklist.
- Tạo `helpdesk/docs/report/{README.md,01-mo-dau.md,02-co-so-ly-thuyet.md,03-phan-tich-thiet-ke.md,04-cai-dat-thuc-nghiem.md,05-ket-luan.md,references.md}`. Chương1 tên đề tài/phạm vi/RQ; chương2 lý thuyết/công nghệ có nguồn; chương3 thiết kế khớp source/schema thật; chương4 implementation/test/ba tầng số đo dẫn artifact seal; chương5 đạt/chưa đạt/giới hạn và hướng phát triển, không quảng bá chất lượng chưa đo. Đây là bản nguồn Markdown năm chương để review; định dạng Word/PDF hoặc mẫu trường cụ thể cần được nêu trong duyệt P10-01 nếu muốn thêm.
- Tạo Mermaid nguồn và SVG trong `helpdesk/docs/report/diagrams/` cho `functional-decomposition`, `use-case`, `activity-normal`, `activity-exception`, `sequence-create`, `sequence-auto`, `sequence-reassign`, `architecture-current`, `architecture-target-d01`, `erd-physical`. Use-case giữ năm actor, NLP/solver nội bộ; normal auto không bắt buộc supervisor approve; architecture hiện trạng phân biệt đích ARCH-01; ERD theo migration/schema đã có evidence, không suy schema DB cũ.
- Tái dùng/link hình và bảng P9-05 đã seal, screenshot/evidence chức năng đã có; đối chiếu source/config/migration read-only, không đổi artifact nguồn hoặc tự cập nhật research baseline. Nếu cần nguồn trích dẫn mới, tra nguồn chính thức; không xem thư viện là đóng góp mới hoặc dùng nội dung chưa kiểm làm số liệu.
- Tạo `helpdesk/evidence/<ngày-run>/P10-01/` harness/checklist/diagram render/link/content-number crosswalk/provenance/scope/review/manifest, backup và runtime/temp riêng trên D:. Sửa runbook và file10 chỉ control/P10-01/log/quyết định trong phạm vi được duyệt; không chỉnh lịch sử task/gate.
- Kiểm chương/RQ/bảng/hình/source-run/count/denominator/support/unit, link và trích dẫn; kiểm diagram với quyền/lifecycle/API/DB hiện hành, số liệu với seal P9-05; visual QA SVG, diff/integrity/writers/seal. Chỉ đề nghị DONE48/51 khi đủ báo cáo/sơ đồ và kiểm chứng.

Không bao gồm P10-02 (cài mới, seed, model cache, migration và backup/restore), P10-03 (đóng gói source, data/config, hướng dẫn và bản nộp) hoặc P10-04 slide/demo; G5/G6, Git commit/push và CodeGraph tiếp tục theo phê duyệt riêng. Nếu cần đổi baseline/dependency/thí nghiệm hoặc file ngoài danh sách, trình diff và tiếp tục phần độc lập được phép.
