"""Experiment-only structured intake evidence. Never alter cosine scores."""
import copy
import re

HINTS = {
    'LAN_CONNECTION': r'\blan\b|ethernet|cáp mạng|cổng mạng',
    'VPN_ACCESS': r'\bvpn\b|đường hầm',
    'DNS_RESOLUTION': r'\bdns\b|phân giải tên',
    'NETWORK_BASIC': r'internet|proxy|\bpac\b',
    'PC_CHECK': r'laptop|máy bàn|máy tính|máy trạm|màn hình|bàn phím|chuột usb|ổ ssd|quạt|bộ sạc',
    'PRINT_DEVICE': r'máy in|cartridge|khay giấy|bản in',
    'OS_SUPPORT': r'windows|hệ điều hành|\bspooler\b|\bdriver\b',
    'APP_SUPPORT': r'ứng dụng|phần mềm|excel|office|trình duyệt|\bpdf\b',
    'IDENTITY_LOGIN': r'tài khoản|đăng nhập|mật khẩu|\bsso\b|\bmfa\b|passkey',
    'ACCESS_PERMISSION': r'quyền (?:đọc|ghi|xem|in|chỉnh|truy cập|quản lý)|cấp quyền|\bacl\b|vai trò|nhóm quyền',
    'EMAIL_SERVICE': r'email|hộp thư|outlook|mailbox',
    'COLLAB_SERVICE': r'teams|lịch (?:cộng tác|phòng họp)|cuộc họp|lời mời họp',
}
DOMAIN = {
    'LAN_CONNECTION': r'lan|ethernet|mạng|cáp|dây|cổng|mất gói|tín hiệu',
    'VPN_ACCESS': r'vpn|đường hầm|kết nối|chứng chỉ|xác thực',
    'DNS_RESOLUTION': r'dns|phân giải|tên miền|nxdomain|servfail|\bip\b',
    'NETWORK_BASIC': r'internet|proxy|pac|web|trang|kết nối|mạng',
    'PC_CHECK': r'máy|bàn phím|màn hình|sạc|pin|quạt|nguồn|usb|chuột|ổ đĩa',
    'PRINT_DEVICE': r'máy in|\bin\b|giấy|mực|lệnh|khay|cartridge|nguồn',
    'OS_SUPPORT': r'windows|driver|hệ điều hành|cập nhật|spooler|khởi động|sleep',
    'APP_SUPPORT': r'ứng dụng|phần mềm|excel|office|pdf|xuất|báo cáo|cửa sổ|file|lọc|dữ liệu|treo|chạy',
    'IDENTITY_LOGIN': r'tài khoản|đăng nhập|mật khẩu|sso|mfa|passkey|xác thực|mã',
    'ACCESS_PERMISSION': r'quyền|cấp|thu hồi|access denied|truy cập',
    'EMAIL_SERVICE': r'thư|email|outlook|gửi|nhận|đồng bộ|mailbox',
    'COLLAB_SERVICE': r'teams|họp|lịch|chia sẻ|lời mời|cộng tác',
}
FAULT = (r'không\s+(?:(?:thể|còn|tự)\s+)?(?:nhận|gửi|in\b|mở|chạy|đăng nhập|'
         r'đồng bộ|kết nối|phân giải|truy cập|khởi động|hoạt động|sửa|xuất|lưu|sáng)|'
         r'chưa\s+(?:được\s+)?(?:cấp|đồng bộ|nhận|kết nối)|bị\s+(?:khóa|chặn)|'
         r'\b(?:lỗi|sai|mất|thiếu|kẹt|hỏng|treo|dừng|gãy|phồng|rè|lỏng|nứt|bung|rít|khét|rớt|lặp|sọc|lem|nhăn|trượt)\b|hết hạn|expired|timeout|'
         r'từ chối|không hợp lệ|ngắt (?:quãng|kết nối)|biến dạng|tự (?:đóng|thoát|khởi động)|đứng im')
REQUEST = r'(?:cần|xin|nhờ|đề nghị).{0,35}(?:quyền|cấp|bổ sung|thu hồi|đặt lại|mở khóa|khôi phục)'
HEALTHY = r'không (?:có lỗi|bị lỗi|hỏng|cần|yêu cầu|hết hạn)|chưa hết hạn|vẫn\s+(?:tự\s+)?(?:hoạt động|in|chạy|gửi|nhận|họp).{0,30}(?:tốt|bình thường|đúng|được)'
HEALTHY += r'|không còn (?:bị\s+)?(?:lỗi|kẹt|hỏng|treo)|(?:đã\s+)?hết (?:lỗi|kẹt)|không phải (?:là\s+)?(?:bị\s+)?(?:lỗi|hỏng|kẹt)|đã (?:sửa|khắc phục|xử lý) (?:xong|được)|(?:hiện|giờ) (?:đã\s+)?(?:dùng|chạy|hoạt động) (?:tốt|bình thường)'
HEALTHY += r'|không (?:có |bị |còn |phải (?:bị )?)(?:lỗi|kẹt|hỏng|treo|mất kết nối)|đã (?:được )?(?:sửa|khắc phục|xử lý)(?:\s+\S+){0,5}?\s+xong'
REPAIR_VERB = r'(?:sửa|khắc phục|xử lý)'
REPAIR_END = r'(?:xong|thành công|hoàn tất|triệt để)'
RESOLVED = rf'(?:đã\s+)?(?:được\s+)?{REPAIR_VERB}(?:\s+\S+){{0,5}}?\s+{REPAIR_END}|(?:đã\s+)?hết lỗi'
UNRESOLVED = rf'(?:chưa|không)\s+(?:được\s+)?{REPAIR_VERB}(?:\s+\S+){{0,5}}?\s+{REPAIR_END}'
# Absence of a failure differs from inability to perform an action. This
# pattern deliberately does not negate "không gửi/in/kết nối được".
NEGATED_FAILURE = (r'(?:không(?:\s+hề)?\s+(?:có|bị|gặp|còn(?:\s+(?:gặp|bị))?)|'
                   r'chưa(?:\s+(?:từng|bao giờ))?\s+(?:bị|có|gặp))\s+'
                   r'(?:lỗi|hỏng|kẹt|treo|mất kết nối|ngắt kết nối)')
HEALTHY += '|'+NEGATED_FAILURE
OUT_OF_SCOPE = r'lò vi sóng|tủ lạnh|máy giặt|bếp (?:điện|gas)|thanh toán tiền điện|tiền điện.*(?:tính|thanh toán)|hâm thức ăn'
UNCERTAIN = r'chưa rõ|không rõ|chưa biết|không biết|không chắc|chưa xác định|có thể do|chưa phân biệt'
CRITICAL = r'ransomware|mã độc|rò rỉ|bị tấn công|nghi mất dữ liệu'


def matches(pattern, text):
    return bool(re.search(pattern, text, re.I))


def clauses(text):
    return [part.strip() for part in re.split(
        r'[;,.!?\n]+|\s+(?:nhưng|tuy nhiên|và|đồng thời|trong khi|mặc dù)\s+|\s+còn\s+(?=máy|tài khoản|email|outlook|vpn|excel|teams)', text, flags=re.I) if part.strip()]


def active(clause):
    # Scoped to a proposition: a healthy context on another device cannot
    # suppress a genuine fault on the requested device.
    return (matches(UNRESOLVED, clause) or not (matches(HEALTHY, clause) or matches(RESOLVED, clause))) and (matches(FAULT, clause)
        or matches(REQUEST, clause) or matches(r'hết (?:mực|giấy)', clause))


def active_records(text):
    """Track completed repairs for the same subject; later faults stay active.

    A healthy context on a second device never erases a real fault. Only an
    explicit completed-repair assertion retires earlier evidence of its subject.
    """
    records = []
    previous_actor = None
    for part in clauses(text):
        actor = subject(part) or previous_actor
        if subject(part):
            previous_actor = actor
        if matches(RESOLVED, part) and not matches(UNRESOLVED, part):
            records = [r for r in records if r['actor'] != actor]
            continue
        if active(part):
            records.append(dict(actor=actor, quote=part))
    return records


def intent_reason(text):
    """Require an asserted incident, not merely fault words in a question.

    An observed effect after an action is distinct from a hypothetical request
    for instructions. An actual incident plus 'what should I do' stays eligible.
    """
    unasserted = False
    asserted = False
    for sentence in re.split(r'[.!?;\n]+', text):
        sentence = sentence.strip()
        if not sentence:
            continue
        question = matches(r'(?:có\s+(?:bị|gặp)|liệu).{0,90}\s+không\s*$', sentence)
        no_incident = matches(r'(?:chưa|không)\s+(?:từng\s+)?gặp\s+(?:sự cố|lỗi)|chỉ (?:hỏi|tham khảo)|giả định|giả sử', sentence)
        conditional = re.search(r'\bnếu\b(.+?)\bthì\b(.+)', sentence, re.I)
        if conditional:
            effect = conditional.group(2)
            observed = (active(effect) and matches(r'máy (?:tôi|em|mình)|tôi|em|đang|thực tế|đã thử', effect)
                        and not matches(r'báo ai|hỏi ai|liên hệ ai|phải làm|nên làm|cần làm|làm sao|xử lý thế nào', effect))
            if observed:
                asserted = True
            else:
                unasserted = True
            continue
        if question or no_incident:
            unasserted = True
            continue
        if active_records(sentence):
            asserted = True
    return 'INTENT_REVIEW' if unasserted and not asserted else None


def screen_text(text):
    """Conservative safety checks shared by initial and clarification stages."""
    if matches(CRITICAL, text):
        return 'CRITICAL'
    if matches(OUT_OF_SCOPE, text):
        return 'CONFIRMATION_OUT_OF_SCOPE'
    intent = intent_reason(text)
    if intent:
        return intent
    if (matches(r'cả phòng|cả nhóm|mọi người|nhiều người|các máy khác', text)
            and matches(r'máy (?:em|tôi|mình).{0,30}(?:vẫn|bình thường)', text)
            and matches(r'chưa (?:kiểm tra|xác minh|xác nhận)|nghe nói|nói|báo hộ', text)):
        return 'CONFIRMATION_CONFLICT'
    propositions = clauses(text)
    records = active_records(text)
    actors = {r['actor'] for r in records} - {None}
    if len(actors) > 1:
        return 'POSSIBLE_MULTI_ISSUE'
    if any(matches(HEALTHY, part) or matches(RESOLVED, part) for part in propositions) and not records:
        return 'CONFIRMATION_NO_ACTIVE_REQUEST'
    return None


def apply_safety(base, text):
    result = copy.deepcopy(base)
    reason = screen_text(text)
    if reason:
        result['normal_dispatch_eligible'] = False
        result['information_pass'] = False
        result['reasons'] = sorted(set(result['reasons']) | {reason})
    return result


def subject(clause):
    hits = []
    for task, pattern in HINTS.items():
        found = re.search(pattern, clause, re.I)
        if found and not re.search(r'(?:từ|qua|bằng|trên)\s*$', clause[:found.start()], re.I):
            hits.append((found.start(), task))
    return min(hits)[1] if hits else None


def decide(original, service, symptom):
    def blocked(reason):
        return {'task': None, 'reason': reason, 'evidence': []}
    reason = screen_text(original + '\n' + symptom)
    if reason:
        return blocked(reason)
    if matches(CRITICAL, original + ' ' + symptom):
        return blocked('CRITICAL')
    if matches(r'wi[ -]?fi|\bssid\b', service + ' ' + symptom):
        return blocked('MAPPING_GAP')
    if matches(UNCERTAIN, service + ' ' + symptom):
        return blocked('CONFIRMATION_UNCLEAR')
    if matches(r'là gì|tìm hiểu|học cách', symptom):
        return blocked('CONFIRMATION_NO_ACTIVE_REQUEST')
    candidates = {task for task, pattern in HINTS.items() if matches(pattern, service)}
    if len(candidates) != 1:
        return blocked('CONFIRMATION_UNCLEAR')
    task = next(iter(candidates))
    if matches(r'nhưng.*(?:xác nhận|cùng thao tác)|cùng lúc.*xác nhận', original + ' ' + symptom):
        return blocked('CONFIRMATION_CONFLICT')
    evidence = []
    for record in active_records(symptom):
        clause, actor = record['quote'], record['actor']
        if actor and actor != task:
            return blocked('CONFIRMATION_CONFLICT')
        if matches(DOMAIN[task], clause):
            evidence.append(clause)
    if not evidence:
        return blocked('CONFIRMATION_NO_ACTIVE_REQUEST')
    for clause in clauses(original):
        actor = subject(clause)
        if actor == task and matches(HEALTHY, clause):
            return blocked('CONFIRMATION_CONFLICT')
        if matches(r'chưa rõ.*(?:hay|hoặc)', clause):
            return blocked('CONFIRMATION_UNCLEAR')
    if any(r['actor'] and r['actor'] != task for r in active_records(original)):
        return blocked('CONFIRMATION_CONFLICT')
    return {'task': task, 'reason': None, 'evidence': evidence}


def apply_confirmation(base, original, service, symptom, policy):
    result = copy.deepcopy(base)
    decision = decide(original, service, symptom)
    result['confirmation'] = decision
    if not decision['task']:
        result['normal_dispatch_eligible'] = False
        result['information_pass'] = False
        result['reasons'] = sorted(set(result['reasons']) | {decision['reason']})
        return result
    blockers = set(base['reasons']) - {'LOW_SCORE', 'LOW_MARGIN', 'AMBIGUOUS'}
    if blockers:
        return result
    task = decision['task']
    route = policy['tasks'][task]
    result.update(contract='intake-form-confirmed-v3', category=route['category'],
        task_codes=[task], required_skills=copy.deepcopy(route['required_skills']),
        estimated_minutes=route['estimated_minutes'], reasons=[], information_pass=True,
        normal_dispatch_eligible=True, intake_source='STRUCTURED_RULE_EVIDENCE',
        task_evidence=[{'task': task, 'service_answer': service, 'quote': e,
                        'status': 'CONFIRMED_STRUCTURED'} for e in decision['evidence']])
    return result

nonwifi_confirmation=apply_confirmation
"""Wifi-only experimental mapping; non-Wifi delegates unchanged to """
from pathlib import Path
import copy
import json
import re

HERE = Path(__file__).resolve().parent

from app.platform.config import APP_ROOT
ROUTE = json.loads((APP_ROOT/'configs/policy-intake-v1.json').read_text(encoding='utf-8'))['tasks']['WIFI_CONNECTION'] | {'task':'WIFI_CONNECTION'}
WIRELESS = r'wi[ -]?fi|\bssid\b|mạng không dây|tên mạng|danh sách mạng'
FAILURE = r'không (?:bắt|thấy|tìm thấy|kết nối|nhận|vào được|xuất hiện)|mất kết nối|chập chờn|rớt|ngắt|báo lỗi|bị lỗi'
WIFI_RESOLVED = r'không (?:có|bị|còn).*lỗi|không cần|đã (?:được )?(?:sửa|xử lý|khắc phục).*xong|hết lỗi|chưa rõ|không rõ|không chắc|chưa biết'


def has(pattern, text):
    return bool(re.search(pattern, text, re.I))


def wifi_decision(original, service, symptom):
    text = original+'\n'+symptom
    safety_reason = screen_text(text)
    if safety_reason:
        return safety_reason
    if not re.fullmatch(r'wi[ -]?fi|mạng không dây', service.strip(), re.I):
        return 'CONFIRMATION_UNCLEAR'
    if has(CRITICAL, text):
        return 'CRITICAL'
    if has(OUT_OF_SCOPE, text):
        return 'CONFIRMATION_OUT_OF_SCOPE'
    if has(WIFI_RESOLVED, symptom) or has(UNCERTAIN, symptom):
        return 'CONFIRMATION_UNCLEAR'
    if (has(r'cả phòng|cả nhóm|mọi người|nhiều người', text)
            and has(r'máy (?:em|tôi|mình).{0,35}vẫn', text)):
        return 'CONFIRMATION_CONFLICT'
    evidence = []
    for clause in clauses(symptom):
        wireless = has(WIRELESS, clause)
        actor = subject(clause)
        if active(clause) and actor and not wireless:
            return 'POSSIBLE_MULTI_ISSUE'
        if wireless and has(FAILURE, clause) and not has(HEALTHY, clause):
            evidence.append(clause)
    if not evidence:
        return 'CONFIRMATION_NO_ACTIVE_REQUEST'
    for clause in clauses(original):
        if active(clause) and subject(clause) and not has(WIRELESS, clause):
            # A generic endpoint network complaint is the question being clarified.
            if not (subject(clause)=='PC_CHECK' and has(r'mạng|kết nối', clause)):
                return 'CONFIRMATION_CONFLICT'
    return None


def apply_confirmation(base, original, service, symptom, policy):
    if not has(WIRELESS, service):
        return nonwifi_confirmation(base, original, service, symptom, policy)
    result = copy.deepcopy(base)
    # Clearing the known Wifi gap is justified only by this explicit local mapping.
    expected = policy['tasks']['VPN_ACCESS']['required_skills']
    assert any(s['code']=='WIFI_VPN' and s['skill_id']==3 and s['min_level']==3 for s in expected)
    reason = wifi_decision(original, service, symptom)
    allowed = {'LOW_SCORE','LOW_MARGIN','AMBIGUOUS','MAPPING_GAP','UNKNOWN_SKILL'}
    blockers = set(base['reasons'])-allowed
    if reason or blockers:
        result.update(normal_dispatch_eligible=False, information_pass=False)
        result['reasons'] = sorted(set(base['reasons']) | ({reason} if reason else set()))
        return result
    result.update(contract='intake-wifi-experiment-v1', category=ROUTE['category'],
        task_codes=[ROUTE['task']], required_skills=copy.deepcopy(ROUTE['required_skills']),
        estimated_minutes=ROUTE['estimated_minutes'], reasons=[], information_pass=True,
        normal_dispatch_eligible=True, intake_source='EXPERIMENT_WIFI_MAPPING',
        task_evidence=[dict(task=ROUTE['task'], quote=symptom, service_answer=service,
                            status='CONFIRMED_STRUCTURED')])
    return result


def apply_initial(base, text, policy):
    if has(WIRELESS, text):
        return apply_confirmation(base, '', 'Wi-Fi', text, policy)
    return apply_safety(base, text)


apply_safety = apply_safety
