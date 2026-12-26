"""Real MySQL ownership, reservation, replay, rollback and resource contention."""
from datetime import timedelta, timezone
from threading import Barrier, Thread
import uuid

import pytest
from sqlalchemy import delete, event as sql_event, insert, select, update

from app.models import assignments, events, idempotency, notifications, now, policies, reviews, state, technician_skills, technicians, tickets, user_roles, users
from app.modules.dispatch.reassignment import ReassignmentService
from app.modules.dispatch.service import DispatchService
from app.modules.tickets.service import LifecycleService
from app.modules.tickets.schemas import UnableTicket
from app.schemas.contracts import Reassign
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate, business
from test_ticket_lifecycle_mysql import SETTINGS, client, owned, row, assignment, post, headers, fresh_ticket


def reassign(engine, tid, *, version=3, key=None, technician=1, minutes=25, uid=901, ack=True, at=None):
    return ReassignmentService(engine, SETTINGS, clock=lambda: at or now()).command(uid, tid, key or uuid.uuid4().hex,
        Reassign(expected_version=version, technician_id=technician, remaining_minutes=minutes,
            reason='Supervisor confirmed remaining work and reassignment.', risk_acknowledged=ack), uuid.uuid4().hex)


def unable(engine, tid, *, version=3, uid=101, key=None):
    return LifecycleService(engine, SETTINGS).command(uid, tid, 'unable', key or uuid.uuid4().hex,
        UnableTicket(expected_version=version, reason='Need a different verified skill to proceed.'), uuid.uuid4().hex)


def target_two(engine):
    with engine.begin() as c:
        skills = [dict(r) for r in c.execute(select(technician_skills).where(technician_skills.c.technician_id == 1)).mappings()]
        c.execute(delete(technician_skills).where(technician_skills.c.technician_id == 2))
        c.execute(insert(technician_skills), [{**r, 'technician_id': 2} for r in skills])


def frozen(engine):
    with engine.connect() as c:
        return {**business(engine), 'receipts': [dict(r) for r in c.execute(select(idempotency).order_by(idempotency.c.id)).mappings()]}


def test_p703_resolved_without_pending_cannot_be_reassigned(mysql):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    before=frozen(engine)
    with pytest.raises(DomainError,match='REASSIGN_REQUIRES_ACTIVE_WORK'):
        reassign(engine,tid)
    assert frozen(engine)==before


@pytest.mark.parametrize('status', ['ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'])
def test_unable_retains_every_reservation_and_dedupes_review_and_notice(mysql, status):
    engine, _ = mysql
    tid, aid = owned(engine, status=status)
    before, old = row(engine, tid), assignment(engine, aid)
    first = unable(engine, tid, key='unable')[1]
    snap = frozen(engine)
    assert unable(engine, tid, key='unable')[1] == first and frozen(engine) == snap
    unable(engine, tid, version=4)
    current = row(engine, tid)
    for key in ('ticket_status', 'dispatch_status', 'remaining_minutes', 'due_at', 'estimated_minutes'):
        assert current[key] == before[key]
    assert assignment(engine, aid) == old
    with engine.connect() as c:
        cases = list(c.execute(select(reviews).where(reviews.c.ticket_id == tid)).mappings())
        assert len(cases) == 1 and cases[0]['reason_code'] == 'TECHNICIAN_UNABLE' and cases[0]['blocker']
        assert cases[0]['status'] == 'OPEN'
        assert len(c.execute(select(notifications).where(notifications.c.ticket_id == tid)).all()) == 1
        audit = list(c.execute(select(events).where(events.c.ticket_id == tid)).mappings())
        assert len(audit) == 2 and all(r['reason'] and r['actor_id'] == 101 for r in audit)


@pytest.mark.parametrize('change', ['owner', 'role', 'account'])
def test_unable_rechecks_current_authority_before_replay_even_with_own_read(mysql, client, change):
    engine, _ = mysql
    tid, _ = owned(engine, requester=101)
    h = headers(client, 'requester2@helpdesk.demo')
    payload = dict(expected_version=3, reason='Need help')
    assert post(client, tid, 'unable', payload, h=h, key='authority').status_code == 200
    with engine.begin() as c:
        if change == 'owner': c.execute(update(assignments).where(assignments.c.ticket_id == tid).values(technician_id=2))
        elif change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'TECHNICIAN'))
        else: c.execute(update(users).where(users.c.id == 101).values(is_active=False))
    before = frozen(engine)
    assert post(client, tid, 'unable', payload, h=h, key='authority').status_code == (401 if change == 'account' else 403)
    assert frozen(engine) == before


@pytest.mark.parametrize('same_tech', [False, True])
def test_reassign_atomic_history_old_new_receipt_and_new_accept(mysql, client, same_tech):
    engine, _ = mysql
    tid, aid = owned(engine, status='IN_PROGRESS')
    target_two(engine)
    unable(engine, tid)
    before = row(engine, tid)
    target = 1 if same_tech else 2
    result = reassign(engine, tid, version=4, technician=target, key='new-owner')[1]
    snapshot = frozen(engine)
    assert reassign(engine, tid, version=4, technician=target, key='new-owner')[1] == result
    assert frozen(engine) == snapshot
    old, new = assignment(engine, aid), assignment(engine, result['assignment_id'])
    assert old['ended_at'] is not None and old['end_reason'] == 'REASSIGNED' and old['accepted_at'] is not None
    assert new['ended_at'] is None and new['accepted_at'] is None and new['technician_id'] == target
    current = row(engine, tid)
    assert current['remaining_minutes'] == 25 and current['estimated_minutes'] == before['estimated_minutes'] == 30
    assert current['due_at'] == before['due_at'] and current['ticket_status'] == 'ASSIGNED'
    assert current['effective_data_hash'] == before['effective_data_hash']
    with engine.connect() as c:
        assert c.execute(select(reviews.c.status).where(reviews.c.ticket_id == tid)).scalar_one() == 'RESOLVED'
        audit = c.execute(select(events).where(events.c.id == result['event_id'])).mappings().one()
        assert audit['before_after_json']['before']['assignment_id'] == aid
        assert audit['before_after_json']['after']['new_assignment']['id'] == new['id']
    h = headers(client, 'requester2@helpdesk.demo' if target == 1 else 'tech2@helpdesk.demo')
    assert post(client, tid, 'start', dict(expected_version=5), h=h).status_code == 409
    assert post(client, tid, 'accept', dict(expected_version=5), h=h).status_code == 200
    assert post(client, tid, 'start', dict(expected_version=6), h=h).status_code == 200
    if not same_tech:
        assert post(client, tid, 'unable', dict(expected_version=7, reason='old owner'), h=headers(client, 'requester2@helpdesk.demo')).status_code in (403, 404)


def test_same_technician_replaces_old_minutes_and_slot_without_early_release(mysql):
    engine, _ = mysql
    tid, _ = owned(engine, status='IN_PROGRESS', minutes=30)
    with engine.begin() as c:
        c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=30, max_active=1))
    assert reassign(engine, tid, minutes=30)[0] == 200
    before = frozen(engine)
    with pytest.raises(DomainError, match='TECHNICIAN_INELIGIBLE'):
        reassign(engine, tid, version=4, minutes=31)
    assert frozen(engine) == before


@pytest.mark.parametrize('change', ['skill', 'account', 'role', 'available', 'shift', 'leave', 'minutes', 'slots', 'policy', 'hash', 'revision', 'validation', 'blocker', 'deadline'])
def test_reassign_revalidates_all_hard_constraints_and_current_ticket_data(mysql, change):
    engine, _ = mysql
    tid, _ = owned(engine)
    with engine.begin() as c:
        if change == 'skill': c.execute(delete(technician_skills).where(technician_skills.c.technician_id == 1))
        elif change == 'account': c.execute(update(users).where(users.c.id == 101).values(is_active=False))
        elif change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'TECHNICIAN'))
        elif change == 'available': c.execute(update(technicians).where(technicians.c.id == 1).values(available=False))
        elif change in ('shift', 'leave'):
            at = now().replace(tzinfo=timezone.utc)
            c.execute(update(technicians).where(technicians.c.id == 1).values(availability_json=dict(timezone='UTC',
                weekdays=[] if change == 'shift' else list(range(7)), start='00:00', end='23:59',
                leave_from=(at-timedelta(minutes=1)).isoformat() if change == 'leave' else None,
                leave_to=(at+timedelta(hours=1)).isoformat() if change == 'leave' else None)))
        elif change == 'minutes': c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=20))
        elif change == 'slots': c.execute(update(technicians).where(technicians.c.id == 1).values(max_active=0))
        elif change == 'policy': c.execute(update(policies).values(config_hash='c'*64))
        elif change == 'hash': c.execute(update(tickets).where(tickets.c.id == tid).values(effective_data_hash='c'*64))
        elif change == 'revision': c.execute(update(tickets).where(tickets.c.id == tid).values(input_revision=2))
        elif change == 'validation': c.execute(update(tickets).where(tickets.c.id == tid).values(validated_revision=None))
        elif change == 'deadline': c.execute(update(tickets).where(tickets.c.id == tid).values(created_at=now()-timedelta(days=7)))
        else: c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code='INCOMPLETE_INFO',blocker=True,dedupe_key=uuid.uuid4().hex))
    before = frozen(engine)
    with pytest.raises(DomainError) as error: reassign(engine, tid)
    assert error.value.status in (409, 422) and frozen(engine) == before


@pytest.mark.parametrize('stage', ['old', 'new', 'ticket', 'event', 'review', 'notification', 'response'])
def test_all_reassign_writes_and_receipt_rollback_together(mysql, stage):
    engine, _ = mysql
    tid, _ = owned(engine)
    unable(engine, tid)
    targets = dict(old='UPDATE ticket_assignments', new='INSERT INTO ticket_assignments', ticket='UPDATE tickets',
        event='INSERT INTO ticket_events', review='UPDATE review_cases', notification='INSERT INTO notifications', response='UPDATE idempotency_records')
    before = frozen(engine)
    def fail(c, cursor, statement, parameters, context, many):
        if statement.startswith(targets[stage]): raise RuntimeError('P702_ATOMIC_FAILURE')
    sql_event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='P702_ATOMIC_FAILURE'): reassign(engine, tid, version=4, key='atomic')
    finally: sql_event.remove(engine, 'before_cursor_execute', fail)
    assert frozen(engine) == before
    assert reassign(engine, tid, version=4, key='atomic')[0] == 200


@pytest.mark.parametrize('change', ['owner', 'role', 'account'])
def test_reassign_authorization_before_cached_response(mysql, client, change):
    engine, _ = mysql
    tid, _ = owned(engine)
    target_two(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, technician_id=2, remaining_minutes=25, reason='confirmed', risk_acknowledged=True)
    result = post(client, tid, 'reassign', payload, h=h, key='replay')
    assert result.status_code == 200, result.text
    assert post(client, tid, 'reassign', payload, h=h, key='replay').json() == result.json()
    assert post(client, tid, 'reassign', {**payload, 'remaining_minutes': 24}, h=h, key='replay').status_code == 409
    with engine.begin() as c:
        if change == 'owner': c.execute(update(assignments).where(assignments.c.id == result.json()['assignment_id']).values(technician_id=1))
        elif change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 901, user_roles.c.role_code == 'SUPERVISOR'))
        else: c.execute(update(users).where(users.c.id == 901).values(is_active=False))
    before = frozen(engine)
    assert post(client, tid, 'reassign', payload, h=h, key='replay').status_code == (401 if change == 'account' else 403 if change == 'role' else 409)
    assert frozen(engine) == before


@pytest.mark.parametrize('kind', ['same-key', 'same-ticket', 'two-tickets-minutes', 'two-tickets-slots', 'auto', 'manual'])
def test_reassign_serializes_with_other_reassign_manual_and_auto(mysql, kind):
    engine, _ = mysql
    target_two(engine)
    first, _ = owned(engine)
    second = first if kind in ('same-key', 'same-ticket') else owned(engine)[0] if kind.startswith('two-') else fresh_ticket(engine)
    with engine.begin() as c:
        c.execute(update(technicians).values(available=False))
        c.execute(update(technicians).where(technicians.c.id == 2).values(available=True,
            capacity_minutes=30 if kind != 'two-tickets-slots' else 240,
            max_active=1 if kind == 'two-tickets-slots' else 5))
    computed = DispatchService(engine).compute(key=uuid.uuid4().hex) if kind == 'auto' else None
    barrier, outcomes, errors = Barrier(2), [], []
    def run(index):
        barrier.wait()
        try:
            if index and kind == 'auto': outcomes.append(str(DispatchService(engine).commit(computed.run_id).status))
            elif index and kind == 'manual':
                from test_manual_assignment_mysql import assign
                outcomes.append(assign(engine, second, technician_id=2, acknowledged=True)[0])
            else: outcomes.append(reassign(engine, first if not index else second, technician=2,
                minutes=30, key='concurrent-shared' if kind == 'same-key' else None)[0])
        except DomainError as error: outcomes.append(error.status)
        except BaseException as error: errors.append(type(error).__name__)
    threads = [Thread(target=run, args=(i,)) for i in (0, 1)]
    for thread in threads: thread.start()
    for thread in threads: thread.join(20); assert not thread.is_alive()
    assert not errors, errors
    with engine.connect() as c:
        active = list(c.execute(select(assignments.c.ticket_id, tickets.c.remaining_minutes).join(tickets,
            tickets.c.id == assignments.c.ticket_id).where(assignments.c.ended_at.is_(None), assignments.c.technician_id == 2)).all())
        assert len(active) == 1 and sum(r.remaining_minutes for r in active) == 30
        assert len(c.execute(select(assignments.c.id).where(assignments.c.ticket_id == first, assignments.c.ended_at.is_(None))).all()) == 1
    assert outcomes.count(200) == (2 if kind == 'same-key' else 1) or kind == 'auto' and 'COMMITTED' in outcomes


@pytest.mark.parametrize('action', ['unable', 'reassign'])
def test_http_invalid_payload_stale_missing_and_wrong_role(mysql, client, action):
    engine, _ = mysql
    tid, _ = owned(engine)
    h = headers(client, 'requester2@helpdesk.demo' if action == 'unable' else 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, reason='confirmed')
    if action == 'reassign': payload.update(technician_id=1, remaining_minutes=25, risk_acknowledged=True)
    assert post(client, tid, action, {**payload, 'reason': ' '}, h=h).status_code == 422
    assert post(client, tid, action, {**payload, 'expected_version': 1}, h=h).status_code == 409
    assert post(client, 999999, action, payload, h=h).status_code == 404
    assert post(client, tid, action, payload, h=headers(client, 'admin@helpdesk.demo')).status_code in (403, 404)


def test_expired_reassign_receipt_uses_shared_retention_and_allows_new_command(mysql):
    engine, _ = mysql
    tid, _ = owned(engine)
    target_two(engine)
    reassign(engine, tid, key='expired-reassign')
    reassign(engine, tid, version=4, technician=2)
    with engine.begin() as c:
        c.execute(update(idempotency).where(idempotency.c.operation == f'tickets:{tid}:reassign',
            idempotency.c.key == 'expired-reassign').values(expires_at=now()-timedelta(minutes=1)))
    result = reassign(engine, tid, version=5, key='expired-reassign', technician=1, minutes=20)[1]
    assert result['row_version'] == 6 and result['technician_id'] == 1 and result['remaining_minutes'] == 20
