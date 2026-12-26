"""Read-only routing suggestions. No effective-data or assignment writes."""
import re

from app.modules.analysis.intake import rules
from .extended import shadow as ten
from .trial import normalize

# Require a supported service and a concrete observation in the symptom field.
OBSERVATIONS = {
    "DNS / phân giải tên": (
        "DNS_RESOLUTION", r"dns|tên (?:máy|miền|host)|hostname|bản ghi",
        r"trỏ (?:nhầm|sai|.{0,22}cũ)|(?:tra|phân giải|phản hồi|trả).{0,32}(?:chậm|lâu|quá hạn)|"
        r"không (?:vào|mở|truy cập) được.{0,40}\bip\b.{0,32}(?:mở|vào|được)",
    ),
    "Máy in": (
        "PRINT_DEVICE", r"\bin\b|máy in|trang giấy",
        r"(?:bản in|trang in|giấy|in ra|in bị).{0,50}(?:mờ|vệt|sọc|nhòe|nhoè|đen|trắng|mất chữ|đứt nét|loang|chấm đen)",
    ),
    "Ứng dụng / phần mềm": (
        "APP_SUPPORT", r"ứng dụng|phần mềm|chương trình|excel|word|app\b",
        r"(?:nút|giao diện|cửa sổ|ô nhập|thanh công cụ).{0,40}(?:che|khuất|mất|biến mất|không (?:bấm|nhấn|hiện)|tràn)|"
        r"quay (?:mãi|hoài|liên tục)|kẹt ở|đứng ở|tải mãi|không bấm được",
    ),
    "Tài khoản / đăng nhập": (
        "IDENTITY_LOGIN", r"đăng nhập|xác thực|otp|mật khẩu|phiên làm việc",
        r"(?:otp|mã xác thực|mã đăng nhập).{0,45}(?:trễ|muộn|chậm|sau .{0,18}phút|hết hạn|hết hiệu lực)|"
        r"(?:phiên|đăng nhập|mật khẩu).{0,45}(?:hết hạn|hết hiệu lực|bị đăng xuất)",
    ),
    "Email / Outlook": (
        "EMAIL_SERVICE", r"email|outlook|\bmail\b|hộp thư",
        r"(?:thư|outlook|mail).{0,50}(?:lệch|sai (?:giờ|ngày|thời gian)|chưa (?:về|tới|đến)|không (?:gửi|nhận|đồng bộ))|"
        r"(?:không gửi|không nhận|chưa nhận).{0,30}(?:mail|thư)",
    ),
    "Wi-Fi": (
        "WIFI_CONNECTION", r"wi[ ‑-]?fi|mạng không dây|ssid",
        r"chậm|ì ạch|rất lâu|chỉ (?:còn|đạt|được).{0,16}[mk]bps|biến mất|mất (?:biểu tượng|nút)|không hiện",
    ),
    "Máy tính / thiết bị ngoại vi": (
        "PC_CHECK", r"laptop|máy tính|máy bàn|máy trạm",
        r"(?:máy tính|laptop|máy bàn|máy trạm).{0,24}không (?:bật được|lên nguồn)|bấm (?:nút )?nguồn.{0,30}(?:im|không lên)",
    ),
    "Quyền truy cập": (
        "ACCESS_PERMISSION", r"thư mục|folder|ổ chung|tệp|ổ mạng|tập tin",
        r"access denied|permission denied|không (?:đủ|có) quyền|bị từ chối truy cập",
    ),
}
REVIEW = (
    r"\bnếu\b|giả (?:định|sử)|phòng khi|chỉ (?:muốn )?hỏi|hỏi trước|tham khảo|"
    r"chưa (?:từng )?gặp|không gặp|chưa xảy ra|nghe nói|báo hộ|không chắc|"
    r"đã (?:hết (?!hạn|hiệu lực)|sửa xong|khắc phục|xử lý xong|ổn)|không còn|"
    r"hết lỗi|đã (?:dùng|vào|in|nhận|gửi) được|không (?:phải|hề|bị lỗi|có lỗi)|"
    r"quản trị|\badmin(?:istrator)?\b|toàn quyền|nâng quyền|\broot\b|xin cấp|nhờ cấp"
)


def shadow(snapshot, result, gate) -> str | None:
    prior = ten(snapshot, result, gate)
    ticket = snapshot.ticket
    answers = ticket["intake_answers"]
    service = answers["service"]
    if service not in OBSERVATIONS:
        return prior
    task, domain, observed = OBSERVATIONS[service]
    symptom = normalize(answers["symptom"])
    original = normalize(ticket["title"] + " " + ticket["description"])
    text = original + " " + symptom
    screening = original + "\n" + symptom
    if task == "EMAIL_SERVICE":
        screening = re.sub(r"\b(?:ứng dụng|phần mềm) outlook\b", "outlook", screening)
    if re.search(REVIEW, text) or rules.screen_text(screening):
        return None
    if prior:
        return prior
    if not gate.auto_ready and {r.value for r in gate.reasons} != {"AMBIGUOUS", "INCOMPLETE_INFO"}:
        return None
    if gate.auto_ready and result.intake["task"] != task:
        return None
    if not re.search(domain, text) or not re.search(observed, symptom):
        return None
    if "?" in symptom or re.search(rules.UNCERTAIN, symptom):
        return None
    if "bình thường" in text and not (
            task == "DNS_RESOLUTION" and re.search(r"\bip\b.{0,22}bình thường", symptom)):
        return None
    # Remove specific context phrases only for detecting conflicting services.
    context = text
    if task == "DNS_RESOLUTION":
        context = re.sub(r"địa chỉ (?:của )?máy in|tên máy in", "", context)
    if task == "PRINT_DEVICE":
        context = re.sub(r"(?:bản|file) pdf (?:nhìn )?(?:rõ|đẹp|đúng)", "", context)
    if task == "APP_SUPPORT":
        context = re.sub(r"màn hình (?:không đổi|đang tải|chờ|của ứng dụng)", "", context)
    if task == "EMAIL_SERVICE":
        context = re.sub(r"(?:ứng dụng|phần mềm) outlook|thư (?:mời )?cuộc họp", "", context)
    if task != "PC_CHECK":
        context = re.sub(r"(?:trên |dùng )?(?:máy tính|máy bàn|laptop)\b", "", context)
        if re.search(r"không lên nguồn|không bật được|hỏng nguồn|vỡ màn hình", text):
            return None
    for other, pattern in dict(rules.HINTS, WIFI_CONNECTION=rules.WIRELESS).items():
        if other != task and re.search(pattern, context):
            return None
    if task in snapshot.policy.tasks and snapshot.policy.tasks[task].required_skills:
        return task
    return None
