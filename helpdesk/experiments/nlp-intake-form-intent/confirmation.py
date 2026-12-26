"""Wifi-only experimental mapping; non-Wifi delegates unchanged to v3."""
from pathlib import Path
import copy
import json
import re

HERE = Path(__file__).resolve().parent
import core_confirmation as v3
ROUTE = json.loads((HERE/'wifi-route.json').read_text(encoding='utf-8'))
WIRELESS = r'wi[ -]?fi|\bssid\b|mạng không dây|tên mạng|danh sách mạng'
FAILURE = r'không (?:bắt|thấy|tìm thấy|kết nối|nhận|vào được|xuất hiện)|mất kết nối|chập chờn|rớt|ngắt|báo lỗi|bị lỗi'
RESOLVED = r'không (?:có|bị|còn).*lỗi|không cần|đã (?:được )?(?:sửa|xử lý|khắc phục).*xong|hết lỗi|chưa rõ|không rõ|không chắc|chưa biết'


def has(pattern, text):
    return bool(re.search(pattern, text, re.I))


def wifi_decision(original, service, symptom):
    text = original+'\n'+symptom
    safety_reason = v3.screen_text(text)
    if safety_reason:
        return safety_reason
    if not re.fullmatch(r'wi[ -]?fi|mạng không dây', service.strip(), re.I):
        return 'CONFIRMATION_UNCLEAR'
    if has(v3.CRITICAL, text):
        return 'CRITICAL'
    if has(v3.OUT_OF_SCOPE, text):
        return 'CONFIRMATION_OUT_OF_SCOPE'
    if has(RESOLVED, symptom) or has(v3.UNCERTAIN, symptom):
        return 'CONFIRMATION_UNCLEAR'
    if (has(r'cả phòng|cả nhóm|mọi người|nhiều người', text)
            and has(r'máy (?:em|tôi|mình).{0,35}vẫn', text)):
        return 'CONFIRMATION_CONFLICT'
    evidence = []
    for clause in v3.clauses(symptom):
        wireless = has(WIRELESS, clause)
        actor = v3.subject(clause)
        if v3.active(clause) and actor and not wireless:
            return 'POSSIBLE_MULTI_ISSUE'
        if wireless and has(FAILURE, clause) and not has(v3.HEALTHY, clause):
            evidence.append(clause)
    if not evidence:
        return 'CONFIRMATION_NO_ACTIVE_REQUEST'
    for clause in v3.clauses(original):
        if v3.active(clause) and v3.subject(clause) and not has(WIRELESS, clause):
            # A generic endpoint network complaint is the question being clarified.
            if not (v3.subject(clause)=='PC_CHECK' and has(r'mạng|kết nối', clause)):
                return 'CONFIRMATION_CONFLICT'
    return None


def apply_confirmation(base, original, service, symptom, policy):
    if not has(WIRELESS, service):
        return v3.apply_confirmation(base, original, service, symptom, policy)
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
    return v3.apply_safety(base, text)


apply_safety = v3.apply_safety
