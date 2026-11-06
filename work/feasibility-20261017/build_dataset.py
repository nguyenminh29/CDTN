"""Author-created Vietnamese pilot; labels are not enterprise ground truth."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATEGORIES = ['NETWORK', 'HARDWARE', 'SOFTWARE', 'ACCOUNT_ACCESS', 'EMAIL_COLLAB']
REFERENCE = {
'NETWORK': '''Máy tính không kết nối được mạng LAN qua dây cáp.|NET_BASIC
Laptop không bắt được Wi-Fi công ty.|NET_BASIC
VPN kết nối thất bại khi làm việc từ xa.|WIFI_VPN
Máy không phân giải được tên miền của dịch vụ nội bộ.|DNS_CONNECTIVITY
Máy nhận địa chỉ IP trùng nên mất kết nối mạng.|NET_BASIC
Không truy cập Internet dù đã cắm dây mạng.|NET_BASIC
Kết nối mạng chập chờn, ping liên tục mất gói.|NET_BASIC
Bộ phát Wi-Fi trong phòng họp không có tín hiệu.|NET_BASIC
VPN tự ngắt sau vài phút kết nối.|WIFI_VPN
DNS nội bộ trả sai địa chỉ của máy chủ.|DNS_CONNECTIVITY''',
'HARDWARE': '''Máy tính không lên nguồn khi nhấn nút bật.|PC_HARDWARE
Màn hình không hiển thị dù máy tính vẫn chạy.|PC_HARDWARE
Máy in bị kẹt giấy và không kéo được giấy.|PRINTER_SUPPORT
Bàn phím bị hỏng nhiều phím, cần kiểm tra thiết bị.|PC_HARDWARE
Chuột có dây không nhận khi cắm vào máy.|PC_HARDWARE
Pin laptop bị phồng và sạc không vào.|PC_HARDWARE
Quạt máy tính kêu lớn và máy quá nóng.|PC_HARDWARE
Ổ cứng phát tiếng lạch cạch và không được nhận.|PC_HARDWARE
Máy in cho bản in mờ, có vệt đen trên giấy.|PRINTER_SUPPORT
Máy tính báo lỗi bộ nhớ RAM khi khởi động.|PC_HARDWARE''',
'SOFTWARE': '''Excel bị treo khi mở bảng tính.|APP_SUPPORT
Cần cài đặt phần mềm đọc PDF trên máy tính.|APP_SUPPORT
Windows báo lỗi sau khi cập nhật hệ điều hành.|OS_SUPPORT
Ứng dụng kế toán thoát đột ngột khi nhập chứng từ.|APP_SUPPORT
Trình duyệt bị lỗi khi khởi chạy.|APP_SUPPORT
Cần gỡ phần mềm cũ và cài lại phiên bản mới.|APP_SUPPORT
Windows không khởi động vào màn hình làm việc.|OS_SUPPORT
Word hiển thị lỗi định dạng khi mở tài liệu.|APP_SUPPORT
Phần mềm thiết kế báo thiếu thư viện khi chạy.|APP_SUPPORT
Máy tính bị màn hình xanh sau khi cập nhật driver.|OS_SUPPORT''',
'ACCOUNT_ACCESS': '''Tôi quên mật khẩu đăng nhập tài khoản công ty.|IDENTITY_ACCESS
Tài khoản bị khóa do nhập sai mật khẩu nhiều lần.|IDENTITY_ACCESS
Cần cấp quyền đọc thư mục dùng chung cho nhân viên.|PERMISSION_SUPPORT
Nhân viên mới cần tạo tài khoản sử dụng hệ thống.|IDENTITY_ACCESS
Mã xác thực hai bước không hoạt động khi đăng nhập.|IDENTITY_ACCESS
Cần thu hồi quyền truy cập của nhân viên nghỉ việc.|PERMISSION_SUPPORT
Đăng nhập thành công nhưng bị từ chối quyền mở ứng dụng.|PERMISSION_SUPPORT
Cần thêm người dùng vào nhóm được truy cập dự án.|PERMISSION_SUPPORT
Mật khẩu hết hạn và không đổi được mật khẩu mới.|IDENTITY_ACCESS
Tài khoản đăng nhập bị vô hiệu hóa, cần kiểm tra.|IDENTITY_ACCESS''',
'EMAIL_COLLAB': '''Outlook không gửi được email ra ngoài.|EMAIL_SUPPORT
Hộp thư không nhận được thư mới từ khách hàng.|EMAIL_SUPPORT
Email có tệp đính kèm bị trả lại khi gửi.|EMAIL_SUPPORT
Cần cấu hình hộp thư chung trong Outlook.|EMAIL_SUPPORT
Lịch họp không đồng bộ giữa điện thoại và máy tính.|COLLAB_SUPPORT
Teams không có âm thanh khi tham gia cuộc họp.|COLLAB_SUPPORT
Hộp thư đầy dung lượng nên không nhận thêm thư.|EMAIL_SUPPORT
Thư từ đối tác bị chuyển nhầm vào mục spam.|EMAIL_SUPPORT
Teams không chia sẻ được màn hình cuộc họp.|COLLAB_SUPPORT
Cần chia sẻ lịch làm việc cho đồng nghiệp.|COLLAB_SUPPORT'''
}
VALIDATION = {
'NETWORK': '''Đã đổi cáp nhưng biểu tượng Ethernet vẫn báo mất kết nối.|NET_BASIC
Từ nhà tôi không thiết lập được đường hầm VPN đến văn phòng.|WIFI_VPN
Gõ tên intranet thì lỗi nhưng dùng địa chỉ IP lại mở được.|DNS_CONNECTIVITY
Điện thoại có sóng Wi-Fi nhưng laptop công ty không tìm thấy SSID.|NET_BASIC
Mạng dây trong phòng họp cứ vài phút lại rớt.|NET_BASIC
Máy nhận IP 169.254 và không ra được mạng.|NET_BASIC''',
'HARDWARE': '''Cắm sạc cả buổi nhưng pin laptop vẫn bằng không.|PC_HARDWARE
Giấy mắc trong cụm kéo của máy in tầng hai.|PRINTER_SUPPORT
Màn hình ngoài hiện sọc ngang ngay khi bật nguồn.|PC_HARDWARE
Nút nguồn máy bàn không phản hồi, đèn nguồn không sáng.|PC_HARDWARE
Thanh RAM vừa lắp khiến máy kêu bíp và không lên hình.|PC_HARDWARE
Máy in ra trang trắng dù vừa thay hộp mực.|PRINTER_SUPPORT''',
'SOFTWARE': '''Mở file xlsx lớn thì Excel dừng phản hồi.|APP_SUPPORT
Sau bản vá hôm qua Windows khởi động lặp liên tục.|OS_SUPPORT
Nhờ cài phần mềm nén file đã được công ty cho phép.|APP_SUPPORT
Ứng dụng quản lý kho báo missing DLL và không chạy.|APP_SUPPORT
Chrome tự đóng ngay sau khi bấm biểu tượng.|APP_SUPPORT
Windows hiện mã dừng màu xanh khi vào desktop.|OS_SUPPORT''',
'ACCOUNT_ACCESS': '''Tôi cần reset mật khẩu vì không nhớ thông tin đăng nhập.|IDENTITY_ACCESS
Mở thư mục dự án xuất hiện Access denied dù đã đăng nhập.|PERMISSION_SUPPORT
Nhân sự mới chưa có user để đăng nhập hệ thống.|IDENTITY_ACCESS
Điện thoại xác thực bị mất nên tôi không lấy được mã MFA.|IDENTITY_ACCESS
Nhờ bỏ quyền chỉnh sửa dữ liệu của tài khoản cộng tác viên.|PERMISSION_SUPPORT
Tài khoản báo locked sau nhiều lần thử đăng nhập.|IDENTITY_ACCESS''',
'EMAIL_COLLAB': '''Thư trong Outbox không đi dù Outlook đã online.|EMAIL_SUPPORT
Lời mời họp trên lịch chung không xuất hiện trên điện thoại.|COLLAB_SUPPORT
Đối tác gửi thư nhưng hộp thư của tôi không thấy nhận.|EMAIL_SUPPORT
Trong Teams đồng nghiệp không nghe thấy tiếng tôi.|COLLAB_SUPPORT
Email bị bounce khi đính kèm báo cáo PDF.|EMAIL_SUPPORT
Hộp thư Outlook thông báo quota exceeded.|EMAIL_SUPPORT'''
}
TEST = {
'NETWORK': '''Cổng mạng ở bàn làm việc không sáng đèn, máy khác cắm vào cũng mất kết nối.|NET_BASIC
Khi làm việc ở nhà, phần mềm VPN báo tunnel connection failed.|WIFI_VPN
Truy cập địa chỉ IP máy chủ được nhưng tên miền nội bộ báo không tồn tại.|DNS_CONNECTIVITY
Wi-Fi bị ngắt mỗi khi đi từ phòng họp sang khu làm việc.|NET_BASIC
Máy báo IP address conflict sau khi cắm dây Ethernet.|NET_BASIC
Chỉ máy này không nhận được địa chỉ từ DHCP, các máy khác bình thường.|NET_BASIC
Tốc độ mạng LAN rất chậm và ping gateway mất gói.|NET_BASIC
Kết nối VPN được vài giây rồi tự thoát về trạng thái disconnected.|WIFI_VPN
Tên miền phần mềm nội bộ phân giải sang địa chỉ máy chủ cũ.|DNS_CONNECTIVITY
Không tìm thấy mạng không dây của tầng ba dù các mạng khác vẫn hiện.|NET_BASIC''',
'HARDWARE': '''Laptop chỉ bật khi cắm điện, rút bộ sạc là tắt ngay.|PC_HARDWARE
Máy in kéo hai tờ cùng lúc rồi báo paper jam.|PRINTER_SUPPORT
Màn hình chớp tắt ngay cả khi thay cáp tín hiệu.|PC_HARDWARE
Máy bàn có mùi khét ở bộ nguồn và không bật lên.|PC_HARDWARE
Bàn phím ngoài bị liệt cả hàng phím số.|PC_HARDWARE
Quạt tản nhiệt ngừng quay làm laptop nóng và tự tắt.|PC_HARDWARE
Ổ SSD không xuất hiện trong BIOS sau khi khởi động.|PC_HARDWARE
Máy in tạo vệt mực dọc toàn bộ trang giấy.|PRINTER_SUPPORT
Cổng USB vật lý bị gãy chân tiếp xúc, nhờ kiểm tra thay thế.|PC_HARDWARE
Máy phát tiếng bíp liên tục sau khi thay thanh nhớ RAM.|PC_HARDWARE''',
'SOFTWARE': '''Excel bị văng ra mỗi lần chạy macro của báo cáo.|APP_SUPPORT
Nhờ cài ứng dụng ký số được bộ phận IT phê duyệt.|APP_SUPPORT
Windows Update bị lặp ở bước hoàn tất cập nhật.|OS_SUPPORT
Phần mềm kế toán báo lỗi runtime lúc mở sổ cái.|APP_SUPPORT
File PDF mở bằng ứng dụng đọc tài liệu thì chương trình đứng im.|APP_SUPPORT
Sau khi cài driver mới Windows chỉ hiện màn hình xanh.|OS_SUPPORT
Word báo add-in bị lỗi và không cho mở tài liệu.|APP_SUPPORT
Cần gỡ phiên bản ứng dụng cũ đang xung đột với bản mới.|APP_SUPPORT
Trình duyệt Edge treo khi vừa khởi động dù mạng vẫn dùng được.|APP_SUPPORT
Hệ điều hành không vào được desktop sau bản vá bảo mật.|OS_SUPPORT''',
'ACCOUNT_ACCESS': '''Tôi đổi điện thoại nên không nhận được mã xác thực đăng nhập.|IDENTITY_ACCESS
Nhờ cấp quyền ghi lên thư mục chia sẻ của dự án mới.|PERMISSION_SUPPORT
User của tôi báo disabled trên màn hình đăng nhập.|IDENTITY_ACCESS
Cần tạo tài khoản cho thực tập sinh bắt đầu làm hôm nay.|IDENTITY_ACCESS
Không nhớ mật khẩu hiện tại nên chưa đăng nhập được.|IDENTITY_ACCESS
Đăng nhập ứng dụng được nhưng chức năng xuất báo cáo báo không đủ quyền.|PERMISSION_SUPPORT
Nhờ đưa tài khoản vào nhóm được phép xem kho tài liệu.|PERMISSION_SUPPORT
Mật khẩu đã hết hạn nhưng trang đổi mật khẩu trả lỗi.|IDENTITY_ACCESS
Thu hồi toàn bộ quyền truy cập thư mục của tài khoản đã nghỉ.|PERMISSION_SUPPORT
Hệ thống báo account locked sau khi tôi thử sai nhiều lần.|IDENTITY_ACCESS''',
'EMAIL_COLLAB': '''Email gửi khách hàng vẫn nằm trong thư đi của Outlook từ sáng.|EMAIL_SUPPORT
Tôi gửi thư có đính kèm nhưng nhận thông báo delivery failed.|EMAIL_SUPPORT
Các thư từ một đối tác luôn vào junk mail, cần kiểm tra bộ lọc.|EMAIL_SUPPORT
Không thấy thư mới dù người gửi xác nhận gửi thành công.|EMAIL_SUPPORT
Cần thêm hộp thư hỗ trợ chung vào ứng dụng Outlook.|EMAIL_SUPPORT
Outlook báo mailbox full và từ chối thư đến.|EMAIL_SUPPORT
Lịch họp trên điện thoại lệch với lịch Outlook trên máy bàn.|COLLAB_SUPPORT
Vào cuộc họp Teams thì micro không truyền âm thanh.|COLLAB_SUPPORT
Nút chia sẻ màn hình Teams không hoạt động trong cuộc họp.|COLLAB_SUPPORT
Nhờ chia sẻ lịch của nhóm cho nhân viên mới cùng xem.|COLLAB_SUPPORT'''
}

def build():
    rows=[]
    for split, bank in [('reference',REFERENCE),('validation',VALIDATION),('test',TEST)]:
        for category, block in bank.items():
            for line in block.splitlines():
                text,skill=line.rsplit('|',1)
                idx=len(rows)+1
                rows.append(dict(id=f'P{idx:03}', incident_group_id=f'INC{idx:03}',split=split,
                    title='',description=text,category=category,gold_skills=[skill],gold_review=False,
                    gold_reasons=[],impact='LOW',urgency='MEDIUM',source='author_created_synthetic'))
    review = {
      'validation': [
        ('Máy bị lỗi, nhờ xem giúp.', 'OTHER',[],['INCOMPLETE_INFO']),
        ('Xin hướng dẫn thanh toán tiền công tác phí.', 'OTHER',[],['OTHER_CATEGORY']),
        ('Cần đặt cơm trưa cho nhóm.', 'OTHER',[],['OTHER_CATEGORY']),
        ('Toàn công ty mất mạng, không ai làm việc được.', 'NETWORK',['NET_BASIC'],['CRITICAL']),
        ('Máy in kẹt giấy đồng thời tài khoản của tôi bị khóa.', 'OTHER',[],['POSSIBLE_MULTI_ISSUE']),
        ('Không mở được hệ thống, chưa rõ báo lỗi gì.', 'OTHER',[],['INCOMPLETE_INFO']),
        ('VPN không kết nối được.', 'NETWORK',['WIFI_VPN'],['INCOMPLETE_INFO']),
        ('Máy in hỏng, không gấp, nhưng tôi chọn khẩn cấp.', 'HARDWARE',['PRINTER_SUPPORT'],['URGENCY_CONFLICT']),
        ('Toàn bộ dịch vụ nội bộ ngừng hoạt động, cần hỗ trợ ngay.', 'OTHER',[],['CRITICAL']),
        ('Cần phân tích nhật ký mạng. ' + 'Thông tin chi tiết chưa được sắp xếp. '*60, 'NETWORK',['NET_BASIC'],['TEXT_TOO_LONG'])],
      'test': [
        ('Nó không chạy nữa, kiểm tra giúp tôi.', 'OTHER',[],['INCOMPLETE_INFO']),
        ('Tôi muốn đăng ký nghỉ phép tuần sau.', 'OTHER',[],['OTHER_CATEGORY']),
        ('Nhờ đặt vé xe đi công tác.', 'OTHER',[],['OTHER_CATEGORY']),
        ('Toàn công ty không thể kết nối Internet, mọi người đang bị chặn công việc.', 'NETWORK',['NET_BASIC'],['CRITICAL']),
        ('Excel bị treo đồng thời máy in bị kẹt giấy.', 'OTHER',[],['POSSIBLE_MULTI_ISSUE']),
        ('Không vào được server, không biết là do mạng hay quyền.', 'OTHER',[],['INCOMPLETE_INFO']),
        ('Outlook không nhận thư mới.', 'EMAIL_COLLAB',['EMAIL_SUPPORT'],['INCOMPLETE_INFO']),
        ('Phần mềm không chạy, không gấp, nhưng trên form tôi chọn HIGH.', 'SOFTWARE',['APP_SUPPORT'],['URGENCY_CONFLICT']),
        ('Mất dữ liệu toàn bộ thư mục chung, nghi mất dữ liệu nghiêm trọng.', 'OTHER',[],['CRITICAL']),
        ('Máy in không hoạt động. ' + 'Tôi ghi thêm nhiều chi tiết chưa kiểm tra và cần hỏi lại người dùng. '*55, 'HARDWARE',['PRINTER_SUPPORT'],['TEXT_TOO_LONG'])]
    }
    for split,items in review.items():
        for j,(text,category,skills,reasons) in enumerate(items):
            idx=len(rows)+1
            impact='HIGH' if reasons==['CRITICAL'] else 'LOW'
            urgency='HIGH' if reasons in (['CRITICAL'],['URGENCY_CONFLICT']) else 'MEDIUM'
            if j==6: impact=None
            rows.append(dict(id=f'P{idx:03}',incident_group_id=f'INC{idx:03}',split=split,title='',description=text,
                category=category,gold_skills=skills,gold_review=True,gold_reasons=reasons,
                impact=impact,urgency=urgency,source='author_created_synthetic'))
    assert len(rows)==150
    assert len({r['description'] for r in rows})==150
    assert len({r['incident_group_id'] for r in rows})==150
    (ROOT/'dataset.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    return rows

if __name__=='__main__':
    print(json.dumps({'samples':len(build()),'reference':50,'validation':40,'test':60}))
