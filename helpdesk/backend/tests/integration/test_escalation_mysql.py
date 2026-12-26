"""Escalation preserves ownership and private decision audit on real MySQL."""
from threading import Barrier, Thread
import uuid

import pytest
from sqlalchemy import delete, event as sql_event, insert, select, update

from app.models import assignments, events, notifications, reviews, tickets, user_roles, users
from app.modules.reviews.escalation import EscalationService
from app.schemas.contracts import ReviewDecision
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate
from test_ticket_lifecycle_mysql import SETTINGS, client, owned, assignment, row, post, headers, fresh_ticket
from test_reassignment_mysql import frozen, unable, reassign


def escalation(engine, tid, *, version=3, key=None):
    return EscalationService(engine, SETTINGS).command(901, tid, key or uuid.uuid4().hex,
        ReviewDecision(expected_version=version, action='ESCALATE', escalation_target='IT Manager',
            reason='Need coordination and approved specialist support.'), uuid.uuid4().hex)


@pytest.mark.parametrize('with_owner', [False, True])
def test_escalation_records_exact_owner_and_keeps_status_reservation_and_blockers(mysql, with_owner):
    engine, _ = mysql
    tid, aid = owned(engine, status='IN_PROGRESS') if with_owner else (fresh_ticket(engine), None)
    if with_owner: unable(engine, tid)
    prior = row(engine, tid)
    old = assignment(engine, aid) if aid else None
    result = escalation(engine, tid, version=4 if with_owner else 3, key='escalation')[1]
    snapshot = frozen(engine)
    assert escalation(engine, tid, version=4 if with_owner else 3, key='escalation')[1] == result
    assert frozen(engine) == snapshot
    current = row(engine, tid)
    for field in ('ticket_status', 'dispatch_status', 'remaining_minutes', 'due_at', 'estimated_minutes'):
        assert current[field] == prior[field]
    if aid: assert assignment(engine, aid) == old
    with engine.connect() as c:
        event = c.execute(select(events).where(events.c.id == result['event_id'])).mappings().one()
        value = event['before_after_json']['after']
        assert value['action'] == 'ESCALATE' and value['target'] == 'IT Manager' and value['reason'] == event['reason']
        assert value['assignment_id'] == aid
        if with_owner:
            assert value['owner_at_decision'] == dict(assignment_id=aid, technician_id=1, user_id=101)
            review = c.execute(select(reviews).where(reviews.c.ticket_id == tid)).mappings().one()
            assert review['status'] == 'OPEN' and review['blocker'] and review['owner_supervisor_id'] == 901
            assert review['resolution_json'] is None


def test_review_decision_and_escalate_aliases_share_atomic_receipt(mysql, client):
    engine, _ = mysql
    tid, _ = owned(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, action='ESCALATE', escalation_target='IT Manager', reason='Coordinate')
    first = post(client, tid, 'escalate', payload, h=h, key='alias')
    assert first.status_code == 200, first.text
    snapshot = frozen(engine)
    assert post(client, tid, 'review-decision', payload, h=h, key='alias').json() == first.json()
    assert frozen(engine) == snapshot
    assert post(client, tid, 'escalate', {**payload, 'escalation_target': 'Other team'}, h=h, key='alias').status_code == 409


@pytest.mark.parametrize('change', ['role', 'account'])
def test_escalation_checks_current_authority_before_replay(mysql, client, change):
    engine, _ = mysql
    tid, _ = owned(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, action='ESCALATE', escalation_target='IT Manager', reason='Need support')
    assert post(client, tid, 'escalate', payload, h=h, key='auth').status_code == 200
    with engine.begin() as c:
        if change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 901, user_roles.c.role_code == 'SUPERVISOR'))
        else: c.execute(update(users).where(users.c.id == 901).values(is_active=False))
    before = frozen(engine)
    assert post(client, tid, 'escalate', payload, h=h, key='auth').status_code == (403 if change == 'role' else 401)
    assert frozen(engine) == before


@pytest.mark.parametrize('stage', ['review', 'ticket', 'event', 'notification', 'response'])
def test_escalation_review_event_notification_response_rollback(mysql, stage):
    engine, _ = mysql
    tid, _ = owned(engine)
    unable(engine, tid)
    prefix = dict(review='UPDATE review_cases', ticket='UPDATE tickets', event='INSERT INTO ticket_events',
        notification='INSERT INTO notifications', response='UPDATE idempotency_records')[stage]
    before = frozen(engine)
    def fail(c, cursor, statement, parameters, context, many):
        if statement.startswith(prefix): raise RuntimeError('P702_ESCALATION_ROLLBACK')
    sql_event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='P702_ESCALATION_ROLLBACK'): escalation(engine, tid, version=4, key='atomic')
    finally: sql_event.remove(engine, 'before_cursor_execute', fail)
    assert frozen(engine) == before
    assert escalation(engine, tid, version=4, key='atomic')[0] == 200


def test_escalation_private_target_reason_never_leaks_to_requester(mysql, client):
    engine, _ = mysql
    tid, _ = owned(engine)
    escalation(engine, tid)
    h = headers(client, 'requester@helpdesk.demo')
    response = client.get(f'/api/v1/tickets/{tid}/events', headers=h)
    assert response.status_code == 200
    assert 'IT Manager' not in response.text and 'specialist support' not in response.text
    assert client.get(f'/api/v1/tickets/{tid}/candidates', headers=h).status_code == 403


def test_escalation_http_invalid_state_action_target_role_and_missing(mysql, client):
    engine, _ = mysql
    tid, _ = owned(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, action='ESCALATE', escalation_target='IT Manager', reason='Coordinate')
    for bad in ({'escalation_target': ''}, {'reason': ''}, {'technician_id': 2}):
        assert post(client, tid, 'escalate', {**payload, **bad}, h=h).status_code == 422
    assert post(client, tid, 'escalate', {**payload, 'action': 'VALIDATE'}, h=h).status_code == 422
    assert post(client, tid, 'escalate', {**payload, 'expected_version': 1}, h=h).status_code == 409
    assert post(client, 999999, 'escalate', payload, h=h).status_code == 404
    for email in ('requester@helpdesk.demo', 'requester2@helpdesk.demo', 'manager@helpdesk.demo', 'admin@helpdesk.demo'):
        assert post(client, tid, 'escalate', payload, h=headers(client, email)).status_code == 403


def test_concurrent_same_escalation_key_yields_one_event_and_receipt(mysql):
    engine, _ = mysql
    tid, _ = owned(engine)
    barrier, results = Barrier(2), []
    def run():
        barrier.wait()
        results.append(escalation(engine, tid, key='concurrent'))
    threads = [Thread(target=run) for _ in range(2)]
    for thread in threads: thread.start()
    for thread in threads: thread.join(20); assert not thread.is_alive()
    assert len(results) == 2 and results[0] == results[1]
    with engine.connect() as c:
        assert len(c.execute(select(events).where(events.c.ticket_id == tid, events.c.type == 'ESCALATED')).all()) == 1


def test_owner_after_escalation_changes_only_through_reassign_and_audit_stays(mysql):
    engine, _ = mysql
    tid, old = owned(engine)
    decision = escalation(engine, tid)[1]
    new = reassign(engine, tid, version=4)[1]
    with engine.connect() as c:
        audit = c.execute(select(events.c.before_after_json).where(events.c.id == decision['event_id'])).scalar_one()
    assert audit['after']['assignment_id'] == old and new['assignment_id'] != old
