"""Shadow routing only. Never issue an assignment or a production proof."""
import re
import unicodedata

from app.modules.analysis.intake import rules

ROUTES = {
    "Internet / proxy": ("NETWORK_BASIC", (
        r"(?:báo )?lỗi proxy|proxy (?:báo lỗi|không phản hồi|từ chối kết nối)",
        r"(?:không có|mất|không (?:vào|truy cập|kết nối) được) internet",
    )),
    "Máy tính / thiết bị ngoại vi": ("PC_CHECK", (
        r"(?:máy tính|máy bàn|laptop|máy trạm).{0,30}không (?:lên nguồn|bật được|khởi động lên)",
        r"(?:chuột|con trỏ).{0,60}(?:không (?:di chuyển|nhúc nhích|phản hồi)|đứng yên)",
        r"bàn phím.{0,35}không (?:gõ được|phản hồi)",
    )),
    "Quyền truy cập": ("ACCESS_PERMISSION", (
        r"(?:không có|thiếu|chưa có|không đủ) quyền (?:truy cập|mở|đọc|ghi|xem|chỉnh sửa)",
        r"access denied|permission denied|bị từ chối truy cập",
    )),
    "Teams / lịch họp": ("COLLAB_SERVICE", (
        r"(?:không|chưa) (?:thể )?(?:tham gia|vào) (?:được )?(?:cuộc họp|phòng họp|buổi họp)",
        r"(?:lịch họp|cuộc họp|buổi họp|lời mời họp).{0,55}không (?:hiện|hiển thị|xuất hiện)",
    )),
}
CAUTION = (
    r"\?|nếu|giả sử|giả định|chỉ hỏi|hỏi cách|hướng dẫn|tham khảo|chưa gặp|không gặp|"
    r"bình thường|đã hết|hết lỗi|đã sửa|đã khắc phục|đã vào được|đã dùng được|"
    r"không còn|không phải|không bị|không hề|không báo|không có lỗi|trước đây|"
    r"đã hoạt động|đã kết nối|đã truy cập|đã lên nguồn|đã hiện|đã tham gia|"
    r"đã có quyền|xin cấp|đề nghị cấp|nhờ cấp|cần cấp|thu hồi|báo hộ|nghe nói"
)


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def propose(original: str, service: str, symptom: str) -> str | None:
    """Return an additional route only for corroborated symptoms."""
    if service not in ROUTES:
        return None
    task, patterns = ROUTES[service]
    text = normalize(original + " " + symptom)
    if (rules.screen_text(original + "\n" + symptom)
            or rules.matches(CAUTION, text) or rules.matches(rules.UNCERTAIN, text)
            or rules.matches(rules.WIRELESS, text)):
        return None
    # The browser is a reporting surface only in explicit proxy diagnostics.
    context = text
    if task == "NETWORK_BASIC":
        context = re.sub(r"trình duyệt (?=(?:báo )?lỗi proxy)", "", context)
    if any(key != task and rules.matches(pattern, context)
           for key, pattern in rules.HINTS.items()):
        return None
    if task == "ACCESS_PERMISSION" and not rules.matches(
            r"thư mục|tệp|tập tin|ổ (?:đĩa|chung)|chia sẻ|dùng chung|folder", text):
        return None
    if task == "COLLAB_SERVICE" and not rules.matches(r"\bteams\b|lịch họp", text):
        return None
    if not any(re.search(pattern, normalize(symptom)) for pattern in patterns):
        return None
    if not (rules.matches(rules.DOMAIN[task], normalize(original))
            or any(re.search(pattern, normalize(original)) for pattern in patterns)):
        return None
    return task


def shadow(snapshot, result, gate) -> str | None:
    """Compare to the real baseline, retaining its external and hard stops."""
    ticket = snapshot.ticket
    answers = ticket["intake_answers"]
    text = normalize(" ".join((ticket["title"], ticket["description"], answers["symptom"])))
    if answers["service"] == "Quyền truy cập" and rules.matches(
            r"quản trị|\badmin(?:istrator)?\b|\broot\b|toàn quyền|nâng quyền", text):
        # Trial only: privileged access requests need a human decision.
        return None
    if gate.auto_ready:
        return result.intake["task"]
    if {reason.value for reason in gate.reasons} != {"AMBIGUOUS", "INCOMPLETE_INFO"}:
        return None
    task = propose(ticket["title"] + "\n" + ticket["description"],
                   answers["service"], answers["symptom"])
    if task and task in snapshot.policy.tasks and snapshot.policy.tasks[task].required_skills:
        return task
    return None
