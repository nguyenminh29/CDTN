# Policy, taxonomy và seed — P0-05

**Version:** taxonomy-v1 / policy-v1 / resources-v1, 05/11/2026. Các file JSON trong `configs/` là cấu hình khởi đầu có version, không phải chính sách doanh nghiệp hoặc tham số đã validation. Loader `app.schemas.configuration.load_configuration` chỉ đọc/kiểm cấu trúc và cross-reference, chưa suy luận NLP hoặc áp dụng gate.

- [taxonomy-v1.json](../../configs/taxonomy-v1.json): năm category chuyên môn + OTHER, 12 skill theo 01 mục 4.1. ID/code cố định để seed DB mới; OTHER không có skill mặc định.
- [policy-v1.json](../../configs/policy-v1.json): ma trận impact × urgency đủ chín ô; SLA 120/480/1440/2880 phút theo P1/P2/P3/P4. Clock liên tục 24/7, tính từ created_at; reassign/reopen/retry không reset. Đổi priority chọn hạn sớm hơn; gia hạn riêng có quyền/lý do/event.
- 12 task policy ghi bộ mandatory skill tối thiểu và level; level 3 cho công việc thông thường, printer 2. Estimate mẫu: network basic 30; LAN/VPN/DNS 45; PC 45; printer 30; OS 60; application 45; identity 20; permission/email/collab 30 phút. Đây là giá trị tự xây để phát triển, cần validation và độ nhạy estimate sau này, không phải thời gian đo.
- Không gán tất cả skill của category cho mọi ticket. Category default dẫn tới một task cơ bản; task cụ thể có requirement riêng. Chưa viết rule nhận diện task trong text; thuộc P2-03.
- Horizon 240 phút và chặn cuối ca; capacity/slot residual clamp 0. WAITING_REQUESTER giữ reservation; RESOLVED giữ owner đến close nhưng không giữ tải; pending reopen chưa reserve tải mới trước xác nhận IT.
- Objective M×U+V, weight P2/P3/P4=9/3/1; alpha/beta/gamma=1/2/2, Q=1000, H=240; M tính từ bound V, không hardcode. Các hệ số chỉ khởi đầu; chưa tuyên bố ưu tiên tuyệt đối hoặc hiệu quả.
- Risk threshold 250 trên thang 0–1000 là lựa chọn thử chưa validation; bật pre/post risk gate, tối đa hai rebuild/wakeup theo 09. Chỉ đánh giá “mọi cặp rủi ro” khi có cặp đủ hard constraints. Không có deadline hard constraint theo queue, không có strict priority objective.
- Chỉ lưu grid NLP {0.45,0.55,0.65,0.75} × {0.03,0.07,0.12}; `selected_nlp_thresholds=null`. Chưa chọn ngưỡng hoặc chạy validation. Reference không đi kèm điểm cosine giả.
- Worker mẫu 1/5/60/30 giây (poll/batch/SLA/rescan), batch 20, lease 120 giây, job attempts 3/backoff 5–15–45, solver 2 giây/1 search worker. Giới hạn retry job không xóa ticket thiếu nguồn lực khỏi queue.

[resources-v1.json](../../configs/resources-v1.json) có năm technician **giả lập**, role Technician, ca minh họa 09:00–17:00 Asia/Barnaul lưu UTC. Manager ID 900 là actor giả để gán skill theo rubric 1–5; không phải xác nhận của người thật. Technician A có NET_BASIC 3 + IDENTITY_ACCESS 4, B chỉ NET_BASIC/LAN 3; mỗi người 60 phút/1 slot. Hai ticket scenario 60 phút cần NET3 và IDENTITY4 có phương án T1→B, T2→A; kết quả này được kiểm bằng số học fixture, chưa chạy solver ứng dụng. Ba technician còn lại phủ phần cứng, phần mềm, email/cộng tác/VPN/DNS với capacity mẫu 240/4 slots.

Seed chưa được ghi vào MySQL. Không thay venv, dependency lock, model/encoder, API/UI health hoặc schema DB trong chặng này. Trước P4-01 dùng config để seed có audit; version đã được run sử dụng phải immutable trong DB. Script chuẩn bị artifact từ chối ghi nội dung khác vào file version đã có; cần version mới khi điều chỉnh sau bàn giao.
