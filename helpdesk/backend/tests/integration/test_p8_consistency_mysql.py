"""P8-01: real MySQL contention and atomicity, with independent SQL arithmetic.

Schema/seed, initial resources and clock are fixtures. Ticket transitions use
the current HTTP contract; AUTO uses the public dispatch contract and CP-SAT.
Only the explicitly named DB-constraint test attempts direct assignment writes.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from threading import Barrier, Lock, Thread
import time
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError

from app.main import create_app
from app.modules.dispatch.manual_assignment import ManualAssignmentService
from app.modules.dispatch.service import DispatchService
from app.platform.config import Settings
from app.schemas.contracts import ManualAssign
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql as schema_fixture

SETTINGS = Settings(_env_file=None, jwt_secret='p801-test-secret-with-at-least-32-characters')
REASON = 'P8-01 supervisor verified input and current resources'
TABLES = ('tickets', 'ticket_required_skills', 'ticket_assignments', 'ticket_events',
          'notifications', 'review_cases', 'idempotency_records', 'dispatch_state',
          'assignment_runs', 'worker_jobs')


def journal(**value):
    path = Path(os.environ['HELPDESK_P5_EVIDENCE_DIR']) / 'p801-consistency.jsonl'
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, default=str) + '\n')


class Case:
    def __init__(self, engine, client):
        self.engine, self.client = engine, client
        self.at = datetime.now(timezone.utc)
        self.auth = {}

    def sql(self, statement, **params):
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(text(statement), params).mappings()]

    def headers(self, email='supervisor@helpdesk.demo', key=None):
        if email not in self.auth:
            response = self.client.post('/api/v1/auth/token', json={
                'email': email, 'password': 'P5-dispatch-test-only-password'})
            assert response.status_code == 200
            self.auth[email] = 'Bearer ' + response.json()['access_token']
        return {'Authorization': self.auth[email], 'Idempotency-Key': key or uuid.uuid4().hex}

    def command(self, tid, endpoint, *, email='supervisor@helpdesk.demo', **fields):
        payload = {'expected_version': self.sql('SELECT row_version FROM tickets WHERE id=:id', id=tid)[0]['row_version'], **fields}
        result = self.client.post(f'/api/v1/tickets/{tid}/{endpoint}', json=payload, headers=self.headers(email))
        assert result.status_code == 200, result.text
        return result.json()

    def ticket(self, minutes=30):
        # Synthetic development input only. Manual validation is an authorized
        # business operation, not a fabricated NLP result or SQL transition.
        result = self.client.post('/api/v1/tickets', json=dict(title='P8 consistency network input',
            description='One workstation cannot use its local network port; supervisor verified the scope.',
            impact='LOW', urgency='LOW'), headers=self.headers('requester@helpdesk.demo'))
        assert result.status_code == 201, result.text
        tid = result.json()['id']
        self.command(tid, 'review-decision', action='CORRECT_AND_VALIDATE',
            changes=dict(category='NETWORK', estimated_minutes=minutes), reason=REASON)
        self.at = datetime.now(timezone.utc)
        return tid

    def payload(self, tid, **changes):
        return ManualAssign(expected_version=self.sql('SELECT row_version FROM tickets WHERE id=:id', id=tid)[0]['row_version'],
            technician_id=1, reason=REASON, **changes)

    def manual(self, tid, *, engine=None, key=None, payload=None):
        return ManualAssignmentService(engine or self.engine, SETTINGS, clock=lambda: self.at).command(
            901, tid, key or uuid.uuid4().hex, payload or self.payload(tid), uuid.uuid4().hex)

    def dispatch(self, engine=None):
        return DispatchService(engine or self.engine, clock=lambda: self.at)

    def resources(self, capacity, slots):
        # Initial resource fixture only, before any business transition.
        with self.engine.begin() as connection:
            connection.exec_driver_sql('UPDATE technicians SET available=0')
            connection.exec_driver_sql('UPDATE technicians SET available=1,capacity_minutes=%s,max_active=%s WHERE id=1', (capacity, slots))

    def snapshot(self):
        # Full logical business state, independent of ORM helper/validator.
        with self.engine.connect() as connection:
            connection.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
            result = {table: [dict(row) for row in connection.exec_driver_sql(
                'SELECT * FROM `' + table + '` ORDER BY ' +
                ('ticket_id,skill_id' if table == 'ticket_required_skills' else 'id')).mappings()] for table in TABLES}
            connection.rollback()
        return result

    def oracle(self, stage, *, expected_minutes=None, expected_active=None, enforce=True):
        queries = dict(
            assignments='SELECT a.*,t.ticket_status,t.remaining_minutes,t.row_version,t.due_at FROM ticket_assignments a JOIN tickets t ON t.id=a.ticket_id ORDER BY a.id',
            resources='SELECT id,capacity_minutes,max_active,availability_json FROM technicians ORDER BY id',
            state='SELECT * FROM dispatch_state ORDER BY id',
            tickets='SELECT id,ticket_status,dispatch_status,row_version,input_revision,remaining_minutes,estimated_minutes,due_at FROM tickets ORDER BY id',
            events='SELECT * FROM ticket_events ORDER BY id',
            notifications='SELECT * FROM notifications ORDER BY id',
            receipts='SELECT * FROM idempotency_records ORDER BY id',
            runs='SELECT * FROM assignment_runs ORDER BY id',
            sql_totals="SELECT r.id,COALESCE(SUM(CASE WHEN t.ticket_status IN ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER') THEN t.remaining_minutes ELSE 0 END),0) AS minutes,COUNT(CASE WHEN t.ticket_status IN ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER') THEN 1 END) AS active FROM technicians r LEFT JOIN ticket_assignments a ON a.technician_id=r.id AND a.ended_at IS NULL LEFT JOIN tickets t ON t.id=a.ticket_id GROUP BY r.id ORDER BY r.id")
        rows = {key: self.sql(sql) for key, sql in queries.items()}
        active = [a for a in rows['assignments'] if a['ended_at'] is None]
        assert len({a['ticket_id'] for a in active}) == len(active)
        arithmetic = []
        for resource in rows['resources']:
            reserved = [a for a in active if a['technician_id'] == resource['id'] and
                        a['ticket_status'] in ('ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER')]
            minutes, count = sum(a['remaining_minutes'] for a in reserved), len(reserved)
            # Independent arithmetic on raw rows; no production resource math.
            aggregate = next(v for v in rows['sql_totals'] if v['id'] == resource['id'])
            assert int(aggregate['minutes']) == minutes and aggregate['active'] == count
            if enforce:
                assert minutes <= resource['capacity_minutes'] and count <= resource['max_active']
            arithmetic.append(dict(technician_id=resource['id'], terms=[a['remaining_minutes'] for a in reserved],
                minutes=minutes, active=count, capacity=resource['capacity_minutes'], max_active=resource['max_active']))
        first = next(a for a in arithmetic if a['technician_id'] == 1)
        if expected_minutes is not None:
            assert first['minutes'] == expected_minutes
        if expected_active is not None:
            assert first['active'] == expected_active
        for table in ('notifications',):
            assert len({r['dedupe_key'] for r in rows[table]}) == len(rows[table])
        journal(stage=stage, schema=self.engine.url.database, queries=queries, rows=rows, arithmetic=arithmetic)
        return rows


@pytest.fixture
def case():
    generator = schema_fixture.__wrapped__()
    try:
        engine, name = next(generator)
        with engine.begin() as connection:
            connection.exec_driver_sql('UPDATE technicians SET availability_json=%s', (json.dumps(dict(
                timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59', leave_from=None, leave_to=None)),))
        app = create_app(SETTINGS)
        app.state.database.engine = engine
        with TestClient(app) as client:
            yield Case(engine, client)
    finally:
        generator.close()


def race(case, operations, *, state_barrier=True):
    """One physical connection pool/transaction per actor, bounded at every wait."""
    barrier, mutex = Barrier(len(operations), timeout=5), Lock()
    engines, threads, outcomes, trace = [], [], {}, []
    started = time.monotonic()

    def run(index, operation):
        seen = False
        engine = engines[index]

        def before(connection, cursor, statement, parameters, context, many):
            nonlocal seen
            lock_sql = 'dispatch_state' in statement and 'FOR UPDATE' in statement.upper()
            if (lock_sql or not state_barrier) and not seen:
                seen = True
                cid = connection.connection.driver_connection.thread_id()
                with mutex:
                    trace.append(dict(actor=index, connection_id=cid, phase='before_lock', sql=statement))
                barrier.wait()

        event.listen(engine, 'before_cursor_execute', before)
        try:
            value = operation(engine)
            result = dict(kind='return', value=value)
        except DomainError as error:
            result = dict(kind='domain_error', status=error.status, code=error.code, reasons=error.reasons)
        except BaseException as error:
            result = dict(kind='exception', type=type(error).__name__, message=str(error)[:300])
        finally:
            event.remove(engine, 'before_cursor_execute', before)
        with mutex:
            outcomes[index] = result

    try:
        for _ in operations:
            engines.append(create_engine(case.engine.url, pool_size=1, max_overflow=0, pool_timeout=5,
                hide_parameters=True, connect_args={'connect_timeout':5, 'read_timeout':10, 'write_timeout':10,
                    'init_command': "SET time_zone='+00:00',innodb_lock_wait_timeout=3,lock_wait_timeout=5"}))
        for index, operation in enumerate(operations):
            thread = Thread(target=run, args=(index, operation), daemon=True, name=f'p801-actor-{index}')
            threads.append(thread)
            thread.start()
        deadline = time.monotonic() + 20
        for thread in threads:
            thread.join(max(0, deadline-time.monotonic()))
        journal(stage='race_all_outcomes', schema=case.engine.url.database, outcomes=outcomes, trace=trace,
            elapsed_seconds=time.monotonic()-started, alive=[t.name for t in threads if t.is_alive()])
        assert not any(t.is_alive() for t in threads)
        assert len(outcomes) == len(operations)
        assert all(v['kind'] != 'exception' for v in outcomes.values()), outcomes
        assert len({t['connection_id'] for t in trace}) == len(operations)
        return [outcomes[i] for i in range(len(operations))]
    finally:
        barrier.abort()
        for thread in threads:
            thread.join(12)
        for engine in engines:
            engine.dispose()


@pytest.mark.parametrize('mode', ['manual_manual', 'manual_auto', 'auto_auto'])
@pytest.mark.parametrize('limit', ['minutes', 'slots'])
def test_two_commands_two_tickets_compete_for_shared_resource(case, mode, limit):
    case.resources(30 if limit == 'minutes' else 240, 1 if limit == 'slots' else 5)
    tids = [case.ticket(), case.ticket()]
    payloads = [case.payload(tid) for tid in tids]
    runs = [case.dispatch().compute(key=uuid.uuid4().hex) for _ in range(2)] if 'auto' in mode else []
    operations = []
    for index, kind in enumerate(mode.split('_')):
        if kind == 'manual':
            operations.append(lambda engine, i=index: case.manual(tids[i], engine=engine, payload=payloads[i]))
        else:
            operations.append(lambda engine, i=index: case.dispatch(engine).commit(runs[i].run_id).model_dump(mode='json'))
    before_version = case.sql('SELECT version FROM dispatch_state WHERE id=1')[0]['version']
    values = race(case, operations)
    rows = case.oracle('two_ticket_' + mode + '_' + limit, expected_minutes=30, expected_active=1)
    assert sum(a['ended_at'] is None for a in rows['assignments']) == 1
    assert rows['state'][0]['version'] == before_version + 1
    assert sum(v['kind'] == 'return' and (isinstance(v['value'], tuple) or v['value'].get('status') == 'COMMITTED') for v in values) == 1


@pytest.mark.parametrize('kind', ['manual', 'auto'])
@pytest.mark.parametrize('same_key', [False, True])
def test_same_ticket_owner_and_same_key_replay_races(case, kind, same_key):
    case.resources(240, 5)
    tid, key = case.ticket(), uuid.uuid4().hex
    payload = case.payload(tid)
    if kind == 'manual':
        operations = [lambda engine, k=key if same_key else uuid.uuid4().hex:
            case.manual(tid, engine=engine, key=k, payload=payload) for _ in range(2)]
    else:
        first = case.dispatch().compute(key=key)
        other = first if same_key else case.dispatch().compute(key=uuid.uuid4().hex)
        operations = [lambda engine, run=run: case.dispatch(engine).commit(run.run_id).model_dump(mode='json')
                      for run in (first, other)]
    values = race(case, operations)
    case.oracle('same_ticket_' + kind + '_' + str(same_key), expected_minutes=30, expected_active=1)
    returns = [v['value'] for v in values if v['kind'] == 'return']
    if same_key:
        assert len(returns) == 2 and returns[0] == returns[1]
    elif kind == 'manual':
        assert sorted(v.get('status', 200) for v in values) == [200, 409]
    else:
        assert sorted(v['status'] for v in returns) == ['COMMITTED', 'STALE']


def test_same_key_different_payload_race_returns_exact_reuse_error(case):
    case.resources(240, 5)
    tid, key = case.ticket(), uuid.uuid4().hex
    first = case.payload(tid)
    second = first.model_copy(update={'reason': REASON + ' alternate payload'})
    values = race(case, [lambda engine, p=p: case.manual(tid, engine=engine, key=key, payload=p) for p in (first, second)])
    rejected = [v for v in values if v['kind'] == 'domain_error']
    assert len(rejected) == 1 and rejected[0]['status'] == 409 and rejected[0]['code'] == 'IDEMPOTENCY_KEY_REUSED'
    rows = case.oracle('same_key_different_payload', expected_minutes=30, expected_active=1)
    receipts = [r for r in rows['receipts'] if r['key'] == key]
    assert len(receipts) == 1 and receipts[0]['state'] == 'DONE'
    winner = next(v['value'][1] for v in values if v['kind'] == 'return')
    assert json.loads(receipts[0]['response_json']) == winner


@pytest.mark.parametrize('limit', ['minutes', 'slots'])
def test_whole_batch_respects_existing_waiting_reservation(case, limit):
    case.resources(80 if limit == 'minutes' else 240, 2 if limit == 'slots' else 5)
    old = case.ticket()
    case.manual(old)
    case.command(old, 'accept', email='requester2@helpdesk.demo')
    case.command(old, 'start', email='requester2@helpdesk.demo')
    case.command(old, 'request-info', email='requester2@helpdesk.demo', question='Confirm network port', reason=REASON)
    pending = [case.ticket(), case.ticket()]
    before = case.oracle('batch_before_' + limit, expected_minutes=30, expected_active=1)
    resource = before['resources'][0]
    assert all(30 + 30 <= resource['capacity_minutes'] and 1 + 1 <= resource['max_active'] for _ in pending)
    result = case.dispatch().dispatch(key=uuid.uuid4().hex)
    assert result.status == 'COMMITTED' and len(result.assignment_ids) == 1
    rows = case.oracle('batch_after_' + limit, expected_minutes=60, expected_active=2)
    assert any(a['ticket_id'] == old and a['ticket_status'] == 'WAITING_REQUESTER' for a in rows['assignments'])
    assert sum(t['ticket_status'] == 'OPEN' for t in rows['tickets'] if t['id'] in pending) == 1


@pytest.mark.parametrize('kind', ['manual', 'auto'])
@pytest.mark.parametrize('stage', ['assignment', 'ticket', 'event', 'notification', 'receipt', 'version'])
def test_after_real_write_fault_rolls_back_all_and_same_request_retries(case, kind, stage):
    case.resources(240, 5)
    tids = [case.ticket() for _ in range(2 if kind == 'auto' else 1)]
    key, payload = uuid.uuid4().hex, case.payload(tids[0])
    computed = case.dispatch().compute(key=key) if kind == 'auto' else None
    targets = dict(assignment='INSERT INTO ticket_assignments', ticket='UPDATE tickets',
        event='INSERT INTO ticket_events', notification='INSERT INTO notifications',
        receipt='UPDATE assignment_runs' if kind == 'auto' else 'UPDATE idempotency_records',
        version='UPDATE dispatch_state')
    before = case.snapshot()
    count = 0
    fire_at = 2 if kind == 'auto' and stage in ('assignment', 'ticket', 'event', 'notification') else 1

    def fail_after_write(connection, cursor, statement, parameters, context, many):
        nonlocal count
        if statement.startswith(targets[stage]):
            count += 1
            if count == fire_at:
                journal(stage='fault_fired', kind=kind, target=stage, ordinal=count,
                    connection_id=connection.connection.driver_connection.thread_id(), sql=statement)
                raise RuntimeError('P801_AFTER_REAL_WRITE')

    def submit():
        return case.dispatch().commit(computed.run_id) if computed else case.manual(tids[0], key=key, payload=payload)

    event.listen(case.engine, 'after_cursor_execute', fail_after_write)
    try:
        with pytest.raises(RuntimeError, match='P801_AFTER_REAL_WRITE'):
            submit()
    finally:
        event.remove(case.engine, 'after_cursor_execute', fail_after_write)
    assert count == fire_at
    after = case.snapshot()
    assert after == before
    journal(stage='rollback_exact_state', kind=kind, target=stage, schema=case.engine.url.database,
        before=before, after=after, equal=True)
    case.oracle('rollback_' + kind + '_' + stage, expected_minutes=0, expected_active=0)
    result = submit()
    committed = case.snapshot()
    assert submit() == result and case.snapshot() == committed
    rows = case.oracle('retry_' + kind + '_' + stage, expected_minutes=30*len(tids), expected_active=len(tids))
    assert rows['state'][0]['version'] == before['dispatch_state'][0]['version'] + 1
    assigned_events = [v for v in rows['events'] if v['type'] in ('MANUAL_ASSIGNED', 'AUTO_ASSIGNED')]
    assert len(assigned_events) == len(tids)
    assert len([v for v in rows['notifications'] if v['kind'] in ('MANUAL_ASSIGNED', 'AUTO_ASSIGNED')]) == len(tids)*2


def test_db_layer_generated_unique_active_owner_and_nullable_history(case):
    case.resources(240, 5)
    tid = case.ticket()
    case.manual(tid)
    before = case.snapshot()
    sql = "INSERT INTO ticket_assignments(ticket_id,technician_id,source,assigned_by,reason,policy_version_id,input_revision,resource_version,assigned_at,ended_at) SELECT ticket_id,technician_id,source,assigned_by,reason,policy_version_id,input_revision,resource_version,assigned_at,:ended FROM ticket_assignments WHERE ticket_id=:tid AND ended_at IS NULL"
    with case.engine.connect() as connection:
        transaction = connection.begin()
        # DB-layer probe only; rolled back. Multiple ended history rows have NULL
        # generated keys, while a second NULL ended_at must hit the real UNIQUE.
        for _ in range(2):
            connection.execute(text(sql), dict(ended=case.at.replace(tzinfo=None), tid=tid))
        assert connection.exec_driver_sql('SELECT COUNT(*) FROM ticket_assignments WHERE ticket_id=%s AND active_ticket_id IS NULL', (tid,)).scalar_one() == 2
        with pytest.raises(IntegrityError) as error:
            connection.execute(text(sql), dict(ended=None, tid=tid))
        assert error.value.orig.args[0] == 1062 and 'uq_active_assignment_ticket' in str(error.value.orig)
        journal(stage='db_constraint_rejected', schema=case.engine.url.database, sql=sql,
            mysql_error_code=1062, constraint='uq_active_assignment_ticket', nullable_history_count=2)
        transaction.rollback()
    assert case.snapshot() == before
    case.oracle('db_constraint_final', expected_minutes=30, expected_active=1)
