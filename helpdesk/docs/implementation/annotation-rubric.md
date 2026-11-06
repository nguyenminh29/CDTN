# Rubric gán nhãn — P1-01

**Version:** rubric-v1, 05/11/2026. Nguồn: 01 mục 4/5, 03 mục 8.2–8.8, 05 mục 16.1–16.3. Định dạng máy đọc tại `app.schemas.dataset.TicketInput` và `Annotation`; ví dụ có thật trong dev inputs/labels của `datasets/foundation-v1/`.

## Đơn vị và nguồn

Một incident_group_id là một tình huống/sự cố đã tự xây; hai cách diễn đạt của nó là hai sample có cùng group/family. Cả nhóm nằm trong một split. Cùng tên category hoặc cùng thuật ngữ chưa đủ chứng minh cùng sự cố; cùng tình huống chỉ đổi câu/tên máy thì vẫn cùng nhóm. Không lấy solution, comment tương lai, technician hay output model để gán nhãn input.

Người gán ở bộ này là `codex_assistant_synthetic`, trạng thái `PROTOTYPE_SINGLE_ANNOTATOR`; reviewers rỗng, chưa có phản biện độc lập. Không ghi sinh viên, Manager hay chuyên gia là người xác nhận thật nếu chưa diễn ra. Toàn bộ nội dung mới tự tạo, không có dữ liệu nhân viên/doanh nghiệp hoặc ticket thật. Annotation evidence ghi family/task và lý do review, không phải chứng cứ kết quả vận hành.

## Quy tắc nhãn

| Trường | Cách gán |
| --- | --- |
| Category | NETWORK cho hạ tầng kết nối/DNS/VPN; HARDWARE cho hỏng/cơ cấu thiết bị vật lý; SOFTWARE cho OS/ứng dụng; ACCOUNT_ACCESS cho xác thực/quyền; EMAIL_COLLAB cho email/lịch/họp. Dựa vào biểu hiện và thông tin phân biệt đã có, không từ khóa đơn lẻ |
| OTHER | Nội dung rõ ngoài phạm vi CNTT như suất ăn, nội thất. Không suy skill để ép giao |
| Category=null | Chưa đủ thông tin phân biệt các nhóm. Gán AMBIGUOUS/INCOMPLETE_INFO hoặc POSSIBLE_MULTI_ISSUE, không ép một nhãn chắc chắn. Category evaluation phải báo số mẫu xác định và nhóm null riêng, không âm thầm loại khỏi coverage/review denominator |
| Mandatory skills/min_level | Bộ nhỏ nhất theo task policy phù hợp công việc; min level 1–5 theo 01, chưa suy từ embedding. Không gán mọi skill của category; null/OTHER không có requirement tưởng tượng. `GOLD_PROTOTYPE` phân biệt nhãn với output model |
| Impact/urgency | Chép mức người dùng khai trong input giả lập; không suy impact từ chức danh/phòng ban. Thiếu trường giữ null và INCOMPLETE_INFO; conflict giữ mức khai và gán URGENCY_CONFLICT, không lặng lẽ hạ urgency |
| Priority/estimate/deadline | Policy-generated gold, không phải model prediction. Priority theo ma trận; deadline = created_at + SLA cùng policy version. Thiếu impact/urgency thì priority/deadline null; estimate chỉ có khi task xác định |
| Critical | HIGH×HIGH hoặc tín hiệu diện rộng/nghi mất dữ liệu cần kiểm tra; ghi CRITICAL và review ngay. Tín hiệu nghi ngờ không phải kết luận sự cố an ninh đã xác nhận |
| Review reasons | Có thể nhiều reason. Nội dung thiếu, mơ hồ, OTHER, nhiều vấn đề, text dài, urgency conflict hoặc Critical không được biến thành normal auto chỉ vì category có vẻ rõ |
| Nhiều vấn đề | Hai sự cố độc lập trong một mô tả: POSSIBLE_MULTI_ISSUE, category null để Supervisor tách/làm rõ; không thêm workflow cha–con |
| Text dài | Case chủ động lặp mô tả để vượt giới hạn model: TEXT_TOO_LONG. Đây là gold review cho input cố ý quá dài; token thực của title+description vẫn phải kiểm bằng tokenizer ở P2-02, không dùng số từ thay token |

Category OTHER và ambiguity là hai nhãn khác nhau. Request xin quyền mới chỉ nằm trong bộ này khi có lời khai hồ sơ đã được duyệt; không bổ sung approval engine. Rule Critical/urgency tương lai cần xét phủ định; câu “không gấp” đi với HIGH là conflict trong dữ liệu.

## Quy trình sửa và rà soát

1. Viết tình huống, chọn family/group rồi phân bổ split trước khi dùng encoder. Viết hai diễn đạt cùng thông tin và giữ nguyên mức form.
2. Gán category/task/skills/review từ rubric; chạy schema, catalog, policy và kiểm split/group/hash. Ghi mọi thay đổi bằng version, không sửa nhãn test để làm đẹp kết quả.
3. Nếu có người hiểu CNTT rà soát sau này, ghi người/ngày/mẫu/bất đồng/cách xử lý thật. Nếu bất đồng về category chưa giải quyết, dùng review thay vì tự tuyên bố chắc chắn.
4. Dev dùng xây reference/rule; validation dùng chọn ngưỡng; test chỉ dùng đánh giá sau khóa protocol ở P9. Cả ba không phải tập huấn luyện khi model pretrained không fine-tune.

Không có accuracy/F1/coverage đo trong P1. Bộ nhãn tự xây chỉ cho phép phát triển và nghiên cứu PoC có giới hạn; chưa đại diện phân bố ticket doanh nghiệp.
