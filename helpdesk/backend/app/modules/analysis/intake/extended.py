"""Pure shadow proposals. No persistence, policy edits or production proof."""
import re

from app.modules.analysis.intake import rules
from .trial import normalize, shadow as previous

# Each pair needs both an object and an observable symptom.
PATTERNS = {
    "DNS / phân giải tên": (
        "DNS_RESOLUTION", r"dns|tên miền|tên máy|tên web|địa chỉ web|hostname|domain",
        r"nxdomain|servfail|dns_probe|không (?:tìm thấy|tra được|phân giải|nhận diện)|"
        r"(?:không (?:vào|mở|truy cập) được|không được|thất bại).{0,65}\bip\b.{0,30}(?:được|vào|mở|chạy)|"
        r"\bip\b.{0,30}(?:vào|mở|chạy|được).{0,60}không|sai (?:địa chỉ|ip)|timed? ?out",
    ),
    "Máy in": (
        "PRINT_DEVICE", r"\bin\b|bản in|khay giấy|hộp mực",
        r"(?:chẳng|không|chả|chưa) (?:chịu |thấy |có |nhả |cho )?(?:ra|in|kéo|ăn|nhả|cuốn|phản hồi|chạy)|"
        r"(?:trắng (?:tinh|trơn)|mờ|nhòe|nhoè|lệch|sọc|lem|kẹt|kẹt giấy|offline|mất chữ)|"
        r"(?:nằm|đứng|treo|kẹt).{0,30}(?:hàng đợi|queue)|in mãi.{0,30}(?:im|chẳng|không)",
    ),
    "Ứng dụng / phần mềm": (
        "APP_SUPPORT", r"ứng dụng|phần mềm|chương trình|excel|word|powerpoint|office|\bapp\b",
        r"(?:văng|thoát|sập|tắt|đóng|treo|đơ|đứng hình|crash|not responding|quay (?:mãi|vòng))|"
        r"không (?:lên|phản hồi|mở|lưu|xuất|chạy)|mở.{0,30}(?:biến mất|trắng xóa)",
    ),
    "Tài khoản / đăng nhập": (
        "IDENTITY_LOGIN", r"đăng nhập|tài khoản|mật khẩu|xác thực|otp|mfa|sso|login",
        r"(?:đá|đẩy|bật|quay|trả|văng|chuyển).{0,35}(?:lại|về|ra ngoài|đăng nhập|login)|"
        r"(?:hỏi|yêu cầu|bắt).{0,25}(?:lại|liên tục|mãi)|lặp|vòng lặp|hết hạn|"
        r"không (?:nhận|vào|đăng nhập|gửi|chấp nhận)|bị (?:khóa|khoá|vô hiệu)|sai mật khẩu",
    ),
    "Email / Outlook": (
        "EMAIL_SERVICE", r"outlook|email|hộp thư|thư đi|thư đến|mail|outbox",
        r"(?:nằm|kẹt|đọng|mắc|treo|ở|dừng).{0,45}(?:thư đi|outbox|chờ gửi)|"
        r"(?:thư đi|outbox).{0,35}(?:mãi|kẹt|không đi|không gửi)|"
        r"không (?:đi|đến|tới|về|nhận|gửi|đồng bộ|tải|cập nhật)|bị trả (?:về|lại)|chưa (?:tới|về|đến)|báo đầy",
    ),
    "Wi-Fi": (
        "WIFI_CONNECTION", r"wi[ ‑-]?fi|ssid|mạng không dây",
        r"(?:không|chẳng|chả) (?:thể )?(?:vào|ra|lên|truy cập|kết nối|bắt|dò|thấy|tìm|hiện|có mạng|có internet)|"
        r"(?:chập chờn|văng|rớt|rụng|mất mạng|mất sóng|tụt|ngắt|yếu|no internet|không ổn định|quay mãi)",
    ),
}
STOP = (
    r"\bnếu\b|giả (?:sử|định)|chỉ (?:muốn )?hỏi|hỏi cách|hỏi trước|tham khảo|"
    r"chưa (?:từng )?gặp|không gặp|hướng dẫn|phòng khi|giả dụ|chưa xảy ra|"
    r"đã (?:hết|sửa|khắc phục|xử lý|ổn)|hết lỗi|không còn|không phải|"
    r"(?:nay|giờ|hiện|lại|đã).{0,20}(?:bình thường|hoạt động tốt|dùng được rồi)|"
    r"không (?:hề|bị lỗi|có lỗi)|nghe nói|báo hộ|chưa rõ|không chắc|"
    r"(?:cả phòng|cả nhóm|mọi người).{0,70}(?:vẫn|bình thường)"
)


def shadow(snapshot, result, gate) -> str | None:
    old = previous(snapshot, result, gate)
    ticket = snapshot.ticket
    answers = ticket.get("intake_answers") or {}
    service = answers.get("service")
    if service not in PATTERNS:
        return old
    original = normalize(ticket["title"] + " " + ticket["description"])
    symptom = normalize(answers["symptom"])
    text = original + " " + symptom
    task, domain, fault = PATTERNS[service]
    if re.search(STOP, text) or rules.screen_text(original + "\n" + symptom):
        return None
    if old:
        return old
    if {r.value for r in gate.reasons} != {"AMBIGUOUS", "INCOMPLETE_INFO"}:
        return None
    if not re.search(domain, text) or not re.search(fault, symptom):
        return None
    if not (re.search(domain, symptom) or re.search(domain, original)):
        return None
    if rules.matches(rules.UNCERTAIN, symptom) or "?" in symptom:
        return None
    # Do not reinterpret an unrelated service as the selected category.
    hints = dict(rules.HINTS, WIFI_CONNECTION=rules.WIRELESS)
    for key, pattern in hints.items():
        if key == task:
            continue
        context = text
        if key == "PC_CHECK":
            context = re.sub(r"máy tính|laptop|máy bàn", "", context)
            if task == "IDENTITY_LOGIN":
                context = re.sub(r"màn hình (?:đăng nhập|login)", "", context)
        if key == "NETWORK_BASIC" and task == "WIFI_CONNECTION":
            context = context.replace("internet", "")
        if key == "APP_SUPPORT" and task == "DNS_RESOLUTION":
            context = context.replace("trình duyệt", "")
        if re.search(pattern, context):
            return None
    if re.search(r"không lên nguồn|kẹt giấy.{0,35}(?:và|cùng lúc).{0,20}lỗi", text):
        return None
    if task in snapshot.policy.tasks and snapshot.policy.tasks[task].required_skills:
        return task
    return None
