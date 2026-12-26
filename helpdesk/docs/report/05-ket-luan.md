# Chương 5. Kết luận và hướng phát triển

## 5.1. Kết quả xây dựng và giá trị nghiên cứu

Chuyên đề đã cụ thể hóa và hiện thực chuỗi tiếp nhận → phân tích local pretrained → policy/gate → batch CP-SAT → revalidation/atomic commit → technician xử lý → requester xác nhận, kèm tuyến ngoại lệ. Evidence G4/P8-04 chứng minh chức năng qua MySQL/API/UI/worker trên schema test riêng, với 29 AT mapping, sáu gate bắt buộc và rubric 75/100. Đây là bằng chứng chức năng lịch sử, không phải một lần kiểm thử lại ứng dụng trong P10-01, và không phải mức accuracy hoặc điểm chất lượng vận hành.

Nghiên cứu đã khóa cấu hình, thực hiện ba tầng đánh giá, giữ bốn baseline cùng điều kiện, xuất raw/metrics/errors và kiểm aggregation/provenance. Ngày 20/11/2026, người dùng nghiệm thu G5 ở mức **có kết quả nghiên cứu được kiểm chứng theo điều kiện file10**, với đầy đủ giới hạn P9-05. Kết quả này xác nhận độ minh bạch và khả năng kiểm tra các phép đo; nó không biến kết quả thấp thành chất lượng đạt vận hành.

Đóng góp là mô hình và tích hợp cụ thể, protocol bảo toàn invariant, bộ dữ liệu/kịch bản giả lập có version, công cụ đánh giá và phân tích những điều kiện phương pháp hữu ích hoặc bất lợi. Chuyên đề không nhận các thư viện nền là đóng góp mới, không tuyên bố cải thiện thời gian lao động hay SLA tại doanh nghiệp khi chưa có dữ liệu đó.

## 5.2. Kết luận theo từng câu hỏi nghiên cứu

Quy ước nguồn N/E/P/F và bảng chi tiết ở [Chương 4](04-cai-dat-thuc-nghiem.md). Mọi tỷ lệ dưới đây giữ cohort/statistical unit gốc, không cộng các tầng thành một tập kiểm thử lớn hơn.

**Bảng 5.1. Bằng chứng đạt được, phần chưa đạt và giới hạn trả lời RQ.** Nguồn: [RQ crosswalk đã seal P9-05](../../evidence/2026-11-20/P9-05/runs/P9-05-20261120-aggregate-02/rq-crosswalk.json).

| RQ | Bằng chứng đạt được | Phần còn thiếu và kết luận trong phạm vi |
| --- | --- | --- |
| RQ-01 | N: routed accuracy 7/60; defined 7/56; macro-F1 0,1236897275 trên sáu lớp/support56; skill micro-F1 10/59 = 0,1694915254, recall5/54; auto5/60 | Pipeline NLP chạy được nhưng coverage/recall thấp. Chưa chứng minh đủ dùng cho tự động hóa rộng hoặc dữ liệu doanh nghiệp; NLP-QUAL-01 OPEN |
| RQ-02 | N ở ngưỡng frozen0,75/0,12: auto5/60, review55/60, selective error0/5, unsafe pass0/10. Có validation grid lịch sử trước holdout | Chỉ một operating point đã kiểm trên holdout; chưa có đường cong/hiệu ứng nhân quả holdout hoặc bằng chứng an toàn với support lớn. Chi phí55review chưa được đo bằng lao động con người |
| RQ-03 | E development rare-skill: OR2/2, RR/Least/Skill1/2; suite ORweighted51/85 nhưng raw11/26, so RR/Least45/85 và13/26. P mọi method cùng5/60 assigned và53/58 missed | Có lợi có điều kiện, chưa có ưu thế phổ quát hoặc engine holdout độc lập. Counterexample projection có OR1/2 so RR/Least2/2. ENGINE-QUAL-01 OPEN |
| RQ-04 | Cấu hình frozen, fit/load/status và hai counterexamples cho thấy tradeoff; 576 comparison rows mô tả hơn/bằng/kém/N/A theo từng metric | **Thiếu controlled ablation** skill/load/risk hoặc alpha/beta/gamma. Không tách được đóng góp nhân quả của từng thành phần; không chọn lại trọng số bằng kết quả đã xem |
| RQ-05 | F:10 AT/19 mapping tới assertion/test PASS lịch sử cho review/correction/override/reassign, fresh recheck, rollback/audit/replay/reopen | Chứng minh hành vi chức năng trong test runtime, chưa đo hiệu quả người điều phối. P là NO_MANUAL_INTERVENTION,55review giữ đến cuối; không dùng functional PASS để giả định can thiệp làm SLA tốt hơn |

Đối với RQ-01, 7/56 skill exact còn gồm hai mẫu OTHER có tập skill rỗng. Precision5/5 không bù cho49 gold skill instances bị thiếu. Các lỗi route OTHER ở HARDWARE, SOFTWARE, ACCOUNT_ACCESS và EMAIL_COLLAB cho thấy điểm nghẽn thông tin/coverage; báo cáo giữ routed metric chính thức và không thay bằng raw top specialist.

Đối với RQ-02, gate bảo thủ giảm tự động nhận nhầm trên tập được chọn nhỏ, đồng thời đẩy phần lớn mẫu sang review. `0/5` selective error và `0/10` unsafe pass là các quan sát có mẫu số hữu hạn, chưa là bảo đảm an toàn. Holdout đã được xem; mọi cải thiện sau đó cần version/protocol và đánh giá độc lập mới được duyệt.

Đối với RQ-03/RQ-04, weighted coverage tốt hơn có thể đi cùng số ticket giao thấp hơn. Ở case weighted-vs-raw, OR2/5 nhưng18/21 weight, còn greedy4/5 nhưng12/21. Ở projection-loss, solve OPTIMAL từng attempt vẫn đưa ra kết quả cuối kém RR/Least. Fit chỉ trên assignments và util thấp do ít giao cũng có thể gây hiểu nhầm nếu bỏ coverage. Không gộp các metric thành một nhãn “thắng” tổng thể.

Đối với RQ-05, giữ owner đến khi reassign thành công và giữ deadline qua reopen là các thuộc tính được kiểm. Chúng không chứng minh owner cũ đang đủ nguồn lực để xử lý hay mọi ngoại lệ đã hết tồn đọng. SLA mô phỏng53/58 phản ánh cohort/protocol không can thiệp; nó không phủ định khả năng chức năng của thao tác manual, cũng không dự đoán kết quả khi Supervisor thực sự làm việc.

## 5.3. Giới hạn dữ liệu, phép đo và triển khai

Dataset synthetic do cùng tác giả xây dựng và gán nhãn theo rubric; 60 mẫu NLP thuộc30 nhóm tương quan. Không có dữ liệu vận hành ngoài tổ chức, nhãn nhiều chuyên gia hoặc ước lượng bất đồng annotator. Development engine suite gồm16 scenario và2 counterexample đã biết; nó đã tham gia phát triển nên chưa là engine holdout mới. Pipeline tái dùng predictions của NLP holdout, không cung cấp một lần đánh giá NLP độc lập thứ hai.

Mô phỏng dùng duration/deadline tổng hợp, zero NLP delay, ca lặp, xử lý tuần tự không preempt và không can thiệp thủ công. Thiếu deadline2/60 và duration6/60 được báo riêng, không impute thành công. 55 pending không bị bỏ khỏi cohort hoặc coi waiting bằng0. Seed variation đo lựa chọn thuật toán trên cùng dữ liệu; runtime trên môi trường pin không chứng minh throughput, khả năng mở rộng hoặc hiệu quả production.

**NLP-QUAL-01 OPEN** phản ánh coverage/recall và khả năng khái quát hóa còn thấp. **ENGINE-QUAL-01 OPEN** phản ánh tradeoff raw/weighted và mất coverage sau projection/rebuild. `0 hard violations` trên các outcome đã kiểm không giải quyết hai giới hạn chất lượng này.

**INV-02** tiếp tục ghi nhận chưa audit schema/dữ liệu Helpdesk DB cũ. Metadata/migration và evidence DB mới không cho phép suy DB cũ không tồn tại hoặc có thể migrate an toàn. **ARCH-01 IN_PROGRESS** tiếp tục phản ánh chuyển đổi tổ chức chưa hoàn tất: compatibility, model tập trung, `nlp/`, `assignment/`, test/scripts còn phần chưa chuyển. Không tô sơ đồ đích thành hiện trạng.

Các service và worker còn guard exact test schema; G4 không tự chứng minh triển khai production. P10-01 không khởi động DB/API/worker/model, không rerun thực nghiệm, không kiểm clean install/restore. Bản này là nguồn Markdown, chưa là Word/PDF theo mẫu trường hoặc bản nộp được đóng gói.

## 5.4. Hướng phát triển có căn cứ

Ưu tiên nghiên cứu tiếp theo là tạo phiên bản dữ liệu/reference/rule từ dev với rubric tốt hơn, nhiều người gán nhãn và dữ liệu thực được phép dùng. Cần đo lỗi theo lớp, ambiguity/OOD và chi phí review trước khi lựa chọn ngưỡng. Do holdout đã xem, việc đánh giá cải tiến phải dùng protocol và tập độc lập mới; không tinh chỉnh trên cohort60 hiện tại.

Với engine, cần một tập đánh giá độc lập và controlled ablation skill/load/risk để trả lời đầy đủ RQ-04. Nếu cân nhắc thay mục tiêu, trọng số hoặc cơ chế SLA, phải mô tả tác động lên weighted/raw coverage, oracle và baseline; giữ phiên bản cũ cùng counterexamples. Chưa có căn cứ để tự đổi sang ưu tiên tuyệt đối, deadline hard constraint hoặc lập lịch nhiều ca.

Với human-in-the-loop, một protocol chung về review delay, tỷ lệ xử lý và quyết định manual cho mọi algorithm sẽ cho phép đo tác động downstream. Cần phân biệt giả định mô phỏng can thiệp với quan sát người dùng thực. Với triển khai, tiếp tục ARCH-01 theo lát cắt giữ hành vi; audit DB cũ chỉ khi có quyền truy cập và backup/clone được duyệt.

## 5.5. Phần bàn giao còn lại

Theo [file10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md), **P10-02** là thử cài mới, seed, model cache, migration và backup/restore trong môi trường sạch/DB thử. **P10-03** là đóng gói source, data/config, hướng dẫn và bản nộp, phụ thuộc P10-01/P10-02. P10-04 là slide, diễn tập và rà soát từ bản giao. Phạm vi đề nghị P10-02 nằm trong [hồ sơ P10-01](../implementation/p10-report.md); các task này cần phê duyệt riêng và chưa được thực hiện trong báo cáo. G6 chưa nghiệm thu.
