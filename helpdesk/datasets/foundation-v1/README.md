# Dataset foundation-v1 — P1-02/03

200 mẫu mới tự tạo, 100 nhóm sự cố; mỗi nhóm có hai paraphrase ở cùng split. Dev/validation/test = **100/40/60 mẫu**, tương ứng **50/20/30 nhóm**. Phân bổ theo family đã viết trước, không random shuffle câu; split_seed=null. Không nạp dữ liệu hoặc dự đoán pilot vào bộ mới.

- `dev/inputs.jsonl`, `dev/labels.jsonl`: xây reference/rule, phân tích lỗi phát triển.
- `validation/inputs.jsonl`, `validation/labels.jsonl`: chọn ngưỡng sau khi P2-02/03 đã có pipeline; chưa chạy trong chặng này.
- `test/inputs.jsonl`, `test/labels.locked.jsonl`, `test/label-lock.json`: input/gold tách biệt, hash khóa trước thử NLP; từ đây chỉ kiểm hash đến khi protocol P9 được khóa.
- `manifest.json`: nguồn/người gán, ngày tạo thật, count/category/review/Critical theo split, group overlap, policy/source/file hash và giới hạn.
- Rubric: [annotation-rubric.md](../../docs/implementation/annotation-rubric.md). Schema trong `backend/app/schemas/dataset.py`.

50 reference trong `configs/references-v1.json` đều chọn từ dev, 10/category chuyên môn; chọn một câu mỗi nhóm trước, thêm hai paraphrase/category. Chỉ chứa title/description, category được tác giả gán và ID nguồn, không chứa solution hoặc gold từ validation/test. Chưa tạo embedding/cache reference, ranking, rule hay chọn ngưỡng.

Nhãn test được **tạo và kiểm cấu trúc trong P1**. “Locked” là quy tắc thao tác và hash, không phải mã hóa/phân quyền, nhãn mù với tác giả hoặc ground truth doanh nghiệp. Nguồn authoring `scripts/foundation_dataset_source.py` chứa cả tình huống test để tái lập xây dựng, chỉ được dùng khi xây bộ dữ liệu; runtime NLP/reference/rule không được import nó. Không chạy lại hoặc sửa authoring/test labels để tune phương pháp. Nếu cần thay bộ đánh giá sau phát hiện lỗi, tạo version mới, ghi nguyên nhân và ảnh hưởng tới tính độc lập.

Kiểm leakage: group/family rời nhau; không trùng văn bản title+description đã chuẩn hóa giữa split; không trùng description nguyên văn với 150 mẫu pilot; sàng token Jaccard ≥0,65 giữa split không có candidate ở bản này. Đây là kiểm cấu trúc/từ vựng, không chứng minh không có mọi tương đồng ngữ nghĩa. Cùng taxonomy, từ kỹ thuật và cấu trúc câu vẫn có thể lặp; synthetic single-author và các cặp paraphrase làm hạn chế tính đại diện/độc lập thống kê.

`scripts/verify-foundation.py` mặc định không mở nhãn test; kiểm hash, input/group và schema/labels dev/validation. Script xây dữ liệu đã validate toàn bộ 200 nhãn trước khóa; chưa có predictions hoặc metric NLP. Kiểm số lượng/nhãn không đồng nghĩa AT-22 của hệ thống tích hợp đã PASS.
