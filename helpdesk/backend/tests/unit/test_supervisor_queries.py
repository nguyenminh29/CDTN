"""Independent literal expectations for read-only resource assessment."""
from datetime import datetime, timedelta, timezone
import copy

import pytest

from app.modules.dispatch.queries import assess_resource
from app.platform.config import APP_ROOT
from app.schemas.configuration import Policy

AT = datetime(2026, 11, 9, 9, tzinfo=timezone.utc)
POLICY = Policy.model_validate_json((APP_ROOT / 'configs/policy-v1.json').read_text(encoding='utf-8'))


def inputs():
    row = dict(id=1, user_id=101, resource_version=4, account_active=True, available=True,
        capacity_minutes=60, max_active=2, ticket_minutes=30,
        availability_json=dict(timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59', leave_from=None, leave_to=None))
    skills = [dict(skill_code='NET_BASIC', level=3, verified_by=900, verified_at=AT)]
    requirements = [dict(skill_code='NET_BASIC', min_level=3, mandatory=True, skill_active=True)]
    old = [dict(technician_id=1, ticket_status='IN_PROGRESS', remaining_minutes=30)]
    return row, ['TECHNICIAN'], skills, old, requirements


@pytest.mark.parametrize('status,load,active', [('ASSIGNED', 30, 1), ('IN_PROGRESS', 30, 1),
    ('WAITING_REQUESTER', 30, 1), ('RESOLVED', 0, 0), ('CLOSED', 0, 0)])
def test_candidate_reservations_are_state_based(status, load, active):
    row, roles, skills, old, requirements = inputs()
    old[0]['ticket_status'] = status
    value = assess_resource(row, roles, skills, old, requirements, POLICY, AT, ())
    assert (value.workload_minutes, value.active_count, value.residual_minutes, value.slots) == (load, active, 60 - load, 2 - active)
    assert value.resource_eligible and value.eligible_for_auto


@pytest.mark.parametrize('case,reason', [('account', 'NO_AVAILABLE_TECH'), ('role', 'NO_AVAILABLE_TECH'),
    ('manual', 'NO_AVAILABLE_TECH'), ('weekday', 'NO_AVAILABLE_TECH'), ('leave', 'NO_AVAILABLE_TECH'),
    ('skill', 'NO_SKILL_CANDIDATE'), ('catalog', 'UNKNOWN_SKILL'), ('capacity', 'NO_CAPACITY'),
    ('slots', 'NO_ACTIVE_SLOT'), ('unknown', 'NO_CAPACITY'), ('future_leave', 'NO_CAPACITY')])
def test_literal_resource_exclusion_cases(case, reason):
    row, roles, skills, old, requirements = inputs()
    if case == 'account': row['account_active'] = False
    elif case == 'role': roles.clear()
    elif case == 'manual': row['available'] = False
    elif case == 'weekday': row['availability_json']['weekdays'] = [(AT.weekday() + 1) % 7]
    elif case == 'leave': row['availability_json'].update(leave_from=(AT-timedelta(minutes=1)).isoformat(), leave_to=(AT+timedelta(hours=1)).isoformat())
    elif case == 'skill': skills[0]['level'] = 2
    elif case == 'catalog': requirements[0]['skill_active'] = False
    elif case == 'capacity': row['capacity_minutes'] = 50
    elif case == 'slots': row['max_active'] = 1
    elif case == 'unknown': old[0]['remaining_minutes'] = None
    elif case == 'future_leave': row['availability_json'].update(leave_from=(AT+timedelta(minutes=10)).isoformat(), leave_to=(AT+timedelta(hours=1)).isoformat())
    value = assess_resource(row, roles, skills, old, requirements, POLICY, AT, ())
    assert reason in value.exclusion_reasons and not value.eligible_for_auto
    assert value.residual_minutes >= 0 and value.slots >= 0


def test_resource_conditions_are_separate_from_ticket_gate_and_policy_horizon():
    row, roles, skills, old, requirements = inputs()
    before = copy.deepcopy((row, roles, skills, old, requirements))
    value = assess_resource(row, roles, skills, old, requirements, POLICY, AT, ('REVIEW_BLOCKER',))
    assert value.resource_eligible and not value.eligible_for_auto and value.exclusion_reasons == ()
    short = POLICY.model_copy(update={'horizon_minutes': 10})
    value = assess_resource(row, roles, skills, old, requirements, short, AT, ())
    assert value.horizon_minutes == 10 and value.residual_minutes == 0 and value.overloaded
    assert (row, roles, skills, old, requirements) == before
