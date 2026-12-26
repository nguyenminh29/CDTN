"""P4 acceptance on a disposable, uniquely named real MySQL 8.4 database.
Never reset helpdesk_dev or any pre-existing schema.
"""
import json,re,uuid
from datetime import timedelta
from pathlib import Path
import pytest
from sqlalchemy import create_engine,select,insert,update,func,text,inspect
from sqlalchemy.exc import IntegrityError, OperationalError
from alembic.config import Config
from alembic import command
from app.core.config import APP_ROOT,Settings
from app.core.database import Database
from app.models import *
from app.services.seed import seed

@pytest.fixture(scope='module')
def mysql():
    admin=Database(APP_ROOT/'.local/db-admin.json')
    assert admin.engine is not None
    name='helpdesk_p4_test_'+uuid.uuid4().hex[:12]
    assert re.fullmatch(r'helpdesk_p4_test_[a-f0-9]{12}',name)
    created, engine = False, None
    try:
        with admin.engine.connect() as c:
            assert c.exec_driver_sql('SELECT VERSION()').scalar_one().startswith('8.4.')
            c.exec_driver_sql('CREATE DATABASE `'+name+'` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            created = True
        engine=create_engine(admin.engine.url.set(database=name),pool_size=6,max_overflow=0,hide_parameters=True)
        with engine.connect() as c:
            cfg=Config(str(APP_ROOT/'alembic.ini')); cfg.attributes['connection']=c
            command.upgrade(cfg,'head'); c.commit()
        with engine.begin() as c: seed(c,'acceptance-password-local-only')
        yield engine
    finally:
        if engine is not None:
            engine.dispose()
        if created:
            with admin.engine.connect() as c:
                c.exec_driver_sql('DROP DATABASE `'+name+'`')
        admin.close()

@pytest.fixture
def conn(mysql):
    with mysql.connect() as c:
        tx=c.begin()
        yield c
        tx.rollback()

def ticket(c,**kw):
    data=dict(code='T-'+uuid.uuid4().hex,requester_id=100,title='Test',description='Test network',impact='LOW',urgency='LOW')
    data.update(kw)
    return c.execute(insert(tickets).values(**data)).inserted_primary_key[0]

def assignment(c,tid,**kw):
    data=dict(ticket_id=tid,technician_id=1,source='MANUAL',assigned_by=901,reason='Acceptance fixture',policy_version_id=1,input_revision=1,resource_version=1)
    data.update(kw)
    return c.execute(insert(assignments).values(**data)).inserted_primary_key[0]

def rejects(c,statement):
    with pytest.raises((IntegrityError, OperationalError)), c.begin_nested(): c.execute(statement)

def test_p401_schema_seed_guard_fk_history(mysql,conn):
    c=conn
    assert len(inspect(c).get_table_names())==21
    counts=lambda:{t.name:c.execute(select(func.count()).select_from(t)).scalar_one() for t in metadata.tables.values()}
    before=counts(); seed(c,'different-password-must-not-reset'); assert before==counts()
    tid=ticket(c)
    old=assignment(c,tid)
    rejects(c,insert(assignments).values(ticket_id=tid,technician_id=2,source='AUTO',policy_version_id=1,input_revision=1,resource_version=1))
    c.execute(update(assignments).where(assignments.c.id==old).values(ended_at=now(),end_reason='REASSIGNED'))
    new=assignment(c,tid,technician_id=2)
    assert c.execute(select(func.count()).select_from(assignments).where(assignments.c.ticket_id==tid)).scalar_one()==2
    assert c.execute(select(assignments.c.active_ticket_id).where(assignments.c.id==new)).scalar_one()==tid
    rejects(c,insert(tickets).values(code='bad-fk',requester_id=999999,title='x',description='y',impact='LOW',urgency='LOW'))
    rejects(c,insert(assignments).values(ticket_id=tid,technician_id=3,source='MANUAL',policy_version_id=1,input_revision=1,resource_version=1))
    for tab,data in [(jobs,dict(type='NLP_ANALYZE',entity_id=tid,input_revision=1,dedupe_key='job-one')),
                     (reviews,dict(ticket_id=tid,input_revision=1,reason_code='CRITICAL',blocker=True,dedupe_key='review-one')),
                     (analyses,dict(ticket_id=tid,input_revision=1,config_hash='a'*64,versions_json={},raw_result_json={}))]:
        c.execute(insert(tab).values(**data)); rejects(c,insert(tab).values(**data))
    eid=c.execute(insert(events).values(ticket_id=tid,actor_id=100,type='CREATED',before_after_json={},correlation_id='test')).inserted_primary_key[0]
    n=dict(user_id=100,ticket_id=tid,event_id=eid,kind='CREATED',message='Created',dedupe_key='notification-one')
    c.execute(insert(notifications).values(**n)); rejects(c,insert(notifications).values(**n))
    rejects(c,insert(technician_skills).values(technician_id=1,skill_id=12,level=6,verified_by=900,verified_at=now()))
    assert not c.execute(text('SELECT ticket_id FROM ticket_assignments WHERE ended_at IS NULL GROUP BY ticket_id HAVING COUNT(*)>1')).all()

def test_p401_rollback_preserves_existing(conn):
    before=conn.execute(select(func.count()).select_from(tickets)).scalar_one()
    nested=conn.begin_nested(); tid=ticket(conn); assignment(conn,tid); nested.rollback()
    assert conn.execute(select(func.count()).select_from(tickets)).scalar_one()==before


# P4-02 current-account auth and object scopes, checked against real MySQL.
from app.core.auth import principal,get_ticket,is_staff,token_for
from app.main import create_app
from fastapi.testclient import TestClient

@pytest.fixture
def client(mysql):
    app=create_app(Settings(_env_file=None,jwt_secret='p4-test-secret-with-at-least-32-characters'))
    app.state.database.engine=mysql
    with TestClient(app,raise_server_exceptions=True) as client: yield client

def headers(client,email='requester@helpdesk.demo'):
    response=client.post('/api/v1/auth/token',json={'email':email,'password':'acceptance-password-local-only'})
    assert response.status_code==200,response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}

def test_p402_auth_jwt_current_roles_and_deactivation(client,mysql):
    assert client.get('/api/v1/users/me').status_code==401
    assert client.get('/api/v1/users/me',headers={'Authorization':'Bearer bad'}).status_code==401
    assert client.post('/api/v1/auth/token',json={'email':'unknown@helpdesk.demo','password':'bad'}).status_code==401
    h=headers(client)
    assert client.get('/api/v1/users/me',headers=h).json()['roles']==['REQUESTER']
    with mysql.begin() as c: c.execute(update(users).where(users.c.id==100).values(is_active=False))
    try: assert client.get('/api/v1/users/me',headers=h).status_code==401
    finally:
        with mysql.begin() as c: c.execute(update(users).where(users.c.id==100).values(is_active=True))
    admin=client.get('/api/v1/users/me',headers=headers(client,'admin@helpdesk.demo')).json()
    assert 'dispatch.review' not in admin['permissions'] and 'ticket.read_dept' not in admin['permissions']
    with mysql.begin() as c: c.execute(insert(user_roles).values(user_id=902,role_code='SUPERVISOR'))
    ah=headers(client,'admin@helpdesk.demo')
    try: assert 'dispatch.review' in client.get('/api/v1/users/me',headers=ah).json()['permissions']
    finally:
        with mysql.begin() as c: c.execute(user_roles.delete().where(user_roles.c.user_id==902,user_roles.c.role_code=='SUPERVISOR'))
    assert 'dispatch.review' not in client.get('/api/v1/users/me',headers=ah).json()['permissions']

def test_p402_resource_scopes_and_assignment_history(conn):
    c=conn; own=ticket(c); other=ticket(c,requester_id=101); assignment(c,other,technician_id=2)
    assert get_ticket(c,principal(c,100),own)['id']==own
    from app.core.auth import DomainError
    for uid in (100,900,902,103):
        with pytest.raises(DomainError) as err: get_ticket(c,principal(c,uid),other)
        assert err.value.status==404
    assert get_ticket(c,principal(c,102),other)['id']==other
    assert is_staff(c,principal(c,102),{'id':other})
    c.execute(update(assignments).where(assignments.c.ticket_id==other).values(ended_at=now()))
    with pytest.raises(DomainError): get_ticket(c,principal(c,102),other)
    assert get_ticket(c,principal(c,901),other)['id']==other

# P4-03 transactions, expected_version, concurrent key and dispatch serialization.
from app.services.commands import execute,event,notify,expected,lock_resources
from app.core.auth import DomainError
from concurrent.futures import ThreadPoolExecutor
import threading,time

CFG=Settings(_env_file=None)

def test_p403_atomic_command_rollback_and_replay(mysql):
    with mysql.begin() as c: tid=ticket(c)
    def auth(c,p): return get_ticket(c,p,tid,lock=True)
    def change(c,p,t):
        expected(t,1)
        c.execute(update(tickets).where(tickets.c.id==tid).values(row_version=2,title='Changed'))
        e=event(c,p.id,'TEST_ATOMIC','p403',tid,after={'row_version':2})
        notify(c,100,tid,e,'TEST','Ticket updated')
        return 200,{'id':tid,'row_version':2}
    key=uuid.uuid4().hex
    with mysql.connect() as c: version=c.execute(select(state.c.version)).scalar_one()
    def fail(c,p,t): change(c,p,t); raise RuntimeError('fault after notification before commit')
    with pytest.raises(RuntimeError): execute(mysql,CFG,100,'test:'+str(tid),key,{'expected_version':1},auth,fail,ticket_ids=(tid,))
    with mysql.connect() as c:
        assert c.execute(select(tickets.c.row_version).where(tickets.c.id==tid)).scalar_one()==1
        assert c.execute(select(func.count()).select_from(events).where(events.c.ticket_id==tid)).scalar_one()==0
        assert c.execute(select(func.count()).select_from(idempotency).where(idempotency.c.key==key)).scalar_one()==0
        assert c.execute(select(state.c.version)).scalar_one()==version
    args=(mysql,CFG,100,'test:'+str(tid),key,{'expected_version':1},auth,change)
    first=execute(*args,ticket_ids=(tid,)); second=execute(*args,ticket_ids=(tid,))
    assert first==second==(200,{'id':tid,'row_version':2})
    with pytest.raises(DomainError) as error: execute(mysql,CFG,100,'test:'+str(tid),key,{'expected_version':2},auth,change,ticket_ids=(tid,))
    assert error.value.code=='IDEMPOTENCY_KEY_REUSED'
    with pytest.raises(DomainError) as error: execute(mysql,CFG,100,'test:'+str(tid),uuid.uuid4().hex,{},auth,change,ticket_ids=(tid,))
    assert error.value.code=='VERSION_CONFLICT'
    with mysql.connect() as c:
        assert c.execute(select(state.c.version)).scalar_one()==version+1
        assert c.execute(select(func.count()).select_from(notifications).where(notifications.c.ticket_id==tid)).scalar_one()==1

def test_p403_concurrent_same_key_and_current_authorization(mysql):
    with mysql.begin() as c: tid=ticket(c,requester_id=101); assignment(c,tid,technician_id=2)
    key=uuid.uuid4().hex
    entered=threading.Event()
    def auth(c,p): return get_ticket(c,p,tid,lock=True)
    def change(c,p,t):
        expected(t,1); entered.set(); time.sleep(.15)
        c.execute(update(tickets).where(tickets.c.id==tid).values(row_version=2))
        e=event(c,p.id,'CONCURRENT','p403',tid)
        return 200,{'id':tid,'event_id':e}
    def call(): return execute(mysql,CFG,102,'test:'+str(tid),key,{},auth,change,ticket_ids=(tid,))
    with ThreadPoolExecutor(2) as pool:
        a=pool.submit(call); assert entered.wait(3); b=pool.submit(call)
        assert a.result(6)==b.result(6)
    with mysql.begin() as c: c.execute(update(assignments).where(assignments.c.ticket_id==tid).values(ended_at=now()))
    with pytest.raises(DomainError) as error: call()
    assert error.value.status==404

def test_p403_dispatch_lock_serializes_distinct_tickets(mysql):
    entered=threading.Event(); acquired=threading.Event()
    def first():
        with mysql.begin() as c:
            c.execute(select(state).with_for_update()).all(); lock_resources(c,(),(2,1))
            entered.set(); assert not acquired.wait(.15)
    def second():
        assert entered.wait(3)
        with mysql.begin() as c:
            c.execute(select(state).with_for_update()).all(); lock_resources(c,(),(1,2)); acquired.set()
    with ThreadPoolExecutor(2) as pool:
        a=pool.submit(first); b=pool.submit(second); a.result(6); b.result(6)
    assert acquired.is_set()

# P4-04 workload arithmetic is checked at a fixed clock against actual assignment rows.
from app.services.resources import workload
from datetime import datetime,timezone

def keyed(h,key=None): return {**h,'Idempotency-Key':key or uuid.uuid4().hex}

def test_p404_workload_reservations_and_shift(conn):
    at=datetime(2026,11,6,3,0,tzinfo=timezone.utc)
    cfg=dict(timezone='Asia/Barnaul',weekdays=[4],start='09:00',end='17:00',leave_from=None,leave_to=None)
    conn.execute(update(technicians).where(technicians.c.id==3).values(available=True,capacity_minutes=120,max_active=4,availability_json=cfg))
    for status,remaining in [('ASSIGNED',30),('IN_PROGRESS',20),('WAITING_REQUESTER',15),('RESOLVED',0)]:
        tid=ticket(conn,ticket_status=status,remaining_minutes=remaining)
        assignment(conn,tid,technician_id=3)
    row=next(x for x in workload(conn,at) if x['technician_id']==3)
    assert (row['workload_minutes'],row['active_count'],row['residual_minutes'],row['slots'])==(65,3,55,1)
    row=next(x for x in workload(conn,datetime(2026,11,6,9,50,tzinfo=timezone.utc)) if x['technician_id']==3)
    assert row['horizon_minutes']==10 and row['overloaded'] and not row['eligible_for_new']
    conn.execute(update(technicians).where(technicians.c.id==3).values(capacity_minutes=50,max_active=2))
    row=next(x for x in workload(conn,at) if x['technician_id']==3)
    assert row['overloaded'] and row['residual_minutes']==row['slots']==0
    assert conn.execute(select(func.count()).select_from(assignments).where(assignments.c.technician_id==3,assignments.c.ended_at.is_(None))).scalar_one()==4

def test_p404_resource_apis_skills_auth_and_stale(client,mysql):
    manager=headers(client,'manager@helpdesk.demo'); tech=headers(client,'tech2@helpdesk.demo'); req=headers(client)
    assert client.get('/api/v1/technicians/workload',headers=req).status_code==403
    own_load=client.get('/api/v1/technicians/workload',headers=tech)
    assert own_load.status_code==200 and [x['technician_id'] for x in own_load.json()['items']]==[2]
    rows=client.get('/api/v1/technicians/workload',headers=manager).json()['items']
    row=next(x for x in rows if x['technician_id']==4)
    body={'expected_version':row['resource_version'],'capacity_minutes':0,'max_active':0,'reason':'Acceptance capacity update'}
    assert client.put('/api/v1/technicians/4/capacity',headers=keyed(tech),json=body).status_code==403
    h=keyed(manager)
    a=client.put('/api/v1/technicians/4/capacity',headers=h,json=body)
    assert a.status_code==200,a.text
    assert not a.json()['eligible_for_new']
    assert client.put('/api/v1/technicians/4/capacity',headers=h,json=body).json()==a.json()
    assert client.put('/api/v1/technicians/4/capacity',headers=keyed(manager),json=body).status_code==409
    version=a.json()['resource_version']
    skill={'expected_version':version,'skills':[{'skill_id':1,'level':4}],'reason':'Rubric checked by manager'}
    assert client.put('/api/v1/technicians/4/skills',headers=keyed(tech),json=skill).status_code==403
    result=client.put('/api/v1/technicians/4/skills',headers=keyed(manager),json=skill)
    assert result.status_code==200,result.text
    assert result.json()['skills'][0]['verified_by']==900
    skill['expected_version']=result.json()['resource_version']; skill['skills'][0]['skill_id']=99999
    assert client.put('/api/v1/technicians/4/skills',headers=keyed(manager),json=skill).status_code==422
    availability={'expected_version':1,'available':False,'timezone':'Asia/Barnaul','weekdays':[0,1,2,3,4],'start':'09:00','end':'17:00','reason':'Leave'}
    assert client.put('/api/v1/technicians/3/availability',headers=keyed(tech),json=availability).status_code==403
    availability['expected_version']=next(x for x in rows if x['technician_id']==2)['resource_version']
    response=client.put('/api/v1/technicians/2/availability',headers=keyed(tech),json=availability)
    assert response.status_code==200,response.text
    assert not response.json()['available']
    with mysql.connect() as c:
        assert c.execute(select(func.count()).select_from(jobs).where(jobs.c.type=='DISPATCH_WAKEUP')).scalar_one()>=3

def test_p404_policy_immutable_activation_and_permissions(client,mysql):
    manager=headers(client,'manager@helpdesk.demo'); admin=headers(client,'admin@helpdesk.demo')
    assert client.get('/api/v1/policies',headers=admin).status_code==403
    config=json.loads((APP_ROOT/'configs/policy-v1.json').read_text(encoding='utf-8')); config['version']='policy-acceptance-v2'
    data={'config':config,'reason':'Create immutable candidate'}
    assert client.post('/api/v1/policies',headers=keyed(admin),json=data).status_code==403
    h=keyed(manager)
    created=client.post('/api/v1/policies',headers=h,json=data)
    assert created.status_code==201,created.text
    assert client.post('/api/v1/policies',headers=h,json=data).json()==created.json()
    pid=created.json()['id']
    activated=client.post(f'/api/v1/policies/{pid}/activate',headers=keyed(manager),json={'expected_version':1,'reason':'Activate verified config'})
    assert activated.status_code==200,activated.text
    assert client.post(f'/api/v1/policies/{pid}/activate',headers=keyed(manager),json={'expected_version':2,'reason':'Try reactivate'}).status_code==409
    assert client.put(f'/api/v1/policies/{pid}',headers=keyed(manager),json=data).status_code in (404,405)
    with mysql.connect() as c:
        assert c.execute(select(policies.c.config_json).where(policies.c.id==1)).scalar_one()['version']=='policy-v1'
        assert c.execute(select(policies.c.status).where(policies.c.id==1)).scalar_one()=='RETIRED'
        assert c.execute(select(func.count()).select_from(policies).where(policies.c.status=='ACTIVE')).scalar_one()==1


# P4-05 HTTP/API transaction acceptance. Workers and inference are explicitly forbidden.
PAYLOAD={'title':'Lỗi kết nối mạng','description':'Máy cá nhân không mở được thư mục LAN.','impact':'LOW','urgency':'LOW'}

def test_p405_create_atomic_replay_critical_and_scopes(client,mysql,monkeypatch):
    import app.nlp.encoder
    monkeypatch.setattr(app.nlp.encoder,'load_encoder',lambda *a,**k:pytest.fail('No inference in P4'),raising=False)
    req=headers(client); sup=headers(client,'supervisor@helpdesk.demo')
    h=keyed(req)
    response=client.post('/api/v1/tickets',headers=h,json=PAYLOAD)
    assert response.status_code==201,response.text
    data=response.json(); tid=data['id']
    assert data['requester_id']==100 and data['ticket_status']=='OPEN' and data['dispatch_status']=='PENDING_ANALYSIS' and data['assignment'] is None
    assert client.post('/api/v1/tickets',headers=h,json=PAYLOAD).json()==data
    assert client.post('/api/v1/tickets',headers=h,json={**PAYLOAD,'title':'Different'}).status_code==409
    assert client.post('/api/v1/tickets',headers=keyed(req),json={**PAYLOAD,'requester_id':101}).status_code==422
    assert client.post('/api/v1/tickets',headers=req,json=PAYLOAD).status_code==422
    for email in ('admin@helpdesk.demo','manager@helpdesk.demo','tech3@helpdesk.demo'):
        auth=headers(client,email)
        assert client.get(f'/api/v1/tickets/{tid}',headers=auth).status_code==404
    assert client.get(f'/api/v1/tickets/{tid}',headers=sup).status_code==200
    assert client.get('/api/v1/tickets?page_size=101',headers=req).status_code==422
    assert all(x['requester_id']==100 for x in client.get('/api/v1/tickets?mine=true',headers=req).json()['items'])
    with mysql.connect() as c:
        assert c.execute(select(func.count()).select_from(jobs).where(jobs.c.entity_id==tid,jobs.c.type=='NLP_ANALYZE',jobs.c.status=='PENDING')).scalar_one()==1
        assert c.execute(select(func.count()).select_from(events).where(events.c.ticket_id==tid,events.c.type=='CREATED')).scalar_one()==1
        assert c.execute(select(func.count()).select_from(analyses).where(analyses.c.ticket_id==tid)).scalar_one()==0
    critical=client.post('/api/v1/tickets',headers=keyed(req),json={**PAYLOAD,'impact':'HIGH','urgency':'HIGH'})
    assert critical.status_code==201
    ct=critical.json()['id']
    with mysql.connect() as c:
        assert c.execute(select(reviews.c.blocker).where(reviews.c.ticket_id==ct,reviews.c.reason_code=='CRITICAL')).scalar_one()
        assert c.execute(select(func.count()).select_from(notifications).where(notifications.c.ticket_id==ct,notifications.c.kind=='CRITICAL')).scalar_one()>=1

def test_p405_supplement_revision_analysis_history_and_stale(client,mysql):
    req=headers(client)
    original=client.post('/api/v1/tickets',headers=keyed(req),json=PAYLOAD).json(); tid=original['id']
    with mysql.begin() as c:
        aid=c.execute(insert(analyses).values(ticket_id=tid,input_revision=1,config_hash='f'*64,versions_json={'reference':'frozen'},raw_result_json={'category':'NETWORK'})).inserted_primary_key[0]
        c.execute(update(tickets).where(tickets.c.id==tid).values(current_analysis_id=aid,validated_revision=1,validated_by=901,validated_at=now(),effective_data_hash='a'*64))
    payload={'expected_version':1,'description':'Thông tin LAN mới đã kiểm tra','reason':'Bổ sung lỗi cụ thể'}
    h=keyed(req)
    changed=client.post(f'/api/v1/tickets/{tid}/supplements',headers=h,json=payload)
    assert changed.status_code==200,changed.text
    assert changed.json()['input_revision']==changed.json()['row_version']==2
    assert client.post(f'/api/v1/tickets/{tid}/supplements',headers=h,json=payload).json()==changed.json()
    assert client.post(f'/api/v1/tickets/{tid}/supplements',headers=keyed(req),json=payload).status_code==409
    assert client.post(f'/api/v1/tickets/{tid}/supplements',headers=keyed(req),json={**payload,'category_id':1}).status_code==422
    with mysql.connect() as c:
        t=c.execute(select(tickets).where(tickets.c.id==tid)).mappings().one()
        assert t['current_analysis_id'] is None and t['validated_revision'] is None and t['effective_data_hash'] is None
        assert c.execute(select(analyses.c.raw_result_json).where(analyses.c.id==aid)).scalar_one()=={'category':'NETWORK'}
        assert c.execute(select(func.count()).select_from(jobs).where(jobs.c.entity_id==tid,jobs.c.type=='NLP_ANALYZE')).scalar_one()==2
    assert client.get(f'/api/v1/tickets/{tid}',headers=req).json()['due_at']==original['due_at']

def test_p405_after_assignment_supplement_and_internal_filter(client,mysql):
    req=headers(client); sup=headers(client,'supervisor@helpdesk.demo')
    original=client.post('/api/v1/tickets',headers=keyed(req),json=PAYLOAD).json(); tid=original['id']
    with mysql.begin() as c:
        c.execute(update(tickets).where(tickets.c.id==tid).values(ticket_status='ASSIGNED',dispatch_status='ASSIGNED',remaining_minutes=40))
        aid=assignment(c,tid,technician_id=3)
    p={'expected_version':1,'description':'Bổ sung sau giao giữ chủ','reason':'Trao đổi'}
    default=client.post(f'/api/v1/tickets/{tid}/supplements',headers=keyed(req),json=p)
    assert default.status_code==200 and default.json()['mode']=='COMMENT'
    assert default.json()['input_revision']==1
    p.update(expected_version=2,mode='INPUT',urgency='HIGH')
    changed=client.post(f'/api/v1/tickets/{tid}/supplements',headers=keyed(sup),json=p)
    assert changed.status_code==200,changed.text
    assert changed.json()['owner_preserved']
    with mysql.connect() as c:
        assert c.execute(select(assignments.c.id).where(assignments.c.ticket_id==tid,assignments.c.ended_at.is_(None))).scalar_one()==aid
        assert c.execute(select(tickets.c.remaining_minutes).where(tickets.c.id==tid)).scalar_one()==40
        assert c.execute(select(reviews.c.reason_code).where(reviews.c.ticket_id==tid)).scalar_one()=='DATA_CHANGED_AFTER_ASSIGNMENT'
        v=c.execute(select(state.c.version)).scalar_one()
    secret='INTERNAL private diagnosis do not expose'
    assert client.post(f'/api/v1/tickets/{tid}/comments',headers=keyed(req),json={'body':secret,'visibility':'INTERNAL'}).status_code==403
    h=keyed(sup)
    internal=client.post(f'/api/v1/tickets/{tid}/comments',headers=h,json={'body':secret,'visibility':'INTERNAL'})
    assert internal.status_code==201
    assert client.post(f'/api/v1/tickets/{tid}/comments',headers=h,json={'body':secret,'visibility':'INTERNAL'}).json()==internal.json()
    assert client.post(f'/api/v1/tickets/{tid}/comments',headers=keyed(sup),json={'body':'Public update'}).status_code==201
    for path in (f'/api/v1/tickets/{tid}',f'/api/v1/tickets/{tid}/comments',f'/api/v1/tickets/{tid}/events'):
        response=client.get(path,headers=req)
        assert response.status_code==200 and secret not in response.text and 'COMMENT_INTERNAL' not in response.text
    assert secret in client.get(f'/api/v1/tickets/{tid}',headers=sup).text
    with mysql.connect() as c: assert c.execute(select(state.c.version)).scalar_one()==v

def test_p405_create_job_event_notification_failures_rollback(client,mysql,monkeypatch):
    import app.services.tickets as service
    req=headers(client)
    with mysql.connect() as c:
        before={t:c.execute(select(func.count()).select_from(t)).scalar_one() for t in (tickets,jobs,events,notifications,idempotency,state)}
        v=c.execute(select(state.c.version)).scalar_one()
    original=service.notify
    def fault(*a,**kw):
        original(*a,**kw)
        raise RuntimeError('injected failure before commit')
    monkeypatch.setattr(service,'notify',fault)
    with pytest.raises(RuntimeError): client.post('/api/v1/tickets',headers=keyed(req),json=PAYLOAD)
    with mysql.connect() as c:
        assert before=={t:c.execute(select(func.count()).select_from(t)).scalar_one() for t in before}
        assert c.execute(select(state.c.version)).scalar_one()==v


def test_p401_no_schema_drift_and_seed_preserves_management(conn):
    from alembic.migration import MigrationContext
    from alembic.autogenerate import compare_metadata
    diffs=compare_metadata(MigrationContext.configure(conn),metadata)
    assert not diffs,str(diffs)
    old=conn.execute(select(users.c.password_hash).where(users.c.id==100)).scalar_one()
    conn.execute(update(technicians).where(technicians.c.id==1).values(capacity_minutes=17))
    conn.execute(technician_skills.delete().where(technician_skills.c.technician_id==1))
    conn.execute(user_roles.delete().where(user_roles.c.user_id==902))
    seed(conn,'new-password-must-not-overwrite')
    assert conn.execute(select(users.c.password_hash).where(users.c.id==100)).scalar_one()==old
    assert conn.execute(select(technicians.c.capacity_minutes).where(technicians.c.id==1)).scalar_one()==17
    assert conn.execute(select(func.count()).select_from(technician_skills).where(technician_skills.c.technician_id==1)).scalar_one()==0
    assert conn.execute(select(func.count()).select_from(user_roles).where(user_roles.c.user_id==902)).scalar_one()==0

def test_p403_key_case_retention_and_policy_key_scope(mysql):
    uid=900;op='test:retention:'+uuid.uuid4().hex
    def auth(c,p): return None
    def mutate(c,p,_):
        eid=event(c,p.id,'RETENTION_TEST','p403')
        return 200,{'event_id':eid}
    a=execute(mysql,CFG,uid,op,'CaseKey',{},auth,mutate)
    b=execute(mysql,CFG,uid,op,'casekey',{},auth,mutate)
    assert a!=b
    assert execute(mysql,CFG,uid,op,'CaseKey',{},auth,mutate)==a
    with mysql.begin() as c: c.execute(update(idempotency).where(idempotency.c.operation==op).values(expires_at=now()-timedelta(seconds=1)))
    fresh=execute(mysql,CFG,uid,op,'CaseKey',{},auth,mutate)
    assert fresh!=a
    with pytest.raises(DomainError): execute(mysql,CFG,uid,op,' CaseKey',{},auth,mutate)

def test_p402_expired_token_and_wrong_signature(client,mysql):
    import jwt
    with mysql.connect() as c: p=principal(c,100)
    cfg=client.app.state.settings
    expired=jwt.encode({'sub':'100','iat':now()-timedelta(hours=2),'exp':now()-timedelta(hours=1),'iss':'helpdesk','aud':'helpdesk-api'},cfg.jwt_secret.get_secret_value(),algorithm='HS256')
    assert client.get('/api/v1/users/me',headers={'Authorization':'Bearer '+expired}).status_code==401
    wrong=token_for(p,Settings(_env_file=None,jwt_secret='different-secret-with-at-least-32-characters'))
    assert client.get('/api/v1/users/me',headers={'Authorization':'Bearer '+wrong}).status_code==401

def test_p404_invalid_timezone_and_self_verification(client,mysql):
    manager=headers(client,'manager@helpdesk.demo')
    bad={'expected_version':1,'available':True,'timezone':'No/Such_Timezone','weekdays':[0],'start':'09:00','end':'17:00','reason':'Check input validation'}
    assert client.put('/api/v1/technicians/1/availability',headers=keyed(manager),json=bad).status_code==422
    tech=headers(client,'requester2@helpdesk.demo')
    with mysql.begin() as c: c.execute(insert(user_roles).values(user_id=101,role_code='IT_MANAGER'))
    try:
        with mysql.connect() as c: version=c.execute(select(technicians.c.resource_version).where(technicians.c.id==1)).scalar_one()
        result=client.put('/api/v1/technicians/1/skills',headers=keyed(tech),json={'expected_version':version,'skills':[{'skill_id':1,'level':5}],'reason':'Self claim'})
        assert result.status_code==403 and result.json()['error']['code']=='CANNOT_SELF_VERIFY'
    finally:
        with mysql.begin() as c: c.execute(user_roles.delete().where(user_roles.c.user_id==101,user_roles.c.role_code=='IT_MANAGER'))

def test_p405_original_requirements_archived_on_input_change(client,mysql):
    req=headers(client)
    tid=client.post('/api/v1/tickets',headers=keyed(req),json=PAYLOAD).json()['id']
    with mysql.begin() as c:
        c.execute(insert(required_skills).values(ticket_id=tid,input_revision=1,skill_id=1,min_level=3,mandatory=True,importance=1.5,source='MANUAL',evidence='Previous verified requirement'))
    response=client.post(f'/api/v1/tickets/{tid}/supplements',headers=keyed(req),json={'expected_version':1,'title':'Input mới','reason':'Bổ sung'})
    assert response.status_code==200,response.text
    with mysql.connect() as c:
        before=c.execute(select(events.c.before_after_json).where(events.c.ticket_id==tid,events.c.type=='INPUT_SUPPLEMENTED')).scalar_one()['before']
        assert before['required_skills'][0]['importance']==1.5 and before['required_skills'][0]['skill_id']==1

