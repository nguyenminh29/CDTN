# Chương 1. Mở đầu

## 1.1. Bối cảnh và vấn đề nghiên cứu

Yêu cầu hỗ trợ CNTT nội bộ thường được mô tả bằng ngôn ngữ tự nhiên, trong khi quyết định phân công cần thông tin có cấu trúc: vấn đề thuộc nhóm nào, cần kỹ năng gì, mức ảnh hưởng và khẩn cấp ra sao, người nào còn khả năng nhận việc. Khi nhiều yêu cầu đến gần nhau, chọn người cho từng ticket riêng lẻ có thể làm mất cơ hội xử lý một ticket khác cần kỹ năng hiếm. Vì thế, bài toán của chuyên đề gồm hai quyết định liên quan: chuyển mô tả thành thông tin đủ tin cậy, và phân bổ một nhóm yêu cầu trong giới hạn năng lực và lượng việc đã cam kết.

Bối cảnh trên là mô hình nghiên cứu được xác định trong [research 01, mục 2A](../../../research/01_Nghiep_vu_Use_Case_UI_UX.md). Chuyên đề chưa có khảo sát vận hành tại một doanh nghiệp, số ticket mỗi ngày, thời gian lao động trước/sau hoặc nhãn sự cố được nhiều chuyên gia độc lập xác nhận. Không gán những bất cập giả định cho một đơn vị cụ thể. Các baseline thuật toán cũng không đại diện mặc nhiên cho cách làm thủ công của doanh nghiệp.

Tên đề tài là **“Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc”**. Hệ thống hỗ trợ quyết định giao việc và quản lý trách nhiệm xử lý; kết quả phân loại không phải chẩn đoán nguyên nhân gốc, và assignment không phải cam kết rằng sự cố sẽ được khắc phục đúng hạn.

## 1.2. Mục tiêu và đóng góp trong phạm vi chuyên đề

Mục tiêu thứ nhất là xây dựng một prototype hoạt động xuyên suốt từ tiếp nhận tiếng Việt, phân tích, policy/gate, phân công theo batch đến xử lý và xác nhận kết quả. Ticket thường đủ điều kiện được tự giao. Khi thông tin không đủ, có Critical, thiếu nguồn lực hoặc phát sinh unable/reopen, Supervisor có một tuyến can thiệp được kiểm tra quyền và lưu dấu vết.

Mục tiêu thứ hai là giữ các điều kiện bắt buộc xuyên suốt mọi đường ghi: một owner hiệu lực, đủ kỹ năng tối thiểu, tài khoản/role và ca làm hợp lệ, tổng phút và active slots không vượt giới hạn khi giao mới. Correction, retry, reassign và restart phải giữ cùng nguyên tắc; một proposal hợp lệ ở thời điểm chụp snapshot có thể không còn hợp lệ lúc commit.

Mục tiêu thứ ba là đánh giá phương pháp với nguồn dữ liệu, cấu hình và mẫu số rõ ràng. Ba tầng NLP độc lập, engine dùng gold và pipeline/SLA mô phỏng được báo riêng. Đóng góp của chuyên đề nằm ở việc cụ thể hóa mô hình, tích hợp giao dịch và phục hồi, xây bộ kiểm chứng và phân tích kết quả có đối chứng. Việc sử dụng Sentence Transformers, OR-Tools, FastAPI hoặc MySQL không được nhận là phát minh thuật toán/thư viện mới.

## 1.3. Câu hỏi nghiên cứu

**Bảng 1.1. Câu hỏi, loại bằng chứng và giới hạn cần kiểm tra.** Nguồn: [research 00, mục 1.1](../../../research/00_Muc_luc_va_Doi_chieu_BM02.md); mapping kết quả cuối ở [Chương 5](05-ket-luan.md).

| Mã | Câu hỏi | Cách kiểm chứng đã dùng |
| --- | --- | --- |
| RQ-01 | NLP pretrained có chuyển mô tả tiếng Việt thành category và skill đủ dùng cho điều phối không? | Routed category accuracy, macro-F1, skill exact/micro-F1, support và lỗi trên synthetic holdout đã khóa |
| RQ-02 | Gate score/margin đánh đổi coverage tự động và lỗi đầu vào thế nào? | Chọn ngưỡng trên validation; giữ cố định trước holdout; báo auto/review, selective error và unsafe pass cùng mẫu số |
| RQ-03 | Batch có lợi khi kỹ năng chồng lấn và capacity hữu hạn không? | Engine development gold và bốn baseline cùng snapshot; rare-skill, weighted/raw coverage, mọi trường hợp hơn/bằng/kém |
| RQ-04 | Skill, tải sau giao và SLA risk thay đổi phương án thế nào? | Phân tích cấu hình frozen và counterexamples; chưa có controlled component ablation để tách tác dụng nhân quả |
| RQ-05 | Can thiệp Helpdesk giải quyết ngoại lệ mà giữ nhất quán không? | Evidence chức năng review/correction/manual assign/reassign/reopen, SQL/rollback/replay; tách khỏi mô phỏng không can thiệp |

Giả thuyết nghiên cứu là phân công theo batch có thể tạo lợi ích trong một số cấu hình nguồn lực. Chuyên đề không đặt giả thuyết OR-Tools luôn thắng mọi baseline hoặc mọi metric. Bằng chứng kết quả thấp và phản ví dụ là một phần của câu trả lời nghiên cứu, không bị loại vì không thuận lợi.

## 1.4. Đối tượng và phạm vi

Đối tượng là một bộ phận IT nội bộ với năm vai trò: Requester, Technician, Helpdesk/Supervisor, IT Manager và System Administrator. Một tài khoản có thể mang nhiều role; quyền có hiệu lực là hợp các capability hiện hành nhưng vẫn chịu phạm vi tài nguyên. NLP, solver, worker và DB là thành phần bên trong hệ thống.

Một ticket là một đơn vị điều phối, có một bộ yêu cầu kỹ năng, một estimate và tối đa một technician phụ trách chính. Duration, skill rubric, priority/SLA và nguồn lực demo là dữ liệu giả lập có version. Engine quyết định nhận thêm việc trong horizon hiện tại; không lập lịch chi tiết nhiều ca, không tự đổi assignment đang hiệu lực và không thêm deadline hard constraint của lab ngoài baseline.

Lõi gồm tiếp nhận, phân tích local pretrained, policy/gate, CP-SAT, persistence, lifecycle, ngoại lệ, SLA warning và quản trị tối thiểu. KB, Vendor và UI nâng cao không được coi là đã triển khai chỉ vì có trong thiết kế. Không đưa fine-tuning, LLM/RAG, chatbot, vector database, đa kênh hay quy trình ITSM đầy đủ vào kết quả của chuyên đề.

Phạm vi chứng minh ứng dụng hiện tại là môi trường kiểm thử/diễn tập riêng. `WorkerConfig` và các service dispatch/lifecycle/reassign có guard schema `helpdesk_p5_test_[a-f0-9]{12}` trên MySQL loopback cổng 3307. Kết quả chức năng tại P8-04 không tự chứng minh cài đặt production hoặc khả năng vận hành tại doanh nghiệp.

## 1.5. Phương pháp và bảo toàn bằng chứng

Chuyên đề sử dụng phân tích yêu cầu và invariant; mô hình hóa embedding/reference matching và bài toán phân công có ràng buộc; hiện thực một modular monolith chuyển đổi dần; kiểm thử unit/contract và MySQL/API/UI/worker; thực nghiệm ba tầng với cấu hình khóa. Dataset được tách theo nhóm incident/paraphrase để hạn chế leakage, thay vì chỉ chia ngẫu nhiên từng câu.

Các số đo trong báo cáo lấy từ P9-05 đã seal, dẫn ngược tới raw/metrics và manifest P9-02/P9-03/P9-04. Không chạy lại model/solver/simulation hoặc điều chỉnh ngưỡng sau khi xem kết quả để viết báo cáo. Kết quả chức năng lịch sử và kiểm tra tài liệu mới của P10-01 được phân biệt. Số dòng export, số seed và số mapping không được biến thành số sự cố độc lập.

G5 được người dùng nghiệm thu ngày 20/11/2026 ở mức **có kết quả nghiên cứu được kiểm chứng theo điều kiện file10**, cùng đầy đủ giới hạn P9-05. G6 cần cài mới/restore, bản đóng gói và diễn tập từ bản giao; việc có bản nguồn báo cáo chưa hoàn thành những yêu cầu đó.

## 1.6. Bố cục báo cáo

Chương 2 trình bày nền tảng embedding, gate, CP-SAT, transaction và phương pháp đánh giá. Chương 3 cụ thể hóa actor/quyền, lifecycle, kiến trúc hiện trạng so với đích D-01, contract và ERD vật lý. Chương 4 mô tả cài đặt, kiểm thử và ba tầng kết quả từ artifacts đã seal. Chương 5 kết luận từng RQ, nêu phần đạt/chưa đạt và hướng phát triển gắn với bằng chứng còn thiếu. [References](references.md) phân biệt tài liệu kỹ thuật bên ngoài, nguồn thiết kế nội bộ và artifact thực nghiệm.
