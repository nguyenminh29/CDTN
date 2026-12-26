"""P8-03: real Windows API/worker death, durable recovery and fenced claims.

Subprocess fault adapters below are test code only. Input/resource setup uses
HTTP contracts; SQL is an independent observer, except initial resources.
"""
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from threading import Thread
from time import monotonic, sleep
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine

from app.main import create_app
from app.modules.dispatch.contracts import DispatchFailure
from app.modules.dispatch.service import DispatchService
from app.platform.config import APP_ROOT, Settings
from app.worker import job_repository as jobs
from test_dispatch_mysql import mysql as schema_fixture
from test_p8_stale_mysql import Case

SECRET = 'p803-test-secret-with-at-least-32-characters'
SETTINGS = Settings(_env_file=None, jwt_secret=SECRET)
TABLES = dict(tickets='id', worker_jobs='id', assignment_runs='id', idempotency_records='id',
    ticket_assignments='id', ticket_events='id', notifications='id', review_cases='id',
    dispatch_state='id', nlp_analyses='id', ticket_required_skills='ticket_id,skill_id')
kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel.OpenProcess.restype = wintypes.HANDLE
kernel.CloseHandle.argtypes = [wintypes.HANDLE]
kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]


def creation(handle):
    values = [wintypes.FILETIME() for _ in range(4)]
    assert kernel.GetProcessTimes(handle, *(ctypes.byref(v) for v in values))
    return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime


def identity():
    handle = kernel.OpenProcess(0x1000, False, os.getpid())
    try:
        return dict(pid=os.getpid(), parent_pid=os.getppid(), creation_filetime=creation(handle))
    finally:
        kernel.CloseHandle(handle)


def write_new(path, value):
    temporary = path.with_name(path.name + '.tmp')
    assert not path.exists()
    with temporary.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, default=str, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.rename(path)


def journal(**value):
    with (Path(os.environ['HELPDESK_P5_EVIDENCE_DIR']) / 'p803-recovery.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, default=str, ensure_ascii=False) + '\n')


def until(predicate, seconds=25):
    deadline = monotonic() + seconds
    while monotonic() < deadline:
        result = predicate()
        if result:
            return result
        sleep(.05)
    raise AssertionError('P803_BOUNDED_WAIT_EXPIRED')


class RecoveryCase(Case):
    def __init__(self, engine, client):
        super().__init__(engine, client)
        self.runtime = Path(os.environ['HELPDESK_P803_RUNTIME']) / 'recovery' / uuid.uuid4().hex
        self.runtime.mkdir(parents=True)
        cfg = json.loads((APP_ROOT / '.local/db-admin.json').read_text(encoding='utf-8'))
        cfg['database'] = engine.url.database
        self.db_path = self.runtime / 'database.json'
        write_new(self.db_path, cfg)
        self.processes = []

    def observe(self, stage):
        queries = {name: 'SELECT * FROM ' + name + ' ORDER BY ' + order for name, order in TABLES.items()}
        with self.engine.connect() as connection:
            connection.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
            rows = {name: [dict(row) for row in connection.exec_driver_sql(query).mappings()]
                for name, query in queries.items()}
            sql_totals = [dict(row) for row in connection.exec_driver_sql("SELECT a.technician_id, SUM(t.remaining_minutes) AS minutes, COUNT(*) AS slots FROM ticket_assignments a JOIN tickets t ON t.id=a.ticket_id WHERE a.ended_at IS NULL AND t.ticket_status IN ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER') GROUP BY a.technician_id").mappings()]
            resources = [dict(row) for row in connection.exec_driver_sql('SELECT * FROM technicians ORDER BY id').mappings()]
            connection.rollback()
        owners = [a for a in rows['ticket_assignments'] if a['ended_at'] is None]
        assert len(owners) == len({a['ticket_id'] for a in owners})
        by_ticket = {t['id']: t for t in rows['tickets']}
        arithmetic = []
        for tech in resources:
            reserved = [by_ticket[a['ticket_id']] for a in owners if a['technician_id'] == tech['id']
                and by_ticket[a['ticket_id']]['ticket_status'] in ('ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER')]
            minutes = sum(t['remaining_minutes'] for t in reserved)
            count = len(reserved)
            aggregate = next((r for r in sql_totals if r['technician_id'] == tech['id']), None)
            assert (minutes, count) == ((int(aggregate['minutes']), aggregate['slots']) if aggregate else (0, 0))
            assert minutes <= tech['capacity_minutes'] and count <= tech['max_active']
            arithmetic.append(dict(technician_id=tech['id'], terms=[t['remaining_minutes'] for t in reserved],
                minutes=minutes, slots=count, capacity=tech['capacity_minutes'], max_active=tech['max_active']))
        for receipt in rows['idempotency_records']:
            assert receipt['state'] == 'DONE' and receipt['response_json'] is not None
        for assignment in owners:
            ticket = by_ticket[assignment['ticket_id']]
            assert ticket['ticket_status'] == ticket['dispatch_status'] == 'ASSIGNED'
            if assignment['source'] == 'AUTO':
                run = next(r for r in rows['assignment_runs'] if r['id'] == assignment['run_id'])
                assert run['run_status'] == 'COMMITTED'
                metadata = json.loads(run['metadata_json'])
                assert assignment['id'] in metadata['commit']['assignment_ids']
                events = [e for e in rows['ticket_events'] if e['ticket_id'] == ticket['id'] and e['type'] == 'AUTO_ASSIGNED']
                assert len(events) == 1
                notices = [n for n in rows['notifications'] if n['event_id'] == events[0]['id']]
                assert len(notices) == 2 and len({n['user_id'] for n in notices}) == 2
        for table in ('worker_jobs', 'notifications', 'review_cases'):
            assert len(rows[table]) == len({r['dedupe_key'] for r in rows[table]})
        journal(stage=stage, schema=self.engine.url.database, queries=queries, rows=rows,
            sql_totals=sql_totals, arithmetic=arithmetic)
        return rows

    def spawn(self, role='worker', point='none', *, analysis=False, timers=False, maximum=3, sla_at=None):
        directory = self.runtime / uuid.uuid4().hex
        directory.mkdir()
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        config = dict(db_config_file=str(self.db_path), schema_name=self.engine.url.database, runtime_dir=str(directory),
            analysis_enabled=analysis, dispatch_enabled=not analysis, dispatch_commit_enabled=not analysis,
            poll_seconds=.1, lease_seconds=2, heartbeat_seconds=.25, retry_backoff_seconds=[2, 2, 2],
            batch_seconds=.4 if timers else 3600, resource_rescan_seconds=.5 if timers else 3600,
            sla_scan_seconds=.5 if timers else 3600, sla_enabled=bool(sla_at), max_attempts=maximum)
        write_new(directory / 'config.json', config)
        descriptor = dict(role=role, point=point, timers=timers, clock=self.clock.isoformat(), port=port,
            schema=self.engine.url.database, sla_at=sla_at.isoformat() if sla_at else None)
        write_new(directory / 'descriptor.json', descriptor)
        env = dict(os.environ)
        env['PYTHONPATH'] = str(Path(__file__).parent) + ';' + env['PYTHONPATH']
        log = (directory / 'process.log').open('xb')
        child = subprocess.Popen([sys.executable, '-B', '-u', str(Path(__file__).resolve()), str(directory)],
            cwd=APP_ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        record = dict(directory=directory, child=child, log=log, handle=None, descriptor=descriptor)
        self.processes.append(record)
        until(lambda: (directory / 'identity.json').exists() or child.poll() is not None, 45)
        assert (directory / 'identity.json').exists(), (directory / 'process.log').read_text(encoding='utf-8')
        proof = json.loads((directory / 'identity.json').read_text(encoding='utf-8'))
        assert proof['schema'] == descriptor['schema'] and proof['helper'] == str(Path(__file__).resolve())
        assert proof['parent_pid'] in (child.pid, os.getpid())
        handle = kernel.OpenProcess(0x1000 | 0x100000 | 1, False, proof['pid'])
        assert handle and creation(handle) == proof['creation_filetime']
        record.update(handle=handle, identity=proof)
        journal(stage='process_start', schema=proof['schema'], launcher_pid=child.pid, identity=proof,
            config_sha256=hashlib.sha256((directory / 'config.json').read_bytes()).hexdigest(), descriptor=descriptor)
        if role == 'api':
            def ready():
                try:
                    record['ready'] = httpx.get(f'http://127.0.0.1:{port}/health/ready', timeout=1).status_code == 200
                    return record['ready']
                except httpx.HTTPError:
                    return False
        else:
            def ready():
                try:
                    report = json.loads((directory / 'status.json').read_text(encoding='utf-8'))
                    record['ready'] = report['ready']
                    if report['ready']:
                        record['readiness_report'] = report
                    return report['ready']
                except (FileNotFoundError, PermissionError, json.JSONDecodeError):
                    return False
        until(lambda: ready() or child.poll() is not None, 120 if analysis else 45)
        assert record.get('ready'), (directory / 'process.log').read_text(encoding='utf-8')
        if role == 'worker':
            journal(stage='process_ready', schema=descriptor['schema'], identity=proof,
                report=record['readiness_report'])
        return record

    def barrier(self, process):
        path = process['directory'] / 'reached.json'
        until(lambda: path.exists() or process['child'].poll() is not None, 45)
        assert path.exists(), (process['directory'] / 'process.log').read_text(encoding='utf-8')
        marker = json.loads(path.read_text(encoding='utf-8'))
        assert marker['pid'] == process['identity']['pid'] and marker['creation_filetime'] == process['identity']['creation_filetime']
        assert marker['schema'] == self.engine.url.database and marker['point'] == process['descriptor']['point']
        journal(stage='crash_point_reached', **marker)
        return marker

    def stop(self, process, *, crash=False):
        if process.get('exit') is not None:
            return process['exit']
        handle = process['handle']
        assert handle and creation(handle) == process['identity']['creation_filetime']
        status = wintypes.DWORD()
        assert kernel.GetExitCodeProcess(handle, ctypes.byref(status))
        if status.value == 259:
            if crash or process['descriptor']['role'] == 'api':
                assert kernel.TerminateProcess(handle, 77 if crash else 78)
            else:
                (process['directory'] / 'stop').touch()
            waited = kernel.WaitForSingleObject(handle, 20000)
            if waited != 0:
                assert kernel.TerminateProcess(handle, 79)
                assert kernel.WaitForSingleObject(handle, 5000) == 0
                journal(stage='cleanup_timeout_forced', schema=self.engine.url.database, identity=process['identity'])
        assert kernel.GetExitCodeProcess(handle, ctypes.byref(status)) and status.value != 259
        wrapper_exit = process['child'].wait(timeout=10)
        process['log'].close()
        kernel.CloseHandle(handle)
        process['handle'] = None
        process['exit'] = status.value
        journal(stage='process_exit', schema=self.engine.url.database, identity=process['identity'],
            descriptor=process['descriptor'], exit_code=status.value, launcher_exit_code=wrapper_exit, crash=crash)
        if crash:
            assert status.value == 77
        elif process['descriptor']['role'] == 'worker':
            assert status.value == 0
        return status.value

    def all_done(self, kind):
        return all(j['status'] == 'DONE' for j in self.sql('SELECT * FROM worker_jobs WHERE type=:kind', kind=kind))

    def drain(self, kind):
        # Acknowledge signal jobs through the repository contract; never DELETE or
        # fabricate their status. Durable queue must suffice without a live signal.
        with self.engine.begin() as connection:
            jobs.recover_expired(connection, (kind,), 3)
        for _ in range(40):
            with self.engine.begin() as connection:
                claim = jobs.claim_next(connection, uuid.uuid4().hex, (kind,), 2, 3)
            if claim is None:
                return
            with self.engine.begin() as connection:
                assert jobs.acknowledge(connection, claim)
        raise AssertionError('DRAIN_BOUND_EXCEEDED')


@pytest.fixture
def recovery():
    generator = schema_fixture.__wrapped__()
    engine = case = None
    try:
        original, _ = next(generator)
        engine = create_engine(original.url, pool_size=6, max_overflow=0, pool_timeout=5, hide_parameters=True,
            connect_args={'connect_timeout':5, 'read_timeout':12, 'write_timeout':12,
                'init_command': "SET time_zone='+00:00',innodb_lock_wait_timeout=5,lock_wait_timeout=5"})
        with engine.begin() as connection:
            connection.exec_driver_sql('UPDATE technicians SET available=0')
            connection.exec_driver_sql('UPDATE technicians SET available=1,capacity_minutes=240,max_active=5,availability_json=%s WHERE id=1',
                (json.dumps(dict(timezone='UTC', weekdays=list(range(7)), start='00:00:00', end='23:59:00', leave_from=None, leave_to=None)),))
        app = create_app(SETTINGS)
        app.state.database.engine = engine
        with TestClient(app) as client:
            case = RecoveryCase(engine, client)
            yield case
    finally:
        errors = []
        if case:
            for process in reversed(case.processes):
                try:
                    case.stop(process, crash=(process['directory'] / 'reached.json').exists() and process.get('exit') is None)
                except BaseException as exc:
                    errors.append(type(exc).__name__)
        if engine:
            engine.dispose()
        generator.close()
        assert not errors, errors


def stable_business(rows):
    return {name: value for name, value in rows.items() if name not in ('worker_jobs', 'assignment_runs')}


@pytest.mark.parametrize('point', ['before_commit', 'after_commit'])
def test_api_real_crash_ticket_job_receipt_atomic_replay(recovery, point):
    case = recovery
    process = case.spawn('api', point)
    port = process['descriptor']['port']
    token = httpx.post(f'http://127.0.0.1:{port}/api/v1/auth/token', timeout=5,
        json=dict(email='requester@helpdesk.demo', password='P5-dispatch-test-only-password')).json()['access_token']
    reference = json.loads((APP_ROOT / 'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
    payload = dict(title=reference['title'], description=reference['description'], impact='LOW', urgency='LOW')
    headers = {'Authorization':'Bearer ' + token, 'Idempotency-Key':uuid.uuid4().hex}
    outcome = []
    def send():
        try:
            response = httpx.post(f'http://127.0.0.1:{port}/api/v1/tickets', json=payload, headers=headers, timeout=15)
            outcome.append(dict(status=response.status_code, body=response.json()))
        except Exception as exc:
            outcome.append(dict(error=type(exc).__name__))
    before = case.observe('api_before')
    actor = Thread(target=send, daemon=True)
    actor.start()
    marker = case.barrier(process)
    assert marker['transaction_counts']['tickets'] == 1 and marker['transaction_counts']['worker_jobs'] >= 1
    assert marker['transaction_counts']['idempotency_records'] == 1
    case.stop(process, crash=True)
    actor.join(timeout=20)
    journal(stage='api_request_outcome', schema=case.engine.url.database, outcome=outcome, alive=actor.is_alive())
    assert not actor.is_alive() and len(outcome) == 1
    crashed = case.observe('api_after_crash')
    if point == 'before_commit':
        assert stable_business(crashed) == stable_business(before)
        assert not crashed['worker_jobs']
    else:
        assert len(crashed['tickets']) == 1 and len(crashed['idempotency_records']) == 1
        assert len([j for j in crashed['worker_jobs'] if j['type'] == 'NLP_ANALYZE']) == 1
    restarted = case.spawn('api')
    assert restarted['identity'] != process['identity']
    url = f"http://127.0.0.1:{restarted['descriptor']['port']}/api/v1/tickets"
    response = httpx.post(url, json=payload, headers=headers, timeout=10)
    assert response.status_code == 201
    frozen = case.observe('api_recovered')
    assert len(frozen['tickets']) == 1 and len(frozen['idempotency_records']) == 1
    replay = httpx.post(url, json=payload, headers=headers, timeout=10)
    assert replay.status_code == 201 and replay.json() == response.json()
    assert case.observe('api_replay') == frozen
    case.stop(restarted)


@pytest.mark.parametrize('point,maximum', [('before_commit',3), ('after_commit',3), ('before_ack',3), ('before_ack',1)])
def test_dispatch_worker_real_crash_atomic_restart_and_final_attempt(recovery, point, maximum):
    case = recovery
    tids = [case.ticket(), case.ticket()]
    before = case.observe('dispatch_before')
    process = case.spawn(point=point, maximum=maximum)
    marker = case.barrier(process)
    assert marker['transaction_counts']['ticket_assignments'] == 2
    case.stop(process, crash=True)
    crashed = case.observe('dispatch_after_crash')
    if point == 'before_commit':
        assert stable_business(crashed) == stable_business(before)
        assert not crashed['ticket_assignments']
    else:
        assert len(crashed['ticket_assignments']) == 2
    until(lambda: all(j['lease_until'] <= datetime.now(timezone.utc).replace(tzinfo=None)
        for j in case.sql("SELECT * FROM worker_jobs WHERE status='RUNNING'")), 5)
    restarted = case.spawn(maximum=maximum)
    until(lambda: case.all_done('DISPATCH_WAKEUP'), 25)
    recovered = case.observe('dispatch_recovered')
    assert {a['ticket_id'] for a in recovered['ticket_assignments']} == set(tids)
    assert len(recovered['ticket_assignments']) == 2
    if point != 'before_commit':
        assert stable_business(recovered) == stable_business(crashed)
    assert restarted['identity'] != process['identity']
    case.stop(restarted)


@pytest.mark.parametrize('point', ['before_commit', 'after_commit', 'before_ack'])
def test_analysis_worker_real_crash_offline_revision_dedupe(recovery, point):
    case = recovery
    tid = case.ticket(validated=False)
    before = case.observe('analysis_before')
    process = case.spawn(point=point, analysis=True)
    marker = case.barrier(process)
    assert marker['transaction_counts']['nlp_analyses'] == 1
    case.stop(process, crash=True)
    crashed = case.observe('analysis_after_crash')
    if point == 'before_commit':
        assert stable_business(crashed) == stable_business(before)
    else:
        assert len(crashed['nlp_analyses']) == 1
    until(lambda: all(j['lease_until'] <= datetime.now(timezone.utc).replace(tzinfo=None)
        for j in case.sql("SELECT * FROM worker_jobs WHERE status='RUNNING'")), 5)
    restarted = case.spawn(analysis=True)
    until(lambda: case.all_done('NLP_ANALYZE'), 30)
    recovered = case.observe('analysis_recovered')
    assert len(recovered['nlp_analyses']) == 1 and recovered['nlp_analyses'][0]['ticket_id'] == tid
    assert len([e for e in recovered['ticket_events'] if e['type'] == 'ANALYZED']) == 1
    if point != 'before_commit':
        assert stable_business(recovered) == stable_business(crashed)
    case.stop(restarted)


@pytest.mark.parametrize('same_owner', [False, True])
def test_expired_reclaim_old_owner_and_attempt_fenced_from_business_ack(recovery, same_owner):
    case = recovery
    case.ticket()
    service = DispatchService(case.engine, clock=lambda:case.clock, queue_enabled=True)
    computed = service.compute(key=uuid.uuid4().hex)
    with case.engine.begin() as connection:
        old = jobs.claim_next(connection, 'P803-owner', ('DISPATCH_WAKEUP',), .3, 3)
    assert old is not None
    until(lambda: datetime.now(timezone.utc).replace(tzinfo=None) >= old.lease_until, 3)
    with case.engine.begin() as connection:
        assert not jobs.heartbeat(connection, old, 2)
        assert not jobs.acknowledge(connection, old)
        assert jobs.recover_expired(connection, ('DISPATCH_WAKEUP',), 3) == 1
    with case.engine.begin() as connection:
        current = jobs.claim_next(connection, old.owner if same_owner else 'P803-new-owner', ('DISPATCH_WAKEUP',), 10, 3)
    assert current.id == old.id and current.attempt == old.attempt + 1
    frozen = case.observe('lease_reclaimed')
    outcomes = []
    for invalid in (old, replace(current, owner=current.owner.swapcase()), replace(current, attempt=current.attempt-1)):
        with case.engine.begin() as connection:
            values = dict(heartbeat=jobs.heartbeat(connection, invalid, 10), ack=jobs.acknowledge(connection, invalid),
                fail=jobs.fail(connection, invalid, 'HANDLER_ERROR', retryable=True, max_attempts=3, backoff=(.1,.1)))
            assert not any(values.values())
        with pytest.raises(DispatchFailure, match='LEASE_EXPIRED'):
            service.commit(computed.run_id, guard=lambda connection:jobs.lock_owned(connection, invalid))
        outcomes.append(dict(claim=asdict(invalid), operations=values, business='LEASE_EXPIRED'))
    assert case.observe('lease_old_claim_blocked') == frozen
    result = service.commit(computed.run_id, guard=lambda connection:jobs.lock_owned(connection, current))
    assert result.status == 'COMMITTED'
    with case.engine.begin() as connection:
        assert jobs.acknowledge(connection, current)
        assert not jobs.acknowledge(connection, old)
    journal(stage='fence_outcomes', schema=case.engine.url.database, old=asdict(old), current=asdict(current), outcomes=outcomes)
    case.observe('lease_current_committed')


def test_actual_heartbeat_extends_live_claim_then_restart_reclaims(recovery):
    case = recovery
    case.ticket()
    process = case.spawn(point='heartbeat')
    marker = case.barrier(process)
    original = case.sql("SELECT * FROM worker_jobs WHERE status='RUNNING'")[0]
    until(lambda: case.sql('SELECT * FROM worker_jobs WHERE id=:id', id=original['id'])[0]['lease_until'] > original['lease_until'], 4)
    sleep(2.2)
    with case.engine.begin() as connection:
        reclaimed = jobs.recover_expired(connection, ('DISPATCH_WAKEUP',), 3)
    live = case.observe('heartbeat_live_past_original_lease')
    job = next(j for j in live['worker_jobs'] if j['id'] == original['id'])
    assert reclaimed == 0 and job['lease_until'] > datetime.now(timezone.utc).replace(tzinfo=None)
    journal(stage='heartbeat_proof', schema=case.engine.url.database, marker=marker, initial=original, current=job, reclaimed=reclaimed)
    case.stop(process, crash=True)
    case.observe('heartbeat_after_crash')
    until(lambda: case.sql('SELECT * FROM worker_jobs WHERE id=:id', id=job['id'])[0]['lease_until'] <= datetime.now(timezone.utc).replace(tzinfo=None), 5)
    restarted = case.spawn()
    until(lambda: case.all_done('DISPATCH_WAKEUP'), 25)
    case.observe('heartbeat_recovered')
    case.stop(restarted)


def test_retry_backoff_survives_restart_and_attempt_is_incremented(recovery):
    case = recovery
    case.ticket()
    with case.engine.begin() as connection:
        claim = jobs.claim_next(connection, 'P803-retry-owner', ('DISPATCH_WAKEUP',), 5, 3)
        assert jobs.fail(connection, claim, 'HANDLER_ERROR', retryable=True, max_attempts=3, backoff=(2,2))
    retry = case.observe('retry_durable_before_start')
    row = next(j for j in retry['worker_jobs'] if j['id'] == claim.id)
    assert row['status'] == 'RETRY' and row['last_error'] == 'HANDLER_ERROR'
    with case.engine.begin() as connection:
        assert jobs.claim_next(connection, 'too-early', ('DISPATCH_WAKEUP',), 2, 3) is None
    restarted = case.spawn()
    until(lambda: case.all_done('DISPATCH_WAKEUP'), 25)
    recovered = case.observe('retry_recovered')
    assert next(j for j in recovered['worker_jobs'] if j['id'] == claim.id)['attempt_count'] == 2
    with case.engine.begin() as connection:
        assert not jobs.acknowledge(connection, claim)
    case.stop(restarted)


@pytest.mark.parametrize('queued', [False, True])
def test_startup_timers_scan_ready_queued_without_pending_wakeup(recovery, queued):
    case = recovery
    if queued:
        case.resource('capacity', capacity_minutes=0, max_active=0)
    tid = case.ticket()
    if queued:
        result = DispatchService(case.engine, clock=lambda:case.clock, queue_enabled=True).dispatch(key=uuid.uuid4().hex)
        assert result.status == 'COMMITTED'
        assert case.row(tid)['dispatch_status'] == 'QUEUED'
        case.resource('capacity', capacity_minutes=240, max_active=5)
    case.drain('DISPATCH_WAKEUP')
    before = case.observe('timer_no_pending_signal')
    assert not any(j['status'] in ('PENDING','RETRY','RUNNING') and j['type'] == 'DISPATCH_WAKEUP' for j in before['worker_jobs'])
    process = case.spawn(timers=True)
    until(lambda: case.row(tid)['ticket_status'] == 'ASSIGNED', 25)
    after = case.observe('timer_startup_recovered')
    assert len(after['ticket_assignments']) == 1
    case.stop(process)
    report = json.loads((process['directory'] / 'status.json').read_text(encoding='utf-8'))
    assert report['timers']['BATCH']['handler_calls'] > 0
    assert report['timers']['RESOURCE_RESCAN']['handler_calls'] > 0
    journal(stage='timer_report', schema=case.engine.url.database, report=report, queued=queued)
    restarted = case.spawn(timers=True)
    sleep(.7)
    case.stop(restarted)
    assert stable_business(case.observe('timer_second_restart_dedupe')) == stable_business(after)


def test_sla_timer_restart_uses_db_deadline_and_dedupes(recovery):
    case = recovery
    tid = case.ticket(validated=False)
    due = case.row(tid)['due_at'].replace(tzinfo=timezone.utc)
    case.observe('sla_before_start')
    first = case.spawn(timers=True, sla_at=due + timedelta(minutes=1))
    until(lambda: case.sql("SELECT * FROM ticket_events WHERE type='SLA_DEADLINE_BREACHED'"), 25)
    case.stop(first)
    committed = case.observe('sla_after_first')
    restarted = case.spawn(timers=True, sla_at=due + timedelta(minutes=1))
    sleep(1)
    case.stop(restarted)
    after = case.observe('sla_after_restart')
    for name in ('tickets', 'ticket_assignments', 'notifications', 'review_cases', 'dispatch_state'):
        assert after[name] == committed[name]
    alerts = lambda rows:[e for e in rows['ticket_events'] if e['type'] != 'SLA_SCAN_COMPLETED']
    assert alerts(after) == alerts(committed)
    assert case.row(tid)['due_at'] == due.replace(tzinfo=None)


def child_main(directory):
    """Only test process patches: fault barriers, clocks, local SQL boundary."""
    descriptor = json.loads((directory / 'descriptor.json').read_text(encoding='utf-8'))
    config = json.loads((directory / 'config.json').read_text(encoding='utf-8'))
    schema = descriptor['schema']
    proof = dict(**identity(), schema=schema, helper=str(Path(__file__).resolve()), role=descriptor['role'])
    write_new(directory / 'identity.json', proof)
    point = descriptor['point']
    reached = False
    def barrier(**extra):
        nonlocal reached
        if reached:
            return
        reached = True
        write_new(directory / 'reached.json', dict(**proof, point=point, **extra))
        deadline = monotonic() + 60
        while monotonic() < deadline:
            sleep(.05)
        os._exit(91)
    def sql_boundary(connection, cursor, statement, parameters, context, many):
        assert connection.engine.url.database == schema
        assert connection.engine.url.host == '127.0.0.1' and connection.engine.url.port == 3307
        assert statement.lstrip().split(None,1)[0].upper() not in ('CREATE','DROP','ALTER','TRUNCATE')
    event.listen(Engine, 'before_cursor_execute', sql_boundary)
    @event.listens_for(Engine, 'connect')
    def bounded(dbapi, record):
        with dbapi.cursor() as cursor:
            cursor.execute('SET innodb_lock_wait_timeout=5,lock_wait_timeout=5')
    from sqlalchemy.dialects.mysql.pymysql import MySQLDialect_pymysql
    original_commit = MySQLDialect_pymysql.do_commit
    armed = set()
    target = 'tickets' if descriptor['role'] == 'api' else ('nlp_analyses' if config['analysis_enabled'] else 'ticket_assignments')
    @event.listens_for(Engine, 'after_cursor_execute')
    def arm(connection, cursor, statement, parameters, context, many):
        if statement.lstrip().upper().startswith('INSERT INTO ' + target.upper() + ' '):
            armed.add(id(connection.connection.driver_connection))
    def counts(raw):
        result = {}
        with raw.cursor() as cursor:
            for name in TABLES:
                cursor.execute('SELECT COUNT(*) FROM ' + name)
                result[name] = cursor.fetchone()[0]
        return result
    def commit_hook(self, dbapi):
        raw = getattr(dbapi, 'driver_connection', dbapi)
        hit = id(raw) in armed and point in ('before_commit','after_commit')
        if hit:
            armed.discard(id(raw))
            snapshot = counts(raw)
            if point == 'before_commit':
                barrier(transaction_counts=snapshot, sql_connection_id=raw.thread_id(), commit_completed=False)
        original_commit(self, dbapi)
        if hit and point == 'after_commit':
            barrier(transaction_counts=snapshot, sql_connection_id=raw.thread_id(), commit_completed=True)
    MySQLDialect_pymysql.do_commit = commit_hook
    original_ack = jobs.acknowledge
    def acknowledge(connection, claim):
        target_type = 'NLP_ANALYZE' if config['analysis_enabled'] else 'DISPATCH_WAKEUP'
        if point == 'before_ack' and claim.type == target_type:
            barrier(transaction_counts=counts(connection.connection.driver_connection), claim=asdict(claim),
                sql_connection_id=connection.connection.driver_connection.thread_id(), commit_completed=True)
        return original_ack(connection, claim)
    jobs.acknowledge = acknowledge
    if descriptor['role'] == 'api':
        import uvicorn
        from app.worker.config import WorkerConfig, make_engine
        engine = make_engine(WorkerConfig.model_validate(config))
        app = create_app(Settings(_env_file=None, jwt_secret=SECRET, db_config_file=Path(config['db_config_file'])))
        app.state.database.engine = engine
        uvicorn.run(app, host='127.0.0.1', port=descriptor['port'], access_log=False, log_level='warning')
        return 0
    from app.worker.scheduler import Scheduler
    if not descriptor['timers']:
        Scheduler.tick = lambda self: None
    original_init = DispatchService.__init__
    clock = datetime.fromisoformat(descriptor['clock'])
    def dispatch_init(self, *args, **kwargs):
        kwargs['clock'] = lambda:clock
        original_init(self, *args, **kwargs)
    DispatchService.__init__ = dispatch_init
    if point == 'heartbeat':
        from app.worker.handlers.dispatch_batch import DispatchBatch
        original_call = DispatchBatch.__call__
        def hold_handler(self, context):
            barrier(claim=asdict(context.claim), transaction_counts={})
            return original_call(self, context)
        DispatchBatch.__call__ = hold_handler
    if descriptor['sla_at']:
        from app.modules.tickets.sla import SlaService
        original_sla = SlaService.__init__
        def sla_init(self, *args, **kwargs):
            kwargs['clock'] = lambda:datetime.fromisoformat(descriptor['sla_at'])
            original_sla(self, *args, **kwargs)
        SlaService.__init__ = sla_init
    from app.worker.main import main
    return main(['--config', str(directory / 'config.json')])


if __name__ == '__main__':
    raise SystemExit(child_main(Path(sys.argv[1]).resolve()))
