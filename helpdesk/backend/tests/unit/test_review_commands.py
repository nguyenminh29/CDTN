"""Independent assertions for revision, policy, deadline and validation binding."""
from datetime import datetime, timedelta, timezone
import hashlib
import json

import pytest

from app.modules.tickets.corrections import prepare
from app.platform.config import APP_ROOT
from app.schemas.configuration import load_configuration
from app.schemas.contracts import Correction, RequiredSkill
from app.shared.errors import DomainError

AT = datetime(2026, 11, 12, 9, tzinfo=timezone.utc)


def inputs():
    taxonomy, policy = load_configuration(APP_ROOT / 'configs')
    catalog = dict(categories={c.code: c.id for c in taxonomy.categories}, skills={s.id: s.code for s in taxonomy.skills})
    ticket = dict(id=1, category_code='NETWORK', impact='LOW', urgency='LOW', input_revision=3, row_version=8,
        estimated_minutes=30, ticket_status='OPEN', created_at=AT - timedelta(hours=1), due_at=AT + timedelta(hours=2))
    requirements = policy.tasks[policy.category_defaults['NETWORK']].required_skills
    return ticket, requirements, policy, catalog


@pytest.mark.parametrize('validate', [False, True])
def test_derived_correction_keeps_revision_and_bounds_deadline(validate):
    ticket, skills, policy, catalog = inputs()
    fields, requirements, changed = prepare(ticket, skills, policy, Correction(estimated_minutes=45),
        validate=validate, actor_id=901, at=AT, catalog=catalog)
    assert not changed and fields['input_revision'] == 3 and fields['estimated_minutes'] == 45
    assert fields['due_at'] == (AT + timedelta(hours=2)).replace(tzinfo=None)
    assert fields['remaining_minutes'] == 45 and all(s.source == 'MANUAL' for s in requirements)
    assert fields['validated_revision'] == (3 if validate else None)
    assert fields['information_source'] == ('MANUAL_VALIDATED' if validate else 'MANUAL')
    if validate:
        payload = dict(category='NETWORK', required_skills=[s.model_dump(mode='json') for s in requirements],
            impact='LOW', urgency='LOW', priority='P4_LOW', estimated_minutes=45,
            due_at=(AT + timedelta(hours=2)).isoformat().replace('+00:00', 'Z'), policy_version=policy.version, input_revision=3)
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        assert fields['effective_data_hash'] == digest


@pytest.mark.parametrize('status', ['ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'])
def test_correction_after_assignment_preserves_actual_reservation(status):
    ticket, skills, policy, catalog = inputs()
    ticket.update(ticket_status=status, remaining_minutes=17)
    fields, _, _ = prepare(ticket, skills, policy, Correction(estimated_minutes=80),
        validate=False, actor_id=901, at=AT, catalog=catalog)
    assert 'remaining_minutes' not in fields and 'ticket_status' not in fields
    assert fields['validated_by'] is fields['validated_at'] is fields['validated_revision'] is None


def test_input_correction_increments_revision_and_uses_created_time_for_critical():
    ticket, skills, policy, catalog = inputs()
    fields, _, changed = prepare(ticket, skills, policy, Correction(impact='HIGH', urgency='HIGH'),
        validate=True, actor_id=901, at=AT, catalog=catalog)
    assert changed and fields['input_revision'] == fields['validated_revision'] == 4
    assert fields['current_analysis_id'] is None and fields['priority'] == 'P1_CRITICAL'
    assert fields['due_at'] == (ticket['created_at'] + timedelta(minutes=120)).replace(tzinfo=None)


def test_other_cannot_be_manually_validated():
    ticket, skills, policy, catalog = inputs()
    with pytest.raises(DomainError) as error:
        prepare(ticket, skills, policy, Correction(category='OTHER'), validate=True, actor_id=901, at=AT, catalog=catalog)
    assert error.value.code == 'INCOMPLETE_EFFECTIVE_DATA'


def test_input_can_be_corrected_and_critical_detected_before_any_nlp_category():
    ticket, _, policy, catalog = inputs()
    ticket.update(category_code=None, estimated_minutes=None)
    fields, requirements, changed = prepare(ticket, (), policy, Correction(impact='HIGH', urgency='HIGH'),
        validate=False, actor_id=901, at=AT, catalog=catalog)
    assert changed and fields['priority'] == 'P1_CRITICAL' and fields['input_revision'] == 4
    assert fields['category_id'] is fields['effective_data_hash'] is None and not requirements


def test_validation_hash_survives_sql_requirement_order():
    ticket, requirements, policy, catalog = inputs()
    requirements = tuple(RequiredSkill(skill_id=identity, code=code, min_level=2, mandatory=True,
        importance=1.0, source='MANUAL', evidence='Verified requirement order')
        for identity, code in catalog['skills'].items() if code in ('NET_BASIC', 'LAN_TCPIP'))
    assert len(requirements) == 2
    reversed_fields, reversed_rows, _ = prepare(ticket, requirements, policy,
        Correction(required_skills=tuple(reversed(requirements))), validate=True, actor_id=901, at=AT, catalog=catalog)
    ordered_fields, ordered_rows, _ = prepare(ticket, requirements, policy,
        Correction(required_skills=requirements), validate=True, actor_id=901, at=AT, catalog=catalog)
    assert reversed_fields['effective_data_hash'] == ordered_fields['effective_data_hash']
    assert tuple(s.skill_id for s in reversed_rows) == tuple(sorted(s.skill_id for s in ordered_rows))
