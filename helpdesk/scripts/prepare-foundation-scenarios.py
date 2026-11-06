"""P1-04 typed development inputs/expected outcomes, not a solver or DB test run."""
import copy
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.schemas.dataset import DevelopmentScenario
from app.schemas.contracts import effective_fingerprint
from foundation_common import ROOT, file_hash, write_artifact


def main():
    policy = json.loads((ROOT / 'configs/policy-v1.json').read_text(encoding='utf-8'))
    resources = json.loads((ROOT / 'configs/resources-v1.json').read_text(encoding='utf-8'))['technicians']
    as_of, horizon_end = '2026-11-05T02:00:00Z', '2026-11-05T06:00:00Z'

    def ticket(number=1, task='NETWORK_BASIC', minutes=30, priority='P3_MEDIUM', deadline='2026-11-06T02:00:00Z', blockers=None):
        effective = {'category': policy['tasks'][task]['category'], 'required_skills': copy.deepcopy(policy['tasks'][task]['required_skills']),
            'impact': 'LOW', 'urgency': 'MEDIUM', 'priority': priority, 'estimated_minutes': minutes, 'due_at': deadline,
            'policy_version': 'policy-v1', 'input_revision': 1, 'row_version': 1, 'effective_data_hash': 'a' * 64,
            'information_source': 'NLP_POLICY', 'validation': None}
        if priority == 'P2_HIGH':
            effective['urgency'] = 'HIGH'
        if priority == 'P1_CRITICAL':
            effective['impact'] = effective['urgency'] = 'HIGH'
        return {'ticket_id': number, 'created_at': as_of, 'ticket_status': 'OPEN',
                'dispatch_status': 'REVIEW_REQUIRED' if blockers else 'READY', 'effective': effective,
                'review_blockers': blockers or []}

    def existing(number=901, tech=1, minutes=30, status='IN_PROGRESS', pending=False):
        return {'assignment_id': number, 'ticket_id': number, 'technician_id': tech, 'ticket_status': status,
            'remaining_minutes': minutes, 'assigned_at': '2026-11-05T01:50:00Z', 'due_at': '2026-11-05T10:00:00Z',
            'priority': 'P3_MEDIUM', 'pending_reopen': pending}

    def snapshot(tickets=None, techs=None, old=None):
        return {'snapshot_id': 'set-by-case', 'department_id': 1, 'as_of': as_of, 'horizon_end': horizon_end,
            'dispatch_version': 1, 'policy_version': 'policy-v1', 'config_hash': file_hash('configs/policy-v1.json'),
            'tickets': [ticket()] if tickets is None else tickets, 'technicians': copy.deepcopy(resources[:2] if techs is None else techs),
            'existing_assignments': old or []}

    cases = []

    def add(name, covers, snap, expected, mutation=None):
        snap['snapshot_id'] = name
        for item in snap['tickets']:
            item['effective']['effective_data_hash'] = effective_fingerprint(item['effective'])
        value = DevelopmentScenario(scenario_id=name, covers=covers, snapshot=snap, expected=expected, mutation=mutation)
        cases.append(value.model_dump(mode='json'))

    add('F-S01-normal', ['S-01'], snapshot(), {'stage': 'dispatch', 'description': 'Một ticket thường đủ dữ liệu/nguồn lực được giao; chưa kiểm UI/lifecycle.', 'assigned_count': 1})
    add('F-S01-existing-fixed', ['S-01', 'S-10'], snapshot(old=[existing()]), {'stage': 'dispatch', 'description': 'Assignment cũ giữ owner; chỉ ticket chưa giao là biến quyết định.', 'assigned_count': 1, 'preserved_owners': [[901, 1]]})
    rare = ticket(2, 'IDENTITY_LOGIN', 60)
    rare['effective']['required_skills'][0]['min_level'] = 4
    add('F-S02-rare-skill', ['S-02'], snapshot([ticket(1, minutes=60), rare]), {'stage': 'dispatch', 'description': 'Hai ticket cạnh tranh slot: chỉ T1→B, T2→A giao được cả hai; estimate là giả định scenario 60 phút.', 'assignments': [[1, 2], [2, 1]], 'assigned_count': 2})
    add('F-S03-priority-capacity', ['S-03'], snapshot([ticket(1, minutes=60, priority='P2_HIGH'), ticket(2, minutes=60, priority='P4_LOW')], [resources[0]]), {'stage': 'dispatch', 'description': 'Một slot: weighted unassigned chọn P2 thay P4, không gọi đây là strict priority tổng quát.', 'assignments': [[1, 1]], 'assigned_count': 1, 'must_remain_unassigned': [2]})
    no_skill = ticket(2, 'DNS_RESOLUTION')
    add('F-S04-one-no-skill', ['S-04'], snapshot([ticket(), no_skill]), {'stage': 'dispatch', 'description': 'Không có DNS skill trong A/B; ticket NET khác vẫn được giao.', 'assigned_count': 1, 'must_remain_unassigned': [2], 'reasons': ['NO_SKILL_CANDIDATE']})
    add('F-S04-no-resources', ['S-04'], snapshot(techs=[]), {'stage': 'dispatch', 'description': 'Tập nguồn lực rỗng vẫn có phương án all-unassigned, không suy SLA risk từ all(empty).', 'assigned_count': 0, 'must_remain_unassigned': [1], 'reasons': ['NO_AVAILABLE_TECH']})
    off = copy.deepcopy(resources[:2])
    for r in off:
        r['shift_start'], r['shift_end'] = '2026-11-05T07:00:00Z', '2026-11-05T10:00:00Z'
    add('F-S05-off-shift', ['S-05'], snapshot(techs=off), {'stage': 'dispatch', 'description': 'Chưa vào ca, không nhận assignment mới.', 'assigned_count': 0, 'must_remain_unassigned': [1], 'reasons': ['NO_AVAILABLE_TECH']})
    leave = copy.deepcopy(resources[:2]); leave[0]['on_leave'] = True; leave[1]['available'] = False
    add('F-S05-leave-unavailable', ['S-05'], snapshot(techs=leave), {'stage': 'dispatch', 'description': 'Nghỉ phép và manual unavailable đều bị loại.', 'assigned_count': 0, 'must_remain_unassigned': [1], 'reasons': ['NO_AVAILABLE_TECH']})
    add('F-minutes-short', ['S-03'], snapshot([ticket(minutes=61)]), {'stage': 'dispatch', 'description': '61 phút lớn hơn capacity 60 của mọi người; queue không vượt hard constraint.', 'assigned_count': 0, 'must_remain_unassigned': [1], 'reasons': ['NO_CAPACITY']})
    add('F-slots-full', ['S-03'], snapshot(old=[existing(901, 1, 1), existing(902, 2, 1)]), {'stage': 'dispatch', 'description': 'Còn phút nhưng cả hai đã dùng hết active slot; không giao mới.', 'assigned_count': 0, 'must_remain_unassigned': [1], 'preserved_owners': [[901, 1], [902, 2]], 'reasons': ['NO_ACTIVE_SLOT']})
    add('F-S06-near-deadline', ['S-06'], snapshot([ticket(minutes=60, deadline='2026-11-05T02:10:00Z')]), {'stage': 'review', 'description': 'Có cặp đủ hard constraints nhưng risk=round(1000*(60-10)/240)=208; dưới ngưỡng 250 trước giải, projection hoàn tất sau hạn phải mở SLA_RISK và rebuild; không thêm deadline hard constraint.', 'must_remain_unassigned': [1], 'reasons': ['SLA_RISK']})
    add('F-S06-breached-no-skill', ['S-06', 'S-04'], snapshot([ticket(task='DNS_RESOLUTION', deadline='2026-11-05T01:59:00Z')]), {'stage': 'review', 'description': 'Quá hạn mở blocker riêng dù cũng thiếu DNS skill; reason không bị all(empty) tạo giả.', 'must_remain_unassigned': [1], 'reasons': ['SLA_BREACHED', 'NO_SKILL_CANDIDATE']})
    add('F-S07-information-review', ['S-07'], snapshot([ticket(blockers=['AMBIGUOUS'])]), {'stage': 'review', 'description': 'Input mơ hồ phải review; effective trong fixture là dữ liệu giả định chưa được xác minh, không đưa vào auto.', 'must_remain_unassigned': [1], 'reasons': ['AMBIGUOUS']})
    add('F-S07-resource-retry', ['S-07', 'S-10'], snapshot(old=[existing(901, 1, 60), existing(902, 2, 60)]), {'stage': 'command', 'description': 'NO_CAPACITY review không blocker; sau resolve giải phóng tải thì lượt quét xét lại được mà không cần duyệt.', 'must_retry': True, 'reasons': ['NO_CAPACITY']}, {'operation': 'resolve_existing_then_rescan', 'ticket_id': 901, 'resource_review_blocker': False})
    add('F-S08-critical', ['S-08'], snapshot([ticket(priority='P1_CRITICAL', blockers=['CRITICAL'])]), {'stage': 'review', 'description': 'Critical cần alert/review ngay; không vào normal auto dù đủ NET skill và phút.', 'must_remain_unassigned': [1], 'reasons': ['CRITICAL']})
    add('F-S09-unable-owner-kept', ['S-09'], snapshot(tickets=[], old=[existing()]), {'stage': 'command', 'description': 'Unable mở review và giữ owner/reservation cũ cho tới quyết định reassign hợp lệ.', 'preserved_owners': [[901, 1]], 'reasons': ['TECHNICIAN_UNABLE']}, {'operation': 'unable', 'ticket_id': 901, 'expected_version': 1, 'reason': 'Giả định technician không thể xử lý'})
    add('F-S09-reassign-reject', ['S-09'], snapshot(tickets=[], old=[existing()]), {'stage': 'command', 'description': 'Người mới không đủ skill bắt buộc: từ chối reassign, old owner còn nguyên; không kiểm transaction thật trong P1.', 'must_reject': True, 'preserved_owners': [[901, 1]]}, {'operation': 'reassign', 'ticket_id': 901, 'technician_id': 2, 'required_skill_override': 'IDENTITY_ACCESS', 'remaining_minutes': 30})
    add('F-S10-stale-version', ['S-10'], snapshot(), {'stage': 'commit', 'description': 'dispatch version thay trong khi solve: proposal cũ STALE, rollback và chụp lại.', 'must_reject': True, 'must_retry': True, 'reasons': ['STALE_SNAPSHOT']}, {'operation': 'change_dispatch_version', 'from': 1, 'to': 2})
    add('F-S10-idempotency', ['S-10'], snapshot(), {'stage': 'command', 'description': 'Key scope user/operation/resource; cùng payload trả kết quả cũ, khác hash 409; không tạo owner thứ hai.', 'assigned_count': 1}, {'operation': 'replay_same_key', 'same_payload_response': 'cached', 'different_payload_status': 409})
    add('F-S10-shift-expires', ['S-05', 'S-10'], snapshot(), {'stage': 'commit', 'description': 'Thời gian qua hết ca dù version không đổi: revalidate từ chối nhận mới.', 'must_reject': True}, {'operation': 'advance_clock', 'commit_at': '2026-11-05T10:00:00Z', 'dispatch_version_unchanged': True})
    add('F-S11-existing-overload', ['S-11'], snapshot(old=[existing(901, 1, 90)]), {'stage': 'dispatch', 'description': 'A quá tải cũ: residual clamp 0, model vẫn nhận B và giữ A làm owner cũ.', 'assignments': [[1, 2]], 'assigned_count': 1, 'preserved_owners': [[901, 1]], 'reasons': ['OVERLOAD']})
    add('F-S11-waiting-reservation', ['S-11'], snapshot(old=[existing(901, 1, 60, 'WAITING_REQUESTER')]), {'stage': 'dispatch', 'description': 'WAITING_REQUESTER vẫn giữ phút/slot; chỉ B nhận việc mới.', 'assignments': [[1, 2]], 'assigned_count': 1, 'preserved_owners': [[901, 1]]})
    add('F-S12-reopen-no-capacity', ['S-12'], snapshot(tickets=[], old=[existing(901, 1, 0, 'RESOLVED', True), existing(902, 1, 60)]), {'stage': 'command', 'description': 'Resume cần 30 phút nhưng owner đã hết slot/phút: giữ pending, không tăng tải, chặn close và giữ hạn/attempt.', 'must_reject': True, 'preserved_owners': [[901, 1], [902, 1]], 'reasons': ['REOPEN_REQUEST', 'NO_CAPACITY']}, {'operation': 'RESUME_REOPEN', 'ticket_id': 901, 'remaining_minutes': 30, 'can_confirm_close': False, 'deadline_must_not_reset': True})
    add('F-S12-reopen-resume', ['S-12'], snapshot(tickets=[], old=[existing(901, 1, 0, 'RESOLVED', True)]), {'stage': 'command', 'description': 'IT xác nhận remaining 30, owner đủ nguồn lực: reserve một lần, IN_PROGRESS, giữ attempt và hạn gốc.', 'preserved_owners': [[901, 1]]}, {'operation': 'RESUME_REOPEN', 'ticket_id': 901, 'remaining_minutes': 30, 'expected_status': 'IN_PROGRESS', 'deadline_must_not_reset': True})
    assert len(cases) == 24
    write_artifact('datasets/scenarios-v1/scenarios.json', {'version': 'scenarios-v1', 'source': 'synthetic_development_fixtures',
        'scenario_count': len(cases), 'task': 'P1-04', 'separate_from': ['foundation-v1 NLP samples', 'historical pilot', 'final engine test'],
        'not_claimed': ['solver performance', 'production engine validation', 'API/DB transaction acceptance', 'AT-01..29 PASS'], 'cases': cases})
    print('Prepared 24 typed development scenarios covering S-01..12; expected outcomes only, no solver or DB execution')


if __name__ == '__main__':
    main()
