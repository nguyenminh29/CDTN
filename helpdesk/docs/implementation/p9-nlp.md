# P9-02 — NLP độc lập trên final holdout

19/11/2026 — **P9-02 DONE —44/51**; run `P9-02-20261119-01`, decision D-34. Người dùng duyệt phạm vi P9-02 trong [protocol P9-01](p9-protocol.md) và cho phép đọc/parse đúng `datasets/foundation-v1/test/inputs.jsonl` cùng `labels.locked.jsonl`. Quyền này chỉ dùng đánh giá NLP độc lập, metric/error analysis và replay aggregation; không tuning hoặc mở P9-03/P9-04.

## Căn cứ, tiền kiểm và phạm vi

Đã đọc AGENTS workspace/mirror, hai skill preflight/verify, START_HERE/README/00; file10 bảng điều hành/gate/task P9/dependency/ARCH-01/nhật ký/blocker/toàn mục13; research01 invariant,02 persistence,03 §8,05 §15–16/19,09 và báo cáo kiến trúc §7–9. Giữ D-00/D-01/D-02/D-33. P9-01 DONE43/51 có protocol/config/manifest và evidence; trước ghi 244frozen files,500sealed artifacts,4source/document hashes,13candidate runtime hashes đều khớp. Hash/environment check qua frozen `freeze.check` PASS trước model. Không thiếu đầu vào P9-02.

Frozen lock_id `53900ea750d3d41bf43b9a25dfac844204807d570799f5d80e21e100f171727b`; manifest SHA256 `3e9ab6b7a71586cb8bf49963856af4059e8f4e67396d2ec2d1f770a1781e61c8`. [Read authorization](../../evidence/2026-11-19/P9-02/read-authorization.json) dẫn phê duyệt trực tiếp và hash hai file: inputs `ffa231a20051e64e3a03c68c5c9c5d9516a227425c74c0e0ab8534247db52225`; labels `f4d7f2e98ee7bb49f3f914acc0bf98ebd85feebc7f841a9c3781fc541c4cdf53`.

Tạo hồ sơ này và harness/artifact dưới `evidence/2026-11-19/P9-02`: prepare/invoke/execute,read-authorization,run-nlp-holdout,test_holdout_access,review,seal và source snapshots/log/commands/audit/XML/predictions/metrics/errors/environment/replay/manifest theo attempt. Sửa runbook/file10 đúng P9-02/bảng điều hành/log11.2/D-34 và ghi nhận ảnh hưởng NLP-QUAL-01. Backup hai tài liệu tại `.local/backups/p9-02-20261119-01`; runtime/cache/temp/basetemp `.local/p9-02-20261119-01` trênD. Inventory bảo vệ4184file, gồm toàn experiment/evidence P9-01 và runtime P9-01. Không sửa frozen source/config/manifest, candidate, production, baseline, dependency, AGENTS/skill hoặc research00–09; không move/delete/Git/CodeGraph/DB/API/worker.

Độ lệch tổ chức: NLP vẫn ở `app/nlp` theo compatibility đã giữ trong ARCH-01; task này dùng adapter trong evidence, không thêm file vào source set frozen và không di chuyển NLP để đóng ARCH-01. Frozen common bootstrap chỉ gọi ensure-directory cho các thư mục P9-01 đã tồn tại, không cho phép tạo file/thư mục mới ở đó. Adapter đặt lại toàn cache/temp vào P9-02 trước environment/model; `NLPService` nhận reference cache mới rõ ràng. Không patch frozen function/global/source.

## Cấu hình và metric giữ nguyên

MiniLM `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, CPU4threads,384chiều/max128token gồm special. Max-reference/references-v1/nlp-rule-v1/taxonomy-v1/policy-v1; nfc-whitespace-v1/title-description-v1; τscore=.75/τmargin=.12. Offline/local-files-only, kiểm model11file trước deserialize; không tải hoặc nâng package.

Tái dùng nguyên `NLPService`/encoder/policy/gate và `summarize.nlp_metrics` đã frozen. Primary category accuracy bảo thủ đúng category gold xác định/toàn mẫu; gold null không credit đúng, báo riêng accuracy conditional/null support. Macro-F1 sáu class cố định, class vắng góp0 (F1 riêng null khi không định nghĩa); confusion ERROR column và support/TP/FP/FN. Skill exact mandatory ID+min_level/gold category xác định, gồm OTHER bộ rỗng; gold null excluded/count riêng. Skill micro P/R/F1 theo ID, min-level mismatch/số ID chung. Information coverage tách auto-ready; review=(không auto-ready)/toàn mẫu; selective category error trên information-pass; unsafe auto-ready/gold-review hoặc Critical. Mẫu số0→null/N/A. Count/denominator/support/error records giữ đủ, không bỏ inference failure khỏi cohort/runtime.

Model chỉ nhận allowlist title/description/impact/urgency_reported, ID/revision/version; policy nhận created_at từ input. Group/family/source/gold/solution/future comment không vào model. Reader kiểm đúng hai path+hash trước decode; ID input/prediction/label phải unique/khớp đủ, group và numeric ticket ID/order được kiểm riêng. Labels chỉ decode sau khi predictions đã ghi xong; gold không tham gia inference hay mở gate.

Fresh-process import/hash/model load/reference setup/first inference tách riêng; warm-up1 và10probe đầu vào đầu tiên theo thứ tự file, không chọn theo gold. Warm mean/population std/p95 nearest-rank có support và raw probe; full per-sample features/policy-gate/total timing gồm failure. Không cold-disk benchmark; OS file cache không flush. Cả exception và `NLP_ERROR` flag do service trả về được ghi; benchmark failures cũng giữ.

## Lệnh và kiểm chứng

Chạy từ `D:\test\official project\helpdesk`, mỗi PowerShell dot-source storage rồi dùng harness P9-02 remap cache/temp trênD; `PYTHONDONTWRITEBYTECODE=1`, model offline. Dùng Name/output mới, không chạy đè run cũ. `invoke.ps1 -Name <new> -PythonArguments @('evidence/2026-11-19/P9-02/run-nlp-holdout.py','check','--out','evidence/2026-11-19/P9-02/<new>.json')` kiểm frozen mà không decode holdout hoặc load model.

`evaluate --out evidence/2026-11-19/P9-02/runs/<new>` đánh giá; `aggregate --predictions <evaluation>/predictions.json --out <new>` chỉ replay metric, không load model. Việc đọc lại holdout để aggregate vẫn thuộc quyền P9-02 và được audit. Lệnh đầy đủ/exit code/PID/elapsed nằm trong `command-*.json`, log và source snapshot. Không dùng CLI P9-01 đang từ chối test hoặc sửa guard của nó để mở quyền.

Test riêng reader/ID/projection/exception/NLP_ERROR/null/skill-level/metric-oracle/drift/output-boundary dùng fixture tự tạo trong bộ nhớ, không parse holdout. Verifier recompute metric bằng phép đếm/set/số học riêng, không gọi frozen metric/helper; replay so toàn bộ field. Kiểm raw latency, 1+1+10probe, schema/version/ID và audit preflight trước load/predictions trước labels. Hash4184protected files, frozen manifest/model/candidate và lịch sử trước/sau; diff tài liệu so backup phiên hiện tại; writers/PID/log handles đóng trước seal.

## Kết quả và lỗi giữ lại

Preflight-01 PASS code/data/environment/lock_id; tests-01 **27PASS**,6,43s. Preparation đầu parser FAIL do PowerShell đọc chuỗi UTF-8 không BOM; giữ `prepare-attempt-01.ps1` và `preparation-error-01.json`. Parser dừng trước execution, không tạo backup/runtime hoặc parse holdout. Sửa chỉ mô tả ASCII trong harness; preparation sau PASS.

Evaluation-01 hoàn tất **60/60 mẫu,30nhóm**; input/prediction/label IDs unique và khớp đủ, numeric ticket ID/order/group đúng. Không exception, không `NLP_ERROR` hoặc benchmark failure. Cấu hình/source giữ nguyên; raw predictions đã ghi trước khi đọc gold labels. Aggregation-replay-01 không nạp model; independent-review-01 tính lại mọi field bằng phép đếm/set/số học riêng và so khớp với frozen metric/replay, cả latency từ raw probe. Đây là các lần kiểm mới, không cộng222test lịch sử P9-01 vào số PASS của task này.

| Metric holdout | Count/denominator | Giá trị |
| --- | --- | --- |
| Category accuracy bảo thủ toàn cohort | 7/60 | 11,6667% |
| Category accuracy gold xác định | 7/56 | 12,5% |
| Gold category null/unadjudicable | 4/60; không credit đúng, không ép class | 6,6667% |
| Category macro-F1 | 6class cố định | 0,1236897275 |
| Skill exact ID+min_level | 7/56; gồm2OTHER có bộ rỗng,4null loại/count riêng | 12,5% |
| Skill micro precision | TP5/(TP5+FP0)=5/5 | 1,0 |
| Skill micro recall | TP5/(TP5+FN49)=5/54 | 0,0925925926 |
| Skill micro-F1 | 2TP/(2TP+FP+FN)=10/59 | 0,1694915254 |
| Min-level mismatch | 0/5 ID chung | 0; không đại diện toàn54gold skill |
| Information coverage | 5/60 | 8,3333% |
| Auto-ready coverage | 5/60 | 8,3333% |
| Review rate | 55/60 | 91,6667% |
| Selective category error | 0/5 information-pass | 0; support chỉ5mẫu |
| Unsafe auto gate pass | 0/10 gold-review/Critical | 0; Critical2mẫu đều không auto |
| Inference/benchmark failure | 0/60 mẫu;0/12probe gồm first+warmup+10warm | Không quan sát failure |

Category là **category đã route sau gate**, trong đó OTHER là fallback đã khóa. Có55output OTHER;49specialist gold bị route OTHER,2gold OTHER đúng và4gold null chưa adjudicate. Không diễn giải accuracy này như phép đo riêng embedding trước gate. Bốn category HARDWARE/SOFTWARE/ACCOUNT_ACCESS/EMAIL_COLLAB không có dự đoán specialist được giữ lại ở cấu hình này. Skill precision1,0 đi cùng recall5/54 và coverage5/60; không thể kết luận coverage hoặc chất lượng vận hành tốt từ precision đó.

| Gold class | Support | TP | FP | FN | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| NETWORK | 10 | 5 | 0 | 5 | 0,6666667 |
| HARDWARE | 12 | 0 | 0 | 12 | 0 |
| SOFTWARE | 10 | 0 | 0 | 10 | 0 |
| ACCOUNT_ACCESS | 12 | 0 | 0 | 12 | 0 |
| EMAIL_COLLAB | 10 | 0 | 0 | 10 | 0 |
| OTHER | 2 | 2 | 49 | 0 | 0,0754717 |

Confusion dưới đây trên56gold category xác định;4null báo riêng. Tổng ERROR0. Bản JSON giữ cả ERROR column, support, TP/FP/FN/F1 và12skill support/count.

| Gold → predicted | NETWORK | HARDWARE | SOFTWARE | ACCOUNT_ACCESS | EMAIL_COLLAB | OTHER | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NETWORK | 5 | 0 | 0 | 0 | 0 | 5 | 0 |
| HARDWARE | 0 | 0 | 0 | 0 | 0 | 12 | 0 |
| SOFTWARE | 0 | 0 | 0 | 0 | 0 | 10 | 0 |
| ACCOUNT_ACCESS | 0 | 0 | 0 | 0 | 0 | 12 | 0 |
| EMAIL_COLLAB | 0 | 0 | 0 | 0 | 0 | 10 | 0 |
| OTHER | 0 | 0 | 0 | 0 | 0 | 2 | 0 |

### Lỗi và giới hạn quan sát

`errors.json` có53record đầy đủ input/gold/prediction:49category errors đồng thời skill-exact errors,4unadjudicable gold được phân biệt riêng; không có min-level mismatch hay unsafe auto pass. Review flags là nhóm có thể trùng nhau: LOW_SCORE55,OTHER55,LOW_MARGIN36,INCOMPLETE_INFO2,POSSIBLE_MULTI_ISSUE1,CRITICAL2. Không đổi threshold/reference/rule sau khi xem những lỗi này.

| Mẫu đại diện | Gold/routed | Raw top/score/margin | Lý do review |
| --- | --- | --- | --- |
| FND-012-2 — Route tĩnh tới subnet sai | NETWORK/OTHER | NETWORK/0,701950/0,388868 | LOW_SCORE |
| FND-028-1 — Lẫy che webcam mắc cơ khí | HARDWARE/OTHER | HARDWARE/0,485246/0,006640 | LOW_SCORE+LOW_MARGIN |
| FND-044-1 — Windows không tìm thấy phân vùng boot | SOFTWARE/OTHER | SOFTWARE/0,561230/0,167663 | LOW_SCORE |
| FND-060-1 — Danh tính dịch vụ hết hiệu lực | ACCOUNT_ACCESS/OTHER | ACCOUNT_ACCESS/0,557908/0,040923 | LOW_SCORE+LOW_MARGIN |
| FND-076-1 — Chữ ký webmail không lưu | EMAIL_COLLAB/OTHER | EMAIL_COLLAB/0,642697/0,142833 | LOW_SCORE |

Các ví dụ cho thấy gate bảo thủ tạo nhiều fallback ngay cả khi raw top cùng gold. Chúng minh họa các lỗi đã lưu; không thay metric routed hoặc tạo căn cứ tuning trên holdout. Bộ60mẫu tự viết/30nhóm paraphrase, single-author labels và không external adjudication; các paraphrase tương quan, không coi60mẫu là60sự cố độc lập hay ground truth doanh nghiệp.

### Latency thực đo

| Thành phần | Số đo | Support/giới hạn |
| --- | --- | --- |
| Fresh-process app/NLP import | 1,164505s | 1process |
| Model cache hash verify | 1,510629s | 11file pin; trước deserialize |
| Torch/Sentence Transformers import | 20,957663s | 1process |
| Model load | 1,159175s | CPU4threads,offline |
| Reference+service setup | 0,870949s | Cache P9-02 mới |
| First inference | 41,8838ms | FND-012-1 |
| Warm probe | mean48,77582ms/std9,62310ms/p9570,5559ms | 10lượt sau1warm-up; population std |
| Toàn60sample inference | mean48,89777ms/std14,27901ms/p9572,8280ms | 60timings,0missing; preprocessing/encode/rule/policy/gate |

Các pha cold được báo riêng, không dùng riêng1,159s model-load làm toàn thời gian khởi động. Preflight hashes/environment có elapsed riêng trong environment artifact; không cold-disk claim, không bảo đảm latency vận hành hoặc SLA kỹ thuật.

### Artifact và kiểm integrity

[Raw predictions](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/predictions.json), [metrics/confusion/support](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/metrics.json), [toàn bộ lỗi](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/errors.json), [latency](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/latency.json), [environment](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-evaluation-01/environment.json), [JUnit27PASS](../../evidence/2026-11-19/P9-02/tests-01.xml), [replay](../../evidence/2026-11-19/P9-02/runs/P9-02-20261119-aggregation-replay-01/metrics.json), [independent review](../../evidence/2026-11-19/P9-02/independent-review-01.json), [manifest seal](../../evidence/2026-11-19/P9-02/manifest.json). Model-input projections, failure ledger, benchmark raw, commands/audit/source snapshots và backup được dẫn trong manifest.

Independent review xác nhận4184protected hashes, frozen environment và manifest nguyên bytes; raw metric/replay bằng nhau toàn field (float tolerance1e-10). Tests chỉ dùng synthetic fixtures; actual holdout được inference một lần đánh giá, thêm12probe latency trên mẫu đầu theo protocol. Chỉ hai path đã duyệt có decode events; các holdout file khác chỉ bytes/hash qua frozen inventory. Audit giới hạn Python process thuộc run; optional urllib3 IPv6 loopback bind bị chặn, không nhận đây là audit toàn máy. Writers được chờ exit, kiểm PID/creation và giữ read handles chặn ghi log trước seal; không process khác bị dừng.

## Ảnh hưởng chất lượng và phạm vi P9-03

**NLP-QUAL-01 tiếp tục OPEN.** Holdout củng cố hạn chế đã thấy ở validation: routed accuracy/macro-F1 và skill recall thấp, auto-ready8,33%, review91,67%. Chức năng/gate chạy đúng và0/5selective error không chứng minh tính hữu ích hoặc an toàn vận hành. Nếu cải thiện cần phê duyệt version/phạm vi riêng và một đánh giá độc lập mới; không tune trên holdout đã xem. Original dataset/candidate/frozen metadata giữ nguyên trạng thái lịch sử; trạng thái đã đánh giá được ghi ở manifest P9-02 và file10.

ENGINE-QUAL-01 OPEN, INV-02 legacy DB limitation và ARCH-01 IN_PROGRESS giữ; G5/G6 chưa đóng. Không chạy engine hoặc mô phỏng pipeline/SLA trong P9-02.

### Phạm vi P9-03 đề nghị để duyệt

Dependency P9-01 đã đủ; kết quả P9-02 không cấp thêm quyền triển khai engine. Đề nghị P9-03 giữ nguyên config/input gold đã pin trong protocol P9-01:

- Tạo `docs/implementation/p9-engine.md` và harness mới `evidence/<ngày-run>/P9-03/{prepare.ps1,invoke.ps1,execute.py,run-engine-gold.py,test_engine_gold.py,review.py,seal.ps1}` cùng raw snapshots/outcomes/metrics/comparisons/errors/environment/commands/audit/manifest mới; backup/runtime/cache/temp riêng trênD.
- Chạy nguyên `AssignmentEngine`/bốn baseline và validator với16scenario dispatch/review gold đã khóa cùng2counterexample P3; tám command/commit case ghi ngoài scope engine. Cùng snapshot/gate/policy/resources/order/tie, Random0–9, giữ PRNG/cursor liên batch khi có chuỗi, mean/population std/support/status/failure. Pin config/horizon/time-limit/search-workers/weights theo parent frozen; không sửa solver/cost/policy để thắng baseline.
- Kiểm lại độc lập eligibility/owner/phút/slots, cost/objective/bound và oracle liệt kê batch nhỏ; báo assigned/weighted coverage theo priority, fit, eligible utilization max/std/range, waiting nếu có timestamp phù hợp hoặc N/A, runtime full/solve riêng, mọi status, tradeoff tốt/bằng/kém và ENGINE-QUAL-01. CLI rerun/replay/drift, writers/integrity trước seal.
- Sửa runbook/file10 đúng P9-03/bảng điều hành/log/decision và ảnh hưởng ENGINE-QUAL-01, chỉ DONE khi đủ evidence. Không mở P9-04/G5/G6 từ riêng engine tests.

Bộ engine đã pin là **development gold/scenario**, cần ghi giới hạn đó; không gọi là tập engine test độc lập mới. Mở rộng sang gold batches từ foundation holdout cần một phê duyệt riêng chốt adapter/batch-window/cohort/manifest trước chạy vì frozen config hiện chỉ định gold scenarios trên. Không tự thay frozen-v1 hoặc dùng quyền đọc holdout cho NLP để chạy engine. P9-03/P9-04, thay frozen protocol, Git commit/push và CodeGraph tiếp tục cần duyệt riêng. **Chưa thực hiện P9-03.**
