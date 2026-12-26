"""Run-owned persistent MySQL tests. No fixture resets, creates or drops schemas."""
from pathlib import Path
from dataclasses import replace
from datetime import datetime,timezone
import json,os,uuid
import pytest
from sqlalchemy import create_engine,URL,select,func,text,update
from app.platform.config import APP_ROOT
from app.models import tickets,analyses,events,reviews,assignments,jobs,state,policies
from app.modules.analysis.contracts import AnalysisJob
from app.modules.analysis.service import AnalysisService
from app.modules.analysis.pipeline import AnalysisPipeline
from app.modules.analysis.intake.models import intake_assessments
from app.modules.identity.authorization import principal
from app.services.tickets import create_ticket,supplement
from app.schemas.contracts import CreateTicket
from app.schemas.http import Supplement
from app.schemas.configuration import Policy
from app.modules.dispatch.service import DispatchService
from app.modules.dispatch import repository as dispatch_repo
from app.modules.dispatch.commit import verify_canonical,revalidate
from app.modules.dispatch.contracts import DispatchFailure

@pytest.fixture(scope='module')
def db():
    assert os.environ.get('INTAKE_OWNED_MYSQL')=='INTAKE-PROMOTION-REHEARSAL-20261202-01','EXPLICIT_RUN_REQUIRED'
    cfg=json.loads((APP_ROOT.parent/'private/app-db.json').read_text(encoding='utf-8'))
    assert cfg['database']=='helpdesk_p5_test_fa56dd5b850c' and cfg['port']==50317
    engine=create_engine(URL.create('mysql+pymysql',host=cfg['host'],port=cfg['port'],username=cfg['user'],password=cfg['password'],database=cfg['database']),hide_parameters=True,connect_args={'init_command':"SET time_zone = '+00:00'"})
    with engine.connect() as c:
        port,data=c.exec_driver_sql('SELECT @@port,@@datadir').one()
        assert port==50317 and Path(data).resolve()==(APP_ROOT.parent/'mysql-data').resolve()
    from app.worker.config import WorkerConfig, verify_database
    verify_database(engine, WorkerConfig(db_config_file=APP_ROOT/'.local/db.json',
        schema_name=cfg['database'], runtime_dir=APP_ROOT/'.local/test-worker'))
    # Release only prior synthetic test reservations through the public lifecycle.
    # Preserve all rows/history; otherwise repeated fault runs consume capacity.
    from app.modules.tickets.service import LifecycleService
    from app.platform.config import Settings
    from app.schemas.contracts import VersionedCommand,ResolveCommand
    lifecycle=LifecycleService(engine,Settings())
    with engine.connect() as c:
        prior=c.execute(text("SELECT t.id,tech.user_id FROM tickets t JOIN ticket_assignments a ON a.ticket_id=t.id AND a.ended_at IS NULL JOIN technicians tech ON tech.id=a.technician_id WHERE t.title='MySQL intake acceptance' AND t.ticket_status='ASSIGNED'")).all()
    for tid,owner in prior:
        for action,actor in [('accept',owner),('start',owner),('resolve',owner),('confirm-close',100)]:
            current=row(engine,tid)
            payload=ResolveCommand(expected_version=current['row_version'],solution='Kết thúc reservation của ca kiểm thử trước') if action=='resolve' else VersionedCommand(expected_version=current['row_version'])
            lifecycle.command(actor,tid,action,uuid.uuid4().hex,payload,'test-reservation-cleanup')
    yield engine
    engine.dispose()

@pytest.fixture(scope='module')
def pipeline():
    from app.worker.main import warmup_model
    from app.nlp.service import NLPService
    return AnalysisPipeline(NLPService(encoder=warmup_model(1),cache_dir=APP_ROOT/'.local/mysql-test-references'))

def make(db,description='Máy tính không bắt được mạng',answers=True):
    data=dict(title='MySQL intake acceptance',description=description,impact='LOW',urgency='LOW')
    if answers:data['intake_answers']=dict(service='Wi-Fi',symptom='Máy không tìm thấy tên Wi-Fi văn phòng.')
    with db.begin() as c:
        c.execute(select(state).where(state.c.id==1).with_for_update()).one()
        _,created=create_ticket(c,principal(c,100),CreateTicket(**data),'mysql-intake:'+uuid.uuid4().hex,False)
        job=c.execute(select(jobs).where(jobs.c.id==created['job_id'])).mappings().one()
    return created['id'],AnalysisJob(job['id'],job['entity_id'],job['input_revision'],job['dedupe_key'])

def row(db,tid):
    with db.connect() as c:return dict(c.execute(select(tickets).where(tickets.c.id==tid)).mappings().one())

def counts(db,tid):
    with db.connect() as c:return {t.name:c.execute(select(func.count()).select_from(t).where(t.c.ticket_id==tid)).scalar_one() for t in (analyses,intake_assessments,events,assignments)}

def revise(db,tid):
    current=row(db,tid)
    with db.begin() as c:
        c.execute(select(state).where(state.c.id==1).with_for_update()).one()
        supplement(c,principal(c,100),current,Supplement(expected_version=current['row_version'],mode='INPUT',reason='Bổ sung hiện tượng thật trong kiểm race',description='Máy tính vẫn không nhận Wi-Fi',intake_answers=dict(service='Wi-Fi',symptom='Máy không tìm thấy tên Wi-Fi văn phòng.')),'mysql-race:'+uuid.uuid4().hex,False)

def compute_with_ticket(db,tid,prefix):
    service=DispatchService(db)
    for _ in range(4):
        # Production dispatch handles one immutable policy group at a time.
        snapshot=service.snapshot(snapshot_id='test-select:'+uuid.uuid4().hex)
        contains=any(t.ticket_id==tid for t in snapshot.snapshot.tickets)
        run=service.compute(key=prefix+uuid.uuid4().hex)
        assert run.has_solution
        if contains:return service,run
        assert service.commit(run.run_id).status=='COMMITTED'
    raise AssertionError('TEST_TARGET_NOT_IN_SELECTED_POLICY_GROUP')

def test_atomic_rollback_retry_and_replay(db,pipeline,monkeypatch):
    import app.modules.analysis.intake.repository as intake_repo
    tid,job=make(db);before=counts(db,tid);old=row(db,tid)
    append=intake_repo.append
    def fail_after_append(*args):
        append(*args)
        raise RuntimeError('INJECTED_AFTER_INTAKE_APPEND')
    with monkeypatch.context() as m:
        m.setattr(intake_repo,'append',fail_after_append)
        with pytest.raises(RuntimeError,match='INJECTED'):AnalysisService(db,pipeline).process(job,lambda c:True)
    assert counts(db,tid)==before and row(db,tid)['row_version']==old['row_version']
    service=AnalysisService(db,pipeline)
    assert service.process(job,lambda c:True).state=='COMMITTED'
    once=counts(db,tid)
    assert service.process(job,lambda c:True).state=='REPLAY' and counts(db,tid)==once
    assert row(db,tid)['information_source']=='STRUCTURED_INTAKE'

def test_revision_during_real_inference_discards_old_result(db,pipeline):
    tid,job=make(db)
    class DuringInference:
        def run(self,snapshot):
            result=pipeline.run(snapshot)
            revise(db,tid)
            return result
    assert AnalysisService(db,DuringInference()).process(job,lambda c:True).state=='SUPERSEDED'
    assert row(db,tid)['input_revision']==2 and counts(db,tid)['nlp_analyses']==0

def test_correction_after_real_solve_fences_atomic_commit(db,pipeline):
    tid,job=make(db)
    AnalysisService(db,pipeline).process(job,lambda c:True)
    service,run=compute_with_ticket(db,tid,'intake-race:')
    revise(db,tid)
    assert service.commit(run.run_id).status=='STALE'
    assert counts(db,tid)['ticket_assignments']==0

def test_forged_database_proof_rejected_under_commit_locks(db,pipeline):
    tid,job=make(db)
    AnalysisService(db,pipeline).process(job,lambda c:True)
    service,run=compute_with_ticket(db,tid,'intake-forgery:')
    with db.connect().execution_options(isolation_level='READ COMMITTED') as c:
        transaction=c.begin()
        try:
            version=dispatch_repo.lock_state(c)
            stored=dispatch_repo.find_run(c,run.run_id);verified=verify_canonical(stored)
            data=dispatch_repo.commit_inputs(c,verified.snapshot,verified.metadata['policy_id'])
            c.execute(update(intake_assessments).where(intake_assessments.c.ticket_id==tid).values(proof_hash='0'*64))
            with pytest.raises(DispatchFailure,match='SNAPSHOT_STALE'):
                revalidate(verified,data,version,datetime.now(timezone.utc),connection=c)
        finally:transaction.rollback()
    assert counts(db,tid)['ticket_assignments']==0

def test_supervised_information_review_never_auto_resolved(db,pipeline):
    tid,job=make(db,description='Cần giúp đỡ, chưa biết nguyên nhân',answers=False)
    AnalysisService(db,pipeline).process(job,lambda c:True)
    # Fault fixture only: model an already claimed review inside a rollback-only transaction.
    from app.modules.reviews.service import supersede_prior_information
    with db.connect() as c:
        transaction=c.begin()
        try:
            c.execute(update(reviews).where(reviews.c.ticket_id==tid).values(owner_supervisor_id=901,status='IN_REVIEW'))
            current=row(db,tid);current['input_revision']=2
            assert supersede_prior_information(c,current,dict(accepted=True),{})==()
            assert all(r=='IN_REVIEW' for r in c.execute(select(reviews.c.status).where(reviews.c.ticket_id==tid)).scalars())
        finally:transaction.rollback()

def test_v1_policy_keeps_original_pipeline_even_with_answers(db,pipeline):
    from app.modules.analysis.service import bound_snapshot
    tid,job=make(db)
    with db.connect() as c:
        snapshot=bound_snapshot(c,job)
        baseline=c.execute(select(policies).where(policies.c.version=='policy-v1')).mappings().one()
    v1=Policy.model_validate(baseline['config_json'])
    result=pipeline.run(replace(snapshot,policy=v1,policy_id=baseline['id'],policy_hash=baseline['config_hash']))
    assert not hasattr(result,'intake')
    assert result.analysis.ticket_id==tid

def test_original_v1_reference_can_auto_commit_without_structured_marker(db,pipeline,monkeypatch):
    import app.services.tickets as ticket_service
    reference=json.loads((APP_ROOT/'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
    with db.begin() as c:
        baseline=c.execute(select(policies).where(policies.c.version=='policy-v1')).mappings().one()
        original_policy=Policy.model_validate(baseline['config_json'])
        c.execute(select(state).where(state.c.id==1).with_for_update()).one()
        with monkeypatch.context() as m:
            m.setattr(ticket_service,'active_policy',lambda connection:(baseline,original_policy))
            _,created=ticket_service.create_ticket(c,principal(c,100),CreateTicket(title=reference['title'],description=reference['description'],impact='LOW',urgency='LOW'),'baseline-check:'+uuid.uuid4().hex,False)
        jobrow=c.execute(select(jobs).where(jobs.c.id==created['job_id'])).mappings().one()
    tid=created['id'];job=AnalysisJob(jobrow['id'],tid,1,jobrow['dedupe_key'])
    assert AnalysisService(db,pipeline).process(job,lambda c:True).state=='COMMITTED'
    assert row(db,tid)['information_source']=='NLP_POLICY'
    with db.connect() as c:
        raw=c.execute(select(analyses.c.raw_result_json).where(analyses.c.ticket_id==tid)).scalar_one()
        assert 'intake' not in raw and raw['analysis']['classification_score']>.99
    service=DispatchService(db)
    for _ in range(3):
        run=service.compute(key='baseline-check:'+uuid.uuid4().hex)
        assert run.has_solution
        receipt=service.commit(run.run_id)
        assert receipt.status=='COMMITTED'
        if tid in receipt.ticket_ids:break
    assert tid in receipt.ticket_ids
    assert service.commit(run.run_id)==receipt
