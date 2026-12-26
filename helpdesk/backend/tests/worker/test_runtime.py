"""Runtime boundaries and timing; MySQL semantics are tested in test_jobs_mysql."""
import ast
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.platform.config import APP_ROOT
from app.worker.config import WorkerConfig, WorkerConfigurationError, make_engine, read_config
from app.worker.runner import Worker
from app.worker.scheduler import Scheduler


def config(tmp_path, **overrides):
    values = dict(db_config_file=tmp_path / 'worker-db.json', schema_name='helpdesk_p5_test_0123456789ab',
                  runtime_dir=tmp_path / 'worker')
    values.update(overrides)
    return WorkerConfig(**values)


@pytest.mark.parametrize('change', [
    {'schema_name': 'helpdesk_dev'}, {'schema_name': 'helpdesk_p5_test_123'},
    {'db_config_file': 'C:/outside.json'}, {'runtime_dir': '../outside'},
    {'heartbeat_seconds': 60}, {'poll_seconds': 0}, {'lease_seconds': float('inf')},
    {'batch_seconds': float('nan')}, {'retry_backoff_seconds': ()},
    {'retry_backoff_seconds': (-1, 2, 3)}, {'max_attempts': 0}, {'unknown_option': 'x'},
])
def test_invalid_explicit_config(tmp_path, change):
    with pytest.raises((ValidationError, WorkerConfigurationError)):
        config(tmp_path, **change)


def test_config_required_and_paths_are_app_relative(tmp_path, monkeypatch):
    with pytest.raises(ValidationError):
        WorkerConfig(runtime_dir=tmp_path)
    monkeypatch.chdir(tmp_path)
    value = config(tmp_path, db_config_file='.local/example-worker-db.json')
    assert value.db_config_file == APP_ROOT / '.local/example-worker-db.json'
    assert value.lease_seconds == 120 and value.max_attempts == 3
    assert value.retry_backoff_seconds == (5, 15, 45)
    assert (value.batch_seconds, value.sla_scan_seconds, value.resource_rescan_seconds) == (5, 60, 30)
    assert value.sla_enabled is False and value.sla_warning_minutes==60


@pytest.mark.parametrize('minutes',[0,-1,True,1.5,'60'])
def test_sla_warning_configuration_is_strict_positive_minutes(tmp_path,minutes):
    with pytest.raises(ValidationError):config(tmp_path,sla_enabled=True,sla_warning_minutes=minutes)


def test_bad_configuration_never_renders_secret(tmp_path):
    path = tmp_path / 'broken.json'
    path.write_text('{"password":"private-sentinel-for-error-check"}', encoding='utf-8')
    with pytest.raises(WorkerConfigurationError) as error:
        read_config(path)
    assert str(error.value) == 'WORKER_CONFIG_INVALID'
    assert 'private-sentinel' not in str(error.value)


@pytest.mark.parametrize('field,value', [('database', 'helpdesk_dev'), ('port', 3306), ('host', 'example.com')])
def test_database_config_mismatch_rejected_before_connect(tmp_path, field, value):
    cfg = config(tmp_path)
    db = dict(host='127.0.0.1', port=3307, user='test-only', password='private-sentinel', database=cfg.schema_name)
    db[field] = value
    cfg.db_config_file.write_text(json.dumps(db), encoding='utf-8')
    with pytest.raises(WorkerConfigurationError) as error:
        make_engine(cfg)
    assert str(error.value) == 'WORKER_DATABASE_INVALID' and 'private-sentinel' not in str(error.value)


class FakeClock:
    value = 0.0

    def __call__(self):
        return self.value


def test_due_timers_fire_without_waiting_for_queue_empty():
    clock = FakeClock()
    called = []
    scheduler = Scheduler({'BATCH': 5, 'SLA': 60, 'RESCAN': 30},
                          {name: lambda name=name: called.append(name) for name in ('BATCH', 'SLA', 'RESCAN')}, clock=clock)
    for _ in range(22):  # Continuous jobs, each advancing synthetic time by 3 seconds.
        scheduler.tick()
        clock.value += 3
        scheduler.tick()
    assert called.count('BATCH') >= 11 and called.count('SLA') >= 2 and called.count('RESCAN') >= 3
    assert all(row['handler_implemented'] for row in scheduler.report().values())
    assert scheduler.next_delay() <= 5


def test_timer_failure_isolated_and_no_catchup_storm():
    clock = FakeClock()
    called = []

    def failure():
        raise RuntimeError('credential-sentinel-never-reported')

    scheduler = Scheduler({'BAD': 5, 'GOOD': 5}, {'BAD': failure, 'GOOD': lambda: called.append(1)}, clock=clock)
    scheduler.tick()
    clock.value = 1000
    scheduler.tick()
    scheduler.tick()
    assert len(called) == 2 and scheduler.report()['BAD']['errors'] == 2
    assert 'credential-sentinel' not in json.dumps(scheduler.report())


@pytest.mark.parametrize('value', [0, -1, float('inf'), float('nan')])
def test_scheduler_rejects_invalid_interval(value):
    with pytest.raises(ValueError):
        Scheduler({'timer': value})


class FakeConnection:
    def __init__(self, events):
        self.events = events

    def execute(self, *args):
        self.events.append('singleton')
        return self

    def scalar_one(self):
        return 1

    def commit(self):
        self.events.append('commit')

    def exec_driver_sql(self, *args):
        self.events.append('release')
        return self

    def close(self):
        self.events.append('close')


class FakeEngine:
    def __init__(self, events):
        self.events = events

    def connect(self):
        return FakeConnection(self.events)

    def begin(self):
        pytest.fail('No claim transaction before warm-up or without registered handlers')


def test_start_warms_once_before_ready_and_no_handler_does_not_claim(tmp_path, monkeypatch):
    from app.worker import runner
    events = []
    monkeypatch.setattr(runner, 'verify_database', lambda *_: events.append('verify'))
    worker = Worker(FakeEngine(events), config(tmp_path), warmup=lambda: events.append('warmup'))
    assert not worker.ready
    with pytest.raises(RuntimeError, match='WORKER_NOT_READY'):
        worker.run_once()
    worker.start()
    worker.start()
    assert events[:3] == ['verify', 'singleton', 'commit']
    assert events.count('warmup') == 1 and events.count('verify') == 2
    assert events.index('warmup') < max(i for i, value in enumerate(events) if value == 'verify')
    assert worker.ready and worker.warmup_count == 1
    assert worker.run_once() is False
    assert worker.report()['acks'] == 0 and not worker.report()['pipeline_ready']
    assert all(not value['handler_implemented'] for value in worker.report()['timers'].values())
    worker.close()
    assert not worker.ready


def test_failed_warmup_prevents_readiness_and_claim(tmp_path, monkeypatch):
    from app.worker import runner
    events = []
    monkeypatch.setattr(runner, 'verify_database', lambda *_: None)

    def bad_model():
        raise RuntimeError('MODEL_INVALID')

    worker = Worker(FakeEngine(events), config(tmp_path), warmup=bad_model)
    with pytest.raises(RuntimeError, match='MODEL_INVALID'):
        worker.start()
    assert not worker.ready and worker.warmup_count == 0 and 'close' in events
    with pytest.raises(RuntimeError, match='WORKER_NOT_READY'):
        worker.run_once()


def test_model_warmup_enforces_offline_and_one_synthetic_encode(monkeypatch):
    from app.worker.main import warmup_model
    from app.nlp import encoder
    calls = []

    class Encoder:
        def __init__(self, **kwargs):
            calls.append(('load', kwargs))

        def encode(self, texts):
            calls.append(('encode', texts))

    monkeypatch.setattr(encoder, 'LocalMiniLMEncoder', Encoder)
    warmup_model(4)
    import os
    assert all(os.environ[key] == '1' for key in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_DATASETS_OFFLINE'))
    assert [call[0] for call in calls] == ['load', 'encode']
    assert len(calls[1][1]) == 1


def test_repository_dependency_and_transaction_boundary():
    path = APP_ROOT / 'backend/app/worker/job_repository.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    forbidden = {'connect', 'begin', 'commit', 'rollback', 'create_engine'}
    assert not [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                and ((isinstance(node.func, ast.Attribute) and node.func.attr in forbidden)
                     or (isinstance(node.func, ast.Name) and node.func.id in forbidden))]
    imports = [node.module or '' for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert not any(value.startswith(('fastapi', 'app.api', 'app.services')) for value in imports)
