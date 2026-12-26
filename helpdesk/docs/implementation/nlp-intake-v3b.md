# NLP-v3B — kết quả D-46

**KEEP_V1_STOP_TEST_LOCKED**. Selected: `None`; eligible 0/6. Chỉ dev–validation; test100 chưa mở, ứng dụng/v1/A nguyên trạng. P10-04 IN_PROGRESS/50–51, G6 và quality OPEN giữ.

| Method | Category intake / old | Skill P | Skill R | Skill exact | Correct eligible | Review | Composite | Critical detected / auto | Mean / p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| v1 | 6/60 / 6/60 | 2/2 | 2/52 | 2/52 | 2/60 | 58/60 | 0/2 | 4/4 / 0 | 37.109 / 48.970 |
| A-local | 44/60 / 44/60 | 40/40 | 40/52 | 40/52 | 31/60 | 29/60 | 0/31 | 4/4 / 0 | 38.352 / 49.953 |
| B05 | 35/60 / 35/60 | 31/33 | 31/52 | 31/52 | 21/60 | 37/60 | 2/23 | 4/4 / 0 | 30.401 / 38.720 |

B05 là cấu hình chẩn đoán, không ứng viên nào đạt. Skill exact specialist /52; category intake/cũ báo riêng. Correct eligible là NLP đủ điều kiện đúng theo gold/policy, chưa giao/commit technician. Composite trên nhánh auto; Critical detected/auto trong bảng.

Focused {'tests': 31, 'failures': 0, 'errors': 0, 'skipped': 0}; regression {'tests': 59, 'failures': 0, 'errors': 0, 'skipped': 0}. Oracle và replay hai phase có receipt. Final integrity/writers/seal: [verification](../../evidence/2026-11-26/NLP-V3B-20261126-01/verification.json), [seal](../../evidence/2026-11-26/NLP-V3B-20261126-01/seal.json).

[Báo cáo toàn bộ grid/dev/task/nhóm](../../experiments/nlp-intake-v3b/runs/NLP-V3B-20261126-01/report.md), [selection](../../experiments/nlp-intake-v3b/runs/NLP-V3B-20261126-01/selection.json), [protocol sáu cấu hình](../../experiments/nlp-intake-v3b/config/protocol-v3b.json), [validation lock](../../experiments/nlp-intake-v3b/manifests/validation-lock.json), [A labels](../../datasets/nlp-intake-v3a/README.md).

MiniLM frozen/pin + LR task học chỉ dev; task→policy skill/min_level/category/estimate. Không A task rule/category-default skill, không calibration. DNS1 devgroup luôn review. A gold/rationale/acceptable_routes không đổi; nhiều route dev chia trọng số, mỗi nhóm tổng1. Validation đã xem lịch sử, cùng assistant gán/phát triển, synthetic/correlated paraphrase, chưa gold chuyên gia; kết quả chưa chứng minh hiệu quả/an toàn vận hành. Timing v1/A là lịch sử, B shared encoder cost; không kết luận tốc độ production.

Giữ lỗi parser lock index, rejected guard draft được khôi phục hash trước fit, toàn bộ losers/test failures tại evidence. Không package/model download/upgrade, app/API/worker/DB/engine/policy/catalog/v1/Afrozen/evidence cũ/bàn giao/Git/CodeGraph thay đổi. File10 chỉ control/P10-04/log/D46; D43–45 nguyên lịch sử. B có contract/hash artifact riêng; không đổi API DTO/candidate runtime hashes.

Rollback: ngừng dùng B, v1/app giữ; chỉ restore backup file10 khi current hash khớp plan-final, bảo toàn evidence. Bước sau xem [đề xuất](../../experiments/nlp-intake-v3b/runs/NLP-V3B-20261126-01/next-protocol.md), chưa thực hiện.


[QA tiêu chí/category và lỗi task](../../experiments/nlp-intake-v3b/runs/NLP-V3B-20261126-01/review-addendum.md).
