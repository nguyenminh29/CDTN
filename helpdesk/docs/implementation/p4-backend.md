# P4 — Database, quyền và API tiếp nhận

**Version:** BACKEND-P4-20261106-v1. **Ngày:** 06/11/2026 — Asia/Barnaul.

P4-01 → P4-05 hoàn tất theo 01/02/09, dừng trước P5. Giữ 18 DONE P0–P3 và G0/G1/G2; tổng 23/51. Chưa nghiệm thu G3/G4/G5. Không áp dụng 07; không thay model, objective, hard constraints hoặc stack.

## Bằng chứng nghiệm thu

| Task | Kết quả | Evidence |
| --- | --- | --- |
| P4-01 | MySQL 8.4.13:3307/helpdesk_dev được audit trước ghi: bảng rỗng, datadir đúng D; migration p4_001 → p4_002, 20 bảng nghiệp vụ + alembic_version; FK, unique active assignment, history/dedupe/rollback và schema/model không drift | [Audit](../../evidence/2026-11-06/P4-01-05/input-audit.json), [DDL hiện tại](../../evidence/2026-11-06/P4-01-05/schema-current.json), [P4-01](../../evidence/2026-11-06/P4-01-05/p401-final.xml) |
| P4-02 | Argon2, JWT HS256/sub/exp/iat/issuer/audience; năm role hợp quyền; account/permission hiện hành; Own/Assigned/Dept, thu hồi role/deactivate/token sai/hết hạn; Admin không có quyền Supervisor | [P4-02](../../evidence/2026-11-06/P4-01-05/p402.xml), regression bên dưới |
| P4-03 | Key scope user + operation + resource, phân biệt hoa/thường; hash payload, replay, reuse 409, expected_version, authorization trước cache; mutation/event/notification/response cùng commit; retention có expiry + cleanup tối đa 100 row/call | [P4-03/04](../../evidence/2026-11-06/P4-01-05/p403-p404-final.xml), regression |
| P4-04 | API nguồn lực/skill verification server-side; không tự xác nhận skill; ca/timezone/nghỉ, phút và slot; overload giữ assignment và cảnh báo; policy tạo version mới, activate từ DRAFT, không có API sửa config hiện hữu | [P4-03/04](../../evidence/2026-11-06/P4-01-05/p403-p404-final.xml), regression |
| P4-05 | Tạo/xem/lọc/phân trang/bổ sung/comment/event ticket; CREATED/job/notification/idempotency nguyên tử; preliminary Critical alert; revision/validation/history; INTERNAL lọc trước trả dữ liệu | [P4-05](../../evidence/2026-11-06/P4-01-05/p405-final.xml), regression |

[ERD vật lý từ MySQL](p4-schema.md) khớp migration và model.

**Hồi quy cuối:** [217 PASS, 0 fail/error/skip](../../evidence/2026-11-06/P4-01-05/regression-final.xml), [log](../../evidence/2026-11-06/P4-01-05/regression-final.log). Trong đó 198 test nền/NLP/engine và 19 test P4 dùng MySQL 8.4 thật. Schema kiểm thử `helpdesk_p4_test_<random>` được tạo riêng và xóa đúng schema đó sau kiểm thử; không reset helpdesk_dev. Không dùng SQLite. [HTTP thật](../../evidence/2026-11-06/P4-01-05/http-smoke.json), [OpenAPI](../../evidence/2026-11-06/P4-01-05/openapi.json), [verification](../../evidence/2026-11-06/P4-01-05/verification.json).

Có một cảnh báo tương thích Starlette TestClient/httpx, không gây fail; không đổi dependency lock chỉ để bỏ cảnh báo. Log lỗi ban đầu được giữ, token kiểm thử được che.

## Persistence và transaction

Source chính: `backend/app/models`, `backend/migrations`, `backend/app/core/auth.py`, `backend/app/services/{commands,resources,tickets,seed}.py`, `backend/app/api/{routes,resources,tickets}.py`. SQLAlchemy đồng bộ, connection/transaction riêng mỗi request/command. UTC ở kết nối/DB/API; availability dùng IANA timezone. Không thêm tầng kiến trúc hoặc dịch vụ mới.

Ownership chỉ đọc từ ticket_assignments có ended_at NULL. Generated active_ticket_id cùng UNIQUE chặn hai owner, cho phép nhiều assignment đã kết thúc. FK giữ requester/actor/technician/skill/policy/run/analysis/event. Job, review, notification và analysis có unique dedupe không dùng NULL để né guard. Immutable analysis/event được giữ qua các lần sửa input; required skill snapshot trước khi bỏ được lưu trong event.

Command ảnh hưởng điều phối khóa dispatch_state → ticket ID tăng → technician ID tăng → assignment ID tăng. Singleton version tăng cùng mutation. Locking read hiện trạng được dùng trước kiểm tra expected_version. Idempotency row được unique-lock và lưu response trong chính transaction. Lỗi trước commit không để ticket/job/event/notification/response nửa chừng. HTTP 201 chỉ trả sau khi context COMMIT hoàn tất. Comment không tăng dispatch version; input/resource/policy activation đi qua protocol. Hai kết nối thật đã kiểm tra serialization, cùng key và rollback fault. Đây là nền transaction, **chưa phải** nghiệm thu revalidate/commit proposal P5-04.

Retention mặc định 24 giờ, cấu hình HELPDESK_IDEMPOTENCY_RETENTION_HOURS (1–168). Mỗi command dọn tối đa 100 record đã hết hạn bằng SKIP LOCKED; cùng key hết hạn không được replay vô hạn. Trong thời gian ứng dụng không nhận command, dữ liệu hết hạn vẫn nằm trong DB đến lượt cleanup sau. Không có scheduler P5 được khởi động trong P4.

## Quyền và API

Auth dùng POST /api/v1/auth/token với JSON email/password; GET /api/v1/users/me trả role/permissions hiện hành. JWT không chứa role để client tự quyết quyền. Tài khoản bị deactivate hoặc role bị thu hồi có hiệu lực ở request tiếp theo, kể cả khi yêu cầu response cache. Secret lấy từ môi trường HELPDESK_JWT_SECRET hoặc file riêng `.local/demo-auth.json`; không đưa secret/token/hash mật khẩu vào evidence.

Requester tạo và đọc own; Technician đọc ticket đang có assignment và workload/availability của bản thân; Supervisor đọc Dept. Manager đọc workload/policy, quản lý nguồn lực và tạo/kích hoạt policy; không tự đọc trao đổi ticket. Admin ghi nguồn lực/cấu hình nhưng không có quyền ticket/policy business mặc định. Supervisor quản lý nguồn lực theo mapping v1. Quyền có thể hợp khi một user kiêm role; skill verification vẫn cấm xác nhận chính mình.

API P4 gồm tickets, tickets/{id}, supplements, comments, events; technicians/workload, availability, capacity, skills; policies và activate. Idempotency-Key bắt buộc cho writes. expected_version ở supplement, nguồn lực và activate; resource dùng resource_version, policy dùng row_version. Pagination page/page_size, max 100 cho ticket/comment/event. Error envelope có code/message/reasons/correlation_id; không trả SQL/credentials hoặc input đăng nhập trong lỗi validation.

Own requester không thấy INTERNAL comment, event nội bộ, validation metadata hoặc snapshot audit nhạy cảm. Visibility được kiểm tra ở service trước insert và trước replay. Backend không dựa vào ẩn tab UI. /health/ready chỉ chứng nhận API/DB; policy=up khi có đúng một policy ACTIVE. worker/model=not_implemented nghĩa là **thành phần tích hợp API→worker chưa có**, không phủ nhận NLP/engine độc lập đã DONE.

## Bổ sung và workload

POST tickets chỉ nhận title/description/impact/urgency; requester lấy từ token. CREATED, NLP_ANALYZE/PENDING (revision/config hash), notification và idempotency response cùng transaction. Policy sơ bộ đặt priority/deadline từ created_at và phát Critical review/alert theo matrix hoặc regex hiện hành. Kiểm tra hint nhẹ ngoài transaction; không encode, solve hay chờ worker trên HTTP.

Supplement mode=AUTO: trước giao sửa raw input và tạo revision/job mới; khi đã giao hoặc kết thúc chuyển thành PUBLIC comment. mode=INPUT yêu cầu sửa raw input rõ ràng, expected_version và reason. Sau giao, giữ owner/remaining, tạo DATA_CHANGED_AFTER_ASSIGNMENT review và job revision mới; không tự phân công lại. RESOLVED/CLOSED không nhận INPUT, dùng comment hoặc workflow reopen ở P7. Category/required_skills/estimate không được truyền qua supplement: correction/validate có audit thuộc review command P7, giữ output NLP gốc. Deadline chỉ giữ hoặc rút ngắn theo created_at/policy; không reset do revision/giao lại.

Workload = tổng remaining của assignment hiệu lực với trạng thái ASSIGNED/IN_PROGRESS/WAITING_REQUESTER; active_count là số reservation đó. RESOLVED còn owner nhưng tải=0. Capacity horizon chặn cuối ca/horizon policy, nghỉ và tài khoản/role/available. residual/slots không âm; dữ liệu reservation thiếu remaining bị đánh dấu overload và không nhận thêm. Giảm capacity/slots không xóa assignment cũ; trả warning và thông báo Supervisor, tạo wakeup bền vững. Chưa có worker xử lý các wakeup này.

## Migration, seed và dữ liệu đang có

Input audit 06/11 xác nhận riêng helpdesk_dev chưa có bảng; đây là nghiệm thu cài mới. Không kết luận MySQL80/DB cũ rỗng: INV-02 còn giới hạn do chưa có connection cũ. Nếu sau này nhập DB cũ: backup + clone, mapping/FK/history và xử lý xung đột owner trước migration; không chạy migration cài mới lên schema khác.

Alembic p4_001 dùng snapshot schema_v1 cố định, không import model tương lai; p4_002 thêm policy row_version và binary collation key. Downgrade phá dữ liệu bị vô hiệu; restore từ backup đã audit khi cần. Một lỗi MySQL đầu tiên phát hiện CHECK không được tham chiếu auto-increment của singleton; đã đặt id không auto-increment và tiếp tục phần DDL còn thiếu trên schema thử nghiệm chưa seed. Bản migration cuối được kiểm clean install với checkfirst=False, từ chối che giấu bảng trùng. Seed chạy trong transaction, marker SEED_INITIALIZED ngăn ghi đè password/role/skill/availability/capacity đã thay đổi ở lần chạy sau; ID/email trùng không đúng sẽ dừng để audit.

Seed là synthetic foundation-v1: 6 category, 12 skill, 5 technician và năm role. Technician 1 dùng user_id=101 trong foundation, nên liên kết tài khoản requester2 (kiêm REQUESTER + TECHNICIAN); tech2–tech5 là các user khác. Ca mẫu chuyển các giờ local trong fixture thành lịch ngày làm việc lặp lại thứ Hai–thứ Sáu; đây là cấu hình demo, không phải dữ liệu nhân sự thật. Seed không đụng bảng ticket/history đã có. Trong DB chính khi bàn giao chưa tạo ticket/assignment/job nghiệp vụ; có event audit seed. Tests dùng schema riêng.

## Điều kiện bắt đầu P5

P4-05, P2-04 và P3-04 đã DONE, đủ phụ thuộc để nhận P5-01. Triển khai theo P5-01 claim/lease/retry/timer → P5-02 analysis/revision/correction guard → P5-03 snapshot/proposal ngoài transaction → P5-04 revalidation và batch atomic commit → P5-05 retry/review/notifications. Recompute ca/capacity/SLA tại commit kể cả dispatch_version không đổi; phải kiểm tổng batch, không chỉ từng cặp. Giữ pending job qua restart và dedupe sau commit trước ack. Không cho worker ghi đè manual correction hoặc áp dụng analysis revision cũ.

Giữ NLP-QUAL-01 (validation gate 4/40, synthetic single annotator) và ENGINE-QUAL-01 (weighted objective/projection có trường hợp kém greedy); G1/G2 chỉ là nghiệm thu chức năng. Test cuối vẫn khóa, chỉ kiểm SHA256, chưa parse/predict. P5 không tự giải quyết các hạn chế chất lượng hoặc mở quyền đọc test. G3 còn cần P5 và P6; G4 concurrency/recovery/lifecycle/permissions tổng thể cần P8.

