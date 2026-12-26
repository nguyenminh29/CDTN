"""P5-05 actual MySQL queue/review/worker/notification acceptance."""
from dataclasses import replace
from datetime import timedelta
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Barrier, Event, Thread
from time import sleep
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, insert, select, update

from app.main import create_app
from app.models import (assignments, events, jobs, notifications, now, reviews, runs, state,
                        technician_skills, technicians, tickets)
from app.modules.dispatch import queue
from app.modules.dispatch.service import DispatchService
from app.modules.notifications import repository as notification_repository
from app.modules.notifications import service as notification_service
from app.modules.reviews import service as review_service
from app.platform.config import APP_ROOT, Settings
from app.worker import job_repository
from app.worker.config import WorkerConfig
from app.worker.handlers.dispatch_batch import DispatchBatch
from app.worker.runner import Worker
from app.worker.scheduler import Scheduler
from test_dispatch_mysql import AT, manual_ticket, mysql, record
from test_dispatch_commit_mysql import baseline_inputs, isolate, business, only_one_tech


def journal(phase, **fields):
    with (Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])/'queue-events.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(phase=phase, **fields), default=str)+'\n')


@pytest.fixture(autouse=True)
def clear_notifications(mysql, isolate):
    with mysql[0].begin() as c:
        c.execute(delete(notifications))


@pytest.fixture
def client(mysql):
    app = create_app(Settings(_env_file=None, jwt_secret='p5-05-test-secret-with-at-least-32-characters'))
    app.state.database.engine = mysql[0]
    with TestClient(app) as value:
        yield value


def headers(client, email='requester@helpdesk.demo'):
    response = client.post('/api/v1/auth/token', json={'email':email,'password':'P5-dispatch-test-only-password'})
    assert response.status_code == 200
    return {'Authorization':'Bearer '+response.json()['access_token']}


def svc(engine, **kwargs):
    return DispatchService(engine, clock=lambda:AT, queue_enabled=True, **kwargs)


def dispatch(engine, **kwargs):
    return svc(engine, **kwargs).dispatch(key=uuid.uuid4().hex)


def ticket_reviews(engine, tid):
    with engine.connect() as c:
        return list(c.execute(select(reviews).where(reviews.c.ticket_id == tid).order_by(reviews.c.id)).mappings())


def test_p704_sla_signal_does_not_auto_reassign_pending_reopen(mysql):
    from datetime import timezone
    from app.modules.tickets.sla import SlaService
    from test_ticket_lifecycle_mysql import owned, row, assignment
    from test_reopen_mysql import reopen
    engine,_=mysql
    tid,aid=owned(engine,status='RESOLVED')
    at=now()
    with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id==tid).values(due_at=at))
    reopen(engine,tid)
    prior,owner=row(engine,tid),assignment(engine,aid)
    SlaService(engine,clock=lambda:at).scan(key=uuid.uuid4().hex)
    DispatchService(engine,clock=lambda:at.replace(tzinfo=timezone.utc),queue_enabled=True).rescan(key=uuid.uuid4().hex)
    assert row(engine,tid)==prior and assignment(engine,aid)==owner
    with engine.connect() as c:
        pending=c.execute(select(reviews).where(reviews.c.ticket_id==tid,reviews.c.reason_code=='REOPEN_REQUEST')).mappings().one()
    assert pending['status']=='OPEN' and pending['requested_at'] is not None


def counts(engine, tid):
    with engine.connect() as c:
        return {t.name:c.execute(select(func.count()).select_from(t).where(t.c.ticket_id == tid)).scalar_one()
                for t in (assignments,events,notifications,reviews)}


@pytest.mark.parametrize('shortage', ['skill','availability','capacity','slots'])
def test_resource_shortage_queued_repeated_scans_then_assigned(mysql, shortage):
    engine, _ = mysql
    only_one_tech(engine)
    tid = manual_ticket(engine)
    with engine.begin() as c:
        if shortage == 'skill':
            c.execute(update(technician_skills).values(level=1))
        else:
            fields = {'availability':{'available':False},'capacity':{'capacity_minutes':0},'slots':{'max_active':0}}
            c.execute(update(technicians).where(technicians.c.id == 1).values(**fields[shortage]))
    first = dispatch(engine)
    assert first.status == 'COMMITTED' and not first.assignment_ids
    saved = record(engine, first.run_id)
    with engine.connect() as c:
        queued = c.execute(select(tickets).where(tickets.c.id == tid)).mappings().one()
    assert queued['ticket_status'] == 'OPEN' and queued['dispatch_status'] == 'QUEUED'
    assert queued['row_version'] == 4
    opened = ticket_reviews(engine, tid)
    assert opened and all(not r['blocker'] and r['status'] == 'OPEN' for r in opened)
    stable = counts(engine, tid)
    for _ in range(4):
        svc(engine).rescan(key=uuid.uuid4().hex)
    assert counts(engine, tid) == stable
    with engine.begin() as c:
        c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
        if shortage == 'skill':
            c.execute(update(technician_skills).where(technician_skills.c.technician_id == 1).values(level=5))
        c.execute(update(technicians).where(technicians.c.id == 1).values(available=True,capacity_minutes=240,
            max_active=5,resource_version=technicians.c.resource_version+1))
        c.execute(update(state).values(version=state.c.version+1))
    final = svc(engine).rescan(key=uuid.uuid4().hex)
    assert final.status == 'COMMITTED' and final.ticket_ids == (tid,)
    resolved = ticket_reviews(engine, tid)
    assert all(r['status'] == 'RESOLVED' and r['resolution_json']['action'] == 'AUTO_ASSIGNED' for r in resolved)
    assert all(r['resolution_json']['run_id'] == final.run_id for r in resolved)
    with engine.connect() as c:
        assigned = c.execute(select(tickets).where(tickets.c.id == tid)).mappings().one()
    assert assigned['ticket_status'] == assigned['dispatch_status'] == 'ASSIGNED'
    assert assigned['due_at'] == queued['due_at']
    final_meta = record(engine, first.run_id)
    for field in ('snapshot_json','proposal_json','proposal_hash'):
        assert saved['metadata_json'][field] == final_meta['metadata_json'][field]
    journal('resource_queue_then_assigned', shortage=shortage, ticket_id=tid, initial_run=first.run_id,
        assigned_run=final.run_id, repeated_scan_counts=stable, resource_reviews_closed=[r['id'] for r in resolved])


def test_resource_api_wakeup_drives_queue_after_change(mysql, client, tmp_path):
    engine, schema = mysql
    only_one_tech(engine)
    with engine.begin() as c:
        c.execute(update(technicians).where(technicians.c.id == 1).values(available=False))
    tid = manual_ticket(engine)
    dispatch(engine)
    h = headers(client, 'manager@helpdesk.demo')
    h['Idempotency-Key'] = uuid.uuid4().hex
    response = client.put('/api/v1/technicians/1/availability', headers=h, json=dict(expected_version=1,
        available=True, timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59', reason='Resource now available'))
    assert response.status_code == 200, response.text
    with engine.connect() as c:
        assert c.execute(select(func.count()).select_from(jobs).where(jobs.c.type == 'DISPATCH_WAKEUP')).scalar_one() == 1
    handler = DispatchBatch(svc(engine), commit_enabled=True)
    config = WorkerConfig(db_config_file=tmp_path/'db.json', runtime_dir=tmp_path/'worker', schema_name=schema)
    worker = Worker(engine, config, warmup=lambda:None, handlers={'DISPATCH_WAKEUP':handler})
    try:
        worker.start()
        assert worker.run_once()
        assert worker.acks == 1 and worker.failures == 0
    finally:
        worker.close()
    assert all(r['status'] == 'RESOLVED' for r in ticket_reviews(engine,tid))
    with engine.connect() as c:
        assert c.execute(select(assignments.c.id).where(assignments.c.ticket_id == tid, assignments.c.ended_at.is_(None))).scalar_one()
    journal('real_resource_api_wakeup', ticket_id=tid, resource_http_status=200, worker_ack=1)


def test_failed_exhausted_wakeup_does_not_remove_periodic_queue(mysql, tmp_path):
    engine, schema = mysql
    only_one_tech(engine, capacity=0)
    tid = manual_ticket(engine)
    dispatch(engine)
    with engine.begin() as c:
        jid = c.execute(insert(jobs).values(type='DISPATCH_WAKEUP',dedupe_key=uuid.uuid4().hex,status='RUNNING',
            attempt_count=3,lease_owner='dead',lease_until=now()-timedelta(seconds=1))).inserted_primary_key[0]
    handler = DispatchBatch(svc(engine), commit_enabled=True)
    clock = [0.0]
    scheduler = Scheduler({'RESOURCE_RESCAN':1}, {'RESOURCE_RESCAN':lambda:handler.rescan(.000001)}, clock=lambda:clock[0])
    config = WorkerConfig(db_config_file=tmp_path/'db.json',runtime_dir=tmp_path/'worker',schema_name=schema)
    worker = Worker(engine,config,warmup=lambda:None,handlers={'DISPATCH_WAKEUP':handler},scheduler=scheduler)
    try:
        worker.start()
        assert not worker.run_once()
        with engine.connect() as c:
            assert c.execute(select(jobs.c.status).where(jobs.c.id == jid)).scalar_one() == 'FAILED'
        # Deliberately lose the resource wakeup; the periodic timer is sufficient.
        with engine.begin() as c:
            c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
            c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=240,resource_version=2))
            c.execute(update(state).values(version=state.c.version+1))
        clock[0] = 2
        assert not worker.run_once()
    finally:
        worker.close()
    assert all(r['status'] == 'RESOLVED' for r in ticket_reviews(engine,tid))
    with engine.connect() as c:
        assert c.execute(select(assignments.c.id).where(assignments.c.ticket_id == tid, assignments.c.ended_at.is_(None))).scalar_one()
        assert c.execute(select(jobs.c.status).where(jobs.c.id == jid)).scalar_one() == 'FAILED'
    journal('periodic_after_exhausted_job', ticket_id=tid, failed_job=jid, attempts=3,
        timer_calls=scheduler.calls['RESOURCE_RESCAN'], assigned_without_wakeup=True)


@pytest.mark.parametrize('reason', ['INCOMPLETE_INFO','CRITICAL','SLA_RISK','SLA_BREACHED'])
def test_current_information_critical_sla_blocker_survives_rescan(mysql, reason):
    engine, _ = mysql
    only_one_tech(engine,capacity=0)
    tid = manual_ticket(engine)
    dispatch(engine)
    with engine.begin() as c:
        c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code=reason,blocker=True,dedupe_key=uuid.uuid4().hex))
        c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=240))
        c.execute(update(state).values(version=state.c.version+1))
    before = counts(engine,tid)
    svc(engine).rescan(key=uuid.uuid4().hex)
    assert counts(engine,tid) == before
    assert all(r['status'] == 'OPEN' for r in ticket_reviews(engine,tid))


def test_close_only_current_nonblocking_resource_reviews(mysql):
    engine, _ = mysql
    tid = manual_ticket(engine)
    reasons = [('NO_CAPACITY',False,1),('NO_SKILL_CANDIDATE',False,1),('NO_CAPACITY',False,2),
               ('CRITICAL',True,1),('SLA_RISK',True,1),('INCOMPLETE_INFO',True,1)]
    with engine.begin() as c:
        for reason, blocker, revision in reasons:
            c.execute(insert(reviews).values(ticket_id=tid,input_revision=revision,reason_code=reason,
                blocker=blocker,dedupe_key=uuid.uuid4().hex))
        ids = review_service.close_resources(c,tid,1,event_id=1,run_id='test-scope',at=AT.replace(tzinfo=None))
    assert len(ids) == 2
    for row in ticket_reviews(engine,tid):
        assert (row['status'] == 'RESOLVED') == (not row['blocker'] and row['input_revision'] == 1)


@pytest.mark.parametrize('stage', ['queue','close'])
def test_queue_and_review_closure_roll_back_with_assignment(mysql, monkeypatch, stage):
    engine, _ = mysql
    only_one_tech(engine,capacity=0)
    tid = manual_ticket(engine)
    if stage == 'close':
        dispatch(engine)
        with engine.begin() as c:
            c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=240))
            c.execute(update(state).values(version=state.c.version+1))
    service = svc(engine)
    value = service.compute(key=uuid.uuid4().hex)
    frozen = business(engine)
    name = 'persist_unassigned' if stage == 'queue' else 'close_assigned'
    original = getattr(queue,name)
    def fail(*args,**kwargs):
        original(*args,**kwargs)
        raise RuntimeError('P5_05_ROLLBACK_FAULT')
    with monkeypatch.context() as patch:
        patch.setattr(queue,name,fail)
        with pytest.raises(RuntimeError,match='P5_05_ROLLBACK_FAULT'):
            service.commit(value.run_id)
    assert business(engine) == frozen and record(engine,value.run_id)['run_status'] == 'COMPUTED'
    assert service.commit(value.run_id).status == 'COMMITTED'
    journal('queue_rollback',stage=stage,all_atomic=True)


def test_concurrent_queue_commits_dedupe_reviews_and_notifications(mysql):
    engine, _ = mysql
    only_one_tech(engine,capacity=0)
    tid = manual_ticket(engine)
    service = svc(engine)
    values = [service.compute(key=uuid.uuid4().hex) for _ in range(2)]
    barrier, results, failures = Barrier(2),[],[]
    def save(value):
        try:
            barrier.wait(5)
            results.append(service.commit(value.run_id))
        except BaseException as error:
            failures.append(type(error).__name__)
    threads = [Thread(target=save,args=(v,)) for v in values]
    for thread in threads:thread.start()
    for thread in threads:thread.join(15)
    assert all(not t.is_alive() for t in threads) and not failures
    assert sorted(r.status for r in results) == ['COMMITTED','STALE']
    assert len(ticket_reviews(engine,tid)) == 1
    frozen = counts(engine,tid)
    committed = next(r for r in results if r.status == 'COMMITTED')
    assert service.commit(committed.run_id) == committed and counts(engine,tid) == frozen
    journal('queue_concurrency_dedupe',ticket_id=tid,counts=frozen,statuses=[r.status for r in results])


def make_notification(engine, uid, *, message='INTERNAL confidential note', kind='AUTO_ASSIGNED'):
    with engine.begin() as c:
        eid = c.execute(insert(events).values(actor_id=None,type='TEST_INTERNAL',source='WORKER',
            before_after_json={'INTERNAL':'hidden event payload'},correlation_id=uuid.uuid4().hex)).inserted_primary_key[0]
        return c.execute(insert(notifications).values(user_id=uid,event_id=eid,kind=kind,message=message,
            dedupe_key=uuid.uuid4().hex)).inserted_primary_key[0]


@pytest.mark.parametrize('email,uid', [('requester@helpdesk.demo',100),('requester2@helpdesk.demo',101),
    ('supervisor@helpdesk.demo',901),('manager@helpdesk.demo',900),('admin@helpdesk.demo',902)])
def test_notification_api_own_only_all_roles(mysql, client, email, uid):
    engine, _ = mysql
    own = make_notification(engine,uid)
    other = make_notification(engine,102)
    h = headers(client,email)
    response = client.get('/api/v1/notifications?user_id=102',headers=h)
    assert response.status_code == 200
    assert [n['id'] for n in response.json()['items']] == [own]
    assert 'INTERNAL' not in response.text and 'confidential' not in response.text
    before = business(engine)
    assert client.patch('/api/v1/notifications',headers=h,json={'notification_ids':[own,other]}).status_code == 404
    assert business(engine) == before
    response = client.patch('/api/v1/notifications',headers=h,json={'notification_ids':[own]})
    assert response.status_code == 200 and response.json()[0]['read_at']
    assert client.patch('/api/v1/notifications',headers=h,json={'notification_ids':[own]}).json() == response.json()
    assert client.get('/api/v1/notifications?unread_only=true',headers=h).json()['total'] == 0
    with engine.connect() as c:
        assert c.execute(select(notifications.c.read_at).where(notifications.c.id == other)).scalar_one() is None


def test_notification_api_auth_payload_pagination_and_no_internal_leak(mysql, client):
    engine, _ = mysql
    nid = make_notification(engine,100,kind='INTERNAL secret type')
    assert client.get('/api/v1/notifications').status_code == 401
    assert client.patch('/api/v1/notifications',json={'notification_ids':[nid]}).status_code == 401
    h = headers(client)
    for extra in ({'user_id':101},{'recipient_id':101},{'message':'replacement'},{'read_at':'2026-01-01'}):
        assert client.patch('/api/v1/notifications',headers=h,json={'notification_ids':[nid],**extra}).status_code == 422
    for query in ('page=0','page_size=101'):
        assert client.get('/api/v1/notifications?'+query,headers=h).status_code == 422
    response = client.get('/api/v1/notifications',headers=h)
    assert response.status_code == 200 and response.json()['items'][0]['kind'] == 'NOTICE'
    assert 'INTERNAL' not in response.text and 'secret' not in response.text
    with engine.begin() as c:
        from app.models import users
        c.execute(update(users).where(users.c.id == 100).values(is_active=False))
    assert client.get('/api/v1/notifications',headers=h).status_code == 401
    assert client.patch('/api/v1/notifications',headers=h,json={'notification_ids':[nid]}).status_code == 401


def test_notification_mark_read_rollback_and_concurrency(mysql, monkeypatch):
    engine, _ = mysql
    nid = make_notification(engine,100)
    frozen = business(engine)
    original = notification_repository.mark_read
    def fail(*args,**kwargs):
        original(*args,**kwargs)
        raise RuntimeError('P5_05_NOTIFICATION_FAULT')
    with monkeypatch.context() as patch:
        patch.setattr(notification_repository,'mark_read',fail)
        with pytest.raises(RuntimeError,match='P5_05_NOTIFICATION_FAULT'):
            notification_service.mark_read(engine,100,[nid])
    assert business(engine) == frozen
    barrier, results = Barrier(2),[]
    def mark():
        barrier.wait(5)
        results.append(notification_service.mark_read(engine,100,[nid])[0].read_at)
    threads = [Thread(target=mark) for _ in range(2)]
    for thread in threads:thread.start()
    for thread in threads:thread.join(10)
    assert all(not t.is_alive() for t in threads) and len(results) == 2 and results[0] == results[1]
    journal('notification_api_concurrency',id=nid,read_at=results[0],no_dispatch_mutation=True)


@pytest.mark.parametrize('stage', ['queued','assigned'])
@pytest.mark.parametrize('last_attempt', [False,True])
def test_real_crash_replay_queue_or_assignment_no_spam(mysql, tmp_path, stage, last_attempt):
    engine, schema = mysql
    only_one_tech(engine,capacity=0 if stage == 'queued' else 240)
    tid = manual_ticket(engine)
    if stage == 'assigned':
        with engine.begin() as c:
            c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code='NO_CAPACITY',blocker=False,dedupe_key=uuid.uuid4().hex))
    with engine.begin() as c:
        jid = c.execute(insert(jobs).values(type='DISPATCH_WAKEUP',dedupe_key=uuid.uuid4().hex,
            attempt_count=2 if last_attempt else 0)).inserted_primary_key[0]
    code = '''
import os,sys
from pathlib import Path
from datetime import datetime,timezone
from sqlalchemy import create_engine
from app.platform.config import APP_ROOT
from app.platform.database import Database
from app.worker.config import WorkerConfig
from app.worker.runner import Worker
from app.modules.dispatch.service import DispatchService
from app.worker.handlers.dispatch_batch import DispatchBatch
admin=Database(APP_ROOT/'.local/db-admin.json')
engine=create_engine(admin.engine.url.set(database=sys.argv[1]),pool_size=6,max_overflow=0,hide_parameters=True)
config=WorkerConfig(db_config_file=Path(sys.argv[2])/'db.json',runtime_dir=Path(sys.argv[2])/'runtime',schema_name=sys.argv[1],lease_seconds=.3,heartbeat_seconds=.05)
handler=DispatchBatch(DispatchService(engine,queue_enabled=True,clock=lambda:datetime(2026,11,9,9,tzinfo=timezone.utc)),commit_enabled=True)
def crash(context):
    assert handler(context).status=='COMMITTED'
    os._exit(17)
worker=Worker(engine,config,warmup=lambda:None,handlers={'DISPATCH_WAKEUP':crash})
worker.start()
worker.run_once()
os._exit(99)
'''
    env = dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(APP_ROOT/'backend')+os.pathsep+os.environ['HELPDESK_P5_EVIDENCE_DIR'])
    child = subprocess.run([sys.executable,'-B','-c',code,schema,str(tmp_path)],cwd=APP_ROOT,env=env,
        capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    assert child.returncode == 17, child.stderr
    frozen = business(engine)
    sleep(.4)
    handler = DispatchBatch(svc(engine),commit_enabled=True)
    config = WorkerConfig(db_config_file=tmp_path/'db.json',runtime_dir=tmp_path/'recovered',schema_name=schema)
    worker = Worker(engine,config,warmup=lambda:None,handlers={'DISPATCH_WAKEUP':handler})
    try:
        worker.start()
        worker.run_once()
    finally:
        worker.close()
    assert business(engine) == frozen
    with engine.connect() as c:
        assert c.execute(select(jobs.c.status).where(jobs.c.id == jid)).scalar_one() == 'DONE'
    rs = ticket_reviews(engine,tid)
    assert all(r['status'] == ('OPEN' if stage == 'queued' else 'RESOLVED') for r in rs)
    journal('real_queue_crash_replay',stage=stage,final_attempt=last_attempt,job=jid,exit=17,no_duplicates=True)
