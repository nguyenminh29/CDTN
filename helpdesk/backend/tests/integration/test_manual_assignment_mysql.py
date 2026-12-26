"""Manual/auto contention, fresh eligibility, atomic receipts and permissions on MySQL."""
from datetime import timedelta, timezone
from threading import Barrier, Thread
import uuid

import pytest
from sqlalchemy import delete, event as sql_event, insert, select, update

from app.models import assignments, events, idempotency, notifications, now, policies, reviews, state, technician_skills, technicians, tickets, user_roles, users
from app.modules.dispatch.manual_assignment import ManualAssignmentService
from app.modules.dispatch.service import DispatchService
from app.schemas.contracts import ManualAssign
from app.shared.errors import DomainError
from test_dispatch_mysql import AT, manual_ticket, mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate, business, only_one_tech
from test_ticket_lifecycle_mysql import SETTINGS, client, fresh_ticket, headers, post, row
from test_review_commands_mysql import add_reviews, decide


def assign(engine, tid, *, version=3, key=None, acknowledged=False, technician_id=1, at=None):
    return ManualAssignmentService(engine, SETTINGS, clock=lambda: at or now()).command(901, tid, key or uuid.uuid4().hex,
        ManualAssign(expected_version=version, technician_id=technician_id, risk_acknowledged=acknowledged,
            reason='Đã xác minh dữ liệu, nguồn lực và quyết định giao thủ công.'), uuid.uuid4().hex)


def owners(engine, ids):
    with engine.connect() as c:
        rows = list(c.execute(select(assignments).where(assignments.c.ticket_id.in_(ids), assignments.c.ended_at.is_(None))).mappings())
        assert len({r['ticket_id'] for r in rows}) == len(rows)
        return rows


@pytest.mark.parametrize('retired_policy', [False, True])
def test_manual_assign_atomic_audited_replay_and_fresh_version(mysql, retired_policy):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    with engine.begin() as c:
        if retired_policy:
            c.execute(update(policies).values(status='RETIRED'))
        c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='NO_CAPACITY', blocker=False, dedupe_key=uuid.uuid4().hex))
        version = c.execute(select(state.c.version)).scalar_one()
    before = row(engine, tid)
    result = assign(engine, tid, key='manual-atomic')[1]
    frozen = business(engine)
    assert assign(engine, tid, key='manual-atomic')[1] == result and business(engine) == frozen
    with engine.connect() as c:
        owner = owners(engine, [tid])[0]
        assert owner['source'] == 'MANUAL' and owner['assigned_by'] == 901 and owner['accepted_at'] is None
        assert owner['run_id'] is None and owner['reason']
        assert c.execute(select(state.c.version)).scalar_one() == version + 1
        assert c.execute(select(reviews.c.status).where(reviews.c.ticket_id == tid)).scalar_one() == 'RESOLVED'
        audit = c.execute(select(events).where(events.c.id == result['event_id'])).mappings().one()
        assert audit['actor_id'] == 901 and audit['before_after_json']['after']['policy_hash']
        assert sorted(c.execute(select(notifications.c.user_id).where(notifications.c.event_id == result['event_id'])).scalars()) == [100, 101]
        assert c.execute(select(idempotency.c.response_json).where(idempotency.c.key == 'manual-atomic',
            idempotency.c.operation == f'tickets:{tid}:manual-assign')).scalar_one() == result
    current = row(engine, tid)
    assert current['remaining_minutes'] == current['estimated_minutes'] == 30 and current['due_at'] == before['due_at']
    assert current['ticket_status'] == current['dispatch_status'] == 'ASSIGNED'


@pytest.mark.parametrize('change', ['skill', 'account', 'role', 'available', 'shift', 'leave', 'minutes', 'slots',
    'hash', 'validation', 'revision', 'policy', 'status', 'blocker'])
def test_fresh_hard_constraints_and_ticket_gates_reject_without_partial_write(mysql, change):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    with engine.begin() as c:
        if change == 'skill': c.execute(delete(technician_skills).where(technician_skills.c.technician_id == 1))
        elif change == 'account': c.execute(update(users).where(users.c.id == 101).values(is_active=False))
        elif change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'TECHNICIAN'))
        elif change == 'available': c.execute(update(technicians).where(technicians.c.id == 1).values(available=False))
        elif change in ('shift', 'leave'):
            at = now().replace(tzinfo=timezone.utc)
            availability = dict(timezone='UTC', weekdays=[] if change == 'shift' else list(range(7)), start='00:00', end='23:59',
                leave_from=(at-timedelta(minutes=2)).isoformat() if change == 'leave' else None,
                leave_to=(at+timedelta(hours=2)).isoformat() if change == 'leave' else None)
            c.execute(update(technicians).where(technicians.c.id == 1).values(availability_json=availability))
        elif change == 'minutes': c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=20))
        elif change == 'slots': c.execute(update(technicians).where(technicians.c.id == 1).values(max_active=0))
        elif change == 'hash': c.execute(update(tickets).where(tickets.c.id == tid).values(effective_data_hash='b'*64))
        elif change == 'validation': c.execute(update(tickets).where(tickets.c.id == tid).values(validated_revision=2))
        elif change == 'revision': c.execute(update(tickets).where(tickets.c.id == tid).values(input_revision=2))
        elif change == 'policy': c.execute(update(policies).where(policies.c.status == 'ACTIVE').values(config_hash='c'*64))
        elif change == 'status': c.execute(update(tickets).where(tickets.c.id == tid).values(ticket_status='RESOLVED'))
        elif change == 'blocker':
            c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='INCOMPLETE_INFO', blocker=True, dedupe_key=uuid.uuid4().hex))
    frozen = business(engine)
    with pytest.raises(DomainError) as error:
        assign(engine, tid, acknowledged=True)
    assert error.value.status in (409, 422) and business(engine) == frozen and not owners(engine, [tid])


def test_critical_validation_does_not_enable_auto_manual_exception_is_audited(mysql):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    decision = decide(engine, tid, action='CORRECT_AND_VALIDATE', changes={'impact': 'HIGH', 'urgency': 'HIGH'})[1]
    assert decision['remaining_blockers'] == ['CRITICAL']
    assert not DispatchService(engine).snapshot(snapshot_id=uuid.uuid4().hex).snapshot.tickets
    frozen = business(engine)
    with pytest.raises(DomainError) as error:
        assign(engine, tid, version=4)
    assert error.value.code == 'RISK_ACKNOWLEDGEMENT_REQUIRED' and business(engine) == frozen
    result = assign(engine, tid, version=4, acknowledged=True)[1]
    assert 'CRITICAL' in result['exception_reasons'] and len(owners(engine, [tid])) == 1
    with engine.connect() as c:
        review = c.execute(select(reviews).where(reviews.c.ticket_id == tid)).mappings().one()
        assert review['status'] == 'RESOLVED' and review['resolution_json']['action'] == 'MANUAL_ASSIGNED'
        audit = c.execute(select(events.c.before_after_json).where(events.c.id == result['event_id'])).scalar_one()['after']
        assert audit['risk_acknowledged'] and 'CRITICAL' in audit['exception_reasons']


@pytest.mark.parametrize('existing_review', [False, True])
def test_risk_ack_is_required_for_new_projection_risk_and_existing_risk_case(mysql, existing_review):
    engine, _ = mysql
    tid = manual_ticket(engine, due=AT+timedelta(minutes=2))
    if existing_review:
        add_reviews(engine, tid, ('SLA_RISK',))
    with pytest.raises(DomainError, match='RISK_ACKNOWLEDGEMENT_REQUIRED'):
        assign(engine, tid, at=AT)
    assert 'SLA_RISK' in assign(engine, tid, acknowledged=True, at=AT)[1]['exception_reasons']


@pytest.mark.parametrize('failure', ['ticket', 'review', 'notification', 'response'])
def test_every_manual_write_rolls_back_together(mysql, failure):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    with engine.begin() as c:
        c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='NO_CAPACITY', blocker=False, dedupe_key=uuid.uuid4().hex))
    targets = dict(ticket='UPDATE tickets', review='UPDATE review_cases', notification='INSERT INTO notifications', response='UPDATE idempotency_records')
    frozen = business(engine)
    def fail(c, cursor, statement, parameters, context, many):
        if statement.startswith(targets[failure]): raise RuntimeError('INJECTED_ATOMIC_FAILURE')
    sql_event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='INJECTED_ATOMIC_FAILURE'): assign(engine, tid, key='rollback')
    finally:
        sql_event.remove(engine, 'before_cursor_execute', fail)
    assert business(engine) == frozen and not owners(engine, [tid])
    assert assign(engine, tid, key='rollback')[0] == 200


@pytest.mark.parametrize('same_ticket', [False, True])
@pytest.mark.parametrize('constraint', ['minutes', 'slots'])
def test_manual_commands_compete_for_one_owner_and_shared_capacity(mysql, same_ticket, constraint):
    engine, _ = mysql
    only_one_tech(engine, capacity=30 if constraint == 'minutes' else 240, slots=1 if constraint == 'slots' else 5)
    first = fresh_ticket(engine)
    ids = [first, first if same_ticket else fresh_ticket(engine)]
    barrier, results = Barrier(2), []
    def run(tid):
        barrier.wait()
        try: results.append(assign(engine, tid)[0])
        except DomainError as error: results.append(error.status)
    threads = [Thread(target=run, args=(tid,)) for tid in ids]
    for t in threads: t.start()
    for t in threads: t.join(20); assert not t.is_alive()
    assert results.count(200) == 1 and len(owners(engine, ids)) == 1
    with engine.connect() as c:
        reserved = c.execute(select(tickets.c.remaining_minutes).join(assignments, assignments.c.ticket_id == tickets.c.id)
            .where(assignments.c.technician_id == 1, assignments.c.ended_at.is_(None))).scalars().all()
    assert len(reserved) == 1 and sum(reserved) == 30


def test_manual_and_auto_contend_without_duplicate_owner_or_load(mysql):
    engine, _ = mysql
    only_one_tech(engine, capacity=30, slots=1)
    first, second = fresh_ticket(engine), fresh_ticket(engine)
    dispatcher = DispatchService(engine)
    computed = dispatcher.compute(key=uuid.uuid4().hex)
    barrier, outcomes, errors = Barrier(2), [], []
    def manual():
        barrier.wait()
        try: outcomes.append(assign(engine, first)[0])
        except DomainError as error: outcomes.append(error.status)
        except BaseException as error: errors.append(type(error).__name__)
    def auto():
        barrier.wait()
        try: outcomes.append(dispatcher.commit(computed.run_id).status)
        except BaseException as error: errors.append(type(error).__name__)
    threads = [Thread(target=manual), Thread(target=auto)]
    for t in threads: t.start()
    for t in threads: t.join(20); assert not t.is_alive()
    assert not errors and len(owners(engine, [first, second])) == 1
    assert 'COMMITTED' in outcomes or 200 in outcomes


@pytest.mark.parametrize('email', ['requester@helpdesk.demo', 'tech2@helpdesk.demo', 'manager@helpdesk.demo', 'admin@helpdesk.demo'])
def test_manual_http_role_denied(mysql, client, email):
    tid = fresh_ticket(mysql[0])
    assert post(client, tid, 'manual-assign', dict(expected_version=3, technician_id=1, reason='checked'),
        h=headers(client, email)).status_code == 403


@pytest.mark.parametrize('authority_change', ['role', 'account'])
def test_manual_http_replay_current_role_version_key_and_missing(mysql, client, authority_change):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, technician_id=1, reason='checked')
    first = post(client, tid, 'manual-assign', payload, h=h, key='same-manual')
    assert first.status_code == 200, first.text
    assert post(client, tid, 'manual-assign', payload, h=h, key='same-manual').json() == first.json()
    assert post(client, tid, 'manual-assign', {**payload, 'technician_id': 2}, h=h, key='same-manual').status_code == 409
    assert post(client, tid, 'manual-assign', payload, h=h).status_code == 409
    assert post(client, 999999, 'manual-assign', payload, h=h).status_code == 404
    with engine.begin() as c:
        if authority_change == 'role':
            c.execute(delete(user_roles).where(user_roles.c.user_id == 901, user_roles.c.role_code == 'SUPERVISOR'))
        else:
            c.execute(update(users).where(users.c.id == 901).values(is_active=False))
    assert post(client, tid, 'manual-assign', payload, h=h, key='same-manual').status_code == (403 if authority_change == 'role' else 401)
