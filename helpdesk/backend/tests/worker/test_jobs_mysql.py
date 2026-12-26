"""Real MySQL acceptance for infrastructure; fake handlers exist only in this test."""
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, insert, select, update

from app.models import jobs
from app.platform.config import APP_ROOT
from app.platform.database import Database
from app.worker.config import WorkerConfig, make_engine, read_config
from app.worker import job_repository as repo
from app.worker.runner import JobFailure, Worker
from app.worker.scheduler import Scheduler

TEST_TYPE = 'P5_TEST_JOB'


def journal(phase, **fields):
    directory = os.environ.get('HELPDESK_P5_EVIDENCE_DIR')
    if directory:
        target = Path(directory).resolve()
        assert target.is_relative_to(APP_ROOT / 'evidence')
        with (target / 'fixture-events.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(phase=phase, at_utc=datetime.now(timezone.utc).isoformat(), **fields)) + '\n')


@contextmanager
def schema_context(admin_file, fault=None):
    admin = Database(Path(admin_file))
    assert admin.engine is not None
    assert (admin.engine.url.host, admin.engine.url.port) == ('127.0.0.1', 3307)
    name = 'helpdesk_p5_test_' + uuid.uuid4().hex[:12]
    assert re.fullmatch(r'helpdesk_p5_test_[a-f0-9]{12}', name)
    created, engine = False, None
    try:
        with admin.engine.connect() as connection:
            version, data = connection.exec_driver_sql('SELECT @@version, @@datadir').one()
            assert version == '8.4.13' and Path(data).resolve() == (APP_ROOT / '.local/mysql-data').resolve()
            assert name not in connection.exec_driver_sql('SHOW DATABASES').scalars().all()
            journal('create_intent', schema=name)
            connection.exec_driver_sql('CREATE DATABASE `' + name + '` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            created = True
            journal('created', schema=name)
        if fault == 'after_create':
            journal('injected_setup_failure', schema=name, stage=fault)
            raise RuntimeError('intentional fixture setup failure')
        engine = create_engine(admin.engine.url.set(database=name), pool_size=6, max_overflow=0,
                               hide_parameters=True, connect_args={'init_command': "SET time_zone = '+00:00'"})
        with engine.connect() as connection:
            cfg = Config(str(APP_ROOT / 'alembic.ini'))
            cfg.attributes['connection'] = connection
            command.upgrade(cfg, 'head')
            connection.commit()
        if fault == 'after_migration':
            journal('injected_setup_failure', schema=name, stage=fault)
            raise RuntimeError('intentional fixture setup failure')
        yield engine, name
    finally:
        if engine is not None:
            engine.dispose()
        try:
            if created:
                with admin.engine.connect() as connection:
                    connection.exec_driver_sql('DROP DATABASE `' + name + '`')
                    assert name not in connection.exec_driver_sql('SHOW DATABASES').scalars().all()
                journal('dropped', schema=name)
        finally:
            admin.close()


@pytest.fixture(scope='module')
def admin_file():
    value = os.environ.get('HELPDESK_P5_TEST_ADMIN_FILE')
    if not value:
        pytest.skip('Explicit P5 test admin config required; no default main DB fixture')
    path = Path(value).resolve()
    assert path.is_relative_to(APP_ROOT / '.local') and path.is_file()
    return path


@pytest.fixture(scope='module')
def mysql(admin_file):
    with schema_context(admin_file) as instance:
        yield instance


@pytest.fixture(autouse=True)
def clear_only_owned_jobs(mysql):
    engine, name = mysql
    assert engine.url.database == name and re.fullmatch(r'helpdesk_p5_test_[a-f0-9]{12}', name)
    with engine.begin() as connection:
        connection.execute(jobs.delete())
    yield
    with engine.begin() as connection:
        connection.execute(jobs.delete())


@pytest.fixture
def worker_config(mysql, admin_file, tmp_path):
    _, name = mysql
    db = json.loads(admin_file.read_text(encoding='utf-8'))
    db['database'] = name
    path = tmp_path / 'worker-db.json'
    path.write_text(json.dumps(db), encoding='utf-8')
    return WorkerConfig(db_config_file=path, schema_name=name, runtime_dir=tmp_path / 'worker',
                        lease_seconds=2, heartbeat_seconds=0.1, poll_seconds=0.05,
                        retry_backoff_seconds=(0.15, 0.2, 0.3))


def enqueue(engine, **values):
    data = dict(type=TEST_TYPE, dedupe_key='p5:' + uuid.uuid4().hex)
    data.update(values)
    with engine.begin() as connection:
        return connection.execute(insert(jobs).values(**data)).inserted_primary_key[0]


def row(engine, job_id):
    with engine.connect() as connection:
        return dict(connection.execute(select(jobs).where(jobs.c.id == job_id)).mappings().one())


def worker(engine, config, handler=None, scheduler=None):
    return Worker(engine, config, warmup=lambda: object(),
                  handlers={TEST_TYPE: handler or (lambda _: None)}, scheduler=scheduler)


def test_claim_due_filter_rollback_and_no_repository_commit(mysql):
    engine, _ = mysql
    ignored = enqueue(engine, type='NLP_ANALYZE')
    future = enqueue(engine, available_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1))
    ready = enqueue(engine)
    with engine.connect() as connection:
        tx = connection.begin()
        claim = repo.claim_next(connection, 'Owner-Abc', (TEST_TYPE,), 2, 3)
        assert claim.id == ready and claim.attempt == 1
        tx.rollback()
    assert row(engine, ready)['status'] == 'PENDING' and row(engine, ready)['attempt_count'] == 0
    with engine.begin() as connection:
        claim = repo.claim_next(connection, 'Owner-Abc', (TEST_TYPE,), 2, 3)
    with engine.begin() as connection:
        assert repo.claim_next(connection, 'other', (TEST_TYPE,), 2, 3) is None
        assert repo.acknowledge(connection, claim)
    assert row(engine, ready)['status'] == 'DONE'
    assert all(row(engine, identifier)['status'] == 'PENDING' for identifier in (ignored, future))


def test_skip_locked_two_connections_claim_distinct_rows(mysql):
    engine, _ = mysql
    ids = {enqueue(engine), enqueue(engine)}
    with engine.connect() as first, engine.connect() as second:
        a, b = first.begin(), second.begin()
        try:
            one = repo.claim_next(first, 'one', (TEST_TYPE,), 2, 3)
            two = repo.claim_next(second, 'two', (TEST_TYPE,), 2, 3)
            assert {one.id, two.id} == ids
            a.commit()
            b.commit()
        finally:
            if a.is_active:
                a.rollback()
            if b.is_active:
                b.rollback()


def test_ownership_attempt_case_and_expiry_fences_all_updates(mysql):
    engine, _ = mysql
    job_id = enqueue(engine)
    with engine.begin() as connection:
        claim = repo.claim_next(connection, 'Owner-Abc', (TEST_TYPE,), 2, 3)
    impostors = [replace(claim, owner='not-owner'), replace(claim, owner='OWNER-ABC'), replace(claim, attempt=0)]
    for old in impostors:
        with engine.begin() as connection:
            assert not repo.heartbeat(connection, old, 2)
            assert not repo.acknowledge(connection, old)
            assert not repo.fail(connection, old, 'HANDLER_ERROR', retryable=True, max_attempts=3, backoff=(1, 2, 3))
    with engine.begin() as connection:
        connection.execute(update(jobs).where(jobs.c.id == job_id).values(lease_until=datetime(2000, 1, 1)))
        assert not repo.acknowledge(connection, claim) and not repo.heartbeat(connection, claim, 2)
        assert repo.recover_expired(connection, (TEST_TYPE,), 3) == 1
        replacement = repo.claim_next(connection, 'Owner-Abc', (TEST_TYPE,), 2, 3)
        assert replacement.attempt == 2
        assert not repo.acknowledge(connection, claim)
        assert not repo.heartbeat(connection, claim, 2)
        assert not repo.fail(connection, claim, 'HANDLER_ERROR', retryable=True, max_attempts=3, backoff=(1, 2, 3))
        assert repo.acknowledge(connection, replacement)


def test_expired_recovery_exhaustion_and_unsupported_types(mysql):
    engine, _ = mysql
    expired = dict(status='RUNNING', lease_owner='dead-worker', lease_until=datetime(2000, 1, 1))
    retry = enqueue(engine, attempt_count=1, **expired)
    exhausted = enqueue(engine, attempt_count=3, **expired)
    unknown = enqueue(engine, type='NLP_ANALYZE', attempt_count=1, **expired)
    with engine.begin() as connection:
        assert repo.recover_expired(connection, (TEST_TYPE,), 3) == 2
    assert row(engine, retry)['status'] == 'RETRY'
    assert row(engine, retry)['last_error'] == 'LEASE_EXPIRED'
    assert row(engine, exhausted)['status'] == 'FAILED'
    assert row(engine, exhausted)['last_error'] == 'ATTEMPTS_EXHAUSTED'
    assert row(engine, unknown)['status'] == 'RUNNING'


def test_heartbeat_uses_separate_transaction_while_handler_runs(mysql, worker_config):
    engine, _ = mysql
    job_id = enqueue(engine)
    cfg = worker_config.model_copy(update={'lease_seconds': 0.5, 'heartbeat_seconds': 0.05})

    def long_job(context):
        time.sleep(0.8)
        with engine.connect() as connection:
            active = connection.execute(select(jobs.c.status, jobs.c.lease_until > func.utc_timestamp(6))
                                        .where(jobs.c.id == context.claim.id)).one()
        assert active == ('RUNNING', True) and not context.cancelled.is_set()

    runtime = worker(engine, cfg, long_job)
    try:
        runtime.start()
        assert runtime.run_once()
        assert runtime.heartbeats > 0 and runtime.acks == 1
        assert row(engine, job_id)['status'] == 'DONE'
    finally:
        runtime.close()


def test_retry_backoff_exhaustion_and_secret_safe_last_error(mysql, worker_config):
    engine, _ = mysql
    job_id = enqueue(engine)

    def failure(_):
        raise RuntimeError('db-password-and-ticket-content-must-never-be-stored')

    runtime = worker(engine, worker_config, failure)
    try:
        runtime.start()
        runtime.run_once()
        first = row(engine, job_id)
        assert first['status'] == 'RETRY' and first['attempt_count'] == 1
        with engine.connect() as connection:
            assert connection.execute(select(jobs.c.available_at > func.utc_timestamp(6)).where(jobs.c.id == job_id)).scalar_one()
        assert not runtime.run_once()
        time.sleep(0.2)
        runtime.run_once()
        assert row(engine, job_id)['attempt_count'] == 2
        time.sleep(0.25)
        runtime.run_once()
        last = row(engine, job_id)
        assert last['status'] == 'FAILED' and last['attempt_count'] == 3
        assert last['last_error'] == 'HANDLER_ERROR' and last['finished_at'] is not None
        assert not runtime.run_once()
    finally:
        runtime.close()


@pytest.mark.parametrize('code', ['MODEL_INVALID', 'DATA_INVALID'])
def test_permanent_failure_does_not_retry(mysql, worker_config, code):
    engine, _ = mysql
    job_id = enqueue(engine)

    def failure(_):
        raise JobFailure(code, retryable=False)

    runtime = worker(engine, worker_config, failure)
    try:
        runtime.start()
        runtime.run_once()
        assert row(engine, job_id)['status'] == 'FAILED' and row(engine, job_id)['last_error'] == code
        assert not runtime.run_once()
    finally:
        runtime.close()


def test_lease_loss_prevents_ack_after_handler(mysql, worker_config):
    engine, _ = mysql
    job_id = enqueue(engine)

    def stolen(context):
        with engine.begin() as connection:
            connection.execute(update(jobs).where(jobs.c.id == context.claim.id).values(lease_owner='new-worker'))

    runtime = worker(engine, worker_config, stolen)
    try:
        runtime.start()
        runtime.run_once()
        assert runtime.lost_claims == 1 and runtime.acks == 0
        assert row(engine, job_id)['status'] == 'RUNNING' and row(engine, job_id)['lease_owner'] == 'new-worker'
    finally:
        runtime.close()


def test_real_backlog_does_not_starve_timers(mysql, worker_config):
    engine, _ = mysql
    for _ in range(12):
        enqueue(engine)
    clock = [0.0]
    calls = []
    scheduler = Scheduler({'BATCH': 5, 'SLA_SCAN': 10, 'RESOURCE_RESCAN': 7},
                          {name: lambda name=name: calls.append(name) for name in ('BATCH', 'SLA_SCAN', 'RESOURCE_RESCAN')},
                          clock=lambda: clock[0])

    def handler(_):
        clock[0] += 6

    runtime = worker(engine, worker_config, handler, scheduler)
    try:
        runtime.start()
        for _ in range(6):
            assert runtime.run_once()
        assert all(name in calls for name in ('BATCH', 'SLA_SCAN', 'RESOURCE_RESCAN'))
        with engine.connect() as connection:
            assert connection.execute(select(func.count()).select_from(jobs).where(jobs.c.status == 'PENDING')).scalar_one() == 6
        assert runtime.acks == 6
    finally:
        runtime.close()


def test_singleton_fails_before_second_model_warmup(mysql, worker_config):
    engine, _ = mysql
    one = worker(engine, worker_config)
    two = Worker(engine, worker_config, warmup=lambda: pytest.fail('Second worker must not warm model'))
    try:
        one.start()
        with pytest.raises(RuntimeError, match='WORKER_ALREADY_RUNNING'):
            two.start()
        assert one.ready and two.warmup_count == 0
        assert not one.run_once()
    finally:
        two.close()
        one.close()
    three = worker(engine, worker_config)
    try:
        three.start()
        assert three.ready
    finally:
        three.close()


def test_lost_singleton_prevents_new_claim(mysql, worker_config):
    engine, _ = mysql
    job_id = enqueue(engine)
    runtime = worker(engine, worker_config)
    try:
        runtime.start()
        runtime._singleton.exec_driver_sql('SELECT RELEASE_ALL_LOCKS()')
        runtime._singleton.commit()
        with pytest.raises(RuntimeError, match='WORKER_SINGLETON_LOST'):
            runtime.run_once()
        assert row(engine, job_id)['status'] == 'PENDING' and runtime.claims == 0
    finally:
        runtime.close()


def test_no_production_handler_leaves_business_jobs_pending(mysql, worker_config):
    engine, _ = mysql
    ids = [enqueue(engine, type=kind) for kind in ('NLP_ANALYZE', 'DISPATCH_WAKEUP', 'SLA_SCAN')]
    runtime = Worker(engine, worker_config, warmup=lambda: object())
    try:
        runtime.start()
        runtime.run_once()
        assert runtime.claims == runtime.acks == 0
        assert all(row(engine, identifier)['status'] == 'PENDING' and row(engine, identifier)['attempt_count'] == 0 for identifier in ids)
    finally:
        runtime.close()


def test_real_process_crash_and_restart_recovers_persisted_lease(mysql, worker_config, tmp_path):
    engine, _ = mysql
    job_id = enqueue(engine)
    cfg = worker_config.model_copy(update={'lease_seconds': 0.5, 'heartbeat_seconds': 0.05})
    config_file = tmp_path / 'crash-runtime.json'
    config_file.write_text(cfg.model_dump_json(), encoding='utf-8')
    marker = tmp_path / 'crash-marker.json'
    env = dict(os.environ, PYTHONPATH=str(APP_ROOT / 'backend'))
    process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--crash-child', str(config_file), str(marker)],
                               env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        _, stderr = process.communicate(timeout=20)
        assert process.returncode == 17, 'Test child failed before the intentional crash; raw stderr retained locally'
        details = json.loads(marker.read_text(encoding='utf-8'))
        assert process.pid in (details['pid'], details['parent_pid'])
        journal('owned_test_process_crashed', launcher_pid=process.pid, **details)
        assert row(engine, job_id)['status'] == 'RUNNING'
        time.sleep(0.6)
        runtime = worker(engine, cfg)
        try:
            runtime.start()
            assert runtime.run_once()
            assert row(engine, job_id)['status'] == 'DONE' and row(engine, job_id)['attempt_count'] == 2
            assert runtime.owner != details['owner']
        finally:
            runtime.close()
    finally:
        if process.poll() is None:
            process.kill()  # Exact process handle created by this test, never a PID lookup.
            process.wait(timeout=5)
        if 'stderr' in locals() and stderr:
            (tmp_path / 'crash-child.stderr.log').write_bytes(stderr)


def test_cli_rejects_main_database_without_readiness(worker_config, tmp_path):
    db = json.loads(worker_config.db_config_file.read_text(encoding='utf-8'))
    secret = db['password']
    db['database'] = 'helpdesk_dev'
    db_path = tmp_path / 'forbidden-db.json'
    db_path.write_text(json.dumps(db), encoding='utf-8')
    config = worker_config.model_copy(update={'db_config_file': db_path, 'runtime_dir': tmp_path / 'forbidden-worker'})
    config_path = tmp_path / 'forbidden-runtime.json'
    config_path.write_text(config.model_dump_json(), encoding='utf-8')
    response = subprocess.run([sys.executable, '-m', 'app.worker.main', '--config', str(config_path)],
                              env=dict(os.environ, PYTHONPATH=str(APP_ROOT / 'backend')),
                              capture_output=True, text=True, timeout=15)
    assert response.returncode == 2
    assert json.loads(response.stdout)['code'] == 'WORKER_CONFIG_INVALID'
    assert 'WORKER_READY' not in response.stdout and secret not in response.stdout + response.stderr
    assert not (config.runtime_dir / 'worker.pid').exists()
    journal('cli_main_database_rejected', result='PASS')


@pytest.mark.parametrize('fault', ['after_create', 'after_migration'])
def test_fixture_failure_cleanup_is_real_mysql(admin_file, fault):
    with pytest.raises(RuntimeError, match='intentional fixture setup failure'):
        with schema_context(admin_file, fault=fault):
            pytest.fail('Injected setup failure must occur before yield')


def crash_child(config_file, marker):
    config = read_config(Path(config_file))
    engine = make_engine(config)

    def crash(context):
        Path(marker).write_text(json.dumps({'pid': os.getpid(), 'parent_pid': os.getppid(),
                                           'owner': context.claim.owner, 'job_id': context.claim.id,
                                           'attempt': context.claim.attempt}), encoding='utf-8')
        os._exit(17)  # Deliberate death after committed claim, before handler return/ACK.

    runtime = worker(engine, config, crash)
    runtime.start()
    runtime.run_once()
    raise SystemExit(99)


if __name__ == '__main__' and len(sys.argv) == 4 and sys.argv[1] == '--crash-child':
    crash_child(sys.argv[2], sys.argv[3])
