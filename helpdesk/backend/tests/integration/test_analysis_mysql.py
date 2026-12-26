"""P5-02 acceptance: true pinned offline inference and disposable real MySQL."""
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Event
import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, insert, select, update

from app.models import analyses, assignments, events, jobs, notifications, now, policies, reviews, state, tickets
from app.modules.analysis.contracts import AnalysisFailure
from app.modules.analysis.pipeline import AnalysisPipeline
from app.modules.analysis.service import AnalysisService
from app.modules.identity.authorization import Principal
from app.nlp.service import NLPService
from app.platform.config import APP_ROOT
from app.platform.database import Database
from app.schemas.contracts import CreateTicket
from app.services.seed import seed
from app.services.tickets import create_ticket
from app.worker import job_repository as repo
from app.worker.config import WorkerConfig
from app.worker.handlers.analyze_ticket import AnalyzeTicket, job_input
from app.worker.runner import JobContext, Worker


def journal(phase, **fields):
    target = Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])
    with (target / 'analysis-events.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(phase=phase, **fields), default=str) + '\n')


@pytest.fixture(scope='module')
def mysql():
    admin_path = os.environ.get('HELPDESK_P5_TEST_ADMIN_FILE')
    if not admin_path:
        pytest.skip('Explicit P5 test admin required')
    admin = Database(Path(admin_path))
    name = 'helpdesk_p5_test_' + uuid.uuid4().hex[:12]
    engine = None
    created = False
    try:
        assert admin.engine.url.host == '127.0.0.1' and admin.engine.url.port == 3307
        with admin.engine.connect() as c:
            version, port, data = c.exec_driver_sql('SELECT @@version, @@port, @@datadir').one()
            assert version == '8.4.13' and port == 3307
            assert Path(data).resolve() == (APP_ROOT / '.local/mysql-data').resolve()
            assert name not in c.exec_driver_sql('SHOW DATABASES').scalars()
            journal('create_intent', schema=name)
            c.exec_driver_sql('CREATE DATABASE `' + name + '` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            created = True
        engine = create_engine(admin.engine.url.set(database=name), pool_size=6, max_overflow=0,
            hide_parameters=True, connect_args={'init_command': "SET time_zone = '+00:00'"})
        with engine.connect() as c:
            cfg = Config(str(APP_ROOT / 'alembic.ini'))
            cfg.attributes['connection'] = c
            command.upgrade(cfg, 'head')
            c.commit()
        with engine.begin() as c:
            seed(c, 'P5-test-only-password')
        yield engine, name
    finally:
        if engine is not None:
            engine.dispose()
        if created:
            with admin.engine.connect() as c:
                c.exec_driver_sql('DROP DATABASE `' + name + '`')
                assert name not in c.exec_driver_sql('SHOW DATABASES').scalars()
            journal('dropped', schema=name)
        admin.close()


@pytest.fixture(scope='module')
def pipeline():
    from app.worker.main import warmup_model
    encoder = warmup_model(4)
    service = NLPService(encoder=encoder, cache_dir=APP_ROOT / '.local/p5-02-20261107-01/test-references')
    journal('model_warmed', revision=encoder.lock['revision'], files=len(encoder.lock['files']),
            thresholds=service.thresholds.model_dump(), dimension=encoder.dimension)
    return AnalysisPipeline(service)


@pytest.fixture(autouse=True)
def clear_jobs(mysql):
    engine, _ = mysql
    with engine.begin() as c:
        c.execute(jobs.delete())
    yield


def intake(engine, *, critical=False, text=None):
    # A development reference is an intentional high-confidence functional case,
    # not a generalization metric or a threshold search.
    reference = json.loads((APP_ROOT / 'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
    payload = CreateTicket(title=reference['title'] if text is None else text,
        description=reference['description'] if text is None else text,
        impact='HIGH' if critical else 'LOW', urgency='HIGH' if critical else 'LOW')
    principal = Principal(100, 'requester@helpdesk.demo', frozenset({'REQUESTER'}), frozenset({'ticket.read_own'}))
    with engine.begin() as c:
        c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
        _, body = create_ticket(c, principal, payload, uuid.uuid4().hex, critical)
    return body['id'], body['job_id']


def claim(engine, *, lease=120):
    with engine.begin() as c:
        return repo.claim_next(c, uuid.uuid4().hex, ('NLP_ANALYZE',), lease, 3)


def run_claim(engine, pipeline, item):
    handler = AnalyzeTicket(AnalysisService(engine, pipeline))
    return handler(JobContext(item, Event(), pipeline.service.encoder))


def counts(engine, ticket_id):
    with engine.connect() as c:
        return {table.name: c.execute(select(func.count()).select_from(table).where(
            table.c.ticket_id == ticket_id)).scalar_one() for table in (analyses, events, reviews, notifications)}


def ticket(engine, ticket_id):
    with engine.connect() as c:
        return dict(c.execute(select(tickets).where(tickets.c.id == ticket_id)).mappings().one())


def test_real_ready_analysis_and_replay_are_atomic(mysql, pipeline):
    engine, _ = mysql
    tid, jid = intake(engine)
    before = ticket(engine, tid)
    item = claim(engine)
    outcome = run_claim(engine, pipeline, item)
    after = ticket(engine, tid)
    assert outcome.state == 'COMMITTED' and outcome.applied
    assert after['dispatch_status'] == 'READY'
    assert after['effective_data_hash'] and after['estimated_minutes'] > 0
    assert after['due_at'] <= before['due_at']
    once = counts(engine, tid)
    assert run_claim(engine, pipeline, item).state == 'REPLAY'
    assert counts(engine, tid) == once
    with engine.begin() as c:
        assert repo.acknowledge(c, item)
        raw = c.execute(select(analyses).where(analyses.c.ticket_id == tid)).mappings().one()
        audit = c.execute(select(events).where(events.c.ticket_id == tid, events.c.type == 'ANALYZED')).mappings().one()
    assert raw['raw_result_json']['analysis']['classification_score'] > .99
    assert audit['source'] == 'WORKER' and audit['actor_id'] is None
    journal('true_ready', ticket_id=tid, job_id=jid, analysis_id=outcome.analysis_id, counts=once)


@pytest.mark.parametrize('case', ['low_information', 'critical', 'open_blocker'])
def test_real_review_routes(mysql, pipeline, case):
    engine, _ = mysql
    tid, _ = intake(engine, critical=case == 'critical',
                    text='Xin giúp tôi với sự cố chưa biết nguyên nhân' if case == 'low_information' else None)
    if case == 'open_blocker':
        with engine.begin() as c:
            c.execute(insert(reviews).values(ticket_id=tid, input_revision=1,
                reason_code='SLA_RISK', blocker=True, dedupe_key=f'test:block:{tid}'))
    item = claim(engine)
    run_claim(engine, pipeline, item)
    current = ticket(engine, tid)
    assert current['dispatch_status'] == 'REVIEW_REQUIRED'
    if case == 'critical':
        assert current['priority'] == 'P1_CRITICAL'
        with engine.connect() as c:
            assert c.execute(select(func.count()).select_from(reviews).where(
                reviews.c.ticket_id == tid, reviews.c.reason_code == 'CRITICAL')).scalar_one() == 1
    journal('true_review', case=case, ticket_id=tid, counts=counts(engine, tid))


@pytest.mark.parametrize('mutation', ['revision', 'correction', 'validation', 'effective_hash',
                                     'policy', 'lease', 'attempt', 'owner'])
def test_commit_revalidates_live_state(mysql, pipeline, mutation):
    engine, _ = mysql
    tid, _ = intake(engine)
    item = claim(engine)
    original = ticket(engine, tid)

    class DuringInference:
        def run(self, snapshot):
            result = pipeline.run(snapshot)  # Genuine inference; only concurrent mutation is synthetic.
            with engine.begin() as c:
                c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
                c.execute(select(tickets).where(tickets.c.id == tid).with_for_update()).one()
                if mutation == 'revision':
                    c.execute(update(tickets).where(tickets.c.id == tid).values(input_revision=2, row_version=2))
                elif mutation == 'correction':
                    c.execute(update(tickets).where(tickets.c.id == tid).values(
                        information_source='MANUAL_VALIDATED', effective_data_hash='a' * 64, row_version=2))
                elif mutation == 'validation':
                    c.execute(update(tickets).where(tickets.c.id == tid).values(validated_by=901))
                elif mutation == 'effective_hash':
                    c.execute(update(tickets).where(tickets.c.id == tid).values(effective_data_hash='b' * 64))
                elif mutation == 'policy':
                    c.execute(update(tickets).where(tickets.c.id == tid).values(policy_version_id=None))
                elif mutation == 'owner':
                    c.execute(insert(assignments).values(ticket_id=tid, technician_id=1,
                        source='MANUAL', assigned_by=901, reason='concurrent test',
                        policy_version_id=original['policy_version_id'], input_revision=1, resource_version=1))
                    c.execute(update(tickets).where(tickets.c.id == tid).values(ticket_status='ASSIGNED',
                        remaining_minutes=17, row_version=2))
                else:
                    c.execute(update(jobs).where(jobs.c.id == item.id).values(**(
                        {'lease_until': now() - timedelta(seconds=1)} if mutation == 'lease'
                        else {'attempt_count': item.attempt + 1})))
            return result

    handler = AnalyzeTicket(AnalysisService(engine, DuringInference()))
    if mutation == 'revision':
        assert handler(JobContext(item, Event(), None)).state == 'SUPERSEDED'
    else:
        from app.worker.runner import JobFailure
        with pytest.raises(JobFailure, match='LEASE_EXPIRED|SNAPSHOT_STALE'):
            handler(JobContext(item, Event(), None))
    assert counts(engine, tid)['nlp_analyses'] == 0
    assert ticket(engine, tid)['due_at'] == original['due_at']
    if mutation == 'owner':
        assert ticket(engine, tid)['remaining_minutes'] == 17
        owned_state = ticket(engine, tid)
        retry = run_claim(engine, pipeline, item)
        assert retry.state == 'COMMITTED' and not retry.applied
        assert ticket(engine, tid) == owned_state
    journal('commit_guard', mutation=mutation, ticket_id=tid)


def test_correction_present_before_snapshot_is_preserved(mysql, pipeline):
    engine, _ = mysql
    tid, _ = intake(engine)
    with engine.begin() as c:
        c.execute(update(tickets).where(tickets.c.id == tid).values(
            information_source='MANUAL_VALIDATED', effective_data_hash='a' * 64,
            validated_revision=1, validated_by=901, validated_at=now(),
            estimated_minutes=73, remaining_minutes=61, row_version=2))
    before = ticket(engine, tid)
    outcome = run_claim(engine, pipeline, claim(engine))
    assert outcome.state == 'COMMITTED' and not outcome.applied
    assert ticket(engine, tid) == before
    assert counts(engine, tid)['nlp_analyses'] == 1


def test_policy_content_is_rechecked_at_commit(mysql, pipeline):
    from app.shared.hashing import canonical_hash
    from app.worker.runner import JobFailure
    engine, _ = mysql
    tid, _ = intake(engine)
    item = claim(engine)
    with engine.connect() as c:
        original = dict(c.execute(select(policies).where(policies.c.status == 'ACTIVE')).mappings().one())

    class PolicyChanged:
        def run(self, snapshot):
            result = pipeline.run(snapshot)
            changed = json.loads(json.dumps(original['config_json']))
            task = next(iter(changed['tasks'].values()))
            task['estimated_minutes'] += 1
            with engine.begin() as c:
                c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
                c.execute(update(policies).where(policies.c.id == original['id']).values(
                    config_json=changed, config_hash=canonical_hash(changed)))
            return result

    try:
        with pytest.raises(JobFailure, match='SNAPSHOT_STALE'):
            AnalyzeTicket(AnalysisService(engine, PolicyChanged()))(JobContext(item, Event(), None))
        assert counts(engine, tid)['nlp_analyses'] == 0
    finally:
        with engine.begin() as c:
            c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
            c.execute(update(policies).where(policies.c.id == original['id']).values(
                config_json=original['config_json'], config_hash=original['config_hash']))


def test_analysis_event_review_notification_rollback_together(mysql, pipeline, monkeypatch):
    from app.modules.analysis import service
    engine, _ = mysql
    tid, _ = intake(engine, text='Xin giúp tôi với sự cố chưa biết')
    item = claim(engine)
    before = counts(engine, tid)
    original = service.reviews.ensure

    def fail_after_analysis(*args, **kwargs):
        raise RuntimeError('injected storage error')

    with monkeypatch.context() as patch:
        patch.setattr(service.reviews, 'ensure', fail_after_analysis)
        with pytest.raises(RuntimeError, match='injected storage'):
            run_claim(engine, pipeline, item)
    assert counts(engine, tid) == before
    assert ticket(engine, tid)['current_analysis_id'] is None
    assert run_claim(engine, pipeline, item).state == 'COMMITTED'
    assert counts(engine, tid)['nlp_analyses'] == 1


def test_transient_inference_failure_then_true_success(mysql, pipeline, tmp_path):
    engine, name = mysql
    tid, _ = intake(engine)

    class Transient:
        calls = 0

        def run(self, snapshot):
            self.calls += 1
            if self.calls == 1:
                raise AnalysisFailure('HANDLER_ERROR', retryable=True)
            return pipeline.run(snapshot)

    adapter = Transient()
    handler = AnalyzeTicket(AnalysisService(engine, adapter))
    worker = Worker(engine, config_for(engine, name, tmp_path), warmup=lambda: pipeline.service.encoder,
                    handlers={'NLP_ANALYZE': handler})
    try:
        worker.start()
        worker.run_once()
        import time
        time.sleep(.04)
        worker.run_once()
        assert worker.failures == 1 and worker.acks == 1
    finally:
        worker.close()
    assert ticket(engine, tid)['dispatch_status'] == 'READY'
    assert counts(engine, tid)['nlp_analyses'] == 1


def config_for(engine, name, tmp_path):
    config = json.loads(Path(os.environ['HELPDESK_P5_TEST_ADMIN_FILE']).read_text(encoding='utf-8'))
    config['database'] = name
    path = tmp_path / 'analysis-db.json'
    path.write_text(json.dumps(config), encoding='utf-8')
    return WorkerConfig(db_config_file=path, schema_name=name, runtime_dir=tmp_path / 'runtime',
        lease_seconds=3, heartbeat_seconds=.2, retry_backoff_seconds=(.01, .02, .03))


def test_inference_error_retries_then_recovers_review_on_restart(mysql, pipeline, tmp_path):
    engine, name = mysql
    tid, _ = intake(engine)

    class FailingPipeline:
        def run(self, snapshot):
            raise AnalysisFailure('HANDLER_ERROR', retryable=True)

    handler = AnalyzeTicket(AnalysisService(engine, FailingPipeline()))
    config = config_for(engine, name, tmp_path)
    worker = Worker(engine, config, warmup=lambda: pipeline.service.encoder, handlers={'NLP_ANALYZE': handler})
    try:
        worker.start()
        import time
        for _ in range(3):
            assert worker.run_once()
            time.sleep(.04)
    finally:
        worker.close()
    with engine.connect() as c:
        job = c.execute(select(jobs)).mappings().one()
    assert job['status'] == 'FAILED' and job['attempt_count'] == 3 and job['last_error'] == 'HANDLER_ERROR'
    assert ticket(engine, tid)['dispatch_status'] == 'REVIEW_REQUIRED'
    once = counts(engine, tid)
    assert once['nlp_analyses'] == 0
    worker = Worker(engine, config, warmup=lambda: pipeline.service.encoder, handlers={'NLP_ANALYZE': handler})
    try:
        worker.start()
        worker.run_once()
    finally:
        worker.close()
    assert counts(engine, tid) == once
    journal('error_retry_review', ticket_id=tid, counts=once, error='HANDLER_ERROR')


@pytest.mark.parametrize('review_case,last_attempt', [(False, False), (True, False), (True, True)])
def test_crash_after_commit_before_ack_is_replayed_without_duplicates(mysql, pipeline, tmp_path,
                                                                      review_case, last_attempt):
    engine, name = mysql
    tid, _ = intake(engine, text='Xin giúp tôi với sự cố chưa biết' if review_case else None)
    if last_attempt:
        with engine.begin() as c:
            c.execute(update(jobs).values(attempt_count=2))
    config = config_for(engine, name, tmp_path)
    config_path = tmp_path / 'crash-worker.json'
    config_path.write_text(config.model_dump_json(), encoding='utf-8')
    code = """
import os,sys
from pathlib import Path
from app.worker.config import read_config,make_engine
from app.worker.main import warmup_model
from app.worker.runner import Worker
from app.worker.handlers.analyze_ticket import AnalyzeTicket
from app.modules.analysis.pipeline import AnalysisPipeline
from app.modules.analysis.service import AnalysisService
from app.nlp.service import NLPService
cfg=read_config(Path(sys.argv[1]))
engine=make_engine(cfg)
worker=None
def warmup():
    encoder=warmup_model(4)
    service=NLPService(encoder=encoder,cache_dir=cfg.runtime_dir/'references')
    handler=AnalyzeTicket(AnalysisService(engine,AnalysisPipeline(service)))
    def crash(context):
        handler(context)
        os._exit(17)
    worker.handlers['NLP_ANALYZE']=crash
    return encoder
worker=Worker(engine,cfg,warmup=warmup)
worker.start()
worker.run_once()
raise SystemExit(99)
"""
    result = subprocess.run([sys.executable, '-B', '-c', code, str(config_path)],
        cwd=APP_ROOT, env={**os.environ, 'PYTHONPATH': os.pathsep.join(
            (str(APP_ROOT / 'backend'), os.environ.get('PYTHONPATH', '')))},
        capture_output=True, timeout=300)
    (tmp_path / 'crash.stdout.log').write_bytes(result.stdout)
    (tmp_path / 'crash.stderr.log').write_bytes(result.stderr)
    assert result.returncode == 17
    assert ticket(engine, tid)['dispatch_status'] == ('REVIEW_REQUIRED' if review_case else 'READY')
    once = counts(engine, tid)
    assert once['nlp_analyses'] == 1
    if review_case:
        assert once['review_cases'] > 0 and once['notifications'] > 1
    with engine.begin() as c:
        running = c.execute(select(jobs)).mappings().one()
        assert running['status'] == 'RUNNING'
        c.execute(update(jobs).where(jobs.c.id == running['id']).values(
            lease_until=now() - timedelta(seconds=1)))
    handler = AnalyzeTicket(AnalysisService(engine, pipeline))
    worker = Worker(engine, config, warmup=lambda: pipeline.service.encoder, handlers={'NLP_ANALYZE': handler})
    try:
        worker.start()
        assert worker.run_once() is (not last_attempt)
        assert worker.acks == (0 if last_attempt else 1)
    finally:
        worker.close()
    assert counts(engine, tid) == once
    with engine.connect() as c:
        done = c.execute(select(jobs)).mappings().one()
    assert done['status'] == 'DONE' and done['attempt_count'] == (3 if last_attempt else 2)
    journal('actual_crash_after_commit', ticket_id=tid, child_exit=result.returncode, counts=once,
            review_case=review_case, last_attempt=last_attempt)


def test_lease_exhaustion_has_durable_terminal_review(mysql, pipeline, tmp_path):
    engine, name = mysql
    tid, _ = intake(engine)
    with engine.begin() as c:
        c.execute(update(jobs).values(status='RUNNING', attempt_count=3, lease_owner='dead-worker',
            lease_until=now() - timedelta(seconds=1)))
    handler = AnalyzeTicket(AnalysisService(engine, pipeline))
    worker = Worker(engine, config_for(engine, name, tmp_path), warmup=lambda: pipeline.service.encoder,
                    handlers={'NLP_ANALYZE': handler})
    try:
        worker.start()
        worker.run_once()
        worker.run_once()
    finally:
        worker.close()
    assert ticket(engine, tid)['dispatch_status'] == 'REVIEW_REQUIRED'
    assert counts(engine, tid)['nlp_analyses'] == 0
    with engine.connect() as c:
        assert c.execute(select(func.count()).select_from(reviews).where(
            reviews.c.ticket_id == tid, reviews.c.reason_code == 'NLP_ERROR')).scalar_one() == 1
