"""Durable SLA job backlog, lease/retry and real process crash/restart acceptance."""
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event
from time import sleep
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import insert,select,update

from app.models import events,jobs,now
from app.modules.tickets.sla import SlaService
from app.worker import job_repository as repo
from app.worker.config import WorkerConfig
from app.worker.handlers.scan_sla import ScanSla,install_sla
from app.worker.runner import JobFailure,Worker
from app.worker.scheduler import Scheduler
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs,isolate
from test_sla_mysql import fixture,records


def configuration(engine,tmp_path,**extra):
    root=Path.cwd().resolve()
    admin=json.loads(Path(os.environ['HELPDESK_P5_TEST_ADMIN_FILE']).read_text(encoding='utf-8'))
    admin['database']=engine.url.database
    path=tmp_path/'db.json';path.write_text(json.dumps(admin),encoding='utf-8')
    return WorkerConfig(db_config_file=path,schema_name=engine.url.database,runtime_dir=tmp_path/'worker',
        analysis_enabled=False,sla_enabled=True,lease_seconds=2,heartbeat_seconds=.1,
        retry_backoff_seconds=(.01,.02,.03),**extra)


def enqueue(engine):
    with engine.begin() as c:return c.execute(insert(jobs).values(type='SLA_SCAN',dedupe_key='sla-test:'+uuid.uuid4().hex)).inserted_primary_key[0]


def claim(engine,owner='first',max_attempts=3):
    with engine.begin() as c:return repo.claim_next(c,owner,('SLA_SCAN',),2,max_attempts)


def job(engine,jid):
    with engine.connect() as c:return dict(c.execute(select(jobs).where(jobs.c.id==jid)).mappings().one())


def expire(engine,jid):
    with engine.begin() as c:c.execute(update(jobs).where(jobs.c.id==jid).values(lease_until=now()-timedelta(seconds=1)))


def journal(phase,**fields):
    target=Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])/'sla-worker-events.jsonl'
    with target.open('a',encoding='utf-8') as f:f.write(json.dumps(dict(phase=phase,**fields))+'\n')


def test_timer_claims_durable_sla_between_older_continuous_backlog_jobs(mysql,tmp_path):
    engine,_=mysql
    tid,_,at=fixture(engine)
    cfg=configuration(engine,tmp_path)
    with engine.begin() as c:
        for _ in range(10):c.execute(insert(jobs).values(type='P7_BACKLOG',dedupe_key=uuid.uuid4().hex,available_at=now()-timedelta(days=1)))
    seen=[]
    def backlog(ctx):
        seen.append(len(records(engine,tid)['notifications']))
    worker=Worker(engine,cfg,warmup=lambda:install_sla(worker,cfg),handlers={'P7_BACKLOG':backlog})
    try:
        worker.start();assert worker.run_once()
        assert seen==[2] and worker.scheduler.report()['SLA_SCAN']['handler_calls']>=1
        with engine.connect() as c:
            sla=list(c.execute(select(jobs).where(jobs.c.type=='SLA_SCAN')).mappings())
            remaining=c.execute(select(jobs.c.id).where(jobs.c.type=='P7_BACKLOG',jobs.c.status=='PENDING')).all()
        assert sla and all(r['status']=='DONE' for r in sla) and len(remaining)==9
        assert any(r['attempt_count']==1 for r in sla)
    finally:worker.close()


@pytest.mark.parametrize('final_attempt',[False,True])
def test_crash_after_business_commit_before_ack_recovers_receipt_without_duplicate(mysql,final_attempt):
    engine,_=mysql
    tid,_,at=fixture(engine)
    jid=enqueue(engine);first=claim(engine,max_attempts=1 if final_attempt else 3)
    handler=ScanSla(SlaService(engine,clock=lambda:at))
    handler(SimpleNamespace(claim=first,cancelled=Event()))
    before=records(engine,tid)
    assert job(engine,jid)['status']=='RUNNING'
    expire(engine,jid)
    with engine.begin() as c:repo.recover_expired(c,('SLA_SCAN',),1 if final_attempt else 3)
    if final_attempt:
        assert job(engine,jid)['status']=='FAILED'
        handler.terminal(first)
    else:
        second=claim(engine,owner='restarted')
        assert second.attempt==2
        handler(SimpleNamespace(claim=second,cancelled=Event()))
        with engine.begin() as c:assert repo.acknowledge(c,second)
    assert job(engine,jid)['status']=='DONE' and records(engine,tid)==before


@pytest.mark.parametrize('lost',['expired','cancelled','new_attempt'])
def test_stale_claim_cannot_publish_warning_or_complete_receipt(mysql,lost):
    engine,_=mysql
    tid,_,at=fixture(engine);jid=enqueue(engine);current=claim(engine)
    cancelled=Event()
    if lost=='expired':expire(engine,jid)
    elif lost=='cancelled':cancelled.set()
    else:
        with engine.begin() as c:c.execute(update(jobs).where(jobs.c.id==jid).values(attempt_count=2))
    with pytest.raises(JobFailure,match='LEASE_EXPIRED'):
        ScanSla(SlaService(engine,clock=lambda:at))(SimpleNamespace(claim=current,cancelled=cancelled))
    assert not records(engine,tid)['reviews']


def test_timer_failure_retries_durable_job_then_commits_once(mysql,tmp_path,monkeypatch):
    engine,_=mysql
    tid,_,at=fixture(engine)
    cfg=configuration(engine,tmp_path)
    service=SlaService(engine,clock=lambda:at);handler=ScanSla(service)
    original=service.scan
    def fail(**kw):raise RuntimeError('INJECTED_SCAN_FAILURE')
    monkeypatch.setattr(service,'scan',fail)
    handler.timer(cfg,'owner',lambda:None)
    with engine.connect() as c:failed=dict(c.execute(select(jobs).where(jobs.c.type=='SLA_SCAN')).mappings().one())
    assert failed['status']=='RETRY' and failed['attempt_count']==1
    with engine.begin() as c:c.execute(update(jobs).where(jobs.c.id==failed['id']).values(available_at=now()-timedelta(seconds=1)))
    monkeypatch.setattr(service,'scan',original)
    handler.timer(cfg,'owner',lambda:None)
    assert job(engine,failed['id'])['status']=='DONE' and job(engine,failed['id'])['attempt_count']==2
    assert len(records(engine,tid)['reviews'])==1 and len(records(engine,tid)['notifications'])==2


def test_terminal_without_receipt_is_audited_and_new_scan_recovers_db_demand(mysql):
    engine,_=mysql
    tid,_,at=fixture(engine);jid=enqueue(engine);first=claim(engine,max_attempts=1);expire(engine,jid)
    with engine.begin() as c:repo.recover_expired(c,('SLA_SCAN',),1)
    handler=ScanSla(SlaService(engine,clock=lambda:at));handler.terminal(first);handler.terminal(first)
    with engine.connect() as c:
        failures=c.execute(select(events).where(events.c.type=='SLA_SCAN_FAILED',events.c.correlation_id==f'sla-job:{jid}')).all()
        pending=repo.failed_pending(c,('SLA_SCAN',))
    assert len(failures)==1 and not pending
    next_id=enqueue(engine);current=claim(engine,owner='new-worker')
    assert current.id==next_id
    handler(SimpleNamespace(claim=current,cancelled=Event()))
    assert len(records(engine,tid)['notifications'])==2


def test_real_cli_process_crash_after_commit_then_restart_reclaims_and_acks(mysql,tmp_path):
    engine,_=mysql
    tid,_,_=fixture(engine,left=10)
    cfg=configuration(engine,tmp_path,max_iterations=1)
    cfg_path=tmp_path/'config.json';cfg_path.write_text(cfg.model_dump_json(),encoding='utf-8')
    script=tmp_path/'crash-before-ack.py'
    script.write_text("""import os,json,ctypes,sys
from ctypes import wintypes
from pathlib import Path
from app.worker import job_repository as repo
from app.worker.main import main
original=repo.acknowledge
def crash(c,claim):
    if claim.type=='SLA_SCAN':
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
        birth,exit_time,kernel_time,user_time=[wintypes.FILETIME() for _ in range(4)]
        assert kernel.GetProcessTimes(kernel.GetCurrentProcess(),ctypes.byref(birth),ctypes.byref(exit_time),ctypes.byref(kernel_time),ctypes.byref(user_time))
        identity=dict(pid=os.getpid(),parent_pid=os.getppid(),executable=sys.executable,
            creation_100ns=(birth.dwHighDateTime<<32)|birth.dwLowDateTime)
        with (Path(__file__).parent/'crashed-process.json').open('x',encoding='utf-8') as f:json.dump(identity,f)
        os._exit(74)
    return original(c,claim)
repo.acknowledge=crash
raise SystemExit(main())
""",encoding='utf-8')
    log=tmp_path/'crash.log'
    with log.open('x',encoding='utf-8') as stream:
        child=subprocess.Popen([sys.executable,'-B',str(script),'--config',str(cfg_path)],stdout=stream,stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        code=child.wait(timeout=30)
    assert code==74
    before=records(engine,tid)
    assert len(before['reviews'])==1 and len(before['notifications'])==2
    with engine.connect() as c:running=dict(c.execute(select(jobs).where(jobs.c.type=='SLA_SCAN',jobs.c.status=='RUNNING')).mappings().one())
    pid_file=cfg.runtime_dir/'worker.pid'
    identity=json.loads((tmp_path/'crashed-process.json').read_text(encoding='utf-8'))
    assert identity['parent_pid']==child.pid and int(pid_file.read_text(encoding='utf-8'))==identity['pid'] and child.poll()==74
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.OpenProcess(0x100000|0x1000,False,identity['pid'])
    if handle:
        try:
            birth,exit_time,kernel_time,user_time=[wintypes.FILETIME() for _ in range(4)]
            assert kernel.GetProcessTimes(handle,ctypes.byref(birth),ctypes.byref(exit_time),ctypes.byref(kernel_time),ctypes.byref(user_time))
            current_birth=(birth.dwHighDateTime<<32)|birth.dwLowDateTime
            assert current_birth!=identity['creation_100ns'] or kernel.WaitForSingleObject(handle,0)==0
        finally:kernel.CloseHandle(handle)
    else:assert ctypes.get_last_error()==87
    assert pid_file.resolve().is_relative_to(tmp_path.resolve())
    # Only the observed, exited child identity owns this run's stale PID marker.
    pid_file.unlink()
    sleep(2.1)
    restart_log=tmp_path/'restart.log'
    with restart_log.open('x',encoding='utf-8') as stream:
        restarted=subprocess.run([sys.executable,'-B','-m','app.worker.main','--config',str(cfg_path)],stdout=stream,stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
    assert restarted.returncode==0
    assert job(engine,running['id'])['status']=='DONE' and job(engine,running['id'])['attempt_count']==2
    assert records(engine,tid)==before and not pid_file.exists()
    journal('actual_cli_crash_restart',exit_code=code,restart_exit=0,launcher_pid=child.pid,worker_identity=identity,
        identity_gone_before_marker_cleanup=True,job_id=running['id'],attempt=2,
        warning_count=1,notice_count=2,crash_log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
        restart_log_sha256=hashlib.sha256(restart_log.read_bytes()).hexdigest())
