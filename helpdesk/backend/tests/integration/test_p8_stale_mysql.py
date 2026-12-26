"""P8-02: actual contract writes during solve, correction/NLP fences and time.

Only schema/seed/initial resources and clocks are fixtures. No SQL transition
manufactures tickets, assignments, revisions, policies or deadlines.
"""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from threading import Barrier, BrokenBarrierError, Event, Thread
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text

from app.main import create_app
from app.modules.analysis.contracts import AnalysisFailure
from app.modules.analysis.pipeline import AnalysisPipeline
from app.modules.analysis.service import AnalysisService
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.modules.dispatch.service import DispatchService
from app.nlp.service import NLPService
from app.platform.config import APP_ROOT, Settings
from app.worker import job_repository
from app.worker.handlers.analyze_ticket import job_input
from app.worker.main import warmup_model
from test_dispatch_mysql import mysql as schema_fixture

SETTINGS = Settings(_env_file=None, jwt_secret='p802-test-secret-with-at-least-32-characters')
REASON = 'P8-02 verified input, resource mutation and stale protocol'
TABLES = dict(tickets='id', ticket_required_skills='ticket_id,skill_id', ticket_assignments='id',
    ticket_events='id', notifications='id', review_cases='id', idempotency_records='id', dispatch_state='id',
    assignment_runs='id', worker_jobs='id', nlp_analyses='id', technicians='id',
    technician_skills='technician_id,skill_id', policy_versions='id')


def journal(**value):
    with (Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])/'p802-stale.jsonl').open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(value,ensure_ascii=False,default=str)+'\n')


class Case:
    def __init__(self, engine, client):
        self.engine,self.client,self.auth = engine,client,{}
        # Leave at least four minutes for bounded HTTP setup; wall-clock ticket
        # creation must not overtake the controlled snapshot clock at a minute boundary.
        self.clock = datetime.now(timezone.utc).replace(second=0,microsecond=0)+timedelta(minutes=5)
        self.pending = []
        self.write_connections = []

    def sql(self, query, **params):
        with self.engine.connect() as connection:
            return [dict(r) for r in connection.execute(text(query),params).mappings()]

    def headers(self, email='supervisor@helpdesk.demo'):
        if email not in self.auth:
            response=self.client.post('/api/v1/auth/token',json=dict(email=email,password='P5-dispatch-test-only-password'))
            assert response.status_code==200
            self.auth[email]='Bearer '+response.json()['access_token']
        return {'Authorization':self.auth[email],'Idempotency-Key':uuid.uuid4().hex}

    def request(self, method, path, payload, *, email='supervisor@helpdesk.demo', expected=200):
        connections=[]
        def observe(connection,cursor,statement,params,context,many):
            if 'dispatch_state' in statement and 'FOR UPDATE' in statement.upper():
                connections.append(connection.connection.driver_connection.thread_id())
        event.listen(self.engine,'before_cursor_execute',observe)
        try:response=self.client.request(method,'/api/v1/'+path,json=payload,headers=self.headers(email))
        finally:event.remove(self.engine,'before_cursor_execute',observe)
        self.write_connections.extend(connections)
        journal(stage='contract',schema=self.engine.url.database,method=method,path=path,input=payload,
            expected=expected,actual=response.status_code,response=response.json(),connection_ids=connections)
        assert response.status_code==expected,response.text
        return response.json()

    def ticket(self, *, minutes=30, validated=True):
        ref=json.loads((APP_ROOT/'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
        result=self.request('POST','tickets',dict(title=ref['title'],description=ref['description'],impact='LOW',urgency='LOW'),
            email='requester@helpdesk.demo',expected=201)
        if validated:
            self.correct(result['id'],'CORRECT_AND_VALIDATE',dict(category='NETWORK',estimated_minutes=minutes))
        return result['id']

    def row(self, tid):
        return self.sql('SELECT * FROM tickets WHERE id=:tid',tid=tid)[0]

    def correct(self, tid, action, changes):
        return self.request('POST',f'tickets/{tid}/review-decision',dict(expected_version=self.row(tid)['row_version'],
            action=action,changes=changes,reason=REASON))

    def resource(self, kind, **changes):
        version=self.sql('SELECT resource_version FROM technicians WHERE id=1')[0]['resource_version']
        return self.request('PUT','technicians/1/'+kind,dict(expected_version=version,reason=REASON,**changes),email='manager@helpdesk.demo')

    def policy(self, *, allow_risk=False):
        config=json.loads(self.sql("SELECT config_json FROM policy_versions WHERE status='ACTIVE'")[0]['config_json'])
        config['version']='P802-'+uuid.uuid4().hex[:12]
        if allow_risk:
            config['solver']['block_sla_risk']=False
        else:
            for task in config['tasks'].values():
                task['estimated_minutes']+=11
        result=self.request('POST','policies',dict(config=config,reason=REASON),email='manager@helpdesk.demo',expected=201)
        self.request('POST',f"policies/{result['id']}/activate",dict(expected_version=1,reason=REASON),email='manager@helpdesk.demo')
        return result['id']

    def dispatcher(self, engine=None, adapter=None):
        return DispatchService(engine or self.engine,adapter=adapter,clock=lambda:self.clock)

    def separate_engine(self):
        return create_engine(self.engine.url,pool_size=1,max_overflow=0,pool_timeout=5,hide_parameters=True,
            connect_args={'connect_timeout':5,'read_timeout':12,'write_timeout':12,
                'init_command':"SET time_zone='+00:00',innodb_lock_wait_timeout=8,lock_wait_timeout=8"})

    def snapshot(self):
        with self.engine.connect() as connection:
            connection.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
            result={table:[dict(r) for r in connection.exec_driver_sql('SELECT * FROM '+table+' ORDER BY '+order).mappings()]
                for table,order in TABLES.items()}
            connection.rollback()
        return result

    def oracle(self, stage, **metadata):
        rows=self.snapshot()
        queries={table:'SELECT * FROM '+table+' ORDER BY '+order for table,order in TABLES.items()}
        active=[a for a in rows['ticket_assignments'] if a['ended_at'] is None]
        assert len(active)==len({a['ticket_id'] for a in active})
        tech=rows['technicians'][0]
        availability=json.loads(tech['availability_json'])
        assert availability['timezone']=='UTC'
        tickets={t['id']:t for t in rows['tickets']}
        reserved=[tickets[a['ticket_id']] for a in active if a['technician_id']==1 and
            tickets[a['ticket_id']]['ticket_status'] in ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER')]
        load=sum(t['remaining_minutes'] for t in reserved)
        end=datetime.combine(self.clock.date(),datetime.strptime(availability['end'],'%H:%M:%S').time(),timezone.utc)
        start=datetime.combine(self.clock.date(),datetime.strptime(availability['start'],'%H:%M:%S').time(),timezone.utc)
        available=bool(tech['available']) and self.clock.weekday() in availability['weekdays'] and start<=self.clock<end
        policy=json.loads(rows['policy_versions'][0]['config_json'])
        horizon=min(tech['capacity_minutes'],policy['horizon_minutes'],max(0,int((end-self.clock).total_seconds()//60))) if available else 0
        arithmetic=dict(as_of=self.clock,terms=[t['remaining_minutes'] for t in reserved],load=load,
            active=len(reserved),horizon=horizon,residual=max(0,horizon-load),slots=max(0,tech['max_active']-len(reserved)))
        queue=reserved+[tickets[tid] for tid in self.pending if tid in tickets and tickets[tid]['ticket_status']=='OPEN']
        elapsed=0;projection=[]
        for ticket in sorted(queue,key=lambda t:(t['priority_rank'],t['due_at'],t['created_at'],t['id'])):
            elapsed+=ticket['remaining_minutes'] if ticket in reserved else ticket['estimated_minutes']
            left=(ticket['due_at'].replace(tzinfo=timezone.utc)-self.clock).total_seconds()/60
            projection.append(dict(ticket_id=ticket['id'],work_minutes=elapsed,minutes_to_due=left,risk=elapsed>left))
        journal(stage=stage,schema=self.engine.url.database,queries=queries,rows=rows,arithmetic=arithmetic,
            independent_projection=projection,**metadata)
        return rows,arithmetic,projection


@pytest.fixture
def case():
    generator=schema_fixture.__wrapped__()
    engine=None
    try:
        fixture_engine,_=next(generator)
        # Bound the HTTP writer pool too, rather than inheriting a driver's
        # unbounded socket reads from the schema setup fixture.
        engine=create_engine(fixture_engine.url,pool_size=6,max_overflow=0,pool_timeout=5,hide_parameters=True,
            connect_args={'connect_timeout':5,'read_timeout':12,'write_timeout':12,
                'init_command':"SET time_zone='+00:00',innodb_lock_wait_timeout=8,lock_wait_timeout=8"})
        with engine.begin() as connection:
            connection.exec_driver_sql('UPDATE technicians SET available=0')
            connection.exec_driver_sql('UPDATE technicians SET available=1,capacity_minutes=240,max_active=5,availability_json=%s WHERE id=1',
                (json.dumps(dict(timezone='UTC',weekdays=list(range(7)),start='00:00:00',end='23:59:00',leave_from=None,leave_to=None)),))
        app=create_app(SETTINGS);app.state.database.engine=engine
        with TestClient(app) as client:
            yield Case(engine,client)
    finally:
        if engine is not None:engine.dispose()
        generator.close()


def start_actor(case, function):
    engine=case.separate_engine();outcome={};connections=[]
    def observe(connection,cursor,statement,parameters,context,many):
        if 'dispatch_state' in statement and 'FOR UPDATE' in statement.upper():
            connections.append(connection.connection.driver_connection.thread_id())
    event.listen(engine,'before_cursor_execute',observe)
    def run():
        try:
            with engine.connect() as c:
                outcome['connection_id']=c.exec_driver_sql('SELECT CONNECTION_ID()').scalar_one()
            outcome['return']=function(engine)
        except AnalysisFailure as error:
            outcome['analysis_error']=dict(code=error.code,retryable=error.retryable)
        except BaseException as error:
            outcome['exception']=dict(type=type(error).__name__,message=str(error)[:300])
    thread=Thread(target=run,daemon=True,name='p802-concurrent-actor');thread.start()
    def collect():
        thread.join(35)
        journal(stage='actor_outcome',schema=case.engine.url.database,outcome=outcome,
            lock_connection_ids=connections,writer_connection_ids=case.write_connections,alive=thread.is_alive())
        try:
            assert not thread.is_alive() and 'exception' not in outcome,outcome
            assert 'return' in outcome or 'analysis_error' in outcome
            assert outcome['connection_id'] not in case.write_connections
            return outcome
        finally:
            event.remove(engine,'before_cursor_execute',observe);engine.dispose()
    return collect,outcome


@pytest.mark.parametrize('phase',['solve','precommit'])
@pytest.mark.parametrize('change',['skills','availability','capacity','policy'])
def test_contract_mutation_discards_whole_computed_batch(case,phase,change):
    tids=[case.ticket(),case.ticket()];case.pending=tids
    original_policy=case.row(tids[0])['policy_version_id']
    gate=Barrier(2,timeout=20)
    class GatedAdapter(EngineAdapter):
        def propose(self,bundle):
            result=super().propose(bundle)
            if phase=='solve':
                gate.wait();gate.wait()
            return result
    def actor(engine):
        service=case.dispatcher(engine,GatedAdapter())
        value=service.compute(key=uuid.uuid4().hex)
        if phase=='precommit':
            gate.wait();gate.wait()
        return dict(run_id=value.run_id,commit=service.commit(value.run_id).model_dump(mode='json'))
    collect,outcome=start_actor(case,actor)
    try:
        gate.wait()
        if change=='skills':case.resource('skills',skills=[])
        elif change=='availability':case.resource('availability',available=False,timezone='UTC',weekdays=list(range(7)),start='00:00',end='23:59')
        elif change=='capacity':case.resource('capacity',capacity_minutes=40,max_active=5)
        else:case.policy()
        before=case.snapshot()
    finally:
        try:gate.wait()
        except BrokenBarrierError:gate.abort()
        final=collect()
    assert final['return']['commit']['status']=='STALE'
    after,_,_=case.oracle('resource_stale',phase=phase,change=change,outcome=final)
    assert {k:v for k,v in before.items() if k!='assignment_runs'}=={k:v for k,v in after.items() if k!='assignment_runs'}
    run=next(r for r in after['assignment_runs'] if r['id']==final['return']['run_id'])
    meta=json.loads(run['metadata_json'])
    assert len(json.loads(meta['proposal_json'])['assignments'])==2
    assert run['run_status']=='STALE' and all(case.row(tid)['policy_version_id']==original_policy for tid in tids)
    assert case.dispatcher().commit(run['id']).status=='STALE'
    if change=='policy':
        assert next(p for p in after['policy_versions'] if p['id']==original_policy)['status']=='RETIRED'
        retry=case.dispatcher().dispatch(key=uuid.uuid4().hex)
        assert retry.status=='COMMITTED' and set(retry.ticket_ids)==set(tids)
        assert all(a['policy_version_id']==original_policy for a in case.snapshot()['ticket_assignments'])
        new=case.ticket()
        assert case.row(new)['policy_version_id']!=original_policy
        case.oracle('policy_binding_preserved',phase=phase)


@pytest.mark.parametrize('boundary',['shift_end','residual','deadline','risk_block','risk_allow','valid_elapsed'])
def test_clock_after_state_lock_revalidates_without_version_change(case,boundary):
    if boundary=='risk_allow':case.policy(allow_risk=True)
    base=case.clock
    if boundary in ('shift_end','residual'):
        case.resource('availability',available=True,timezone='UTC',weekdays=list(range(7)),start='00:00',end=(base+timedelta(minutes=80)).strftime('%H:%M'))
    old=case.ticket(minutes=10)
    case.request('POST',f'tickets/{old}/manual-assign',dict(expected_version=case.row(old)['row_version'],technician_id=1,reason=REASON))
    tids=[case.ticket(),case.ticket()];case.pending=tids
    computed=case.dispatcher().compute(key=uuid.uuid4().hex)
    run=case.sql('SELECT * FROM assignment_runs WHERE id=:id',id=computed.run_id)[0]
    assert len(json.loads(json.loads(run['metadata_json'])['proposal_json'])['assignments'])==2
    before=case.snapshot();entered=Event()
    holder=case.engine.connect();transaction=holder.begin()
    holder.exec_driver_sql('SELECT version FROM dispatch_state WHERE id=1 FOR UPDATE')
    holder_id=holder.connection.driver_connection.thread_id()
    def actor(engine):
        def signal(c,cursor,statement,params,ctx,many):
            if 'dispatch_state' in statement and 'FOR UPDATE' in statement.upper():entered.set()
        event.listen(engine,'before_cursor_execute',signal)
        try:return case.dispatcher(engine).commit(computed.run_id).model_dump(mode='json')
        finally:event.remove(engine,'before_cursor_execute',signal)
    collect,outcome=start_actor(case,actor)
    try:
        assert entered.wait(10)
        if boundary=='shift_end':case.clock=base+timedelta(minutes=81)
        elif boundary=='residual':case.clock=base+timedelta(minutes=25)
        elif boundary=='deadline':case.clock=min(case.row(tid)['due_at'] for tid in tids).replace(tzinfo=timezone.utc)+timedelta(seconds=1)
        elif boundary.startswith('risk_'):case.clock=min(case.row(tid)['due_at'] for tid in tids).replace(tzinfo=timezone.utc)-timedelta(minutes=50)
        else:case.clock=base+timedelta(minutes=2)
    finally:
        transaction.commit();holder.close()
        final=collect()
    assert final['connection_id']!=holder_id
    success=boundary in ('risk_allow','valid_elapsed')
    assert final['return']['status']==('COMMITTED' if success else 'STALE')
    after,arithmetic,projection=case.oracle('time_revalidation',boundary=boundary,holder_connection_id=holder_id,outcome=final,
        dispatch_version_while_clock_changed=before['dispatch_state'][0]['version'])
    assert after['dispatch_state'][0]['version']==before['dispatch_state'][0]['version']+int(success)
    if not success:
        assert {k:v for k,v in before.items() if k!='assignment_runs'}=={k:v for k,v in after.items() if k!='assignment_runs'}
    assert all(case.row(tid)['due_at']==next(t for t in before['tickets'] if t['id']==tid)['due_at'] for tid in tids)
    if boundary=='residual':assert arithmetic['residual']==45 and 30<=45<60
    if boundary.startswith('risk_'):assert any(p['risk'] for p in projection if p['ticket_id'] in tids)


@pytest.fixture(scope='module')
def encoder():
    return warmup_model(4)


def pipeline(encoder):
    directory=Path(os.environ['HELPDESK_P802_RUNTIME'])/'nlp'/uuid.uuid4().hex
    return AnalysisPipeline(NLPService(encoder=encoder,cache_dir=directory))


def claimed(case):
    with case.engine.begin() as connection:
        item=job_repository.claim_next(connection,uuid.uuid4().hex,('NLP_ANALYZE',),120,3)
    assert item is not None
    return item


def process(case,engine,real_pipeline,item):
    return AnalysisService(engine,real_pipeline).process(job_input(item),lambda c:job_repository.lock_owned(c,item))


@pytest.mark.parametrize('action',['CORRECT','CORRECT_AND_VALIDATE'])
@pytest.mark.parametrize('field',['category','requirements','estimate','impact','urgency'])
def test_correction_versions_validation_and_late_nlp(case,encoder,action,field):
    tid=case.ticket();item=claimed(case);gate=Barrier(2,timeout=25);real=pipeline(encoder)
    computed=case.dispatcher().compute(key=uuid.uuid4().hex)
    before=case.snapshot();prior=case.row(tid)
    if field=='requirements':
        skill=case.sql("SELECT id,code FROM skills WHERE code='NET_BASIC'")[0]
        changes=dict(required_skills=[dict(skill_id=skill['id'],code=skill['code'],min_level=3,mandatory=True,
            importance=1.0,source='MANUAL',evidence=REASON)])
    else:changes={'category':dict(category='HARDWARE'),'estimate':dict(estimated_minutes=35),
        'impact':dict(impact='MEDIUM'),'urgency':dict(urgency='MEDIUM')}[field]
    class GatedPipeline:
        def run(self,snapshot):
            result=real.run(snapshot);gate.wait();gate.wait();return result
    collect,outcome=start_actor(case,lambda engine:asdict(process(case,engine,GatedPipeline(),item)))
    try:
        gate.wait();decision=case.correct(tid,action,changes);protected=case.snapshot()
    finally:
        try:gate.wait()
        except BrokenBarrierError:gate.abort()
        final=collect()
    current=case.row(tid);revision=prior['input_revision']+int(field in ('impact','urgency'))
    assert current['row_version']==prior['row_version']+1 and current['input_revision']==revision
    assert protected['dispatch_state'][0]['version']==before['dispatch_state'][0]['version']+1
    assert current['information_source']==('MANUAL_VALIDATED' if action=='CORRECT_AND_VALIDATE' else 'MANUAL')
    assert current['validated_revision']==(revision if action=='CORRECT_AND_VALIDATE' else None)
    assert current['validated_by']==(901 if action=='CORRECT_AND_VALIDATE' else None)
    assert current['dispatch_status']==('READY' if action=='CORRECT_AND_VALIDATE' else 'REVIEW_REQUIRED')
    assert current['due_at']<=prior['due_at'] and current['effective_data_hash']==decision['effective_data_hash']
    assert current['policy_version_id']==prior['policy_version_id']
    bound=json.loads(next(p for p in protected['policy_versions'] if p['id']==current['policy_version_id'])['config_json'])
    priority=bound['priority_matrix'][current['impact']][current['urgency']]
    assert current['priority']==priority
    assert current['due_at']==min(prior['due_at'],prior['created_at']+timedelta(minutes=bound['resolution_sla_minutes'][priority]))
    assert (current['validated_at'] is not None)==(action=='CORRECT_AND_VALIDATE')
    if field=='category':assert current['category_id']==case.sql("SELECT id FROM categories WHERE code='HARDWARE'")[0]['id']
    elif field=='requirements':
        actual=[r for r in protected['ticket_required_skills'] if r['ticket_id']==tid]
        assert len(actual)==1 and actual[0]['skill_id']==skill['id'] and actual[0]['min_level']==3
    elif field=='estimate':assert current['estimated_minutes']==35
    else:assert current[field]=='MEDIUM'
    assert case.snapshot()==protected
    if field in ('impact','urgency'):assert final['return']['state']=='SUPERSEDED'
    else:assert final['analysis_error']==dict(code='SNAPSHOT_STALE',retryable=True)
    result=process(case,case.engine,real,item)
    if field in ('impact','urgency'):
        assert result.state=='SUPERSEDED' and case.snapshot()==protected
    else:
        assert result.state=='COMMITTED' and not result.applied
        assert case.row(tid)==current
        assert case.snapshot()['ticket_required_skills']==protected['ticket_required_skills']
        assert case.snapshot()['dispatch_state']==protected['dispatch_state']
    before_old_commit=case.snapshot()
    assert case.dispatcher().commit(computed.run_id).status=='STALE'
    after_old_commit=case.snapshot()
    assert {k:v for k,v in before_old_commit.items() if k!='assignment_runs'}=={k:v for k,v in after_old_commit.items() if k!='assignment_runs'}
    case.oracle('late_nlp_correction',field=field,action=action,outcome=final,retry=asdict(result),before_ticket=prior,
        rejected_old_run=computed.run_id)


def test_analysis_replay_keeps_original_history_and_current_correction(case,encoder):
    tid=case.ticket(validated=False);item=claimed(case);real=pipeline(encoder)
    result=process(case,case.engine,real,item)
    assert result.state=='COMMITTED' and result.applied
    original=case.snapshot()['nlp_analyses']
    case.correct(tid,'CORRECT_AND_VALIDATE',dict(category='NETWORK',estimated_minutes=35))
    protected=case.snapshot()
    assert process(case,case.engine,real,item).state=='REPLAY'
    assert case.snapshot()==protected and case.snapshot()['nlp_analyses']==original
    case.oracle('immutable_analysis_replay')
