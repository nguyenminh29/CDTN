"""Additional observations for structured intake, versioned with the trial."""
import re
from app.modules.analysis.intake import rules
from app.modules.analysis.intake.trial import normalize

# Match a concrete symptom and its domain separately.
CASES = {
    "DNS / phân giải tên": ("DNS_RESOLUTION", r"dns|tên máy|tên miền|bản ghi|hostname",
        r"unknown host|(?:trả về|trỏ (?:về|sang)).{0,42}(?:cũ|nhầm)|phân giải (?:thành|ra).{0,40}thay vì"),
    "Máy in": ("PRINT_DEVICE", r"máy in|bản in|lệnh in",
        r"(?:hai|ba|nhiều|\d+) (?:bản|trang|tờ).{0,25}(?:y nhau|giống nhau|thay vì một)|(?:in|nhả) (?:trùng|lặp)"),
    "Ứng dụng / phần mềm": ("APP_SUPPORT", r"ứng dụng|phần mềm|chương trình",
        r"(?:hai|nhiều|2) (?:dòng|bản ghi|chứng từ).{0,35}(?:giống nhau|một lần)|(?:trùng|nhân đôi).{0,30}(?:lưu|ghi)|"
        r"(?:cửa sổ|giao diện|nút).{0,60}(?:tràn lề|bị che|khuất)"),
    "Tài khoản / đăng nhập": ("IDENTITY_LOGIN", r"đăng nhập|xác thực|otp",
        r"(?:otp|mã đăng nhập|mã xác thực).{0,40}(?:nhầm|số khác|số cũ)|(?:xác thực|đăng nhập).{0,45}(?:đứng yên|không chuyển bước|kẹt ở bước)"),
    "Email / Outlook": ("EMAIL_SERVICE", r"email|outlook|thư rác|thư đến",
        r"(?:thư|mail).{0,65}(?:vào|sang|trong).{0,12}(?:spam|thư rác|junk)"),
    "Wi-Fi": ("WIFI_CONNECTION", rules.WIRELESS,
        r"(?:không (?:truy cập|vào|ra) được (?:internet|web)|(?:biểu tượng|nút).{0,28}(?:biến mất|mất hẳn)|(?:vượt|quá|đạt giới hạn) (?:số|lượng) thiết bị)"),
    "Cổng Ethernet / mạng LAN": ("LAN_CONNECTION", r"\blan\b|ethernet|dây mạng",
        r"(?:lan|ethernet|mạng dây).{0,35}(?:ngắt|rớt|mất kết nối).{0,45}(?:chạm|đụng|lay|đầu dây)"),
    "VPN công ty": ("VPN_ACCESS", r"\bvpn\b|đường hầm",
        r"vpn.{0,45}(?:ngắt|rớt|dừng|kẹt).{0,30}(?:xác thực|bắt tay)"),
    "Máy tính / thiết bị ngoại vi": ("PC_CHECK", r"chuột|con trỏ",
        r"(?:chuột|con trỏ).{0,40}không (?:di chuyển|nhúc nhích|chạy theo)"),
}
EXTENSIONS = {'DNS / phân giải tên': '(?:tên miền|dns).{0,38}(?:trả về ip.{0,30}(?:đã '
                        'tháo|đã gỡ)|trả kết quả (?:rất |quá '
                        ')?(?:lâu|chậm))|tên ngắn.{0,32}(?:không hợp lệ|không '
                        'tìm thấy)',
 'Email / Outlook': 'outlook.{0,22}(?:không tải được (?:tệp|file)|không gửi '
                    'được (?:mail|thư)|bỏ '
                    '(?:hình|ảnh)).{0,45}|thư.{0,45}(?:chui|lọt) '
                    'vào.{0,10}(?:spam|junk)',
 'Máy in': '(?:máy in|bản in).{0,35}(?:tự chuyển|sai|nhầm).{0,20}khổ',
 'Tài khoản / đăng nhập': '(?:sso|xác thực).{0,45}(?:đẩy về|quay lại|yêu cầu '
                          'chọn lại)|(?:mã otp|otp).{0,32}gửi nhầm',
 'Ứng dụng / phần mềm': '(?:ứng dụng|phần mềm).{0,25}quay vòng (?:mãi|liên '
                        'tục)|(?:nút|thanh công cụ).{0,35}(?:bị '
                        'che|khuất)|(?:file|tệp).{0,16}xuất.{0,30}ký tự '
                        '(?:lạ|lỗi)'}
CONTEXT_PHRASES = {'APP_SUPPORT': 'màn hình (?:nhỏ|chiếu|lấy số liệu)',
 'DNS_RESOLUTION': 'máy trạm(?= không nhận ra tên)|trình duyệt chờ ở dòng tìm '
                   'máy chủ|cổng mạng xưởng cho vào bằng địa chỉ số',
 'EMAIL_SERVICE': 'tệp của cuộc họp|phần mềm (?=outlook)',
 'IDENTITY_LOGIN': 'màn hình (?:đăng nhập|bắt chọn lại)|trình duyệt đứng '
                   'lại|cho phép truy cập ứng dụng'}
STOP = (r"\?|giả (?:sử|định)|\bnếu\b|chỉ (?:muốn )?hỏi|hỏi (?:trước|cách)|hướng dẫn|"
        r"phòng khi|tham khảo|chưa (?:từng )?gặp|chưa xảy ra|nghe nói|báo hộ|nghi (?:bị|có)|"
        r"không còn|đã (?:hết|khắc phục|sửa|ổn)|hết lỗi|(?:hiện|giờ).{0,20}bình thường|"
        r"không (?:phải|hề|bị lỗi|có lỗi)|không chắc|quản trị|nâng quyền|mã độc|tấn công|rò rỉ")
CONTEXT = {
    "WIFI_CONNECTION": (r"không (truy cập|vào|ra) được internet", r"không \1 được mạng"),
    "IDENTITY_LOGIN": (r"màn hình xác thực", "bước xác thực"),
}


def additional(ticket, answers, policy, prior_reason):
    entry = CASES.get(answers["service"])
    if answers["service"] == "Internet / proxy":
        entry = ("NETWORK_BASIC", r"internet|proxy", r"internet.{0,24}(?:không có kết nối|mất kết nối)")
    if entry is None:
        return None
    task, domain, fault = entry
    if prior_reason not in {"AMBIGUOUS", "CONFIRMATION_UNCLEAR", "CONFIRMATION_CONFLICT",
                            "CONFIRMATION_NO_ACTIVE_REQUEST", "POSSIBLE_MULTI_ISSUE"}:
        return None
    original = normalize(ticket["title"] + "\n" + ticket["description"])
    symptom = normalize(answers["symptom"])
    text = original + "\n" + symptom
    domain = domain + (r"|tên ngắn|tên đầy đủ" if task == "DNS_RESOLUTION" else "")
    if task == "EMAIL_SERVICE":
        domain += r"|spam|junk"
    extra = EXTENSIONS.get(answers["service"])
    if extra:
        fault = fault + "|" + extra
    if not re.search(domain, text) or not re.search(fault, symptom):
        return None
    # Some normal observations concern only the font or the obsolete phone.
    text = text.replace("cỡ chữ bình thường", "cỡ chữ").replace("không còn dùng số", "đổi số")
    text = text.replace("bàn hướng dẫn", "quầy hỗ trợ")
    if task == "WIFI_CONNECTION":
        text = re.sub(r"không còn (?:nút|biểu tượng) (?:mạng không dây|wi-fi)", "thiếu nút wifi", text)
    if re.search(STOP, text) or rules.matches(rules.UNCERTAIN, symptom):
        return None
    if task in CONTEXT:
        text = re.sub(*CONTEXT[task], text)
    if task == "WIFI_CONNECTION":
        text = re.sub(r"(?:góc|thanh tác vụ (?:trên|của)) màn hình", "góc", text)
        text = re.sub(r"sau cuộc họp", "sau đó", text)
    if task == "EMAIL_SERVICE":
        text = text.replace("thư họp", "thư mời")
    if task == "VPN_ACCESS":
        text = text.replace("bước xác thực", "bước kết nối")
    if task in CONTEXT_PHRASES:
        text = re.sub(CONTEXT_PHRASES[task], " ", text)
    if rules.screen_text(text):
        return None
    for other, pattern in dict(rules.HINTS, WIFI_CONNECTION=rules.WIRELESS).items():
        context = text
        if other == "PC_CHECK":
            context = re.sub(r"\blaptop\b|\bmáy tính\b", "", context)
        if other != task and re.search(pattern, context):
            return None
    return task if task in policy.tasks and policy.tasks[task].required_skills else None
