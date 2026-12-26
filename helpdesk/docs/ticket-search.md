# Tra cứu cách xử lý ticket cũ

Trên màn Requester, Kỹ thuật viên hoặc Supervisor, chọn **Tra cứu cách sửa**
ở menu bên trái, nhập từ khóa rồi bấm **Tìm kiếm**.
Có thể tìm theo mã ticket, tiêu đề, mô tả hoặc giải pháp. Từ khóa rỗng
liệt kê ticket đã xử lý trong quyền xem. Mỗi trang có 10 kết quả.

Chỉ lấy trạng thái RESOLVED/CLOSED có solution khác rỗng. Kết quả hiển thị
mô tả, giải pháp đã ghi và thời điểm xử lý. Đây là tìm chuỗi từ khóa,
không phải gợi ý ngữ nghĩa hay tự học từ lịch sử.

Quyền tra cứu: Requester chỉ xem ticket của mình; Supervisor có quyền
read_dept xem trong bộ phận. Technician có quyền riêng ticket.search_resolved_team
để tra cứu cả đội qua GET /api/v1/resolved-ticket-history, chỉ đọc ticket
RESOLVED/CLOSED có solution. Kết quả giới hạn id/code/title/description/
solution/ticket_status/resolved_at, không công khai danh tính, bình luận,
event hoặc thông tin review. Quyền xem chi tiết, bình luận, event và sửa
vẫn dựa vào assignment/quyền cũ; không cấp ticket.read_dept cho Technician.

API GET /api/v1/tickets thêm q (tối đa 200 ký tự), resolved_only (mặc định
false). Các bộ lọc và phân trang hiện có vẫn áp dụng cùng quyền truy cập.
Ký tự % và _ được tìm nguyên văn; truy vấn dùng tham số ràng buộc.
Không thay schema, seed, NLP, policy hoặc candidate hash.

Kiểm chứng: 62 unit/lifecycle tests PASS (5 test tìm kiếm mới), frontend
build PASS; 35 kiểm tra API với MySQL hiện hữu theo quyền tài khoản PASS,
chỉ SELECT; kiểm tra tham số quá dài và page=0 trả 422. Chưa kiểm tra
trực quan qua trình duyệt hoặc benchmark dữ liệu lớn.

Bổ sung quyền lịch sử đội: 65 unit/lifecycle tests PASS, TypeScript PASS.
Kiểm tra API/MySQL chỉ đọc với 5 Technician PASS; 28 ticket ngoài phạm vi
chi tiết bị chặn ở cả detail/comments/events; 4 tài khoản khác bị từ chối
quyền endpoint mới. Endpoint chỉ GET, POST trả 405. Candidate hashes giữ nguyên.

## Gợi ý tự động khi kỹ thuật viên mở chi tiết

Khối Ticket tương tự đã xử lý tự truy vấn GET
/api/v1/tickets/{id}/similar-resolved (mặc định 5 kết quả, tối đa 10).
Cần quyền ticket.search_resolved_team và quyền xem ticket nguồn hiện tại;
đoán ID ticket khác không vượt được kiểm tra quyền nguồn.

Thuật toán v1 (được thay thế bằng v2 bên dưới): dùng tối đa 16 từ khóa phân biệt từ tiêu đề trước, mô tả sau; bỏ từ phổ biến,
chuẩn hóa Wi-Fi/Wi Fi/WiFi. Xếp hạng theo số từ trùng (tiêu đề trọng số 3,
mô tả trọng số 1), sau đó thời điểm xử lý và ID. Không dùng NLP/embedding,
không đưa phần trăm độ chắc chắn; cùng từ khóa có thể khác nguyên nhân.
Không có từ khóa/kết quả thì hiển thị rỗng. Loại chính ticket nguồn,
trạng thái chưa xử lý và solution rỗng. Dữ liệu trả về giữ giới hạn của
tra cứu lịch sử đội; không có nút sửa hoặc tự chép giải pháp vào ticket mới.

Kiểm chứng bổ sung: 69 unit/lifecycle tests PASS; MySQL/API chỉ đọc có
11 kiểm tra nguồn hợp lệ và 133 lượt từ chối quyền/nguồn PASS. Candidate
hashes giữ nguyên. Chưa có đánh giá chất lượng gợi ý trên bộ dữ liệu gán nhãn
hoặc kiểm tra trực quan qua trình duyệt.

## Xếp hạng v2: nhóm sự cố và nguyên từ/cụm lỗi

V2 thay so khớp chuỗi con bằng tập từ chuẩn hóa dấu và nguyên từ; nhận diện
cụm máy in, Wi-Fi/Wi Fi/WiFi, kẹt giấy, in mờ, không tìm thấy, đăng nhập.
Bỏ từ chung/demo; giữ tín hiệu kẹt giấy thay vì nhầm với kết nối.
Các nhóm từ rõ ràng (Wi-Fi, printer, VPN, LAN, email, Excel, Word) phải có
giao nhau; không lấy cùng category để vượt qua nhóm nội dung không phù hợp.
Triệu chứng đặc trưng khác nhau bị loại; cùng nhóm thiết bị nhưng không
có tín hiệu triệu chứng chung bị loại khi nguồn mô tả triệu chứng cụ thể.
Nguồn chưa nhận diện được nhóm cần ít nhất hai từ chung. Thứ tự ưu tiên:
cùng triệu chứng, cùng category_id đã lưu, điểm từ trùng tiêu đề/mô tả,
thời điểm xử lý và ID. Không có kết quả đủ điều kiện thì trả rỗng.

Repository stream toàn bộ ticket đã xử lý để không bỏ sót ca cũ vì cutoff;
chỉ giữ top-k trong bộ nhớ. Chưa benchmark dữ liệu lớn; hiện không có chỉ
mục tìm kiếm chuyên dụng. Giữ nguyên ACL nguồn và DTO tham khảo giới hạn.
Không chỉnh NLP, policy, schema hay candidate hashes.

Kiểm chứng v2: 72 unit/lifecycle tests PASS; 7 ticket MySQL thực đã đối chiếu,
file kết quả .local/similarity-v2-results.json. Ticket11 Wi-Fi -> ticket13
Wi-Fi; ticket3/7/13/22/24/25 trả rỗng thay kết quả lệch chủ đề. Chưa kiểm tra
trực quan vì công cụ UI không khởi động được (Windows error267). Nội dung
solution demo/smoke chưa được biên tập thành kho hướng dẫn xác thực.

## Bố trí tra cứu trên giao diện

Tra cứu được tách thành mục riêng trong menu Requester/Technician/Supervisor;
không gắn cuối danh sách hay cuối trang chi tiết nữa. Chuyển menu cuộn về đầu.
Trong toolbar chi tiết có nút Tra cứu cách sửa, mở Drawer bên phải,
rộng tối đa720px và co theo màn hình. Đóng Drawer giữ nguyên form/nội dung
đang xử lý ở ticket. Nội dung tìm kiếm chỉ mounted khi Drawer mở để không
poll API khi đóng; đóng Drawer đặt lại phiên tìm kiếm trong khung đó.

Có nút tìm nhanh Wi-Fi/Máy in/Email/VPN, ô tìm ở đầu, kết quả tóm tắt
solution hai dòng và bấm mở mô tả/giải pháp đầy đủ. Technician dùng API lịch
sử đội chỉ đọc; Requester/Supervisor giữ API và phạm vi quyền cũ. Khối
ticket tương tự tự động trong chi tiết vẫn giữ. Không thay backend/schema.
TypeScript/build frontend đã kiểm; chưa kiểm tra trực quan bằng helper UI
vì công cụ hiện lỗi đường dẫn267.

## Danh sách xổ xuống gợi ý từ khóa

Thay bốn nút nhanh bằng Select có nhãn Chọn từ khóa gợi ý, tìm trong danh
sách và xóa lựa chọn. Nhãn Wi-Fi / mạng không dây, Máy in, Email / Outlook,
VPN công ty; giá trị tìm kiếm giữ lần lượt Wi-Fi/Máy in/Email/VPN.
Chọn mục tự tìm và về trang1, xóa lựa chọn đưa về chưa tìm. Ô nhập từ khóa
vẫn dùng để tìm chi tiết; nội dung lựa chọn cập nhật theo ô nhập.
Đây vẫn là gợi ý từ khóa, không phải bộ lọc nhóm hay mở rộng từ đồng nghĩa.
Dùng chung ở trang tra cứu và Drawer; API/quyền/dữ liệu không đổi.

## Đủ danh sách thiết bị/dịch vụ

Danh sách tra cứu dùng chung deviceServices/deviceServiceOptions với form
tạo yêu cầu: đủ14 mục, cùng tên và thứ tự. Các giá trị intake gửi API giữ
nguyên nhãn trước đây. Lựa chọn tra cứu chỉ điền từ khóa ngắn vào ô tìm,
không tìm cả chuỗi có dấu / và không đổi thành bộ lọc nhóm/synonym.
Ví dụ LAN, DNS, Internet, driver, Email; người dùng có thể sửa từ khóa để
tìm cụ thể hơn. Tôi chưa rõ dùng từ khóa rỗng để hiện tất cả kết quả theo
quyền, có giải thích; xóa lựa chọn trở về chưa tìm. Áp dụng chung trang/menu
và Drawer. Không thay backend, schema, policy hoặc quyền.

## Bộ lọc dịch vụ v3 (thay lựa chọn từ khóa trước đây)

Dropdown13 mục gửi service enum riêng đến /tickets hoặc
/resolved-ticket-history; q là từ khóa bổ sung trong nhóm đang chọn.
Chọn mục không tự nhét keyword vào ô nhập, sửa keyword không xóa bộ lọc.
API từ chối nhãn ngoài13 mục (kể cả Tôi chưa rõ) bằng422. Có service thì
bắt buộc chỉ lấy ticket RESOLVED/CLOSED có solution, kể cả người gọi bỏ
resolved_only. ACL giữ nguyên trước bộ lọc, lọc trước đếm/phân trang.

Ticket cũ chưa có nhãn dịch vụ thống nhất: nhận diện liên quan bằng cụm từ
nguyên vẹn trong title/description, có biến thể Wi-Fi/WiFi/Wi Fi, Outlook,
Ethernet/LAN, printer, Teams... Không lấy solution làm tín hiệu nhóm vì nó
có thể nhắc thao tác phụ như cài driver. Nhắc máy tính/ứng dụng/tài khoản/
Windows chung trong một lỗi dịch vụ cụ thể không tự làm nó thuộc mọi nhóm.
Không đủ bằng chứng thì không đưa vào nhóm; đây là heuristic tra cứu,
chưa phải bảo đảm phân loại hoàn hảo trên mọi cách diễn đạt. Không đổi NLP,
policy, schema hay nhãn ticket hiện hữu. Stream candidates giữ RAM theo
trang; chưa benchmark lớn.

UI gắn kết quả với đúng service/q/page; khi đổi lựa chọn không hiện kết
quả cũ trong lúc chờ. Giữ tìm kiếm tự do khi không chọn service.
Kiểm chứng:87 unit/lifecycle tests PASS,91 kiểm tra API/MySQL chỉ đọc
(13mục x7 tài khoản có quyền) PASS, invalid service422; category hashes
không đổi. Bộ dữ liệu hiện có: LAN17/2, máy in7, phần mềm6, Email5, Wi-Fi13;
các mục khác chưa có ca đã xử lý đủ tín hiệu. Kết quả lưu ở
.local/service-filter-verification.json. Chưa xác minh trực quan do helper267.
