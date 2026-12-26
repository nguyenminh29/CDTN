---
name: helpdesk-task-preflight
description: "Kiểm tra task, dependency, baseline research và phạm vi file của dự án IT Helpdesk trước khi lập lát cắt triển khai hoặc khảo sát ARCH-01/P0–P10. Dùng khi chọn bước tiếp theo, tiền kiểm hoặc chuẩn bị thay đổi; không dùng cho câu hỏi helpdesk chung hay chỉ định dạng tài liệu."
---

# Tiền kiểm task IT Helpdesk

Đầu ra là phạm vi có thể thực hiện và kiểm chứng, dựa trên trạng thái mới nhất. Skill không tự giao task hoặc mở quyền sửa research/source.

## Xác định đúng bản làm việc

- Tìm repository bằng git rev-parse --show-toplevel; kiểm tra đường dẫn thực trên D: và thay đổi hiện có, kể cả file untracked. Đọc [AGENTS](../../../AGENTS.md) và thực hiện checklist đọc đầu phiên trong đó.
- Workspace hiện hành là D:/CDTN/official project, có research/ và helpdesk/ trực tiếp ở root. Chạy lệnh ứng dụng từ D:/CDTN/official project/helpdesk. Mirror gốc trên D:/CodexData chỉ đọc để đối chiếu; các đường dẫn cũ trong evidence/nhật ký là lịch sử. Không chuyển sang bản gốc để né lỗi đường dẫn hoặc thiếu artifact.
- [Bản đồ khảo sát](../../../.codex/README.md) chỉ giúp tìm source. Kiểm lại đường dẫn bằng rg --files; không coi bản đồ hoặc snapshot ngày cũ là trạng thái hiện tại.

## Lấy trạng thái và căn cứ

1. Đọc [file 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md): mục 1–3, gate mục 4, dòng task/dependency mục 5, ARCH-01, nhật ký/blocker mới nhất mục 11 và toàn bộ mục 13. Theo đủ đặc tả và báo cáo mục 7–9 mà AGENTS yêu cầu cho phạm vi này.
2. Với từng dependency, đối chiếu DONE với hồ sơ và artifact đúng version; nêu thiếu hoặc lệch cụ thể. Evidence cũ là căn cứ lịch sử, chưa chứng minh code hiện tại vẫn khớp. Không mở DB/model/API chỉ để khảo sát tài liệu.
3. Phân biệt dependency kỹ thuật đã đủ với quyền triển khai đã được giao; gate chức năng với chất lượng vận hành; chờ dependency với BLOCKED. Không làm lại task DONE nếu bằng chứng còn hợp lệ.
4. Đọc source, schema, fixture, config và script liên quan trước khi đề nghị diff. CodeGraph chỉ bổ trợ khi freshness/coverage đã được kiểm; đọc bù source, không tự reindex hoặc ghi .codegraph.

## Đánh giá lát cắt

- D-00/D-01/D-02 trong file 10 là căn cứ; 07 và biến thể lab 08 không tự trở thành baseline. Nếu các phần chuẩn mâu thuẫn, nêu file/mục và dừng phần phụ thuộc để làm rõ; không tự chọn theo code hiện tại.
- Với ARCH-01/đổi vị trí: lập mapping old/new, import/caller, APP_ROOT, test discovery, CLI/runbook và compatibility. Chọn một lát cắt giữ hành vi. D-01 không tự cho phép migration toàn repo hoặc phát triển worker.
- Trước khi chạm NLP/config, đọc runtime_hashes trong [candidate](../../../helpdesk/configs/nlp-candidate-v1.json). Kiểm cả import/config liên đới, không chỉ folder NLP. Format/move cũng làm đổi hash; cần phương án version/revalidation được duyệt trước khi sửa. Không viết lại hash để vượt guard.
- Nêu tác động API/JSON/DTO, quyền/INTERNAL, transaction/lock/version/idempotency, schema, owner/capacity/slots và dữ liệu/protocol theo phạm vi. Giữ validator/oracle độc lập, không dùng chính helper solver để tự nghiệm thu.
- Khi cần kiểm chứng, chọn workflow helpdesk-verify-change. Đọc fixture/script để biết schema, cache và evidence nào sẽ bị ghi; tên check/verify không chứng minh lệnh chỉ đọc.

## Bàn giao tiền kiểm

Trình bày ngắn gọn:

- Task được giao, đầu ra và dependency có bằng chứng; đầu vào thiếu thuộc task nào.
- Research/mục, decision ID và độ lệch source so với đích đã chốt.
- Danh sách file/thao tác, căn cứ cho phép ghi; xác định riêng quyền cập nhật file 10.
- Kiểm tra dự kiến, tác dụng ghi và cách khôi phục trong phạm vi; repo chưa có commit không thể dùng git reset/clean làm phương án khôi phục.

Nếu yêu cầu hiện tại đã cho phép rõ phạm vi, tiếp tục trong phạm vi đó, không xin lại từng lệnh. Nếu còn thiếu quyền hoặc cần đổi baseline, trình diff/phương án cụ thể trong trao đổi và đợi duyệt; không tự tạo proposal trong research. Khảo sát chưa có task chỉ kết thúc bằng bước đủ dependency được đề nghị.
