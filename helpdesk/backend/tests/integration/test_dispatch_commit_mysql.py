"""P5-04 acceptance on exact disposable MySQL schemas, never SQLite/main writes."""
import copy
from dataclasses import replace
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Barrier, Event, Thread
from time import sleep
import uuid

import pytest
from sqlalchemy import delete, event as sql_event, func, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.models import (assignments, categories, events, jobs, notifications, now, policies, required_skills,
                        reviews, runs, skills, state, technician_skills, technicians, tickets, user_roles, users)
from app.modules.dispatch import commit as commit_module, repository
from app.modules.dispatch.contracts import DispatchFailure
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.modules.dispatch.service import DispatchService
from app.platform.config import APP_ROOT
from app.shared.hashing import canonical_hash
from app.worker import job_repository
from app.worker.config import WorkerConfig
from app.worker.handlers.dispatch_batch import DispatchBatch
from app.worker.runner import JobContext, Worker
from test_dispatch_mysql import AT, manual_ticket, mysql, record


def journal(phase, **fields):
    with (Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])/'commit-events.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(phase=phase, **fields), default=str) + '\n')


@pytest.fixture(scope='module')
def baseline_inputs(mysql):
    with mysql[0].connect() as c:
        return {t.name: [dict(r) for r in c.execute(select(t)).mappings()] for t in
                (technicians, technician_skills, user_roles, policies)}


@pytest.fixture(autouse=True)
def isolate(mysql, baseline_inputs):
    engine, _ = mysql
    with engine.begin() as c:
        c.execute(update(assignments).where(assignments.c.ended_at.is_(None)).values(ended_at=now(), end_reason='CASE_END'))
        c.execute(update(tickets).values(ticket_status='CLOSED', dispatch_status='FINISHED'))
        c.execute(update(reviews).values(status='RESOLVED'))
        c.execute(delete(jobs))
        c.execute(update(users).values(is_active=True))
        c.execute(update(categories).values(is_active=True))
        c.execute(update(skills).values(is_active=True))
        for table in (technician_skills, user_roles):
            c.execute(delete(table))
            c.execute(insert(table), baseline_inputs[table.name])
        for row in baseline_inputs['policy_versions']:
            c.execute(update(policies).where(policies.c.id == row['id']).values(**row))
        for row in baseline_inputs['technicians']:
            c.execute(update(technicians).where(technicians.c.id == row['id']).values(**row))
        c.execute(update(technicians).values(available=True, capacity_minutes=240, max_active=5,
            availability_json=dict(timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59',
                                   leave_from=None, leave_to=None)))


def business(engine):
    with engine.connect() as c:
        return {t.name: [tuple(r) for r in c.execute(select(t).order_by(*t.primary_key.columns))]
                for t in (tickets, assignments, events, notifications, reviews, state)}


def service(engine, **kw):
    return DispatchService(engine, clock=lambda: AT, **kw)


def only_one_tech(engine, *, capacity=240, slots=5):
    with engine.begin() as c:
        c.execute(update(technicians).values(available=False))
        c.execute(update(technicians).where(technicians.c.id == 1).values(available=True, capacity_minutes=capacity, max_active=slots))


def computed(engine, **kw):
    return service(engine, **kw).compute(key=uuid.uuid4().hex)


def test_atomic_batch_and_canonical_text_unchanged(mysql):
    engine, _ = mysql
    tids = [manual_ticket(engine), manual_ticket(engine)]
    value = computed(engine)
    before = record(engine, value.run_id)
    result = service(engine).commit(value.run_id)
    assert result.status == 'COMMITTED' and set(result.ticket_ids) == set(tids)
    after = record(engine, value.run_id)
    assert after['run_status'] == 'COMMITTED'
    for key in ('snapshot_json', 'proposal_json', 'proposal_hash'):
        assert after['metadata_json'][key] == before['metadata_json'][key]
    assert before['input_hash'] == after['input_hash']
    with engine.connect() as c:
        rows = list(c.execute(select(tickets).where(tickets.c.id.in_(tids))).mappings())
        assert all(t['ticket_status'] == t['dispatch_status'] == 'ASSIGNED' and t['row_version'] == 4
                   and t['remaining_minutes'] == t['estimated_minutes'] == 30 for t in rows)
        assert c.execute(select(state.c.version)).scalar_one() == before['dispatch_version'] + 1
        assert c.execute(select(func.count()).select_from(events).where(events.c.correlation_id == 'dispatch:' + value.run_id)).scalar_one() == 2
        assert c.execute(select(func.count()).select_from(notifications).where(notifications.c.ticket_id.in_(tids))).scalar_one() == 4
        owners = list(c.execute(select(assignments).where(assignments.c.run_id == value.run_id)).mappings())
        assert all(a['source'] == 'AUTO' and a['assigned_by'] is None and a['accepted_at'] is None for a in owners)
        assert all(t['due_at'] == AT.replace(tzinfo=None) + timedelta(hours=8) for t in rows)
    frozen = business(engine)
    assert service(engine).commit(value.run_id) == result
    assert business(engine) == frozen
    journal('atomic_batch_and_replay', run_id=value.run_id, assignments=list(result.assignment_ids), notifications=4)


@pytest.mark.parametrize('corruption', ['snapshot_checksum', 'proposal_checksum', 'run_id', 'snapshot_id', 'policy_id', 'policy_config', 'solver_status'])
def test_corrupted_saved_run_never_assigns(mysql, corruption):
    engine, _ = mysql
    manual_ticket(engine)
    value = computed(engine)
    row = record(engine, value.run_id)
    meta = copy.deepcopy(row['metadata_json'])
    updates = {}
    if corruption == 'snapshot_checksum':
        meta['snapshot_json'] += ' '
    elif corruption == 'proposal_checksum':
        meta['proposal_json'] += ' '
    elif corruption == 'run_id':
        payload = json.loads(meta['proposal_json'])
        payload['run_id'] = 'wrong-run'
        meta['proposal_json'] = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        meta['proposal_hash'] = canonical_hash(payload)
    elif corruption == 'snapshot_id':
        updates['snapshot_id'] = 'wrong-snapshot'
    elif corruption == 'policy_id':
        meta['policy_id'] += 10
    elif corruption == 'policy_config':
        meta['provenance']['policy_config']['horizon_minutes'] += 1
    else:
        updates['solver_status'] = 'UNKNOWN'
    with engine.begin() as c:
        c.execute(update(runs).where(runs.c.id == value.run_id).values(metadata_json=meta, **updates))
    frozen = business(engine)
    assert service(engine).commit(value.run_id).status == 'REJECTED'
    assert business(engine) == frozen


@pytest.mark.parametrize('change', ['dispatch_version', 'row_version', 'revision', 'effective', 'validation',
    'requirement_revision', 'blocker', 'critical', 'owner', 'resource_version', 'skill', 'role', 'account',
    'availability', 'capacity', 'slots', 'policy_hash', 'category'])
def test_fresh_revalidation_rejects_entire_batch(mysql, change):
    engine, _ = mysql
    only_one_tech(engine)
    tids = [manual_ticket(engine), manual_ticket(engine)]
    value = computed(engine)
    saved = record(engine, value.run_id)
    assert len(json.loads(saved['metadata_json']['proposal_json'])['assignments']) == 2
    with engine.begin() as c:
        c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
        if change == 'dispatch_version':
            c.execute(update(state).values(version=state.c.version+1))
        elif change in ('row_version', 'revision', 'effective', 'validation'):
            fields = {'row_version': {'row_version': 4}, 'revision': {'input_revision': 2},
                      'effective': {'estimated_minutes': 31}, 'validation': {'validated_revision': 2}}
            c.execute(update(tickets).where(tickets.c.id == tids[-1]).values(**fields[change]))
        elif change == 'requirement_revision':
            c.execute(update(required_skills).where(required_skills.c.ticket_id == tids[-1]).values(input_revision=2))
        elif change in ('blocker', 'critical'):
            c.execute(insert(reviews).values(ticket_id=tids[-1], input_revision=1, blocker=change=='blocker',
                reason_code='SLA_RISK' if change=='blocker' else 'CRITICAL', dedupe_key=uuid.uuid4().hex))
        elif change == 'owner':
            c.execute(insert(assignments).values(ticket_id=tids[-1], technician_id=1, source='MANUAL', assigned_by=901,
                reason='Concurrent owner', policy_version_id=saved['policy_version_id'], input_revision=1, resource_version=1))
        elif change in ('resource_version', 'availability', 'capacity', 'slots'):
            fields = {'resource_version': {'resource_version': 2}, 'availability': {'available': False},
                      'capacity': {'capacity_minutes': 40}, 'slots': {'max_active': 1}}
            c.execute(update(technicians).where(technicians.c.id == 1).values(**fields[change]))
        elif change == 'skill':
            c.execute(update(technician_skills).where(technician_skills.c.technician_id == 1).values(level=1))
        elif change == 'role':
            c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'TECHNICIAN'))
        elif change == 'account':
            c.execute(update(users).where(users.c.id == 101).values(is_active=False))
        elif change == 'policy_hash':
            c.execute(update(policies).where(policies.c.id == saved['policy_version_id']).values(config_hash='0'*64))
        elif change == 'category':
            c.execute(update(categories).where(categories.c.code == 'NETWORK').values(is_active=False))
    frozen = business(engine)
    assert service(engine).commit(value.run_id).status == 'STALE'
    assert business(engine) == frozen
    assert record(engine, value.run_id)['run_status'] == 'STALE'
    journal('fresh_revalidation_rejected', change=change, all_or_nothing=True)


@pytest.mark.parametrize('limit', ['minutes', 'slots'])
def test_new_existing_load_leaves_each_pair_fitting_but_batch_invalid(mysql, limit):
    engine, _ = mysql
    only_one_tech(engine, capacity=80, slots=2 if limit == 'slots' else 5)
    tids = [manual_ticket(engine, minutes=30), manual_ticket(engine, minutes=30)]
    value = computed(engine)
    old = manual_ticket(engine, minutes=30 if limit == 'minutes' else 1)
    with engine.begin() as c:
        pid = c.execute(select(tickets.c.policy_version_id).where(tickets.c.id == old)).scalar_one()
        c.execute(update(tickets).where(tickets.c.id == old).values(ticket_status='WAITING_REQUESTER', dispatch_status='ASSIGNED'))
        c.execute(insert(assignments).values(ticket_id=old, technician_id=1, source='MANUAL', assigned_by=901,
            reason='New existing load', policy_version_id=pid, input_revision=1, resource_version=1,
            assigned_at=(AT-timedelta(minutes=1)).replace(tzinfo=None)))
    frozen = business(engine)
    assert service(engine).commit(value.run_id).status == 'STALE'
    assert business(engine) == frozen
    journal('batch_aggregate_rejected', limit=limit, individually_fit=True, existing_owner_preserved=old)


@pytest.mark.parametrize('boundary', ['shift', 'deadline', 'sla_projection'])
def test_time_boundaries_without_dispatch_version_change(mysql, boundary):
    engine, _ = mysql
    only_one_tech(engine)
    if boundary == 'shift':
        with engine.begin() as c:
            c.execute(update(technicians).where(technicians.c.id == 1).values(availability_json=dict(
                timezone='UTC', weekdays=list(range(7)), start='08:00', end='09:40', leave_from=None, leave_to=None)))
    due = AT + timedelta(seconds=10) if boundary == 'deadline' else AT + timedelta(minutes=31) if boundary == 'sla_projection' else None
    minutes = 1 if boundary == 'deadline' else 30
    # A 1-minute job must fit at snapshot time even for the deadline crossing.
    if boundary == 'deadline':
        due = AT + timedelta(minutes=2)
    manual_ticket(engine, minutes=minutes, due=due)
    value = computed(engine)
    assert json.loads(record(engine, value.run_id)['metadata_json']['proposal_json'])['assignments']
    frozen = business(engine)
    delta = timedelta(minutes=15) if boundary == 'shift' else timedelta(minutes=3) if boundary == 'deadline' else timedelta(minutes=2)
    result = DispatchService(engine, clock=lambda: AT + delta).commit(value.run_id)
    assert result.status == 'STALE' and business(engine) == frozen
    journal('time_boundary_rejected', boundary=boundary, version_unchanged=True)


@pytest.mark.parametrize('stage', ['assignment', 'ticket', 'event', 'notification', 'run', 'state'])
def test_fault_at_every_commit_stage_rolls_back_everything(mysql, monkeypatch, stage):
    engine, _ = mysql
    manual_ticket(engine)
    manual_ticket(engine)
    value = computed(engine)
    frozen = business(engine)
    module, name = (commit_module, 'event') if stage == 'event' else (commit_module, 'notify') if stage == 'notification' else (
        repository, {'assignment':'append_assignment', 'ticket':'assign_ticket', 'run':'finish_run', 'state':'bump_state'}[stage])
    original = getattr(module, name)

    def fault(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError('controlled rollback fault')

    with monkeypatch.context() as patch:
        patch.setattr(module, name, fault)
        with pytest.raises(RuntimeError, match='controlled rollback fault'):
            service(engine).commit(value.run_id)
    assert business(engine) == frozen
    assert record(engine, value.run_id)['run_status'] == 'COMPUTED'
    assert service(engine).commit(value.run_id).status == 'COMMITTED'
    journal('rollback_fault', stage=stage, rollback_all=True, subsequent_retry='COMMITTED')


@pytest.mark.parametrize('fence', ['expired', 'owner', 'attempt', 'cancelled'])
def test_claim_fence_blocks_assignment_and_run_transition(mysql, fence):
    engine, _ = mysql
    manual_ticket(engine)
    with engine.begin() as c:
        jid = c.execute(insert(jobs).values(type='DISPATCH_WAKEUP', dedupe_key=uuid.uuid4().hex)).inserted_primary_key[0]
        claim = job_repository.claim_next(c, 'owner', ['DISPATCH_WAKEUP'], 120, 3)
    value = computed(engine)
    with engine.begin() as c:
        changes = {'expired': {'lease_until': now()-timedelta(seconds=1)}, 'owner': {'lease_owner':'different'},
                   'attempt': {'attempt_count':claim.attempt+1}, 'cancelled': {}}[fence]
        if changes:
            c.execute(update(jobs).where(jobs.c.id == jid).values(**changes))
    frozen = business(engine)
    with pytest.raises(DispatchFailure, match='LEASE_EXPIRED'):
        service(engine).commit(value.run_id, guard=lambda c: fence != 'cancelled' and job_repository.lock_owned(c, claim))
    assert business(engine) == frozen and record(engine, value.run_id)['run_status'] == 'COMPUTED'


def test_lost_fence_at_end_of_writes_rolls_back_entire_commit(mysql):
    engine, _ = mysql
    manual_ticket(engine)
    value = computed(engine)
    frozen = business(engine)
    checks = []

    def fence(connection):
        checks.append(len(checks))
        return len(checks) == 1

    with pytest.raises(DispatchFailure, match='LEASE_EXPIRED'):
        service(engine).commit(value.run_id, guard=fence)
    assert len(checks) == 2 and business(engine) == frozen
    assert record(engine, value.run_id)['run_status'] == 'COMPUTED'


@pytest.mark.parametrize('same_run', [True, False])
def test_concurrent_commits_preserve_one_owner_and_one_total_load(mysql, same_run):
    engine, _ = mysql
    only_one_tech(engine, capacity=60, slots=2)
    tids = [manual_ticket(engine), manual_ticket(engine)]
    first = computed(engine)
    second = first if same_run else computed(engine)
    barrier, results, errors = Barrier(2), [], []

    def run(rid):
        try:
            barrier.wait(timeout=10)
            results.append(service(engine).commit(rid))
        except BaseException as error:
            errors.append(type(error).__name__)

    children = [Thread(target=run, args=(v.run_id,)) for v in (first, second)]
    for child in children:
        child.start()
    for child in children:
        child.join(15)
    assert all(not child.is_alive() for child in children) and not errors
    assert sorted(r.status for r in results) == (['COMMITTED', 'COMMITTED'] if same_run else ['COMMITTED', 'STALE'])
    with engine.connect() as c:
        active = list(c.execute(select(assignments).where(assignments.c.ticket_id.in_(tids), assignments.c.ended_at.is_(None))).mappings())
        assert len(active) == len({a['ticket_id'] for a in active}) == 2
        assert c.execute(select(func.sum(tickets.c.remaining_minutes)).where(tickets.c.id.in_(tids))).scalar_one() == 60
        assert c.execute(select(state.c.version)).scalar_one() == record(engine, first.run_id)['dispatch_version'] + 1
    journal('concurrent_commit', same_run=same_run, statuses=[r.status for r in results], owner_unique=True, load=60, slots=2)


def test_concurrent_disjoint_tickets_compete_for_same_residual_resource(mysql):
    from dataclasses import replace as replace_bundle
    engine, _ = mysql
    only_one_tech(engine, capacity=40, slots=1)
    tids = [manual_ticket(engine), manual_ticket(engine)]

    class SingleDecision(DispatchService):
        # Model two independently computed, disjoint batches on the SAME state.
        # Both use the real consistent snapshot and unchanged CP-SAT/validator.
        def __init__(self, tid):
            super().__init__(engine, clock=lambda: AT)
            self.tid = tid

        def snapshot(self, **kwargs):
            bundle = super().snapshot(**kwargs)
            return replace_bundle(bundle, snapshot=bundle.snapshot.model_copy(update={
                'tickets': tuple(t for t in bundle.snapshot.tickets if t.ticket_id == self.tid)}))

    values = [SingleDecision(tid).compute(key=uuid.uuid4().hex) for tid in tids]
    assert all(len(json.loads(record(engine, value.run_id)['metadata_json']['proposal_json'])['assignments']) == 1 for value in values)
    barrier, outcomes, errors = Barrier(2), [], []

    def save(value):
        try:
            barrier.wait(5)
            outcomes.append(service(engine).commit(value.run_id))
        except BaseException as error:
            errors.append(type(error).__name__)

    threads = [Thread(target=save, args=(value,)) for value in values]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(15)
    assert not errors and all(not t.is_alive() for t in threads)
    assert sorted(r.status for r in outcomes) == ['COMMITTED', 'STALE']
    with engine.connect() as c:
        owners = c.execute(select(assignments).where(assignments.c.ticket_id.in_(tids), assignments.c.ended_at.is_(None))).mappings().all()
        load = c.execute(select(func.sum(tickets.c.remaining_minutes)).where(tickets.c.id.in_(
            [a['ticket_id'] for a in owners]))).scalar_one()
    assert len(owners) == 1 and load == 30
    journal('disjoint_ticket_resource_concurrency', tickets=tids, statuses=[r.status for r in outcomes],
        existing_capacity=40, existing_slots=1, committed_load=30, committed_slots=1)


def test_database_unique_active_owner_guard(mysql):
    engine, _ = mysql
    tid = manual_ticket(engine)
    result = service(engine).dispatch(key=uuid.uuid4().hex)
    with engine.connect() as c:
        row = dict(c.execute(select(assignments).where(assignments.c.ticket_id == tid)).mappings().one())
    row.pop('id')
    row.pop('active_ticket_id')
    with pytest.raises(IntegrityError):
        with engine.begin() as c:
            c.execute(insert(assignments).values(**row))
    assert service(engine).commit(result.run_id) == result


def test_lock_order_and_clock_sampled_after_wait(mysql):
    engine, _ = mysql
    manual_ticket(engine)
    manual_ticket(engine)
    value = computed(engine)
    statements = []

    def observe(conn, cursor, sql, parameters, context, executemany):
        if 'FOR UPDATE' in sql:
            statements.append((sql, parameters))

    sql_event.listen(engine, 'before_cursor_execute', observe)
    try:
        assert service(engine).commit(value.run_id).status == 'COMMITTED'
    finally:
        sql_event.remove(engine, 'before_cursor_execute', observe)
    order = ['dispatch_state', 'tickets', 'technicians', 'ticket_assignments']
    assert all('FROM ' + table in statements[index][0] for index, table in enumerate(order))
    for sql, parameters in statements[1:3]:
        assert 'ORDER BY' in sql
        ids = [v for key, v in parameters.items() if key.startswith('id_')]
        assert ids == sorted(ids)
    # A commit blocked on state must read its clock after obtaining the lock.
    tid = manual_ticket(engine, minutes=1, due=AT+timedelta(minutes=2))
    value = computed(engine)
    now_value = [AT]
    entered, finished = Event(), Event()
    result = []

    def commit_waiter():
        entered.set()
        result.append(DispatchService(engine, clock=lambda: now_value[0]).commit(value.run_id))
        finished.set()

    with engine.begin() as c:
        c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
        thread = Thread(target=commit_waiter)
        thread.start()
        assert entered.wait(5)
        assert not finished.wait(.15)
        now_value[0] = AT+timedelta(minutes=3)
    thread.join(10)
    assert not thread.is_alive() and result[0].status == 'STALE'
    journal('lock_order_and_post_wait_clock', lock_order=order, crossed_deadline_ticket=tid, rejected=True)


@pytest.mark.parametrize('always_stale', [True, False])
def test_retry_takes_new_snapshot_outside_write_and_is_bounded(mysql, always_stale):
    engine, _ = mysql
    manual_ticket(engine)
    calls = []

    class ChangesDuringSolve(EngineAdapter):
        def propose(self, bundle):
            assert engine.pool.checkedout() == 0
            calls.append(bundle.snapshot.dispatch_version)
            result = super().propose(bundle)
            if always_stale or len(calls) == 1:
                with engine.begin() as c:
                    c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
                    c.execute(update(state).values(version=state.c.version+1))
            return result

    svc = service(engine, adapter=ChangesDuringSolve(), max_commit_retries=2)
    key = uuid.uuid4().hex
    result = svc.dispatch(key=key)
    assert result.status == ('STALE' if always_stale else 'COMMITTED')
    assert len(calls) == (3 if always_stale else 2) and calls == sorted(set(calls))
    if not always_stale:
        frozen = business(engine)
        assert svc.dispatch(key=key) == result and len(calls) == 2 and business(engine) == frozen
    journal('bounded_fresh_snapshot_retry', always_stale=always_stale, calls=calls, result=result.status)


def test_new_claim_attempt_can_refresh_after_previous_retry_budget(mysql):
    from app.worker.runner import JobFailure
    engine, _ = mysql
    manual_ticket(engine)
    calls = []

    class OnceStale(EngineAdapter):
        def propose(self, bundle):
            calls.append(bundle.snapshot.dispatch_version)
            result = super().propose(bundle)
            if len(calls) == 1:
                with engine.begin() as c:
                    c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
                    c.execute(update(state).values(version=state.c.version+1))
            return result

    handler = DispatchBatch(service(engine, adapter=OnceStale(), max_commit_retries=0), commit_enabled=True)
    with engine.begin() as c:
        c.execute(insert(jobs).values(type='DISPATCH_WAKEUP', dedupe_key=uuid.uuid4().hex))
        first = job_repository.claim_next(c, 'first', ['DISPATCH_WAKEUP'], 120, 3)
    with pytest.raises(JobFailure, match='SNAPSHOT_STALE'):
        handler(JobContext(first, Event(), None))
    with engine.begin() as c:
        job_repository.fail(c, first, 'SNAPSHOT_STALE', retryable=True, max_attempts=3, backoff=(.001,.001))
    sleep(.01)
    with engine.begin() as c:
        second = job_repository.claim_next(c, 'second', ['DISPATCH_WAKEUP'], 120, 3)
    assert second.attempt == 2
    result = handler(JobContext(second, Event(), None))
    assert result.status == 'COMMITTED' and len(calls) == 2 and calls[1] > calls[0]
    frozen = business(engine)
    assert handler(JobContext(second, Event(), None)) == result and business(engine) == frozen
    journal('new_claim_refresh_after_bounded_stale', attempts=2, fresh_snapshots=calls, result=result.status)


@pytest.mark.parametrize('final_attempt', [False, True])
def test_real_crash_after_assignment_commit_before_ack(mysql, tmp_path, final_attempt):
    engine, schema = mysql
    manual_ticket(engine)
    with engine.begin() as c:
        jid = c.execute(insert(jobs).values(type='DISPATCH_WAKEUP', dedupe_key=uuid.uuid4().hex,
            attempt_count=2 if final_attempt else 0)).inserted_primary_key[0]
    code = '''
import os, sys
from datetime import datetime, timezone
from pathlib import Path
from app.platform.config import APP_ROOT
from app.platform.database import Database
from sqlalchemy import create_engine
from app.worker.config import WorkerConfig
from app.worker.runner import Worker
from app.modules.dispatch.service import DispatchService
from app.worker.handlers.dispatch_batch import DispatchBatch
admin=Database(APP_ROOT/'.local/db-admin.json')
engine=create_engine(admin.engine.url.set(database=sys.argv[1]), pool_size=6, max_overflow=0, hide_parameters=True)
config=WorkerConfig(db_config_file=Path(sys.argv[2])/'db.json', runtime_dir=Path(sys.argv[2])/'runtime', schema_name=sys.argv[1], lease_seconds=.3, heartbeat_seconds=.05, retry_backoff_seconds=(.1,.1))
handler=DispatchBatch(DispatchService(engine, clock=lambda: datetime(2026,11,9,9,tzinfo=timezone.utc)), commit_enabled=True)
def crash(context):
    outcome=handler(context)
    assert outcome.status=='COMMITTED'
    os._exit(17)
worker=Worker(engine, config, warmup=lambda:None, handlers={'DISPATCH_WAKEUP':crash})
worker.start()
worker.run_once()
os._exit(99)
'''
    environment = dict(os.environ, PYTHONPATH=str(APP_ROOT/'backend') + os.pathsep + str(Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])), PYTHONDONTWRITEBYTECODE='1')
    child = subprocess.run([sys.executable, '-B', '-c', code, schema, str(tmp_path)], cwd=APP_ROOT,
        env=environment, capture_output=True, text=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
    assert child.returncode == 17, child.stderr
    frozen = business(engine)
    sleep(.4)
    handler = DispatchBatch(service(engine), commit_enabled=True)
    config = WorkerConfig(db_config_file=tmp_path/'db.json', runtime_dir=tmp_path/'restarted', schema_name=schema,
                          lease_seconds=2, heartbeat_seconds=.1, retry_backoff_seconds=(.1,.1))
    worker = Worker(engine, config, warmup=lambda: None, handlers={'DISPATCH_WAKEUP': handler})
    try:
        worker.start()
        worker.run_once()
    finally:
        worker.close()
    with engine.connect() as c:
        job = c.execute(select(jobs).where(jobs.c.id == jid)).mappings().one()
    assert job['status'] == 'DONE' and job['last_error'] is None
    assert job['attempt_count'] == (3 if final_attempt else 2)
    assert business(engine) == frozen
    journal('real_crash_after_commit_before_ack', final_attempt=final_attempt, exit=17, job_id=jid,
            recovered_status='DONE', assignment_event_notification_unchanged=True)


def test_http_intake_to_real_offline_worker_auto_commit(mysql, tmp_path):
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.platform.config import Settings
    engine, schema = mysql
    reference = json.loads((APP_ROOT/'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
    app = create_app(Settings(_env_file=None, jwt_secret='p5-04-test-secret-with-at-least-32-characters'))
    app.state.database.engine = engine
    with TestClient(app) as client:
        token = client.post('/api/v1/auth/token', json={'email':'requester@helpdesk.demo',
            'password':'P5-dispatch-test-only-password'})
        assert token.status_code == 200
        response = client.post('/api/v1/tickets', json=dict(title=reference['title'], description=reference['description'],
            impact='LOW', urgency='LOW'), headers={'Authorization':'Bearer '+token.json()['access_token'],
                'Idempotency-Key':uuid.uuid4().hex})
        assert response.status_code == 201, response.text
        tid = response.json()['id']
    db = json.loads((APP_ROOT/'.local/db-admin.json').read_text(encoding='utf-8'))
    db['database'] = schema
    db_path = tmp_path/'worker-db.json'
    db_path.write_text(json.dumps(db), encoding='utf-8')
    config = WorkerConfig(db_config_file=db_path, schema_name=schema, runtime_dir=tmp_path/'worker',
        analysis_enabled=True, dispatch_enabled=True, dispatch_commit_enabled=True,
        poll_seconds=.1, batch_seconds=.2, max_iterations=8)
    config_path = tmp_path/'worker.json'
    config_path.write_text(config.model_dump_json(), encoding='utf-8')
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
        PYTHONPATH=str(APP_ROOT/'backend')+os.pathsep+str(Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])))
    child = subprocess.run([sys.executable, '-B', '-m', 'app.worker.main', '--config', str(config_path)],
        cwd=APP_ROOT, env=environment, capture_output=True, text=True, timeout=120,
        creationflags=subprocess.CREATE_NO_WINDOW)
    # Output is safe worker status only, never config/password/token.
    (tmp_path/'worker.stdout.log').write_text(child.stdout, encoding='utf-8')
    (tmp_path/'worker.stderr.log').write_text(child.stderr, encoding='utf-8')
    assert child.returncode == 0, child.stdout+child.stderr
    status = json.loads((config.runtime_dir/'status.json').read_text())
    assert status['model_warmup_count'] == 1 and status['dispatch_commit_enabled']
    assert status['failures'] == 0 and status['terminal_recovery_errors'] == 0
    assert not (config.runtime_dir/'worker.pid').exists()
    with engine.connect() as c:
        ticket = c.execute(select(tickets).where(tickets.c.id == tid)).mappings().one()
        assignment = c.execute(select(assignments).where(assignments.c.ticket_id == tid,
            assignments.c.ended_at.is_(None))).mappings().one()
        run = c.execute(select(runs).where(runs.c.id == assignment['run_id'])).mappings().one()
        assert ticket['ticket_status'] == ticket['dispatch_status'] == 'ASSIGNED'
        assert ticket['current_analysis_id'] is not None and assignment['source'] == 'AUTO'
        assert run['run_status'] == 'COMMITTED'
        assert c.execute(select(func.count()).select_from(events).where(events.c.ticket_id == tid,
            events.c.type == 'AUTO_ASSIGNED')).scalar_one() == 1
        assert c.execute(select(func.count()).select_from(notifications).where(notifications.c.ticket_id == tid,
            notifications.c.kind == 'AUTO_ASSIGNED')).scalar_one() == 2
    journal('http_intake_real_worker_auto_commit', ticket_id=tid, run_id=assignment['run_id'],
        source='AUTO', model_warmups=1, worker_exit=0, unique_assignment_event=True, assigned_notifications=2,
        worker_status=status)
