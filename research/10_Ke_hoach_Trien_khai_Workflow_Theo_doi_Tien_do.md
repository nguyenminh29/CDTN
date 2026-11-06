# Kế hoạch triển khai, workflow và theo dõi tiến độ IT Helpdesk

**Phiên bản:** PLAN-20261028-v1.  
**Ngày lập:** 28/10/2026 — Asia/Barnaul.  
**Cập nhật tiến độ:** 06/11/2026 — P4-01–05 DONE, BACKEND-P4-20261106-v1; giữ 18 DONE P0–P3/G0/G1/G2, tổng 23/51. Hồi quy 217 PASS gồm 19 P4 MySQL; HTTP API thật PASS. Dừng trước P5; chưa G3/G4/G5. Giữ NLP-QUAL-01/ENGINE-QUAL-01 và khóa test cuối.  
**Người thực hiện:** Nguyễn Quang Minh; một người triển khai, lần lượt đảm nhiệm BA, lập trình, kiểm thử và viết báo cáo.  
**Căn cứ:** Bộ Markdown nghiệp vụ và kỹ thuật đã được người thực hiện chốt trong cuộc trao đổi ngày 28/10/2026.  
**Mục đích:** Dùng làm sổ công việc chính từ lúc bắt đầu triển khai đến lúc nộp chuyên đề; không viết lại đặc tả và không mở rộng phạm vi.

**Bổ sung đã duyệt — GOV-ARCH-20261106-v1:** Người dùng chốt mục 7–9 báo cáo kiến trúc làm chuẩn chuyển đổi dần; D-01/D-02 ở mục 13 quy định kiến trúc và quyền sửa file. Thêm **ARCH-01: NOT_STARTED**, task bắt buộc theo dõi riêng với 51 task lõi; giữ **23/51 DONE**, không ghi nhận refactor hoặc P5 đã triển khai từ việc duyệt tài liệu.

## 1. Bảng điều hành — đọc và cập nhật trước mỗi buổi làm

| Nội dung | Hiện tại | Cách cập nhật |
| --- | --- | --- |
| Baseline thiết kế | Bộ 00–05 và 09; D-01 chốt tổ chức code/lộ trình theo báo cáo mục 7–9 | Research là nguồn chuẩn; khác baseline phải trình và đợi phê duyệt theo mục 13 trước khi sửa |
| Giai đoạn tiếp theo | P4-01–05 DONE; ARCH-01 và P5 chưa triển khai | Khi được giao, chuẩn bị lát cắt chuyển đổi liên quan trước khi phát triển P5 trong cấu trúc đích; G3 còn cần P5/P6 |
| Đầu việc nên bắt đầu | ARCH-01 đủ nền P4; P5-01 vẫn đủ phụ thuộc nghiệp vụ P4-05/P2-04/P3-04 | Chỉ triển khai trong phạm vi file được người dùng đồng ý; chưa khởi động worker hoặc tự phân công |
| Đầu việc đang làm | Không còn task P4 đang triển khai; đã lưu source/MySQL/API/evidence | 23/51 DONE; chưa G3/G4/G5 |
| Đầu việc lõi có bằng chứng DONE trong kế hoạch này | 23/51 — giữ 18 DONE P0–P3, thêm P4 đã nghiệm thu | Bằng chứng từng task ở mục P4 |
| Chuyển đổi kiến trúc đã chốt | ARCH-01 NOT_STARTED — 0/1 task chuyển đổi bắt buộc, theo dõi riêng | [Task và checkpoint](#arch-01); không cộng việc duyệt template vào DONE hoặc thay mẫu số 51 task lõi |
| Tiến độ ứng dụng thực tế | Schema p4_001–002, seed giữ dữ liệu; auth năm role, command transaction và API nguồn lực/policy/ticket thật; 217 test PASS, gồm 19 P4 MySQL; HTTP process thật PASS | [Hồ sơ P4](../helpdesk/docs/implementation/p4-backend.md), [verification](../helpdesk/evidence/2026-11-06/P4-01-05/verification.json); chưa worker/assignment commit/P5/UI ticket |
| Mốc gần nhất | G0/G1 giữ nguyên; G2 đạt — 06/11/2026 | G2 theo mục 4, không đóng G3/G4/G5 từ test engine độc lập |
| Blocker đang mở | PRE-01 gỡ phần DB/API P4; P5 chưa triển khai, đủ phụ thuộc | NLP-QUAL-01/ENGINE-QUAL-01 vẫn OPEN; INV-02 chỉ giới hạn audit DB cũ, không coi DB cũ rỗng |
| Repository ứng dụng chính | [helpdesk/](../helpdesk/) trong workspace hiện tại — thư mục triển khai mới, chưa khởi tạo Git | Tổ chức đích theo D-01/ARCH-01; hiện trạng chưa di chuyển. Mapping nguồn cũ trong [inventory](../helpdesk/docs/implementation/inventory.md) |
| Ngày bắt đầu thực tế / hạn nộp xác nhận | Chưa điền / chưa điền | Điền theo lịch học phần; không tự dùng ngày lập kế hoạch làm tuần 1 |
| Giờ làm thực tế mỗi tuần | Chưa điền | Dùng để dự báo công việc còn lại, không dùng làm bằng chứng hoàn thành |
| Ngày cập nhật gần nhất | 06/11/2026 — bổ sung GOV-ARCH-20261106-v1 sau bàn giao P4 | Giữ G0/G1/G2 và evidence 217 PASS lịch sử; ARCH-01 chưa làm; chưa nghiệm thu G3+ |

**Cách dùng nhanh:** Đọc AGENTS/START_HERE → chọn task được giao và kiểm phụ thuộc hiện tại → đọc đúng đặc tả → xác định phạm vi file được phép → thực hiện lát cắt nhỏ → kiểm tra → lưu bằng chứng/cập nhật tiến độ trong quyền ghi đã được đồng ý. Nếu chưa được giao task, đề xuất bước ở bảng điều hành và đợi giao việc; không tự làm lại P0-01 hoặc chọn lại kiến trúc.

## 2. Baseline và những quyết định giữ nguyên

### 2.1. Tài liệu dùng để triển khai

| Tài liệu | Dùng khi làm gì |
| --- | --- |
| [00 — Mục lục và đối chiếu BM02](00_Muc_luc_va_Doi_chieu_BM02.md) | Kiểm tra mục tiêu nghiên cứu, phạm vi và các nguyên tắc chung |
| [01 — Nghiệp vụ, Use Case, UI/UX](01_Nghiep_vu_Use_Case_UI_UX.md) | Actor, FR/BR, lifecycle, review blocker, reopen, màn hình và quyền |
| [02 — Kiến trúc, dữ liệu, API](02_Kien_truc_Du_lieu_API.md) | Schema, command, worker, transaction, lock, version và idempotency |
| [03 — NLP Service](03_NLP_Service.md) | Model, reference matching, skill/rule, gate và chia dữ liệu |
| [04 — Assignment Engine](04_Assignment_Engine_OR_Tools.md) | Eligibility, biến, hard constraints, objective, SLA risk và status solver |
| [05 — Kiểm thử, thực nghiệm, tiến độ](05_Kiem_thu_Thuc_nghiem_Tien_do.md) | Bốn baseline, ba tầng đánh giá, AT-01–29, rubric, timeline, bàn giao |
| [09 — Thiết kế kỹ thuật chi tiết PoC](09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) | Stack, triển khai một máy, contract, cấu hình và các bổ sung BA cụ thể |
| Bộ lab `08_OR_Tools_Hoc_tu_goc_va_Lab_nho/` | Học và kiểm tra từng khái niệm; không thay bằng chứng ứng dụng tích hợp |

File 07 và deadline hard constraint riêng của lab 10 tiếp tục là tài liệu tham khảo ngoài baseline triển khai chính theo phạm vi đã trao đổi trước. Việc chốt bộ thiết kế trong cuộc trao đổi này không tự đưa các đề xuất riêng đó vào mô hình chính. Nếu sau này muốn áp dụng, ghi quyết định thay đổi rõ ràng và đồng bộ nghiệp vụ, mô hình, baseline, test trước khi code.

Các nhãn “đề xuất” trong tài liệu ngày 17/10 được hiểu là lịch sử biên soạn; bộ thiết kế được dùng làm hướng triển khai sau xác nhận ngày 28/10. Điều đó không biến ngưỡng NLP, estimate, SLA mẫu hoặc cấu hình chạy thành số đo đã được validation. File 06 và DOCX gốc chưa có trong bản thư mục kiểm tra; ghi việc bổ sung/đối chiếu trong P0-01, không lấy thiếu nguồn đó làm lý do dừng PoC theo bộ Markdown đã chốt.

### 2.2. Giới hạn phải giữ khi thực hiện

- Một bộ phận IT, năm role, một technician phụ trách chính cho mỗi ticket được giao.
- React/TypeScript + Ant Design; FastAPI; MySQL + SQLAlchemy/Alembic; NLP pretrained local; OR-Tools CP-SAT. Chi tiết phiên bản và cách pin theo file 09; chưa chọn lại stack.
- Một ứng dụng, một API process và một worker cùng codebase; job bền vững trong MySQL. Không thêm message broker hoặc hệ phân tán.
- NLP hiểu mô tả; policy quyết định priority/estimate/SLA; solver chọn người theo batch. Ticket thường đủ điều kiện được tự giao, không chờ Supervisor duyệt.
- Skill, availability, phút, active slots và một owner là điều kiện bắt buộc. Override không vượt hard constraints; assignment cũ không bị tự động đổi.
- SLA risk là ước lượng; không hứa lập lịch start/end hoặc bảo đảm SLA. Không đổi objective sang strict priority hoặc thêm deadline constraint mới.
- Không yêu cầu Clean Architecture, DDD, CQRS hoặc framework quản lý dự án riêng. Giữ code vừa đủ để thực hiện và kiểm tra đúng nghiệp vụ.
- KB là phần bổ trợ sau lõi; Vendor tùy chọn. Không thêm LLM/RAG/chatbot, fine-tune, vector DB, đa kênh, ITSM đầy đủ hoặc tối ưu nhiều ca.

### 2.3. Quy chuẩn đọc tài liệu và tổ chức code được chốt ngày 06/11/2026

Đọc [AGENTS workspace](../../../AGENTS.md), AGENTS của dự án và AGENTS con nếu có trước mỗi phiên. Thứ tự tiếp theo: START_HERE → README/00 → bảng điều hành/task/dependency/decision trong file 10 → đặc tả liên quan trong 01–05/09 → toàn bộ mục 7–9 [báo cáo kiến trúc](../outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md) → hồ sơ/source/test/evidence thực tế. Checklist chi tiết và quyền ghi ở AGENTS; thiếu tài liệu bắt buộc phải báo, không đoán.

**Nguồn chuẩn:** research đã duyệt là căn cứ thiết kế; code/evidence xác minh hiện trạng, không tự thay chuẩn. D-01 tiếp nhận mục 7–9 báo cáo làm phụ lục quy chuẩn tổ chức code và chuyển đổi. D-01 chỉ cập nhật phần đường dẫn/tổ chức ở file 09 mục 4; các quy tắc nghiệp vụ, contract, stack, transaction, solver, dữ liệu và nghiệm thu 00–05/09 giữ nguyên. Không sửa các file đặc tả đó trong buổi bổ sung này; nếu sau này cần đồng bộ nội dung, trình phạm vi file và đợi duyệt. File 07 và biến thể lab 08 vẫn ngoài baseline.

**Quyết định tổ chức:** modular monolith, một backend package và MySQL dùng chung; API/worker entrypoint riêng; module identity/tickets/resources/policies/analysis/dispatch/reviews/notifications; hạ tầng ở platform, contract chung ở shared, HTTP adapter ở api. Frontend theo app/pages/features/shared; test theo unit/contracts/integration/worker/E2E, scripts theo dev/data/validation/release. Tạo dần khi có chức năng, không dựng folder rỗng hoặc thêm framework/hạ tầng chỉ để đủ cấu trúc.

**Phụ thuộc:** main/bootstrap chỉ wiring; router → service/queries → repository → DB; repository không tự commit hoặc import FastAPI. Module qua public service/contract, không vòng phụ thuộc; shared không import feature; engine không DB/API/worker; worker điều phối qua service. Validator/oracle vẫn độc lập. Mapping cụ thể, APP_ROOT/junction/hash guard và lộ trình áp dụng theo báo cáo mục 7–9 và ARCH-01 dưới đây.

## 3. Hướng làm và thứ tự ưu tiên

### 3.1. Thứ tự triển khai mặc định

```text
P0: Kiểm kê, môi trường, contract và policy
 ↓
P1: Rubric, dữ liệu tách nhóm và snapshot kiểm thử
 ↓
P2: NLP chạy thật  +  P3: Engine/baseline chạy độc lập
 ↓
P4: MySQL, quyền, command và API nền
 ↓
P5: Worker → NLP → policy/gate → batch → commit thật
 ↓
P6: Lifecycle và ba workspace dùng API thật
 ↓
P7: Review, Critical, reassign, reopen, SLA và quản trị tối thiểu
 ↓
P8: Concurrency, restart, quyền và nghiệm thu lõi
 ↓
P9: Khóa cấu hình, chạy thực nghiệm và phân tích kết quả
 ↓
P10: Báo cáo, cài mới, bàn giao và diễn tập
```

P2 và P3 có thể đổi thứ tự hoặc làm xen kẽ; ưu tiên thử sớm cả hai phần khó. Một số việc P4 có thể chuẩn bị khi contract đã ổn định, nhưng chưa làm UI rộng trước khi model và solver chạy thật. Thứ tự phụ thuộc cụ thể ở mục 5 được dùng khi chọn đầu việc; sơ đồ trên là hướng đi tổng quát.

**Bổ sung 06/11/2026:** ARCH-01 là chuyển đổi cấu trúc xuyên chặng, không thay chuỗi nghiệp vụ trên. Chuẩn bị baseline và lát cắt tổ chức code hiện có trước khi mở rộng module tương ứng; P5/P6/P7 mới theo cấu trúc đích. Không buộc hoàn tất nghiệp vụ P5/P6 để đóng phần di chuyển code hiện có của ARCH-01; không tạo phụ thuộc vòng và không gộp refactor toàn repo với triển khai worker trong một diff.

**Làm rõ chuyển chặng ngày 05/11/2026:** Có thể thử P2-01 sớm sau P0-02; P2-02 vẫn cần P0-04 và P1-03, P2-03 cần thêm P0-05. Đổi tên hoặc mở chat P2/P3 không thay trạng thái task hay làm các đầu vào tự tồn tại. Trước khi code một chặng, báo ngay phần đủ điều kiện và các phụ thuộc còn thiếu; không đợi cuối buổi mới nêu giới hạn. Chốt đặc tả là thống nhất hướng làm, còn DTO/contract, cấu hình policy và dataset split là đầu ra cần hiện thực theo task. Hướng dẫn này không đổi thứ tự phụ thuộc, scope, trạng thái DONE hoặc tiêu chí G0/G1.

Không chờ hoàn tất mọi màn hình mới tích hợp. Lát cắt đầu tiên cần chứng minh là tạo ticket thật → NLP thật → đủ điều kiện → CP-SAT thật → assignment lưu MySQL. Sau đó mới nối đầy đủ lifecycle, UI và ngoại lệ. Seed chỉ tạo dữ liệu đầu vào; không hardcode category, người nhận hoặc output solver cho kịch bản demo.

### 3.2. Mỗi đầu việc đi theo một vòng làm nhỏ

1. Đọc đúng mục nghiệp vụ/kỹ thuật; ghi rõ input, output, quyền và trạng thái hợp lệ.
2. Chọn một trường hợp nhỏ có kết quả mong đợi; thêm một ngoại lệ quan trọng nếu thao tác giữ tải hoặc thay owner.
3. Hiện thực phần tối thiểu chạy được; dùng cùng service cho các thao tác phải giữ chung invariant.
4. Kiểm tra hành vi thực tế. Với locking/unique/capacity phải dùng MySQL; với NLP/solver phải có lần chạy thư viện thật.
5. Lưu log, input/output, truy vấn DB hoặc ảnh màn hình phù hợp. Không cần ảnh cho mọi unit test.
6. Cập nhật dòng task, nhật ký bằng chứng, tài liệu bị ảnh hưởng và bước tiếp theo trước khi kết thúc buổi.

## 4. Các mốc và điều kiện được đi tiếp

| Mốc | Sau công việc | Điều kiện đạt | Không được thay bằng |
| --- | --- | --- | --- |
| G0 — Sẵn sàng triển khai | P0-01–05 và P1-01–04 | Đã kiểm kê, chạy môi trường cơ bản, thống nhất DTO/policy, có dev/reference và nhóm test tách biệt | Chỉ cài IDE hoặc chỉ có sơ đồ |
| G1 — NLP có thể tích hợp | P2-01–04 | Encode tiếng Việt thật; ranking/margin/skill/gate có version; xem được lỗi và route review. Đạt 05/11/2026, NLP-P2-20261105-v1; validation coverage chỉ 4/40, chưa nghiệm thu chất lượng vận hành | JSON hardcode hoặc tỷ lệ accuracy ước đoán |
| G2 — Engine có thể tích hợp | P3-01–05 | CP-SAT xử lý batch cạnh tranh nguồn lực; validator pass; đủ bốn baseline cùng contract. Đạt 06/11/2026, ENGINE-P3-20261106-v1; [evidence](../helpdesk/evidence/2026-11-06/P3-01-05/verification.json); chưa transaction/DB hoặc P9 | Chỉ giao được một ticket hoặc lab đơn lẻ |
| G3 — Luồng thường chạy qua UI | P4-01–05, P5-01–05, P6-01–04 | Requester tạo → auto commit → technician accept/start/resolve → requester close; không duyệt thường | Giao việc bằng tay trong DB hoặc UI mock |
| G4 — Mốc chức năng lõi | P7-01–06, P8-01–04 và G3 | Ngoại lệ, SLA tối thiểu, quyền, một owner/capacity, restart; các gate bắt buộc của file 05; rubric có bằng chứng ≥70% | Cộng số màn hình hoặc tự đánh dấu đủ điểm |
| G5 — Có kết quả nghiên cứu | P9-01–05 | NLP độc lập + engine gold + pipeline; bốn baseline; cấu hình khóa; số đo và mẫu số đúng | Chỉ số từ gate/risk proxy hoặc demo đẹp |
| G6 — Sẵn sàng nộp | P10-01–04 và G5 | Báo cáo khớp code; cài mới/restore; source/data/model instructions; slide và demo đã diễn tập | Chỉ có source chạy trên máy phát triển |

G4 là mốc chức năng, chưa phải hoàn thành chuyên đề. Theo bảng file 05, các nhóm lõi đầy đủ cộng thành 75/100, đáp ứng yêu cầu ít nhất 70%; không đổi rubric để chỉ cộng vừa 70. G5 và G6 vẫn phải hoàn thành sau đó.

## 5. Danh sách công việc chi tiết — nguồn trạng thái duy nhất

Các trạng thái dùng thống nhất: `NOT_STARTED` — chưa làm; `IN_PROGRESS` — đang làm; `BLOCKED` — có trở ngại cụ thể; `DONE` — đạt điều kiện và có bằng chứng. “Chờ phụ thuộc” vẫn là NOT_STARTED, không tự gọi là BLOCKED. Chỉ sửa trạng thái tại các bảng dưới đây; nhật ký ở mục 11 lưu bằng chứng, không tạo một bảng trạng thái thứ hai.

Các đường dẫn output dưới đây là **vị trí đích trong repository ứng dụng sau P0-01**, không khẳng định đã tồn tại trong thư mục nghiên cứu này. Nếu repository có tên khác, ghi mapping một lần và dùng thống nhất. Phụ thuộc là yêu cầu tối thiểu; trước khi đóng mốc còn phải kiểm tra đầy đủ mục 4.

### P0. Kiểm kê, môi trường và contract

**Mục đích:** Biết đang có gì, dùng nguồn nào và các module sẽ trao đổi dữ liệu gì.  
**Đọc:** File 00; file 01 mục 2A, 3–5; file 02 mục 7, 11, 13; file 09 mục 1–5.  
**Khối lượng dự trù:** 6–10 giờ, chưa gồm buffer chung.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P0-01 | — | Kiểm kê repository ứng dụng, source cũ, DB/schema, máy demo và nguồn dữ liệu | `docs/implementation/inventory.md`: đường dẫn, phần giữ/sửa, schema có/không, bằng chứng hiện có. Không có code/DB thì ghi rõ tạo mới; không coi thiếu DB cũ là blocker. Đã lập [inventory INV-20261104-v1](../helpdesk/docs/implementation/inventory.md) và [evidence](../helpdesk/evidence/2026-11-04/P0-01/verification.json); schema Helpdesk chưa truy xuất, dùng đường cài mới riêng | DONE |
| P0-02 | P0-01 | Chuẩn bị môi trường theo stack đã chốt | Python/Node/MySQL được ghi phiên bản; thử import thư viện chính và kết nối DB; lưu `environment.txt`. Khóa dependency sau khi xác nhận tương thích, không nâng hàng loạt theo nhãn latest | DONE — ENV-20261105-v1; [môi trường](../helpdesk/docs/implementation/environment.md), [environment.txt](../helpdesk/environment.txt), [smoke](../helpdesk/evidence/2026-11-05/P0-02/smoke-results.json) |
| P0-03 | P0-02 | Tạo hoặc điều chỉnh khung backend/frontend và cấu hình local | API health, UI trống gọi được API, `.env.example` không secret, hướng dẫn chạy cơ bản; chưa cần dashboard | DONE — SCAFFOLD-20261105-v1; [runbook](../helpdesk/docs/runbook.md), [HTTP/DB](../helpdesk/evidence/2026-11-05/P0-03/integration-results.json), [browser](../helpdesk/evidence/2026-11-05/P0-03/browser-check.md), [verification](../helpdesk/evidence/2026-11-05/P0-03/verification.json) |
| P0-04 | P0-01 | Chuẩn hóa contract và danh sách enum | `docs/implementation/contracts.md` + schema/DTO: Analysis, EffectiveData, Snapshot, Proposal, command, input/row/dispatch version, reason/blocker, RESUME_REOPEN; đối chiếu file 01/02/09 không mâu thuẫn | DONE — contract-v1; [hồ sơ](../helpdesk/docs/implementation/contracts.md), [DTO](../helpdesk/backend/app/schemas/contracts.py), [schema bundle](../helpdesk/configs/contracts-v1.schema.json); 28 test DTO/config PASS |
| P0-05 | P0-04 | Tạo policy/taxonomy và seed đầu vào có version | `configs/`: category/skill, min level, impact × urgency, estimate, SLA, horizon, weights; ghi nguồn giả lập và điều kiện validate. Có dữ liệu technician cho kịch bản kỹ năng hiếm | DONE — taxonomy-v1/policy-v1/resources-v1; [hồ sơ](../helpdesk/docs/implementation/policy-seed.md), [policy](../helpdesk/configs/policy-v1.json), [resources](../helpdesk/configs/resources-v1.json); cấu hình khởi đầu chưa validation, chưa seed DB |

**Kết quả kiểm kê 04/11/2026:** Chưa tìm thấy repo Helpdesk cũ trong các vị trí đã quét; dùng `<workspace>/helpdesk/` làm thư mục triển khai mới. Từ đây, các output `backend/`, `frontend/`, `configs/`, `datasets/`, `experiments/`, `tests/`, `docs/`, `evidence/` đều tương đối từ `helpdesk/`; tài liệu thiết kế và kế hoạch tiếp tục ở `research/`. Có dịch vụ MySQL80 đang chạy và binary 8.0.43, chưa có connection/schema Helpdesk để audit SQL; không kết luận DB cũ không tồn tại. DONE của P0-01 là hoàn tất kiểm kê cùng giới hạn đã ghi, không phải nghiệm thu môi trường hoặc schema. Không có mốc G0–G6 nào được đóng trong buổi này.

**Kết quả môi trường 05/11/2026:** P0-02 DONE với Python 3.12.14 trong venv riêng, Node 24.22.2/npm 11.19.1 portable và **server đã đăng nhập MySQL 8.4.13** trên `127.0.0.1:3307`, schema mới `helpdesk_dev`. Import thư viện, API/auth fixture, encode tiếng Việt bằng MiniLM PyTorch CPU offline, CP-SAT và TypeScript/Vite/React/Ant Design build PASS; dependency được khóa sau smoke. DB smoke dùng bảng tạm InnoDB, roundtrip Unicode/rollback PASS; dừng êm/mở lại/reconnect PASS; DB mới vẫn chưa có bảng nghiệp vụ. Không thay MySQL80/Node cũ, không suy DB cũ rỗng. Chưa có API/UI/worker ứng dụng hoặc migration; P0-03/P2-01/P3/P4-01 và G0 chưa được nghiệm thu. Xem [hồ sơ môi trường](../helpdesk/docs/implementation/environment.md) và nhật ký 11.2.

**Kết quả khung ứng dụng 05/11/2026:** P0-03 DONE, SCAFFOLD-20261105-v1. Đã có `backend/app/main.py` với `/health/live` và `/health/ready`; readiness chỉ xác nhận API/DB (`scope=api_database`), worker/model/policy ghi `not_implemented`. React/TypeScript + Ant Design có trang trống, loading/error/thử lại; `fetch` gọi health thật qua Vite proxy. Có `.env.example` không secret, dùng lại credential app riêng của P0-02 và [hướng dẫn chạy](../helpdesk/docs/runbook.md). 7 test health/CORS/error PASS; HTTP trực tiếp/proxy, MySQL read-only, UI browser mất/phục hồi kết nối và build PASS. DB mới đúng 8.4.13:3307/`helpdesk_dev`, bảng trước/sau `[]`; không sửa schema/DB cũ. Giữ nguyên lock/dependency; chưa triển khai contract/policy/nghiệp vụ/worker, chưa đóng G0. Bước tiếp theo P0-04.

**Điểm dừng:** Không thiết kế lại bộ skill, ma trận SLA hoặc kiến trúc chỉ để làm schema “đẹp”. Có mâu thuẫn ảnh hưởng hành vi thì ghi quyết định trong mục 13, xử lý riêng điểm đó.

### P1. Dữ liệu và bộ trường hợp kiểm chứng

**Mục đích:** Tạo nền cho cả phát triển và thực nghiệm, tránh dùng test để sửa model/rule.  
**Đọc:** File 03 mục 8.2–8.8; file 05 mục 16.1–16.3.  
**Khối lượng dự trù:** 10–14 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P1-01 | P0-05 | Viết rubric gán nhãn và mẫu dữ liệu | Có incident_group_id, category, mandatory skill/min_level, impact/urgency, review/Critical, source/annotator. Trường hợp mơ hồ được gắn review, không ép nhãn chắc chắn | DONE — rubric-v1; [rubric](../helpdesk/docs/implementation/annotation-rubric.md), [schema dữ liệu](../helpdesk/backend/app/schemas/dataset.py); nhãn prototype do assistant tự xây, chưa có reviewer độc lập |
| P1-02 | P1-01 | Chuẩn bị dataset mục tiêu khoảng 200 ticket và tập tham chiếu từ dev | Có đủ nhóm chuyên môn, OTHER, câu dễ nhầm/thiếu/multi-issue/Critical; lưu manifest và phân bố thực. Quy mô khác mục tiêu phải được giải thích, không bịa đủ số mẫu | DONE — foundation-v1: 200 mẫu mới/100 nhóm; [manifest/phân bố](../helpdesk/datasets/foundation-v1/manifest.json), [hồ sơ](../helpdesk/datasets/foundation-v1/README.md), [50 reference](../helpdesk/configs/references-v1.json) — 10/category, dev-only; chưa embedding |
| P1-03 | P1-02 | Chia dev/reference, validation và test theo nhóm sự cố | Mục tiêu tham khảo 100/40/60; group không giao nhau, kiểm tra leakage và hash. Khóa nhãn test; reference/rule chỉ dùng dev, ngưỡng dùng validation | DONE — 100/40/60 mẫu, 50/20/30 nhóm, group/family/văn bản chuẩn hóa không giao nhau; [label lock](../helpdesk/datasets/foundation-v1/test/label-lock.json), [audit](../helpdesk/evidence/2026-11-05/P0-P1-foundation/artifact-check.json); không chạy NLP hoặc mở nhãn test để tuning |
| P1-04 | P1-01, P0-04 | Viết snapshot/scenario có expected outcome | Khoảng 20–25 trường hợp phát triển phủ S-01–12 của file 05: kỹ năng hiếm, thiếu phút/slots, ngoài ca, overload, stale, reopen. Tách snapshot engine khỏi tập ticket NLP và khỏi bộ test cuối | DONE — scenarios-v1: [24 scenario/expected](../helpdesk/datasets/scenarios-v1/scenarios.json), [giới hạn kiểm chứng](../helpdesk/datasets/scenarios-v1/README.md); schema và số học fixture dispatch PASS, chưa nghiệm thu solver/command/DB |

**Kết quả nền 05/11/2026 — FOUNDATION-20261105-v1:** Đối chiếu source/lock với evidence P0-02/P0-03/P2-01 vẫn khớp; giữ nguyên P0-01–03/P2-01 DONE, không làm lại môi trường/encoder. Thực hiện lần lượt contract → config/seed → rubric → dữ liệu/split/reference → scenario. Có [28 test PASS](../helpdesk/evidence/2026-11-05/P0-P1-foundation/pytest.log), [audit đầu ra](../helpdesk/evidence/2026-11-05/P0-P1-foundation/artifact-check.json) và [verification/hash](../helpdesk/evidence/2026-11-05/P0-P1-foundation/verification.json). G0 đủ điều kiện theo mục 4, chưa đóng G1. Nội dung test được tạo/kiểm cấu trúc trong P1 rồi khóa; nhãn không phải blind human test/ground truth doanh nghiệp. Kiểm lexical không thay rà semantic toàn diện. Chưa có predictions, chọn ngưỡng, reference embeddings, production rule/gate hoặc engine; chưa triển khai P2-02 trở đi. Ngưỡng NLP được chọn sau trên validation; các policy/estimate/risk vẫn là giá trị thử có version.

**Điểm dừng:** Không đưa solution, paraphrase cùng sự cố ở test hoặc output thử khả thi chưa chốt vào reference. Kịch bản kỳ vọng không phải số đo hiệu quả của ứng dụng.

### P2. Prototype NLP độc lập

**Mục đích:** Chứng minh model chạy thật và trả dữ liệu đủ dùng trước khi tích hợp vào worker.  
**Đọc:** File 03; file 09 mục 5, 7.  
**Khối lượng dự trù:** 10–16 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P2-01 | P0-02 | Tải, pin revision và nạp MiniLM theo file 03 | Model id/revision/license/cache thực; encode được tiếng Việt trên máy demo; ghi cold load/warm inference. Không suy từ model card rằng chất lượng đã đạt | DONE — NLP-P2-01-20261105-v1; [hồ sơ/model lock](../helpdesk/docs/implementation/nlp-model.md), [benchmark/DB](../helpdesk/evidence/2026-11-05/P2-01-final/model-check.json), [pytest](../helpdesk/evidence/2026-11-05/P2-01-final/pytest-verified.log), [verification](../helpdesk/evidence/2026-11-05/P2-01-final/verification.json) |
| P2-02 | P2-01, P1-03, P0-04 | Preprocess, token check, reference embeddings và category ranking | Hàm analyze chạy độc lập; giữ tiếng Việt/phủ định; max cosine theo category, margin top hai category; vượt token tạo TEXT_TOO_LONG; output có version | DONE — NLP-P2-20261105-v1; [service](../helpdesk/backend/app/nlp/service.py), [hồ sơ](../helpdesk/docs/implementation/nlp-service.md), [cache 50×384](../helpdesk/evidence/2026-11-05/P2-02-04/reference-embeddings.npz); không sửa encoder/reference nền |
| P2-03 | P2-02, P0-05 | Skill/urgency rules, policy và information gate | Skill chỉ từ catalog có evidence; priority/estimate/SLA do policy; đủ cờ review; Critical không vào auto thường; OTHER không tự nhận bộ skill tùy ý | DONE — nlp-rule-v1/policy-v1; [rule](../helpdesk/configs/nlp-rules-v1.json), [policy/gate](../helpdesk/backend/app/nlp/policy.py), [66 test PASS](../helpdesk/evidence/2026-11-05/P2-02-04/pytest-final.log); chưa command/auth/worker |
| P2-04 | P2-03 | Chạy dev/validation, phân tích lỗi và chọn cấu hình ứng viên | Lưu predictions, coverage/selective error, lỗi skill/Critical, threshold grid và lý do chọn. Chưa mở test cuối; cấu hình ứng viên có thể cập nhật trên dev/validation trước P9-01 | DONE — [candidate 0,75/0,12](../helpdesk/configs/nlp-candidate-v1.json), [grid 12 cấu hình](../helpdesk/evidence/2026-11-05/P2-02-04/validation-v1/threshold-grid.csv), [validation](../helpdesk/evidence/2026-11-05/P2-02-04/validation-v1/summary.json), [verification](../helpdesk/evidence/2026-11-05/P2-02-04/verification.json); coverage 4/40, selective error 0/4, chất lượng còn hạn chế; test khóa |

**Kết quả bắt đầu P2 ngày 05/11/2026:** P2-01 DONE, tái dùng cache MiniLM đã tải thật tại P0-02 với revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, hash lại 11 file và lưu lock trong source, model-card/Apache-2.0 notice. Encoder nạp CPU offline rõ ràng, không nạp từ API, không âm thầm truncate. Năm câu tiếng Việt cho vector thật `(5,384)`, finite/norm ≈ 1; biên 128 token chạy, 129 bị từ chối. Fresh-process verify/import/load lần lượt 1,074/8,926/1,142 s (tổng 11,142 s); warm median single/batch 5 = 21,1/39,3 ms, mỗi chế độ 10 lần. Đây không phải cold disk benchmark hoặc số đo chất lượng. MySQL thật READ ONLY/ROLLBACK trước/sau không đổi: 8.4.13:3307, `helpdesk_dev`, bảng `[]`, constraint/index = 0. P2-02–04 chưa đủ phụ thuộc P0-04/P0-05/P1-03; chưa mở test cuối, chọn threshold hoặc đóng G0/G1. Xem [hồ sơ đầy đủ](../helpdesk/docs/implementation/nlp-model.md) và nhật ký 11.2.

**Kết quả tiếp tục P2 ngày 05/11/2026 — NLP-P2-20261105-v1:** Kiểm lại source/evidence mới: P0–P1/G0 đủ đầu vào; không dùng kết luận thiếu phụ thuộc lịch sử. Dùng nguyên encoder/model cache/contract/policy/reference/dataset nền; thêm analyze/ranking/cache và rule/policy/gate có version. Dev-v1 có một Critical false positive do “nghi” trong “nghiệp”; sửa trên dev, thêm regression, giữ run/snapshot cũ. Dev-v2 và validation-v1 dùng cùng frozen source/rule/reference. Grid 12 cấu hình, protocol chọn trước validation; candidate 0,75/0,12 đạt dev 80/100 và validation **4/40 (10%)** qua gate, unsafe 0/4, Critical 2/2 đều review, 10/10 gold review không auto. Raw top specialist 23/34 và routed category 6/36 trên validation; coverage thấp, không kết luận chất lượng vận hành. 66 test PASS/22,59 s; [artifact checks](../helpdesk/evidence/2026-11-05/P2-02-04/artifact-check.json) kiểm độc lập đủ 24 aggregate dev/validation, contract/catalog/evidence/policy và hash. Test chỉ đọc bytes để kiểm hash, không parse/predict/tune. MySQL READ ONLY/ROLLBACK vẫn bảng/FK/index `[]`, không migration/seed. P2-02–04 DONE và G1 đạt đúng điều kiện chức năng; NLP-QUAL-01 còn mở. Chưa P3 trở đi hoặc P9. [Hồ sơ/bằng chứng](../helpdesk/docs/implementation/nlp-service.md).

**Điểm dừng:** Dành giới hạn 1–2 ngày làm việc cho lựa chọn model như file 03. Nếu model chạy nhưng sai, sửa taxonomy/reference/rule trên dev và tăng review; chỉ thử tối đa một ứng viên thay thế có lý do. Không mở fine-tune/RAG. Nếu không có mẫu qua gate, ghi N/A cho selective error và báo giới hạn coverage.

### P3. Prototype Assignment Engine và baseline

**Mục đích:** Chứng minh bài toán phân bổ nguồn lực theo batch có ý nghĩa, không chỉ gọi được thư viện.  
**Đọc:** File 04; file 05 mục 15, 16.3, 16.5; file 09 mục 6, 8.  
**Khối lượng dự trù:** 14–20 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P3-01 | P1-04, P0-05 | Snapshot validation, eligibility và validator kết quả | Filter đúng role/skill/ca/availability/phút/slots; hàm validator tính lại tổng batch độc lập, giữ assignment cũ; exclusion reasons rõ | DONE — snapshot/filter và validator độc lập; [source](../helpdesk/backend/app/assignment/validator.py), [14 test bước 1](../helpdesk/evidence/2026-11-06/P3-01-05/pytest-p3-01.log); P0-05/P1-04 hash hợp lệ |
| P3-02 | P3-01 | CP-SAT với x_ij, u_i và hard constraints | Kịch bản T1→B, T2→A theo file 04 chạy thật; ticket không ứng viên vẫn để ticket khác được giao; all-unassigned là phương án hợp lệ | DONE — CP-SAT x/u, tổng phút/slots, old owner ngoài biến; rare skill T1→B/T2→A thật, no-candidate/all-unassigned/overload PASS; [gold/oracle](../helpdesk/evidence/2026-11-06/P3-01-05/dev-final/oracle-checks.json) |
| P3-03 | P3-02 | Skill cost, max normalized load, priority weight và M có bound | U/V/objective/bound được lưu; cost số nguyên, kiểm tra overflow; bài tải (60,0) phân biệt được lựa chọn; FEASIBLE không bị gọi là OPTIMAL | DONE — mandatory skill cost, normalized max load, weighted U/V, M=Vmax+1 và overflow guard; [source](../helpdesk/backend/app/assignment/cpsat.py); bài tải (60,0), priority không strict và 40 random small batch/oracle PASS |
| P3-04 | P3-03 | SLA risk, queue projection và xử lý solver status | Gate/projection ngoài hard constraints như file 04/09; không dùng all trên tập rỗng để tạo risk blocker; UNKNOWN/INFEASIBLE/MODEL_INVALID không bị đọc nghiệm | DONE — pair gate không all(empty), conservative queue projection/rebuild≤2, UNKNOWN/INFEASIBLE/MODEL_INVALID không đọc nghiệm; FEASIBLE thật không gọi OPTIMAL; [132 test P3 cuối](../helpdesk/evidence/2026-11-06/P3-01-05/pytest-p3-final-source.log). ENGINE-QUAL-01 giữ giới hạn hậu kiểm |
| P3-05 | P3-04 | Random, Round-robin, Least workload và Skill first | Bốn baseline cùng snapshot/gate/validator, thứ tự/tie/seed đúng file 05; script lưu outcomes. Có thử độ nhạy estimate trên dev; chưa kết luận từ test cuối | DONE — đủ 4 baseline chung contract/gate/validator, order/tie/seed/cursor; Random 10 seed, 224 gold runs, 60 estimate sensitivity và 28 counterexample runs; [outcomes](../helpdesk/evidence/2026-11-06/P3-01-05/dev-final/summary.json), [hồ sơ/G2](../helpdesk/docs/implementation/assignment-engine.md); không P9/test cuối |

**Tái kiểm 05/11/2026:** Chưa thấy source/evidence ứng dụng P3 trong workspace, các vị trí source của inventory hoặc worktree mặc định. Chỉ thấy lab/sandbox 17/10 và smoke môi trường P0-02; không đủ để đóng P3/G2. Chi tiết và giới hạn tìm kiếm ở [tiền kiểm P4–P5](../helpdesk/docs/implementation/p4-p5-preflight.md). Trạng thái P3 giữ NOT_STARTED theo bản local đã kiểm tra; không suy bản khác không tồn tại.

**Nghiệm thu P3 ngày 06/11/2026:** Tái kiểm đủ P0-05/P1-04 và giữ hash/source DONE P0–P2. P3-01→05 hoàn tất theo 04/05/09; G2 đạt engine độc lập. 16/24 scenario P1 thuộc dispatch/review có 224 lượt, 0 hard violations, 17 oracle checks; tám case command/commit/reopen chưa nghiệm thu. Full regression 196 PASS; source P3 cuối 132 PASS (gồm 40 batch random/oracle). CP coverage/weighted coverage hơn 4 và bằng 60 trong 64 so sánh gold; hai phản ví dụ dev ghi rõ CP giao ít hơn và projection/rebuild có thể kém RR/Least. Không sửa NLP, mở test cuối, dùng pilot làm evidence hoặc triển khai P4+. [Hồ sơ](../helpdesk/docs/implementation/assignment-engine.md), [verification](../helpdesk/evidence/2026-11-06/P3-01-05/verification.json).


**Điểm dừng:** Không đổi trọng số nhỏ thành lời hứa strict priority. Không thêm deadline hard constraint từ lab 10. Nếu solver không hơn một baseline ở một scenario, kiểm tra mục tiêu và giải thích; không sửa dữ liệu chỉ để OR-Tools thắng.

### P4. Database, quyền và command nền

**Mục đích:** Có dữ liệu và giao dịch đáng tin cậy trước khi lưu assignment tự động.  
**Đọc:** File 02 mục 10–11, 13; file 09 mục 5–6, 9–10, 12–13.  
**Khối lượng dự trù:** 16–24 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P4-01 | P0-03, P0-04, P0-05 | Model DB, migration và seed có kiểm tra | MySQL schema/ERD khớp migration; unique active assignment, FK và dedupe. Nếu có DB cũ, backup/migrate bản sao và giữ history; nếu không, nghiệm thu cài mới | DONE — MySQL 8.4.13: migration p4_001–002, 21 bảng; seed không ghi đè; FK/active guard/history/dedupe/rollback PASS; cài mới, chưa audit DB cũ; [MySQL tests](../helpdesk/evidence/2026-11-06/P4-01-05/p401-final.xml) |
| P4-02 | P4-01 | Auth, role và kiểm tra tài nguyên | Năm role demo, hash mật khẩu/JWT, permissions backend; requester không đọc ticket người khác, Admin không tự có quyền Supervisor | DONE — Hash Argon2/JWT exp/issuer/audience; năm role và hợp quyền hiện hành; Own/Assigned/Dept, Admin và Manager không có quyền ticket mặc định; deactivate/thu hồi role PASS; [MySQL tests](../helpdesk/evidence/2026-11-06/P4-01-05/p402.xml) |
| P4-03 | P4-02 | Nền command: idempotency, expected_version, event và dispatch lock | Key lặp trả cùng kết quả, payload khác 409; lock order thống nhất; mutation/event/notification/response chốt cùng transaction; chưa chạy inference trong transaction | DONE — Command chốt mutation/event/notification/response cùng transaction; replay/key reuse/stale/rollback/concurrency/state lock PASS; authorization trước cache; không inference trong transaction; [MySQL tests](../helpdesk/evidence/2026-11-06/P4-01-05/p403-p404-final.xml) |
| P4-04 | P4-03 | API cấu hình nguồn lực, skill, policy và workload | Có xác nhận skill, availability/capacity, policy immutable; tính tải từ assignment + trạng thái + remaining; overload hiện hữu có cảnh báo và không nhận thêm | DONE — API skill xác nhận server-side, availability/capacity/version; workload từ assignment/status/remaining và ca/horizon; overload không nhận thêm, giữ owner; policy tạo version mới/activate immutable PASS; [MySQL tests](../helpdesk/evidence/2026-11-06/P4-01-05/p403-p404-final.xml) |
| P4-05 | P4-04 | API tạo/xem/bổ sung/comment ticket và ghi job phân tích | Tạo ticket/job/CREATED cùng transaction; 201 sau commit, requester từ token; phân biệt sửa input với correction; INTERNAL content lọc tại backend | DONE — Tạo/xem/bổ sung/comment/event API thật; ticket/job/CREATED/notification/response cùng transaction; revision/history/deadline/owner và lọc INTERNAL PASS; full regression 217 PASS, trong đó 19 P4 MySQL; chưa worker P5; [MySQL tests](../helpdesk/evidence/2026-11-06/P4-01-05/regression-final.xml) |

**Điểm dừng:** Không tạo nhiều nguồn chuẩn cho owner hoặc workload. Không patch status/owner tùy ý qua endpoint chung. Không dùng SQLite test để đóng task locking của MySQL.

**Tiền kiểm P4–P5 ngày 05/11/2026:** Đọc START_HERE/10 và đặc tả 01/02/09; tái kiểm source tại các vị trí đã ghi trong inventory và truy vấn metadata MySQL thật bằng transaction READ ONLY/rollback. Xác nhận bản hiện có là P0-03, không phải P3. Chưa chạy migration/seed hoặc worker, chưa đổi DB/source ứng dụng. Bước đủ phụ thuộc là P0-04 → P0-05 rồi P4-01; P5-02–04 còn cần P2-04/P3-04. Xem [báo cáo tiền kiểm](../helpdesk/docs/implementation/p4-p5-preflight.md); đây là kết quả kiểm tra đầu vào, không phải DONE P4/P5. **Ghi chú hiện tại 06/11:** tiền kiểm trên là lịch sử; P4-01–05 nay DONE và đủ phụ thuộc P5, xem hồ sơ P4. Không dùng kết luận thiếu contract/config cũ cho hiện tại.

### P5. Tích hợp worker và điều phối tự động

**Mục đích:** Hoàn thành pipeline thật từ ticket mới đến assignment đã commit.  
**Đọc:** File 01 mục 5.3–5.4, 6.3–6.4; file 02 mục 10; file 09 mục 7–11.  
**Khối lượng dự trù:** 20–28 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P5-01 | P4-05 | Worker entrypoint, claim/lease/retry và timer | Một worker độc lập cùng repo; job MySQL bền vững, model warm-up một lần, lỗi có last_error; SLA/batch timer không bị NLP backlog bỏ qua mãi | NOT_STARTED |
| P5-02 | P5-01, P2-04 | Nối job NLP → analysis → policy/gate | Lưu output gốc và effective data; revision stale không ghi đè correction; READY hoặc REVIEW_REQUIRED có reason; inference lỗi không làm mất ticket | NOT_STARTED |
| P5-03 | P5-02, P3-04 | Gom batch và tạo dispatch snapshot/run | Ticket READY/QUEUED chưa owner theo priority/deadline/created/id; snapshot nhất quán, có workload cũ, policy/version/hash; solve ngoài transaction ghi | NOT_STARTED |
| P5-04 | P5-03, P4-03 | Revalidate và commit proposal nguyên tử | Lock state, so version, kiểm tra lại ca/SLA/tổng tải cả batch; assignment/event/notification/run cùng commit; một phần sai thì bỏ proposal cũ, retry hữu hạn | NOT_STARTED |
| P5-05 | P5-04 | Queue nguồn lực, wakeup/rescan và thông báo trong app | NO_CAPACITY/NO_SKILL review không blocker; queue tự thử lại khi có tài nguyên, kết thúc resource review khi giao; không spam notification, không bỏ ticket sau ba lần thử | NOT_STARTED |

**Đầu ra bắt buộc:** Một request tạo ticket bình thường qua API dẫn đến assignment AUTO thật trong DB; có run COMPUTED/COMMITTED phân biệt rõ, không cần Supervisor bấm approve. Kiểm tra idempotency và trạng thái không đọc owner giả từ proposal.

### P6. Vòng đời ticket và UI tối thiểu

**Mục đích:** Người dùng đi hết luồng thường bằng UI thật, không mở rộng dashboard.  
**Đọc:** File 01 mục 3, 5, 6.6, 14; file 02 mục 13; file 09 mục 6, 12–13.  
**Khối lượng dự trù:** 18–24 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P6-01 | P5-04 | API accept/start/progress/request-info/resolve/confirm-close | Accept riêng start; WAITING_REQUESTER giữ reservation; resolve cần solution và thả tải; close kết thúc assignment; trạng thái/quyền sai bị từ chối | NOT_STARTED |
| P6-02 | P6-01, P0-03 | Requester workspace | Tạo, danh sách/chi tiết Own, comment công khai, theo dõi job/review/assignment và confirm-close; gọi API thật, có loading/error/empty state | NOT_STARTED |
| P6-03 | P6-01 | Technician workspace | Chỉ công việc đang phụ trách; accept/start/remaining/solution; phút/SLA/timezone rõ; owner đổi thì thao tác cũ bị chặn | NOT_STARTED |
| P6-04 | P6-02, P6-03, P5-05, P4-04 | Supervisor workspace nền và chạy demo luồng thường | Queue/reason/candidates/workload/audit từ DB, dùng component chung; chạy toàn luồng đến close và lưu evidence G3. Action review/reassign nâng cao làm ở P7 | NOT_STARTED |

**Điểm dừng:** Không thêm năm dashboard riêng. Các nút ngoại lệ chưa có backend phải để trạng thái rõ ràng, không giả lập success. G3 chỉ đóng khi có bằng chứng xuyên API/UI/DB.

### P7. Ngoại lệ, SLA và quyền vận hành tối thiểu

**Mục đích:** Không để ticket mất trách nhiệm hoặc mắc kẹt khi tự động hóa không đủ điều kiện.  
**Đọc:** File 01 mục 5.4–5.5, 6.5–6.7; file 02 mục 10.6, 12–13; file 09 mục 12–14.  
**Khối lượng dự trù:** 24–32 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P7-01 | P6-04 | Review/correction/validation, request-info, Critical và manual assign | Mỗi blocker được giải quyết rõ; giữ NLP gốc; sửa dữ liệu vô hiệu validation; Critical alert sớm, giao thủ công vẫn đủ hard constraints; UI cùng API thật | NOT_STARTED |
| P7-02 | P7-01 | Technician unable, override/reassign và escalation | Unable giữ owner/reservation; reassign old/new atomic và người mới accept; thất bại giữ old; escalation có action/target/reason, không tự đổi owner | NOT_STARTED |
| P7-03 | P7-02 | REOPEN_REQUEST, RESUME_REOPEN và giao lại sau resolve | Requester gửi reason → pending; IT xác nhận remaining dương, recheck nguồn lực; cùng owner resume, đổi người ASSIGNED; chặn close khi pending; giữ attempt/hạn gốc | NOT_STARTED |
| P7-04 | P5-05, P7-03 | SLA scan, warning/breach và báo cáo tối thiểu | Dedupe theo deadline/mức; risk không tự đổi owner, không reset hạn; pending reopen được tính còn nhu cầu xử lý; denominator không che review/unassigned | NOT_STARTED |
| P7-05 | P7-04 | Hoàn thiện form Admin/Manager và quyền theo resource | Tài khoản/role/taxonomy, skill/capacity/availability, policy, workload/run/SLA summary dùng chung layout; năm role nhưng không cần năm dashboard; không lộ INTERNAL | NOT_STARTED |
| P7-06 | P7-05 | Chạy bộ kịch bản ngoại lệ tích hợp | Demo low score, thiếu thông tin, Critical, thiếu nguồn lực rồi retry, unable/reassign, reopen, warning; audit và reason đúng. Ghi lỗi còn mở trước P8 | NOT_STARTED |

**Điểm dừng:** Không dùng manual validation để bỏ qua dữ liệu thực sự chưa có; không lấy một notification làm bằng chứng đã xử lý ngoại lệ. Ticket chờ lâu vẫn phải được nhìn thấy trong queue/báo cáo.

### P8. Kiểm thử nhất quán và mốc chức năng lõi

**Mục đích:** Chứng minh hệ thống giữ đúng quyết định khi có cạnh tranh, dữ liệu đổi và tiến trình dừng.  
**Đọc:** File 02 mục 10; file 05 mục 16.8–17; file 09 mục 10–11, 15.  
**Khối lượng dự trù:** 16–22 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P8-01 | P7-06 | MySQL test cho idempotency, unique owner và cạnh tranh capacity | Hai command/ticket tranh một người; kiểm tổng tải/slots cả batch; rollback không để owner/event nửa chừng; lưu truy vấn xác nhận trạng thái cuối | NOT_STARTED |
| P8-02 | P8-01 | Stale snapshot, correction/revision và thời gian trôi | Skill/availability/policy đổi khi giải; hết ca/deadline dù version không đổi; NLP đến muộn; proposal cũ không commit và correction không bị ghi đè | NOT_STARTED |
| P8-03 | P8-02 | Restart/recovery tại các điểm transaction/ack | Dừng trước/sau commit, lease hết hạn, worker nhận lại job; không mất ticket và không giao/thông báo lặp; quét queue sau khởi động | NOT_STARTED |
| P8-04 | P8-03, P3-05 | Chạy regression AT-01–29, chấm rubric và đóng G4 | Checklist expected/actual/evidence đầy đủ; không còn lỗi chặn invariant; sáu gate bắt buộc file 05 đạt, điểm có bằng chứng ≥70%; ghi rõ mục chưa đạt, không tô hoàn thành | NOT_STARTED |

Kiểm thử lỗi và quyền nên được thêm ngay trong P4–P7 theo từng command; P8 là đợt kiểm tra tích hợp và đóng mốc, không phải lần đầu nghĩ tới transaction hoặc phân quyền.

### P9. Thực nghiệm và phân tích kết quả

**Mục đích:** Trả lời các câu hỏi nghiên cứu bằng số đo có thể tái lập.  
**Đọc:** File 00 mục 1.1; file 05 mục 15–16; file 09 mục 14–15.  
**Khối lượng dự trù:** 24–34 giờ.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P9-01 | P8-04, P3-05 | Khóa protocol/config/version và chuẩn bị lệnh chạy | Model/reference/rule/policy/threshold/weights/seed/horizon/simulator/time limit/env được lưu hash; finalize trên dev/validation. Có script tái chạy và kiểm tra leakage trước khi mở test cuối | NOT_STARTED |
| P9-02 | P9-01 | Đánh giá NLP độc lập trên test đã khóa | Category accuracy/macro-F1, skill exact/F1/min-level mismatch, coverage/selective/unsafe gate error, latency; có support/count/denominator và confusion/error analysis | NOT_STARTED |
| P9-03 | P9-01 | Đánh giá engine với gold labels và bốn baseline | Cùng snapshot/eligibility/capacity/order/policy; Random tối thiểu 10 seeds, báo mean/std; coverage, weighted coverage, fit, load, queue/runtime/status và hard violations | NOT_STARTED |
| P9-04 | P9-02, P9-03 | Đánh giá pipeline và mô phỏng SLA cùng điều kiện | Output NLP thật; common review policy nếu có; event order/ca/queue/non-preemption/censored như file 05; overdue chưa xong vẫn tính missed deadline, không loại review khỏi mẫu số | NOT_STARTED |
| P9-05 | P9-04 | Tổng hợp bảng/hình, phân tích lỗi, tradeoff và giới hạn | `manifest/config/raw outcomes/metrics/errors/environment`; so đúng/tương đương/kém; tách mô phỏng với vận hành thật; có kết luận theo RQ, không chỉnh theo test để làm đẹp kết quả | NOT_STARTED |

**Điểm dừng:** Đọc kết quả test cuối để phân tích là được; sửa ngưỡng/rule sau khi xem test rồi báo lại cùng test là đánh giá độc lập thì không được. Nếu phát hiện lỗi cài đặt, ghi lỗi, tăng version, xác định lần chạy bị ảnh hưởng và chạy lại protocol; nếu thay thiết kế/mô hình, cần ghi thay đổi và đánh giá lại tính độc lập của test.

### P10. Báo cáo và bàn giao

**Mục đích:** Người khác có thể hiểu, cài, chạy, kiểm tra và xem demo từ bản giao.  
**Đọc:** File 05 mục 19; file 09 mục 15.  
**Khối lượng dự trù:** 16–22 giờ cho hoàn thiện cuối; ghi chép ngắn được thực hiện xuyên suốt các pha.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| P10-01 | P9-05 | Đồng bộ báo cáo năm chương và sơ đồ cuối | Use Case, Activity, Sequence create/auto/reassign, kiến trúc/ERD khớp code; bảng số liệu từ outcomes thật; kết luận nêu đạt/chưa đạt và giới hạn | NOT_STARTED |
| P10-02 | P8-04 | Thử cài mới, seed, model cache, migration và backup/restore | Thực hiện trong môi trường sạch/bản DB thử; có runbook và log; không cần mạng sau khi chuẩn bị model; DB cũ chỉ test migration nếu thực sự có | NOT_STARTED |
| P10-03 | P10-01, P10-02 | Đóng gói source, data/config, hướng dẫn và bản nộp | Commit/tag hoặc archive xác định, manifest/hash, license/model setup, tài khoản demo, test/evaluation commands; không đưa secret vào bản giao | NOT_STARTED |
| P10-04 | P10-03 | Slide, diễn tập và rà soát cuối | Chạy kịch bản mục 12 từ bản giao; app/source/report cùng version; không còn lỗi chặn demo hoặc sai invariant; G5/G6 có evidence | NOT_STARTED |

<a id="arch-01"></a>

### ARCH. Chuyển đổi cấu trúc theo quyết định D-01 — task bắt buộc xuyên chặng

**Căn cứ:** Người dùng xác nhận toàn bộ mục 7–9 [báo cáo kiến trúc](../outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md) là quyết định đã chốt, chuyển dần theo kiến trúc đó. Không phải phương án còn chờ chọn.  
**Đọc:** Mục 2.3/13 của file này; file 02; file 09 mục 4; toàn bộ báo cáo mục 7–9; đặc tả và hồ sơ của từng module bị chạm.  
**Thống kê:** Một task bổ sung bắt buộc, trạng thái riêng; không thuộc O-01–03, không thay 51 ID lõi, 23 DONE hiện tại, rubric hoặc lịch sử gate. Không tự ước lượng giờ khi chưa kiểm tác động candidate/hash và phạm vi từng lát cắt.

| ID | Sau | Việc cần làm | Đầu ra và điều kiện DONE | Trạng thái |
| --- | --- | --- | --- | --- |
| ARCH-01 | P4-05, baseline P0–P3 đã kiểm; được giao phạm vi chuyển đổi | Chuyển dần source hiện có sang modular monolith theo nghiệp vụ; chuẩn hóa ranh giới, test/scripts/frontend và đường dẫn theo báo cáo mục 7–9 | Có mapping old/new và bằng chứng trước/sau; code hiện có được chuyển theo phạm vi task, compatibility/discovery/runbook hoạt động; API/contract/schema/invariant giữ nguyên; test/build liên quan PASS; candidate NLP hợp lệ theo protocol được duyệt; metadata không drift, migration/evidence cũ giữ nguyên; dependency không vòng; phần module chưa có nghiệp vụ được ghi rõ giao cho P5/P6/P7, không tạo placeholder để giả DONE | NOT_STARTED |

**Checkpoint trong cùng ARCH-01 — không tạo thêm task ID/trạng thái song song:**

1. **Chốt baseline:** Đối chiếu source/config/lock/candidate/evidence, mapping module và dependency; liệt kê file tạo/sửa/move/xóa, checklist kiểm tra và cách khôi phục. Trình phạm vi, chỉ ghi sau khi người dùng đồng ý.
2. **Chuẩn hóa nhỏ:** Explicit imports, type/public signature; tách hash/error/HTTP serialization trong phạm vi được phép. Kiểm candidate guard trước khi format hoặc sửa import. Giữ hành vi, không chỉnh solver/policy/dữ liệu.
3. **Chuyển code hiện có:** Tách identity/tickets/resources/policies và model/schema theo module, một metadata registry; platform/shared/API adapters đúng ranh giới. Chuyển frontend health/App, test/scripts theo phần thực có, giữ wrapper/compatibility trong giai đoạn chuyển. NLP/assignment chỉ move khi kế hoạch version/hash/revalidation được duyệt; không bỏ chúng khỏi phạm vi hoàn tất ARCH-01 bằng cách tắt guard hoặc coi folder cũ là đích.
4. **P5 theo đích:** Khi được giao P5-01–05, tạo worker/handlers và dispatch orchestration/snapshot_builder/commit theo mẫu. Đây là nghiệp vụ nghiệm thu ở P5, không dùng duyệt ARCH-01 để tự triển khai hoặc đánh dấu P5 DONE.
5. **P6/P7 theo đích:** Feature UI, lifecycle/review/correction dùng public service chung khi được giao các task tương ứng. Không tạo folder rỗng để giả các chức năng đã có.
6. **Khóa chuẩn mở rộng:** Kiểm dependency boundaries, test discovery, CLI, runbook và cấu hình lint/type trong phạm vi đã duyệt; lưu artifact trước/sau đúng version. Phần code hiện có phải đạt điều kiện DONE của ARCH-01; module mới tiếp tục tuân cấu trúc ở task nghiệp vụ riêng.

**Guard nghiệm thu:** Không đổi wire format/API/contract-v1, quyền/INTERNAL, lock order, idempotency, unique owner, capacity/slots hoặc semantics transaction. Kiểm APP_ROOT/parents, .env/config/model/cache và Windows junction sau di chuyển. Candidate `runtime_hashes` có thể mất hiệu lực chỉ từ format/import/move: phải duyệt version/revalidation trên dev/validation; không sửa hash để bỏ guard hoặc mở holdout. Không đổi schema_v1/p4_001/p4_002, reset DB, move work/sources hay sửa snapshot/evidence lịch sử. Dùng MySQL thật cho kiểm locking/rollback, validator độc lập cho engine, build frontend và test tương ứng; 217 PASS hiện có chỉ là baseline lịch sử, không phải test đã chạy cho refactor.

**Lát cắt kế tiếp khi được giao:** Checkpoint 1 → 2 → phần module liên quan của checkpoint 3, mỗi lần có danh sách file và kiểm chứng riêng. Giữ trạng thái NOT_STARTED cho đến khi thực sự bắt đầu chuyển đổi đã được phép; việc tạo AGENTS và thêm task không đóng ARCH-01.

### Phần bổ trợ — không cộng vào 51 đầu việc lõi

| ID | Chỉ xét khi | Nội dung | Điều kiện/giới hạn | Trạng thái |
| --- | --- | --- | --- | --- |
| O-01 | G4 đạt, P9/P10 có đủ quỹ thời gian | KB cơ bản: keyword/category, đọc đúng visibility, nháp từ solution, duyệt xuất bản một cấp, link ticket | FR-13; approval KB tách review ticket; không RAG/semantic search/tự sinh bài | DEFERRED |
| O-02 | O-01 không làm chậm nghiên cứu/bàn giao | Danh bạ Vendor tối giản | FR-14; không portal/hợp đồng/email hai chiều; technician nội bộ vẫn là owner | DEFERRED |
| O-03 | Không còn lỗi lõi và không ảnh hưởng mốc nộp | Chỉnh UI, biểu đồ hoặc attachment giới hạn | Chỉ phạm vi bổ trợ file 01; không thêm chức năng nền tảng mới | DEFERRED |

## 6. Workflow nghiệp vụ dùng làm bản đồ khi triển khai

### 6.1. Luồng ticket thường

```text
Requester gửi title/description/impact/urgency
 → API kiểm quyền + payload + Idempotency-Key
 → Transaction: ticket OPEN/PENDING_ANALYSIS + event + NLP job
 → Worker phân tích ngoài transaction ghi
 → Policy tạo effective data, priority, estimate, due_at
 → Information gate đạt và không có blocker/P1
 → READY → gom batch và chụp snapshot
 → CP-SAT → validator + SLA projection
 → Revalidate/commit MySQL → ASSIGNED + notification
 → Technician accept → start → IN_PROGRESS
 → Progress/comment hoặc WAITING_REQUESTER rồi tiếp tục
 → Solution + resolve → RESOLVED, thả workload
 → Requester confirm-close → CLOSED, kết thúc assignment
```

Ánh xạ triển khai: tiếp nhận P4-05 → NLP P5-02 → dispatch P5-03–05 → lifecycle P6-01 → UI P6-02–04. HTTP tạo ticket trả sau khi lưu, không chờ NLP/solver; proposal không được hiển thị như assignment đã commit.

### 6.2. Các nhánh ngoại lệ và đường quay lại

| Phát hiện | Trạng thái/hành vi | Ai xử lý | Đường tiếp tục và kiểm tra |
| --- | --- | --- | --- |
| Thiếu/mơ hồ/low score/OTHER/urgency conflict | OPEN/REVIEW_REQUIRED, information blocker | Supervisor và requester nếu cần bổ sung | Sửa đầu vào tăng revision hoặc correction/validate có audit → xét READY; không bỏ cờ chỉ vì score cao |
| Critical/P1 hoặc Critical signal chưa giải quyết | Alert ngay khi phát hiện, chặn auto thường | Supervisor | Xác minh, ghi quyết định; manual assign hợp lệ hoặc escalation; không thêm approval cho ticket thường |
| Không có người đủ skill/available/phút/slots | OPEN/QUEUED và resource review không blocker | Worker thử lại; Supervisor giám sát | Rescan khi tài nguyên đổi/đến lượt; assignment thành công kết thúc review nguồn lực tương ứng |
| Risk chặn của ticket chưa giao hoặc đã quá hạn | Review theo policy, không hứa sẽ xong đúng SLA | Supervisor | Ghi nhận rủi ro rồi giao thủ công nếu đủ hard constraints; hoặc đánh giá mới hết rủi ro thì gỡ blocker đúng reason |
| Technician cần hỏi trước/sau giao | Chưa giao: OPEN/REVIEW_REQUIRED; đang xử lý: WAITING_REQUESTER giữ tải | Supervisor/technician, requester trả lời | Comment không tự start/resume; technician xác nhận đủ thông tin để tiếp tục |
| Technician báo unable | Giữ owner và reservation, mở review | Supervisor | Reassign kiểm tra người mới và old/new cùng transaction; thất bại giữ old |
| Requester phản hồi chưa đạt sau resolve | REOPEN_REQUEST, UI chờ xử lý lại, chặn close | Supervisor xác nhận cùng technician nếu cần | Remaining mới >0 từ phía IT; resume cùng owner hoặc reassign; kiểm tra capacity, giữ hạn/attempt cũ |
| Snapshot/ca/nguồn lực đổi trước commit | Không commit proposal cũ | Worker | Retry có giới hạn trên snapshot mới; không cần Supervisor duyệt mỗi xung đột |
| Worker/NLP/solver lỗi hoặc restart | Ticket/job còn trong DB; reason và status đúng | Worker phục hồi; Supervisor khi cần can thiệp | Lease/retry/dedupe; không đọc nghiệm không tồn tại, không giao lặp sau commit trước ack |

### 6.3. Thứ tự lưu batch phải nhất quán ở mọi đường ghi

```text
Đọc snapshot + version → kết thúc transaction đọc
 → Solve/validate/project ngoài transaction ghi
 → Transaction mới: lock dispatch_state
 → Lock ticket ids tăng → technician ids tăng → assignment rows
 → So version + kiểm lại owner/revision/skill/ca/tổng phút/slots/SLA
 → Ghi assignment + ticket + event + notification + run COMMITTED
 → Tăng dispatch version → commit → ack job
```

Nếu kiểm tra thất bại, rollback toàn proposal. Manual assign/reassign/progress/resolve/reopen/resource update cũng phải tuân thủ protocol ảnh hưởng nguồn lực. Thời gian trôi không tăng version nên việc recheck ca/SLA vẫn bắt buộc.

## 7. Đối chiếu yêu cầu và ca nghiệm thu

### 7.1. Không để yêu cầu lõi bị bỏ quên

| Yêu cầu file 01 | Công việc chịu trách nhiệm chính | Bằng chứng cần nhìn thấy |
| --- | --- | --- |
| FR-01 — Đăng nhập/quyền | P4-02, P7-05, P8-04 | Role demo và kiểm tra resource backend |
| FR-02 — Tiếp nhận/theo dõi/bổ sung | P4-05, P6-02 | Ticket thật, revision và requester workspace |
| FR-03 — NLP có version | P2-01–04, P5-02 | Model thật, analysis/version/evidence |
| FR-04 — Policy và gate | P0-05, P2-03, P7-01 | Priority/skill/estimate/deadline, blocker/manual validation |
| FR-05 — Batch engine | P3-01–04, P5-03 | Snapshot, constraints/objective và proposal hợp lệ |
| FR-06 — Tự lưu và thông báo | P5-04–05 | AUTO assignment + run/event/notification đã commit |
| FR-07 — Lifecycle | P6-01–03 | Accept/start/progress/resolve/close xuyên UI/API/DB |
| FR-08 — Can thiệp ngoại lệ | P7-01–03 | Review/correction/override/reassign/escalate có audit |
| FR-09 — SLA/queue/lỗi | P5-05, P7-04, P8-03 | Warning, resource retry, failure/recovery không mất ticket |
| FR-10 — Dữ liệu nguồn lực/policy | P4-04, P7-05 | Skill đã xác nhận, availability/capacity, immutable policy |
| FR-11 — Audit/gọi lặp/phục hồi | P4-03, P5-04, P8-01–03 | Transaction, unique owner, no duplicate, lease/restart |
| FR-12 — Đánh giá | P3-05, P9-01–05 | Manifest, split, bốn baseline, ba tầng và raw metrics |
| FR-13 — KB | O-01 | Chỉ triển khai nếu không ảnh hưởng lõi và nghiên cứu |
| FR-14 — Vendor | O-02 | Tùy chọn, không đưa vào gate lõi |

### 7.2. Lịch đưa ca kiểm thử vào triển khai

| Nhóm ca theo file 05 | Chuẩn bị/chạy từ | Kiểm lại khi đóng mốc |
| --- | --- | --- |
| AT-01 — Toàn vòng đời | P5-04, P6-01–04 | G3, P8-04 |
| AT-02, AT-03, AT-04 — Gate/Critical | P2-03–04, P7-01 | G1, P8-04 |
| AT-05, AT-06, AT-07, AT-08, AT-09 — Engine/nguồn lực | P3-01–04, P5-04 | G2, P8-04 |
| AT-10, AT-11, AT-12 — Correction/manual/reassign | P7-01–02 | P8-04 |
| AT-13, AT-14, AT-15, AT-16 — Cạnh tranh/stale/ca/restart | P4-03, P5-04, P8-01–03 | G4 |
| AT-17 — Quyền/INTERNAL | P4-02, P4-05, P7-05 | P8-04 |
| AT-18 — SLA dedupe/hạn | P7-04 | P8-04 |
| AT-19 — Reopen thiếu nguồn lực | P7-03 | P8-04 |
| AT-20 — Solver status | P3-04, P5-03–04 | G2, P8-04 |
| AT-21 — Baseline công bằng | P3-05, P9-03 | G2, G5 |
| AT-22 — Dataset leakage | P1-03, P9-01 | G0, G5 |
| AT-23 — Cài mới/migration | P4-01, P10-02 | G4 kiểm cài/migration nền; G6 kiểm lại bản giao cuối |
| AT-24 — Resource review không chặn retry | P5-05 | P8-04 |
| AT-25 — Request-info trước/sau giao | P6-01, P7-01 | P8-04 |
| AT-26, AT-27 — Estimate reopen/chặn close/báo cáo | P7-03–04 | P8-04 |
| AT-28 — Revision/correction/NLP đến muộn | P5-02, P7-01, P8-02 | P8-04 |
| AT-29 — Manual validation và risk | P7-01, P7-04 | P8-04 |

Mỗi ca lưu `expected`, `actual`, `PASS/FAIL`, version, thời điểm và evidence. Không ghi PASS chỉ vì đã tạo test case. AT-23 không bắt buộc tạo một DB cũ giả để migrate nếu dự án bắt đầu mới; phải ghi rõ phạm vi cài mới và kiểm lại schema/constraint trên MySQL.

## 8. Khung thời gian và cách lập lịch thực tế

### 8.1. Giữ khung học phần hiện có

| Tuần theo BM02/file 05 | Nội dung đối chiếu | Đầu việc trong kế hoạch |
| --- | --- | --- |
| 1–2 | Bối cảnh, phạm vi, khảo sát và công nghệ | Tài liệu đã có; P0-01 xác minh phần triển khai/nguồn còn thiếu |
| 3–4 | Actor/Use Case/policy/dataset và tiêu chí | P0-04–05, P1-01–04; không viết lại phân tích đã chốt |
| 5–6 | Thiết kế kỹ thuật, prototype NLP/OR-Tools | P0-02–03, P2-01–04, P3-01–05, chuẩn bị P4 |
| 7–8 | FastAPI/React/MySQL và tích hợp pipeline | P4-01–05, P5-01–05, P6-01–04 |
| 9 | Ngoại lệ, SLA, consistency và mốc ≥70% | P7-01–06, P8-01–04, đóng G4 |
| 10 | Thực nghiệm/baseline và phân tích | P9-01–05; cân nhắc KB nếu thực sự còn thời gian |
| 11 | Kiểm thử hệ thống, sửa lỗi và báo cáo | Kiểm tra lại P8; hoàn thiện P10-01–02 |
| 12 | Bàn giao, slide và diễn tập | P10-03–04, đóng G6 |

Đây là mapping vào timeline đang có, **không phải 12 tuần mới bắt đầu ngày 28/10/2026**. Mốc 25/12 được file 05 nhắc trong ngữ cảnh trước; chưa tự đặt lại thành deadline lịch trong kế hoạch này. Điền ngày bắt đầu học phần, hạn nộp chính thức và thời gian còn lại ở mục 1 trước khi cam kết ngày cho từng phase.

### 8.2. Dự trù khối lượng và điều chỉnh theo thực tế

Tổng các khoảng P0–P10 là **174–246 giờ làm tập trung**, chưa tính phần bổ trợ. Dành thêm khoảng 20% buffer sửa lỗi/tích hợp, thành khoảng **209–296 giờ**. Đây là ước lượng lập kế hoạch, chưa phải báo giá hoặc lịch đảm bảo; nếu source/dữ liệu cũ tái sử dụng được, chỉ giảm phần đã kiểm chứng. Không cộng cả khối lượng mới và phần đã có khi dự báo.

Giả định cũ 20–24 giờ/tuần chỉ là tham khảo. Sau hai buổi đầu, ghi giờ thực tế và ước lượng lại phần còn lại. Cách lập lịch:

1. Điền số giờ thực tế còn có thể làm đến hạn xác nhận, trừ thời gian bảo vệ/diễn tập và buffer.
2. Kiểm kê phần đã có bằng chứng DONE; xác định đường phụ thuộc dẫn tới G4, G5 và G6.
3. Chia task quá lớn thành bước 1–3 giờ trong nhật ký, vẫn giữ ID task gốc và một trạng thái chính.
4. Xếp ngày dự kiến cho các phase từ khối lượng còn lại, không từ tỷ lệ tự đánh giá.
5. Nếu quỹ thời gian thiếu, xử lý theo mục 10. Không tự bỏ thực nghiệm hoặc invariant để giữ một ngày ước lượng.

### 8.3. Ba buổi làm đầu tiên được đề nghị

| Buổi | Tập trung | Đầu ra cuối buổi | Nếu còn thời gian |
| --- | --- | --- | --- |
| 1, khoảng 2–3 giờ | P0-01 | Xác định repo/DB/phần tái sử dụng, ghi inventory và phần chưa có; chốt rõ vị trí triển khai app | Chuẩn bị danh sách cài đặt P0-02 |
| 2, khoảng 2–3 giờ | P0-02 và bước đầu P0-03 | Ghi runtime thực, API health/DB connectivity; bắt đầu khung local | Import thử NLP/OR-Tools, không cần UI đẹp |
| 3, khoảng 2–3 giờ | P0-04–05 | DTO/enum skeleton và một policy/technician seed đủ cho kịch bản kỹ năng hiếm | Viết rubric P1-01 và chuẩn bị cache model P2-01 |

Đây là lịch khởi động theo buổi, không khẳng định hoàn tất toàn bộ P0 trong chín giờ; task chưa đạt đủ điều kiện vẫn ở IN_PROGRESS.

## 9. Quy tắc đóng task và tính tiến độ

Một task chỉ DONE khi đồng thời: có đầu ra theo dòng task; chạy/kiểm tra được hành vi liên quan; không còn lỗi làm sai yêu cầu task đó; bằng chứng gắn đúng code/config/data version; đã cập nhật tài liệu ảnh hưởng. Task phân tích/dataset được kiểm tra bằng artifact phù hợp, không đòi chạy UI cho mọi công việc.

Phân biệt ba thông tin khi báo tiến độ:

- **Số task đã DONE:** số dòng DONE/51; chỉ phản ánh backlog, vì task không có kích thước bằng nhau.
- **Chuyển đổi cấu trúc:** ARCH-01 theo dõi riêng 0/1 hoặc 1/1 theo evidence; là task bắt buộc, không sửa mẫu số/lịch sử 51 task lõi hoặc cộng duyệt kiến trúc thành tiến độ thực thi.
- **Điểm chức năng:** chấm từng mục rubric file 05 bằng evidence; không lấy tỷ lệ task thay cho mốc 70%.
- **Mốc đã đạt:** G0–G6 theo điều kiện mục 4; là cách nhanh nhất biết dự án đang đi đến đâu.

Không gán “50%” tùy cảm giác cho task đang làm. Ghi bước đã thực hiện, bước còn lại và giờ còn ước lượng. Khi một lỗi mới làm sai task đã đóng, mở lại task liên quan và ghi lý do; nếu chỉ thiếu một cải thiện ngoài scope thì không mở lại lõi vô lý.

Kết quả lab và script cũ chỉ được tái sử dụng sau khi đối chiếu input, constraint, policy và runtime với baseline này. Không dùng bảng kết quả file 07 để đóng P9, không tự chuyển task DONE theo số file đã tạo.

## 10. Xử lý rủi ro và giữ hướng khi chậm

| Dấu hiệu | Hành động tiếp theo | Giữ nguyên | Cắt/hoãn trước |
| --- | --- | --- | --- |
| Chưa tìm thấy source/DB cũ | P0-01 ghi rõ tạo mới; dùng schema/seed theo 02/09 | Contract, một owner, dữ liệu có version | Thời gian suy đoán schema không có thật |
| Xung đột dependency/model không chạy | Ghi lỗi và runtime; sửa môi trường tối thiểu; thử lại PoC nhỏ | NLP thật và revision thực | UI, model comparison rộng |
| NLP sai hoặc review quá nhiều | Xem lỗi dev/validation; sửa ref/taxonomy/rule, báo coverage/error | Không học theo test, không fake accuracy | Fine-tune/RAG và thêm model liên tục |
| CP-SAT không có ích so baseline | Kiểm scenario cạnh tranh, U/V/M và validator; báo trường hợp tương đương/kém | Cùng input/policy/baseline công bằng | Fairness hoặc scheduling nâng cao |
| End-to-end chưa chạy | Dừng màn hình mới; hoàn thiện P5 và một luồng P6 | API/DB/model/solver thật | Biểu đồ, attachment, KB, Vendor |
| Owner/capacity/reassign không nhất quán | Ưu tiên P4-03/P5-04/P8; thêm test tái hiện lỗi | Hard constraints và rollback | Bất kỳ phần bổ trợ nào |
| Ticket thiếu tài nguyên mắc kẹt | Kiểm blocker, wakeup/rescan và timer; chạy AT-24 | Không ép người thiếu skill nhận | Cơ chế queue phân tán |
| Thiếu thời gian trước mốc nộp | Tính giờ còn lại; tắt O-01–03, giảm trang trí và độ rộng dữ liệu có giải thích; trao đổi phạm vi nếu lõi vẫn không đủ | G4, ba tầng đánh giá/bốn baseline và bàn giao có bằng chứng | UI/report nâng cao, ablation rộng, so model rộng |

Nếu một blocker không tiến triển sau một buổi tập trung, ghi: lỗi chính xác, cách tái hiện, đã thử gì, giả thuyết tiếp theo và việc độc lập có thể làm. Không thêm thư viện/hạ tầng mới chỉ để tránh phân tích lỗi. Blocker cần quyết định nghiệp vụ hoặc đổi scope được đưa vào mục 13 với phương án cụ thể.

## 11. Nhật ký tiến độ và bằng chứng

### 11.1. Nhịp cập nhật mỗi buổi và mỗi tuần

**Đầu buổi, khoảng 5–10 phút:** Đọc bảng điều hành, chọn một task có đủ phụ thuộc, xác định kết quả nhỏ sẽ kiểm chứng.  
**Cuối buổi, khoảng 10 phút:** Lưu thay đổi, chạy kiểm tra liên quan, ghi log/evidence, cập nhật trạng thái task, ghi bước tiếp theo.  
**Cuối tuần, khoảng 30–45 phút:** Chạy lại một luồng demo chính nếu đã có; xem task/blocker/giờ còn lại; đối chiếu gate, cập nhật báo cáo và kế hoạch tuần sau.

### 11.2. Mẫu nhật ký buổi làm — thêm dòng mới, không ghi đè lịch sử

| Ngày/buổi | Task ID | Kết quả cụ thể | Giờ thực tế | Evidence/commit/config | Còn lại hoặc blocker | Bước kế tiếp |
| --- | --- | --- | --- | --- | --- | --- |
| 28/10/2026 — lập kế hoạch | — | Tạo kế hoạch từ bộ thiết kế đã chốt; chưa triển khai ứng dụng trong nhiệm vụ này | — | PLAN-20261028-v1 | Chưa kiểm kê source/DB hiện hành | P0-01 |
| 04/11/2026 — kiểm kê local | P0-01 | Đọc START_HERE/10 và đặc tả liên quan; tìm source tại workspace và các vị trí liên quan; chưa thấy ứng dụng/migration/DB config. Xác nhận máy Dell Precision 5530, RAM khoảng 16 GB, Python pilot 3.12.14, Node 22.14.0; MySQL80 Running, binary 8.0.43, listener 3306/33060. Đối chiếu hash model/lab/9 script pilot; kiểm đếm 150 mẫu (50/40/60), 69 snapshot; test pilot đã dùng. Chọn thư mục triển khai mới `helpdesk/` | — (không đo giờ làm tập trung riêng) | INV-20261104-v1; [inventory](../helpdesk/docs/implementation/inventory.md), [filesystem](../helpdesk/evidence/2026-11-04/P0-01/filesystem-observation.json), [host](../helpdesk/evidence/2026-11-04/P0-01/host-observation.json), [audit/hash](../helpdesk/evidence/2026-11-04/P0-01/artifact-audit.json), [verification](../helpdesk/evidence/2026-11-04/P0-01/verification.json); chưa có commit ứng dụng | Schema Helpdesk chưa truy xuất vì chưa có connection/account/schema; Data access denied. Runtime khác baseline (INV-01/02). Có BM02 khác tên tại `D:\BM CĐTN`, chưa đối chiếu version; file 06 và đúng hai DOCX được dẫn chưa tìm thấy. Dữ liệu pilot không thay holdout mới | P0-02: venv riêng, Node 24 LTS, MySQL 8.4 riêng + tài khoản/schema phát triển; thử toàn stack trước pin. P0-04 đủ phụ thuộc; chưa bắt đầu |
| 05/11/2026 — môi trường riêng | P0-02 | Đối chiếu source sau P0-01: chưa có app/migration/worker, chỉ tạo tooling/fixture môi trường. Tạo venv Python 3.12.14; Node 24.22.2/npm 11.19.1 và MySQL 8.4.13 portable; DB mới loopback 3307, tài khoản app giới hạn schema. Import/API-auth fixture PASS; MiniLM đúng revision encode offline `(3,384)` bằng torch CPU PASS; CP-SAT OPTIMAL và kiểm lại tải/slots PASS; TS/Vite build PASS. DB trả version thật, bảng tạm InnoDB Unicode/rollback và dừng êm/restart/reconnect PASS; freeze Python và package-lock sau smoke | — (không đo giờ làm tập trung riêng) | ENV-20261105-v1; [environment.txt](../helpdesk/environment.txt), [hồ sơ/cách chạy](../helpdesk/docs/implementation/environment.md), [smoke](../helpdesk/evidence/2026-11-05/P0-02/smoke-results.json), [restart DB](../helpdesk/evidence/2026-11-05/P0-02/db-restart.json), [host](../helpdesk/evidence/2026-11-05/P0-02/host-observation.json), [model/hash](../helpdesk/evidence/2026-11-05/P0-02/model-cache.json), [runtime/hash](../helpdesk/evidence/2026-11-05/P0-02/runtime-downloads.json), [Python lock](../helpdesk/backend/requirements.lock.txt), [npm lock](../helpdesk/frontend/package-lock.json), [verification](../helpdesk/evidence/2026-11-05/P0-02/verification.json); chưa khởi tạo Git/commit ứng dụng | Lỗi junction C→D ở Vite và root host khi dừng DB đã sửa, chạy lại PASS. Còn cảnh báo `use client`/TestClient deprecated không làm sai smoke. DB cũ chưa có connection để audit; DB mới chưa có schema nghiệp vụ. Không đóng G0/P0-03/P2/P3/P4 | P0-03: khung API/UI thật, health và UI gọi API, `.env.example` không secret; dùng môi trường/lock hiện có. P0-04 vẫn đủ phụ thuộc; không triển khai ngoài task được giao |

| 05/11/2026 — khung API/UI | P0-03 | Kiểm tra source sau P0-02 còn là tooling/fixture; tạo khung FastAPI và React/TypeScript + Ant Design, health live/ready, UI trống fetch API qua proxy, loading/error/thử lại, `.env.example` không secret và runbook. Truy vấn MySQL thật chỉ đọc: 8.4.13:3307, app account, schema `helpdesk_dev`, bảng trước/sau `[]`. 7 test API PASS; HTTP/proxy/CORS, browser dừng API→lỗi→khởi động lại→thử lại thành công và build PASS | — (không đo giờ làm tập trung riêng) | SCAFFOLD-20261105-v1; [runbook](../helpdesk/docs/runbook.md), [source API](../helpdesk/backend/app/main.py), [UI](../helpdesk/frontend/src/App.tsx), [config mẫu](../helpdesk/.env.example), [pytest](../helpdesk/evidence/2026-11-05/P0-03/pytest.log), [HTTP/DB](../helpdesk/evidence/2026-11-05/P0-03/integration-results.json), [browser/ảnh](../helpdesk/evidence/2026-11-05/P0-03/browser-check.md), [build](../helpdesk/evidence/2026-11-05/P0-03/frontend-build.log), [verification/hash](../helpdesk/evidence/2026-11-05/P0-03/verification.json); chưa Git/commit | Đã sửa prop Alert theo Ant Design 5 và đường dẫn C→D cho Vite dev optimizer (`cwd` vật lý). Phiên thực thi hạn chế ban đầu không truy cập loopback/temp; kiểm tra lại bằng quyền phù hợp và basetemp trong workspace PASS. Còn cảnh báo `use client`/bundle >500 kB, không chặn task. DB cũ chưa audit; health chỉ scope API/DB; chưa schema nghiệp vụ/auth/worker, chưa G0 | P0-04: contract/DTO/enum theo 01/02/09; sau đó P0-05. Không mở rộng nghiệp vụ/UI trước phụ thuộc |

| 05/11/2026 — tiền kiểm P4–P5 và kiểm tra lại theo yêu cầu | P4-01/P5 — kiểm tra phụ thuộc, chưa triển khai | Source local và verification trước đó mới đến P0-03 (3/51 DONE). Tìm lại workspace, D:\cđtn, source/repos, Documents/Codex và worktree mặc định chưa thấy bản ứng dụng P3; chỉ có pilot/lab. MySQL thật 8.4.13:3307, `helpdesk_dev`, app account, datadir đúng dự án: tables/FK/index đều `[]`; READ ONLY/rollback. API từ source hiện tại chỉ có live/ready (200), auth/ticket chưa có route; worker/model/policy not_implemented. Không thay schema, seed hoặc port pilot | — (không đo giờ tập trung riêng) | P4-P5-PREFLIGHT-20261105-v1; [tiền kiểm](../helpdesk/docs/implementation/p4-p5-preflight.md), [SQL/API/source/search/hash](../helpdesk/evidence/2026-11-05/P4-P5-preflight-verified/readiness-audit.json), [script tái kiểm](../helpdesk/scripts/audit-p4-p5-readiness.py), [verification](../helpdesk/evidence/2026-11-05/P4-P5-preflight-verified/verification.json); không có commit ứng dụng | PRE-01: thiếu contract/policy P0-04–05 cho P4-01; chưa có P2/P3 để tích hợp P5. Phiên hạn chế không hoàn tất DB/ASGI, chạy lại quyền phù hợp PASS kiểm kê; lỗi console UTF-8 đã sửa. DB cũ vẫn chưa audit. Không đóng task/gate mới | P0-04 → P0-05 rồi P4-01; nếu có source P3 khác cần đúng đường dẫn/nhánh để audit trước khi nối. P5 theo phụ thuộc P4-05/P2-04/P3-04 |

| 05/11/2026 — bắt đầu P2 | P2-01; kiểm phụ thuộc P2-02–04 | Đọc START_HERE/10, 03 và gate/contract/pipeline trong 01/09. Source thật là khung P0-03; P2-01 đủ P0-02. Thêm encoder local và lock 11 file, hash lại cache revision thật, model-card/license notice, công cụ cache không ghi đè evidence cũ. Chạy offline CPU có chặn socket: 5 câu tiếng Việt → `(5,384)` finite/norm ≈ 1; token 128 chạy/129 bị từ chối. Fresh-process verify/import/load 1,074/8,926/1,142 s; warm median single/batch 5 = 21,1/39,3 ms (10 lần/chế độ). MySQL READ ONLY trước/sau: 8.4.13:3307, `helpdesk_dev`, app account/datadir đúng dự án, tables `[]`, constraint/index = 0. Không migration/seed hoặc mở dataset/test cuối | — (không đo giờ làm tập trung riêng) | NLP-P2-01-20261105-v1; [hồ sơ](../helpdesk/docs/implementation/nlp-model.md), [encoder](../helpdesk/backend/app/nlp/encoder.py), [lock](../helpdesk/backend/app/nlp/model-lock.json), [model/DB/source](../helpdesk/evidence/2026-11-05/P2-01-final/model-check.json), [pytest](../helpdesk/evidence/2026-11-05/P2-01-final/pytest-verified.log), [verification](../helpdesk/evidence/2026-11-05/P2-01-final/verification.json); chưa Git/commit | Hai lỗi công cụ evidence (thiếu psutil, stdout cp1252) đã sửa và giữ log cũ; kiểm DB và hồi quy trong phiên hạn chế phải chạy lại quyền phù hợp. NLP-DEP-01: thiếu P0-04/P0-05/P1-03, chưa analyze/ranking/rules/gate. Load là cold process, không cold disk; không suy accuracy từ smoke. DB cũ chưa audit. Chưa G0/G1 | P0-04 → P0-05 → P1-01–03 rồi P2-02 → P2-03 → P2-04; giữ max-reference và scope đã chốt |

| 05/11/2026 — hoàn thiện nền theo yêu cầu | P0-04 → P0-05 → P1-01–03; P1-04 | Giữ bốn DONE cũ sau kiểm source/lock/evidence; thêm 42 schema DTO/enum, effective hash + validation/revision, command RESUME_REOPEN; taxonomy 6 category/12 skill, 12 task policy, 5 technician giả lập. Rubric rõ nguồn assistant/single-annotator; tạo 200 mẫu mới/100 nhóm, split 100/40/60 theo family, 50 reference dev-only; khóa test trước NLP. Tạo 24 scenario tách khỏi NLP/test cuối, phủ S-01–12. 28 test DTO/config PASS; schema/catalog/priority/deadline/hash/group/reference và fixture arithmetic PASS, 0 exact overlap với description pilot, 0 cặp token Jaccard ≥0,65 giữa split | — (không đo giờ làm tập trung riêng) | FOUNDATION-20261105-v1; [contract](../helpdesk/docs/implementation/contracts.md), [policy/seed](../helpdesk/docs/implementation/policy-seed.md), [rubric](../helpdesk/docs/implementation/annotation-rubric.md), [dataset manifest](../helpdesk/datasets/foundation-v1/manifest.json), [scenarios](../helpdesk/datasets/scenarios-v1/scenarios.json), [audit](../helpdesk/evidence/2026-11-05/P0-P1-foundation/artifact-check.json), [pytest](../helpdesk/evidence/2026-11-05/P0-P1-foundation/pytest.log), [verification](../helpdesk/evidence/2026-11-05/P0-P1-foundation/verification.json); chưa Git/commit | Nhãn test có bước authoring/validate ở P1, không phải nhãn mù; chưa reviewer thật, synthetic không đại diện doanh nghiệp. Case command/commit mới kiểm contract, chưa AT/DB PASS. Không chạy encoder, solver, DB hoặc đổi schema/lock/runtime; chưa P2-02 trở đi/G1. Giới hạn DB cũ INV-02 giữ nguyên | G0 đạt; P2-02 → P2-03 → P2-04 trong chặng NLP tiếp theo, dùng dev/validation đúng vai trò; test tiếp tục khóa. P4-01 đủ contract/config nhưng chưa triển khai trong chặng này |

| 05/11/2026 — tiếp tục chặng NLP | P2-02 → P2-03 → P2-04 | Tái kiểm G0/P0–P1, config/dataset/model/encoder hash trước triển khai; thêm preprocess/token guard, NPZ reference cache 50×384, max-reference/category margin, analyze contract-v1; skill/rule evidence, policy priority/estimate/SLA, effective hash và information gate. Sửa một Critical false positive trên dev (nghi↔nghiệp), giữ dev-v1; source/rule/reference dev-v2 cố định sang validation. Grid 12 ngưỡng; chọn 0,75/0,12 theo protocol có trước validation: 4/40 qua gate, unsafe 0/4, Critical 2/2 review. 66 test PASS, 24 aggregate được kiểm lại độc lập; test không parse/predict, hash nguyên vẹn. MySQL thật READ ONLY/ROLLBACK: bảng/FK/index `[]`; không schema/seed | — (không đo giờ làm tập trung riêng) | NLP-P2-20261105-v1; [hồ sơ G1](../helpdesk/docs/implementation/nlp-service.md), [input audit](../helpdesk/evidence/2026-11-05/P2-02-04/input-audit.json), [validation/predictions/metrics](../helpdesk/evidence/2026-11-05/P2-02-04/validation-v1/summary.json), [candidate](../helpdesk/configs/nlp-candidate-v1.json), [pytest](../helpdesk/evidence/2026-11-05/P2-02-04/pytest-final.log), [artifact checks](../helpdesk/evidence/2026-11-05/P2-02-04/artifact-check.json), [verification](../helpdesk/evidence/2026-11-05/P2-02-04/verification.json); chưa Git/commit | NLP-QUAL-01: validation coverage chỉ 10%; zero error ở 4 mẫu không chứng minh an toàn. Synthetic single-annotator, 20 nhóm/40 mẫu; chưa reviewer độc lập. Không đổi rule/reference theo validation hoặc mở test. DB cũ chưa audit. P3 trở đi chưa triển khai | P2-02–04 DONE; G1 đạt chức năng theo mục 4, mang theo hạn chế chất lượng. Dừng trước P3 theo yêu cầu; nghiên cứu cải thiện chỉ trên dev ở version mới nếu được chọn, giữ test khóa đến P9 |

| 06/11/2026 — hoàn thiện engine độc lập | P3-01 → P3-02 → P3-03 → P3-04 → P3-05 | Đọc START_HERE/10/04 và baseline/capacity/SLA 05/09; hash P0-05/P1-04/P0–P2 còn hợp lệ, giữ 13 DONE. Thêm snapshot checks/filter, validator riêng, CP-SAT x/u/phút/slots, bounded M/U/V/z, SLA pair gate/projection/rebuild và đủ bốn baseline. Gold P1: 16 dispatch/review scenario × 14 lượt = 224, 0 hard violation; 17 solve/oracle PASS; thêm 40 batch random/oracle trong test. Random 10 seeds, 60 estimate sensitivity, 28 counterexample runs; full regression 196 PASS, source P3 cuối 132 PASS | — (không đo giờ tập trung riêng) | ENGINE-P3-20261106-v1; [hồ sơ](../helpdesk/docs/implementation/assignment-engine.md), [input audit](../helpdesk/evidence/2026-11-06/P3-01-05/input-audit.json), [gold/outcomes](../helpdesk/evidence/2026-11-06/P3-01-05/dev-final/summary.json), [oracle](../helpdesk/evidence/2026-11-06/P3-01-05/dev-final/oracle-checks.json), [phản ví dụ](../helpdesk/evidence/2026-11-06/P3-01-05/dev-final/development-counterexamples.json), [pytest full](../helpdesk/evidence/2026-11-06/P3-01-05/pytest-final.log), [pytest P3 cuối](../helpdesk/evidence/2026-11-06/P3-01-05/pytest-p3-final-source.log), [verification/hash](../helpdesk/evidence/2026-11-06/P3-01-05/verification.json); chưa Git/commit | Một assertion best_bound lúc đầu so float tuyệt đối bị sai số 7e-12, đã sửa tolerance, giữ log lỗi. ENGINE-QUAL-01: weighted objective có thể giảm raw count; soft objective + projection/rebuild có thể giảm cả weighted coverage so với greedy. Không sửa mô hình để né; synthetic dev chưa phải P9/doanh nghiệp. Tám case command/commit/reopen chưa PASS; không DB/API/worker/assignment commit. NLP/test cuối/policy/dependency giữ nguyên | P3-01–05 DONE, G2 đạt chức năng. Dừng trước P4 theo yêu cầu; khi được giao P4-01 đủ phụ thuộc; P5 chờ thêm P4-05, mang NLP-QUAL-01/ENGINE-QUAL-01 vào tích hợp và P9 |

| 06/11/2026 — tái kiểm P3 trước bàn giao P4 | Review P3-01–05; chưa triển khai P4 | Đối chiếu code với 04 và G2; chạy lại 132 test PASS, 16 gold scenario/224 lượt/0 hard violation, 17 oracle checks, 60 sensitivity và 28 counterexample runs. Hash 44 đầu vào P0–P2, 3 file holdout (chỉ hash), 5 config khóa, 7 source engine và 48 artifact P3 gốc đều khớp trước khi cập nhật tài liệu này | — (không đo giờ tập trung riêng) | [Review](../helpdesk/evidence/2026-11-06/P3-review-01/verification.json), [pytest](../helpdesk/evidence/2026-11-06/P3-review-01/pytest.log), [dev rerun](../helpdesk/evidence/2026-11-06/P3-review-01/dev/summary.json), [integrity trước cập nhật tài liệu](../helpdesk/evidence/2026-11-06/P3-review-01/integrity-before-doc-update.json) | Không phát hiện lỗi chặn G2; giữ NLP-QUAL-01/ENGINE-QUAL-01. Sửa riêng trạng thái P4-01 còn ghi thiếu P0-04–05 theo tiền kiểm cũ; không sửa evidence lịch sử, code, policy hoặc test | Giữ 18/51 DONE; P4-01 → P4-02 → P4-03 → P4-04 → P4-05 đủ hướng triển khai, dừng trước P5. G3/G4/G5 chưa nghiệm thu |

| 06/11/2026 — triển khai P4-01 | P4-01 | MySQL 8.4.13: migration p4_001–002, 21 bảng; seed không ghi đè; FK/active guard/history/dedupe/rollback PASS; cài mới, chưa audit DB cũ | — | [JUnit](../helpdesk/evidence/2026-11-06/P4-01-05/p401-final.xml) | Giữ NLP-QUAL-01/ENGINE-QUAL-01; chưa chạy P5; DB cũ chưa có kết nối | Tiếp tục task P4 theo thứ tự; dừng trước P5 |

| 06/11/2026 — triển khai P4-02 | P4-02 | Hash Argon2/JWT exp/issuer/audience; năm role và hợp quyền hiện hành; Own/Assigned/Dept, Admin và Manager không có quyền ticket mặc định; deactivate/thu hồi role PASS | — | [JUnit](../helpdesk/evidence/2026-11-06/P4-01-05/p402.xml) | Giữ NLP-QUAL-01/ENGINE-QUAL-01; chưa chạy P5; DB cũ chưa có kết nối | Tiếp tục task P4 theo thứ tự; dừng trước P5 |

| 06/11/2026 — triển khai P4-03 | P4-03 | Command chốt mutation/event/notification/response cùng transaction; replay/key reuse/stale/rollback/concurrency/state lock PASS; authorization trước cache; không inference trong transaction | — | [JUnit](../helpdesk/evidence/2026-11-06/P4-01-05/p403-p404-final.xml) | Giữ NLP-QUAL-01/ENGINE-QUAL-01; chưa chạy P5; DB cũ chưa có kết nối | Tiếp tục task P4 theo thứ tự; dừng trước P5 |

| 06/11/2026 — triển khai P4-04 | P4-04 | API skill xác nhận server-side, availability/capacity/version; workload từ assignment/status/remaining và ca/horizon; overload không nhận thêm, giữ owner; policy tạo version mới/activate immutable PASS | — | [JUnit](../helpdesk/evidence/2026-11-06/P4-01-05/p403-p404-final.xml) | Giữ NLP-QUAL-01/ENGINE-QUAL-01; chưa chạy P5; DB cũ chưa có kết nối | Tiếp tục task P4 theo thứ tự; dừng trước P5 |

| 06/11/2026 — triển khai P4-05 | P4-05 | Tạo/xem/bổ sung/comment/event API thật; ticket/job/CREATED/notification/response cùng transaction; revision/history/deadline/owner và lọc INTERNAL PASS; full regression 217 PASS, trong đó 19 P4 MySQL; chưa worker P5 | — | [JUnit](../helpdesk/evidence/2026-11-06/P4-01-05/regression-final.xml) | Giữ NLP-QUAL-01/ENGINE-QUAL-01; chưa chạy P5; DB cũ chưa có kết nối | Tiếp tục task P4 theo thứ tự; dừng trước P5 |

| 06/11/2026 — chốt bàn giao P4 | P4-01–05 | Hồi quy cuối 217 PASS (198 nền/NLP/engine + 19 P4 MySQL), schema/model không drift; ERD từ MySQL, HTTP process thật và role/workload Own/Dept PASS. Migration/seed chạy lại giữ dữ liệu/cấu hình đã sửa, API không khởi động worker | — | [Hồ sơ P4](../helpdesk/docs/implementation/p4-backend.md), [verification](../helpdesk/evidence/2026-11-06/P4-01-05/verification.json), [hồi quy cuối](../helpdesk/evidence/2026-11-06/P4-01-05/regression-final.xml) | NLP-QUAL-01/ENGINE-QUAL-01 OPEN; DB cũ chưa có connection; chưa P5/assignment commit/P6/G3+; cảnh báo TestClient/httpx không gây fail | 23/51 DONE; dừng trước P5. P5-01 đủ phụ thuộc P4-05/P2-04/P3-04; nhận P5 ở chặng tiếp theo |

| 06/11/2026 — tái kiểm P4 trước bàn giao P5 | Review P4-01–05; chưa triển khai P5 | Đối chiếu source/tiêu chí P4; hồi quy 217 PASS, gồm 19 P4 trên schema MySQL riêng; API process thật PASS cho sáu tài khoản demo. DB chính MySQL 8.4.13:3307, 21 bảng, p4_002, schema/model không drift, không trùng active owner; số dòng giữ nguyên trước/sau HTTP, schema test đã dọn hết. Hash 65 artifact P4, 7 source engine, 5 config và 3 holdout khớp trước cập nhật nhật ký này | — | [Review](../helpdesk/evidence/2026-11-06/P4-review-01/verification.json), [hồi quy](../helpdesk/evidence/2026-11-06/P4-review-01/pytest-native.xml), [DB/API](../helpdesk/evidence/2026-11-06/P4-review-01/runtime-audit.json), [integrity](../helpdesk/evidence/2026-11-06/P4-review-01/integrity-before-doc-update.json) | Lượt chạy hạn chế đầu bị treo tại HTTP và đã dừng; lượt chạy lại đầy đủ PASS, giữ cả log. Không sửa code/config hoặc ghi nghiệp vụ DB chính. Giữ NLP-QUAL-01/ENGINE-QUAL-01, cảnh báo TestClient và giới hạn audit DB cũ | P4 đủ bàn giao; giữ 23/51 DONE và G0/G1/G2; triển khai P5-01 → P5-05 khi được giao, dừng trước P6. G3/G4/G5 chưa nghiệm thu |

| 06/11/2026 — chốt quy chuẩn phiên làm việc và hướng chuyển đổi | Quản trị tài liệu; lập ARCH-01 | Đọc đầy đủ báo cáo mục 7–9, START_HERE/README và phần liên quan của kế hoạch/đặc tả; người dùng chốt kiến trúc đích, research là nguồn chuẩn và phê duyệt trước khi sửa. Cập nhật AGENTS workspace và file 10; thêm ARCH-01, D-01/D-02; giữ AGENTS mirror chỉ đọc | — (không đo giờ tập trung riêng) | GOV-ARCH-20261106-v1; [AGENTS](../../../AGENTS.md), [báo cáo mục 7–9](../outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md), quyết định mục 13 | Chưa move/refactor source, chạy DB/model/worker hoặc nghiệm thu lại test ứng dụng; 23/51 DONE và G0/G1/G2 giữ nguyên; ARCH-01 NOT_STARTED | Khi được giao ARCH-01: lập baseline/mapping, trình phạm vi file cho lát cắt đầu; P5 triển khai riêng theo dependency và cấu trúc đã chốt |

Ví dụ cách ghi đúng: “P5-04: batch hai ticket đã commit đúng tổng tải trên MySQL, log A; còn case hết ca trước commit”. Không ghi “đã làm backend 80%” khi không có bằng chứng tương ứng.

### 11.3. Mẫu bảng blocker và lỗi

| ID | Ngày mở | Task bị ảnh hưởng | Hiện tượng/cách tái hiện | Mức ảnh hưởng | Đã thử và bằng chứng | Hành động kế tiếp/người quyết định | Kết quả/ngày đóng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| INV-01 | 04/11/2026 | P0-02 | Máy có Node 22.14.0 và MySQL binary 8.0.43; file 09 chọn Node 24 LTS/MySQL 8.4. Venv pilot thiếu metadata các package ứng dụng/NLP PyTorch | Chưa đủ điều kiện nghiệm thu môi trường; không chặn kiểm kê | Quan sát ban đầu ở INV-20261104-v1; ngày 05/11 đã tạo venv riêng, Node 24.22.2 và MySQL 8.4.13 portable, smoke và lock trong ENV-20261105-v1 | P0-03 dùng runtime riêng đã kiểm; giữ nguyên runtime cũ và baseline | Đóng — 05/11/2026, P0-02 PASS |
| INV-02 | 04/11/2026 | P0-02, P4-01 | MySQL80 chạy nhưng chưa có kết nối/tài khoản/tên schema Helpdesk; không thể đọc Data. Chưa có SHOW CREATE TABLE/FK/index hoặc mẫu DB cũ | Giới hạn audit schema cũ; không kết luận DB không tồn tại, không chặn P0-01 | Quan sát ban đầu ở INV-20261104-v1. Ngày 05/11: DB mới `helpdesk_dev` trên MySQL 8.4.13:3307, SQLAlchemy/PyMySQL kết nối thật; Unicode/rollback/restart PASS, bảng nghiệp vụ `[]` trên riêng DB mới | P4-01 cài migration/seed vào DB mới; nếu có connection DB cũ, audit/backup clone trước mapping/migration. Không dùng DB mới để kết luận schema cũ | Gỡ chặn P0-02 — 05/11/2026; giới hạn audit DB cũ còn ghi nhận, không chặn P0-03 |
| PRE-01 | 05/11/2026 | P4/P5 | Contract/config, NLP G1, engine G2 và DB/auth/API nền nay đủ; worker/assignment commit chưa triển khai | P4 đã nghiệm thu, P5 đủ phụ thuộc nhưng ngoài phạm vi buổi này | [P4 verification](../helpdesk/evidence/2026-11-06/P4-01-05/verification.json); tiền kiểm cũ giữ nguyên lịch sử | P5-01 → P5-05 khi được giao; không dùng preflight cũ để kết luận thiếu contract/policy | Gỡ phần P4 — 06/11/2026; P5 NOT_STARTED |
| NLP-DEP-01 | 05/11/2026 | P2-02–04 | Ban đầu thiếu P0-04/P0-05/P1-03 sau khi encoder đã xong | FOUNDATION đã đủ đầu vào, tái kiểm P2 không còn thiếu phụ thuộc | [FOUNDATION audit](../helpdesk/evidence/2026-11-05/P0-P1-foundation/artifact-check.json), [P2 input audit](../helpdesk/evidence/2026-11-05/P2-02-04/input-audit.json); không lấy pilot hoặc test labels để tune | Không dùng kết luận thiếu đầu vào lịch sử cho chặng hiện tại | Đóng — 05/11/2026; P2-02–04 nay DONE và G1 có evidence |
| NLP-QUAL-01 | 05/11/2026 | Chất lượng NLP ứng viên trước P9/integration | Validation 4/40 (2 nhóm) qua gate ở 0,75/0,12, 36 review; routed category 6/36, raw top specialist 23/34. Ngưỡng 0,65/0,12 nhận 7 nhưng 1 lỗi skill; 0,45/0,03 nhận 27 nhưng 13 unsafe | Hạn chế chất lượng, không chặn G1 chức năng theo tiêu chí đã chốt; chưa thể kết luận hữu ích/an toàn vận hành từ 0/4 error | [Grid/predictions](../helpdesk/evidence/2026-11-05/P2-02-04/validation-v1/threshold-grid.csv), [diagnostics](../helpdesk/evidence/2026-11-05/P2-02-04/validation-v1/errors.json), [giải thích denominator](../helpdesk/docs/implementation/nlp-service.md); giữ ngưỡng bảo thủ và review, không sửa rule theo validation hoặc mở test | Mang limitation vào tích hợp/báo cáo. Nếu cải thiện, tạo version mới từ dev, giữ lịch sử và protocol; test chỉ sau P9-01. Không đổi max-reference/model/scope trong buổi này | OPEN — đã chọn candidate chức năng, chất lượng khái quát hóa chưa đạt mức vận hành |

| ENGINE-QUAL-01 | 06/11/2026 | Chất lượng engine trước P9/integration | Hai phản ví dụ dev: CP 2/5 weight 18/21 vs greedy 4/5 weight 12/21; CP + SLA projection/rebuild 1/2 weight 3/6 vs RR/Least 2/2 weight 6/6 | Tradeoff và giới hạn hậu kiểm; không vi phạm hard constraints/tiêu chí chức năng G2, chưa kết luận chất lượng vận hành | [Input/outcomes](../helpdesk/evidence/2026-11-06/P3-01-05/dev-final/development-counterexamples.json), [phân tích](../helpdesk/docs/implementation/assignment-engine.md); không thêm deadline hard constraint/strict priority, không đổi baseline | Mang vào P9 và báo cáo; giữ mô hình 04/09, không lấy OPTIMAL của một batch làm bằng chứng tối ưu toàn pipeline sau projection | OPEN — G2 chức năng đạt, chất lượng so baseline có trường hợp kém |

Lỗi chặn invariant: trùng owner, vượt capacity do giao mới, sai quyền, mất ticket/job, reset SLA hoặc nghiệm sai được commit. Lỗi chặn demo: luồng chính không hoàn tất, cài mới không chạy, worker không phục hồi. Các lỗi này phải được xử lý trước G4/G6 tương ứng; lỗi trình bày nhỏ có thể ghi để xử lý sau.

### 11.4. Cách lưu bằng chứng trong repository ứng dụng

```text
docs/implementation/inventory.md
docs/implementation/contracts.md
evidence/YYYY-MM-DD/TASK-ID/       # log, request/response, DB queries, ảnh nếu cần
experiments/runs/RUN-ID/          # manifest, locked config, predictions, outcomes, metrics
docs/test-report.md               # AT: expected/actual/PASS/FAIL/evidence
docs/runbook.md                   # cài mới, seed, start/stop, demo, backup/restore
```

Đây là cấu trúc đích để tạo dần, không phải yêu cầu dựng thêm một hệ thống quản lý. Lưu dữ liệu đủ tái lập và được phép dùng; không lưu token, mật khẩu hoặc secret. Đường dẫn trong nhật ký phải trỏ được tới artifact hoặc commit cụ thể. Evidence ứng dụng khác với file nghiên cứu đồng bộ trong `sources/`, vốn phải giữ chỉ đọc.

## 12. Workflow viết báo cáo và kịch bản demo

### 12.1. Viết theo phần vừa có bằng chứng

| Khi thực hiện | Nội dung viết/cập nhật ngay | Khi nào hoàn thiện |
| --- | --- | --- |
| P0–P1 | Chương 1: vấn đề, scope, mục tiêu và giả định; Chương 3: actor/UC/policy/data rubric | Chốt thuật ngữ sau G0; không dựng số liệu khảo sát |
| P2–P3 | Chương 2: embedding/CP-SAT; Chương 3: pipeline, constraints, objective và giới hạn | Đồng bộ công thức/contract sau G1/G2 |
| P4–P7 | Chương 3: ERD/sequence/state; Chương 4: cài đặt và ảnh chức năng thật | Đổi sơ đồ nếu code đã thay qua quyết định hợp lệ |
| P8 | Chương 4: kiểm thử quyền/concurrency/recovery và bảng nghiệm thu | Ghi expected/actual/evidence sau G4 |
| P9 | Chương 4: dataset/protocol/baseline/kết quả; Chương 5: kết luận và giới hạn | Sau G5, không thay bảng bằng số ước đoán |
| P10 | Rà soát toàn báo cáo, tài liệu tham khảo, hướng dẫn, slide | Bản giao cùng version ứng dụng/experiment |

### 12.2. Kịch bản demo cuối, dùng seed reset được

| Thứ tự | Câu chuyện cần chứng minh | Bằng chứng/điều cần nhìn thấy |
| --- | --- | --- |
| 1 | Ticket tiếng Việt rõ được tự giao và xử lý đến đóng | NLP/solver thật, assignment AUTO, event và lifecycle; không Supervisor duyệt thường |
| 2 | Hai ticket cạnh tranh kỹ năng hiếm | Snapshot/capacity rõ; batch giao hợp lệ theo kịch bản file 04; không hardcode người nhận |
| 3 | Mô tả mơ hồ hoặc Critical | Reason/blocker và alert; Supervisor sửa/validate hoặc giao thủ công theo đúng route |
| 4 | Không đủ capacity rồi nguồn lực được giải phóng | QUEUED có reason, resource review không chặn retry; tự giao sau khi đủ điều kiện |
| 5 | Technician unable và giao lại | Old/new cùng transaction; người không hợp lệ bị từ chối, owner cũ vẫn còn |
| 6 | Resolve rồi requester yêu cầu xử lý lại | Pending reopen, chặn close; IT xác nhận estimate mới và resume/reassign; hạn không reset |
| 7 | SLA warning và tính nhất quán | Risk/breach có nhãn đúng; minh họa idempotency/stale/restart bằng test/log thay vì phá demo trực tiếp |
| 8 | Kết quả nghiên cứu | Ba tầng đánh giá, bốn baseline, count/denominator, trường hợp hơn/tương đương/kém và giới hạn mô phỏng |

Khởi động từ dữ liệu seed và đồng hồ demo đã chuẩn bị, không sửa dữ liệu đột xuất để né ngoại lệ. Kịch bản quá dài thì tách demo live và phần minh chứng bằng log; không bỏ nội dung nghiên cứu chỉ để trình diễn nhiều màn hình.

## 13. Quy tắc thay đổi sau khi đã chốt

Không mở lại phạm vi vì sở thích trình bày/code. **Research đã duyệt là nguồn chuẩn; không tự ý tạo/sửa/format/rename/move/xóa file hoặc dùng công cụ có tác dụng ghi khi chưa có sự đồng ý của người dùng về phạm vi file/thao tác.** Routine implementation như tên hàm, tách file, thêm validation chỉ thực hiện trong phạm vi đã được giao và cho phép; không phải ngoại lệ cho phép sửa mọi file. Đã có phê duyệt rõ thì không hỏi lặp lại từng lệnh trong cùng phạm vi.

Thay đổi actor, lifecycle/quyền, contract/schema, objective/hard constraints, SLA/policy, auto/review, công nghệ/process, dữ liệu/protocol, dependency hoặc kiến trúc D-01 phải trình lý do/bằng chứng, file/mục hiện tại, phương án, affected tasks/files/tests/hash, kiểm chứng và cách khôi phục; **đợi người dùng phê duyệt trước khi sửa nghiên cứu hoặc hiện thực khác baseline**. Code khác chuẩn hoặc test fail không tự cho phép đổi đặc tả. Thiếu quyền cập nhật file 10 thì trình proposal trong trao đổi, không tự ghi bản chờ duyệt vào tài liệu. Im lặng, hết thời gian chờ hoặc nhãn PENDING_APPROVAL không phải phê duyệt; trong lúc chờ chỉ làm phần độc lập đã được phép.

Sau khi được phép, ghi decision dưới đây và đồng bộ đúng phạm vi; không mở rộng một quyết định tổ chức folder thành quyền đổi nghiệp vụ/solver hoặc triển khai chặng chưa được giao. Cập nhật trạng thái/nhật ký cuối buổi cũng phải nằm trong quyền ghi đã đồng ý; nếu chưa có, bàn giao diff để duyệt.

| Decision ID/ngày | Vấn đề và bằng chứng | Quyết định | Task/file/test bị ảnh hưởng | Người chốt | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| D-00 — 28/10/2026 | Người thực hiện xác nhận chốt bộ Markdown đã thảo luận | Dùng 00–05 và 09 làm baseline theo phạm vi đã trao đổi; dùng kế hoạch này để triển khai; 07/lab 10 chưa nhập vào mô hình chính | P0–P10; giữ scope PoC một ứng dụng + một worker + MySQL | Người thực hiện trong cuộc trao đổi | CONFIRMED |
| D-01 — 06/11/2026 | Người dùng yêu cầu đọc toàn bộ báo cáo mục 7–9 và xác nhận đó là quyết định đã chốt | Tiếp nhận mục 7–9 báo cáo làm phụ lục quy chuẩn tổ chức mã nguồn: modular monolith theo nghiệp vụ, mapping và chuyển dần; thay phần folder file 09 mục 4, giữ các quy tắc nghiệp vụ/contract/stack/solver/data/test hiện hành. Thêm ARCH-01 bắt buộc, chưa triển khai refactor | ARCH-01; P5/P6/P7 theo cấu trúc đích; AGENTS workspace, mục 1/2.3/3/5/9/11/13 file 10; không sửa báo cáo gốc hay 00–09 trong phiên này | Người dùng xác nhận trực tiếp trong yêu cầu hiện tại | CONFIRMED |
| D-02 — 06/11/2026 | Người dùng yêu cầu research là giá trị chân lý, cần báo và đợi duyệt khi phát sinh thay đổi | Mỗi phiên đọc tài liệu theo AGENTS; chỉ ghi file trong phạm vi được đồng ý. Khác baseline hoặc ngoài phạm vi phải trình tác động và đợi phê duyệt; không tự sửa file nghiên cứu hoặc ghi proposal chưa được phép vào kế hoạch | Mọi task và tài liệu/source/artifact; AGENTS workspace, mục 2.3/13 file 10. Yêu cầu hiện tại cho phép cập nhật AGENTS và kế hoạch, không tự triển khai ARCH-01/P5 | Người dùng xác nhận trực tiếp trong yêu cầu hiện tại | CONFIRMED |

Mỗi thay đổi được chấp nhận phải sửa đồng thời đặc tả liên quan, DTO/API/schema nếu có, expected outcome và protocol/baseline bị ảnh hưởng. Lưu bản kết quả cũ với version cũ; không sửa lịch sử để trông như thiết kế mới đã tồn tại từ đầu.

## 14. Điều kiện kết thúc dự án

Dự án được coi hoàn thành khi G4, G5 và G6 đều có bằng chứng; source/frontend/backend/model setup/schema/seed chạy được từ bản bàn giao; quyền, owner, capacity, queue, reassign/reopen/SLA đúng baseline; có thực nghiệm trả lời các RQ; báo cáo, slide và hướng dẫn khớp bản cài đặt. Phần chưa làm và giới hạn được ghi trung thực.

Không cần hoàn thành O-01–03 để hoàn thành lõi và nghiên cứu. Không coi một solver script, một model chạy được, tỷ lệ task DONE hoặc mốc 70% chức năng là toàn bộ chuyên đề. Sau mỗi buổi, quay lại mục 1 để dự án luôn có một bước tiếp theo cụ thể.
