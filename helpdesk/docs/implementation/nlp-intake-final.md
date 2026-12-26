# NLP intake final — D-47

**KEEP_V1_TARGETS_NOT_MET_NO_MORE_SEARCH**.

So sánh đúng một lượt v1 .75/.12 và A-local D-45 đã khóa trên cùng100 mẫu/50 nhóm; B dừng ở D-46.

[Bảng đầy đủ và phân tích](../../experiments/nlp-intake-final/runs/NLP-INTAKE-FINAL-20261127-01/report.md) · [Metric](../../experiments/nlp-intake-final/runs/NLP-INTAKE-FINAL-20261127-01/metrics.json) · [Nghiệm thu hữu hạn](../../experiments/nlp-intake-final/runs/NLP-INTAKE-FINAL-20261127-01/acceptance.json) · [Nhãn khóa](../../datasets/nlp-intake-final/manifest.json) · [Protocol](../../experiments/nlp-intake-final/config/protocol-final.json).

Nhãn mới dựa trên input từng mẫu, rubric A đã khóa và task policy, có rationale/evidence từng route. Cùng assistant phát triển/gán nhãn, không có chuyên gia/custodian độc lập; đây không phải kiểm định mù độc lập. Nhãn cũ chỉ mở sau khi hai prediction streams đóng, seal và inference process thoát.

Fixture, tái lập dev200output, oracle/replay, kiểm staged readers và protected bytes là kiểm mới của lượt này; evidence D-43–D-46 được giữ nguyên. Kết quả kém và mọi lỗi/attempt giữ trong run/evidence, không tune/rerun final để đạt.

[Lỗi kỹ thuật trước test và cách xử lý](../../evidence/2026-11-27/NLP-INTAKE-FINAL-20261127-01/technical-attempts.json): preflight01 dừng đúng process vì traversal bản cài quá rộng; preflight02 hash PASS nhưng wrapper cũ ghi exit null. Giữ attempt/source/log/identity, đổi inventory bounded và giữ Process.Handle trước WaitForExit; fixture và dev chạy bằng wrapper sửa trước freeze. Không coi hai attempt lỗi là PASS toàn lệnh.

[Dev comparator FAIL và recovery](../../evidence/2026-11-27/NLP-INTAKE-FINAL-20261127-01/harness-parity-recovery.json):16tuple/list khác khi so Python object nhưng200 persisted JSON khớp nguyên output lịch sử trừ analyzed_at. Giữ attempt FAIL, sửa comparator trước freeze; replay JSON và fixture, không inference lại/sửa A.

NLP đủ điều kiện chuyển sang giao việc chưa phải assignment commit hoặc giao đúng technician. Dữ liệu synthetic và hai paraphrase/nhóm tương quan; không suy chất lượng doanh nghiệp từ test hữu hạn. information_pass có semantics khác nhau và không dùng để kết luận thắng/thua.

Nếu đạt chỉ đề xuất tích hợp/revalidation riêng; nếu không đạt giữ ứng dụng v1 và dừng tìm kiếm trên test đã mở. P10-04 IN_PROGRESS50/51, G6/NLP-QUAL-01/ENGINE-QUAL-01 và giới hạn ARCH/INV/RQ giữ.

Chỉ file10 hiện có sửa đúng control/P10-04/log/decision; source v1/A/B/candidate/runtime_hashes/policy/catalog/model/evidence cũ/bản giao nguyên. Backup bytes file10 ở `.local/backups/nlp-intake-final-20261127-01/file10.before.md`; khôi phục chỉ khi currenthash còn đúng bản lượt này, bảo toàn evidence và lịch sử.
