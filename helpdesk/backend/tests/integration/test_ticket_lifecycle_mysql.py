"""P6-01 MySQL/API lifecycle invariants; all writes use disposable owned schemas."""
from datetime import timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Barrier, Thread
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event as sql_event, func, insert, select, update, delete

from app.main import create_app
from app.models import (assignments, comments, events, idempotency, jobs, notifications, now,
    reviews, state, technicians, tickets, user_roles, users)
from app.modules.resources.queries import workload
from app.modules.tickets import repository
from app.modules.tickets.schemas import ConfirmInformation
from app.modules.tickets.service import LifecycleService
from app.modules.dispatch.service import DispatchService
from app.platform.config import Settings
from app.shared.errors import DomainError
from test_dispatch_mysql import manual_ticket, mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate, only_one_tech

SETTINGS = Settings(_env_file=None,jwt_secret='p6-01-test-secret-with-at-least-32-characters')


def journal(phase,**fields):
    with (Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])/'lifecycle-events.jsonl').open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(dict(phase=phase,**fields),default=str)+'\n')


@pytest.fixture
def client(mysql):
    app = create_app(SETTINGS)
    app.state.database.engine = mysql[0]
    with TestClient(app) as value:yield value


def headers(client,email='requester2@helpdesk.demo'):
    response = client.post('/api/v1/auth/token',json={'email':email,'password':'P5-dispatch-test-only-password'})
    assert response.status_code == 200,response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}


def post(client,tid,action,payload,*,h=None,key=None):
    h = dict(h or headers(client))
    h['Idempotency-Key'] = key or uuid.uuid4().hex
    return client.post(f'/api/v1/tickets/{tid}/{action}',headers=h,json=payload)


def fresh_ticket(engine,**kwargs):
    at = now().replace(tzinfo=timezone.utc)
    tid = manual_ticket(engine,created=at-timedelta(hours=1),due=at+timedelta(hours=8),**kwargs)
    with engine.begin() as c:
        c.execute(update(tickets).where(tickets.c.id == tid).values(validated_at=now()-timedelta(minutes=5)))
    return tid


def owned(engine,*,status='ASSIGNED',accepted=None,requester=100,minutes=30):
    tid = fresh_ticket(engine,minutes=minutes)
    if accepted is None:accepted = status != 'ASSIGNED'
    with engine.begin() as c:
        pid = c.execute(select(tickets.c.policy_version_id).where(tickets.c.id == tid)).scalar_one()
        at = now()-timedelta(hours=1)
        aid = c.execute(insert(assignments).values(ticket_id=tid,technician_id=1,source='MANUAL',assigned_by=901,
            reason='Validated lifecycle fixture',policy_version_id=pid,input_revision=1,resource_version=1,
            assigned_at=at,accepted_at=at if accepted else None)).inserted_primary_key[0]
        c.execute(update(tickets).where(tickets.c.id == tid).values(requester_id=requester,ticket_status=status,
            dispatch_status='ASSIGNED',remaining_minutes=0 if status=='RESOLVED' else minutes,
            solution='Prior solution' if status=='RESOLVED' else None,resolved_at=at if status=='RESOLVED' else None))
    return tid,aid


def row(engine,tid):
    with engine.connect() as c:return dict(c.execute(select(tickets).where(tickets.c.id == tid)).mappings().one())


def assignment(engine,aid):
    with engine.connect() as c:return dict(c.execute(select(assignments).where(assignments.c.id == aid)).mappings().one())


def load(engine):
    with engine.connect() as c:return next(r for r in workload(c) if r['technician_id'] == 1)


def test_p703_reopen_endpoint_is_202_and_closed_request_is_409(mysql,client):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED',requester=101)
    result=post(client,tid,'reopen',dict(expected_version=3,reason='Still failing'))
    assert result.status_code==202 and result.json()['requested_at']
    assert post(client,tid,'confirm-close',dict(expected_version=4)).status_code==409
    closed,_=owned(engine,status='CLOSED',requester=101)
    assert post(client,closed,'reopen',dict(expected_version=3,reason='Still failing')).status_code==409


@pytest.mark.parametrize('pure_technician', [False, True])
def test_p603_assigned_pagination_and_identity_not_requester_scope(mysql, client, pure_technician):
    engine, _ = mysql
    if pure_technician:
        with engine.begin() as c:
            c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'REQUESTER'))
    expected_ids = [owned(engine, requester=100)[0] for _ in range(11)]
    own_only, aid = owned(engine, requester=101)
    with engine.begin() as c:
        c.execute(update(assignments).where(assignments.c.id == aid).values(technician_id=2))
    h = headers(client)
    me = client.get('/api/v1/users/me', headers=h).json()
    assert ('ticket.read_own' in me['permissions']) is not pure_technician
    assert 'ticket.read_assigned' in me['permissions']
    pages = [client.get(f'/api/v1/tickets?assigned=true&page={page}&page_size=10', headers=h).json()
             for page in (1, 2)]
    assert [len(page['items']) for page in pages] == [10, 1]
    assert all(page['total'] == 11 for page in pages)
    assert {t['id'] for page in pages for t in page['items']} == set(expected_ids)
    assert own_only not in {t['id'] for page in pages for t in page['items']}
    resources = client.get('/api/v1/technicians/workload', headers=h).json()['items']
    assert len(resources) == 1 and resources[0]['user_id'] == me['id'] == 101
    assert resources[0]['technician_id'] == 1
    detail = client.get(f'/api/v1/tickets/{expected_ids[0]}', headers=h).json()
    assert detail['assignment']['technician_id'] == resources[0]['technician_id']
    assert client.get(f'/api/v1/tickets/{own_only}', headers=h).status_code == (404 if pure_technician else 200)
    journal('p603_assigned_scope', pure_technician=pure_technician, count=11, pages=[10, 1], own_not_assigned_excluded=True)


@pytest.mark.parametrize('action', ['accept', 'start', 'progress', 'resolve'])
@pytest.mark.parametrize('change', ['owner', 'role', 'account'])
def test_p603_current_authority_denies_new_and_cached_commands_even_when_own(mysql, client, action, change):
    engine, _ = mysql
    status = 'ASSIGNED' if action in ('accept', 'start') else 'IN_PROGRESS'
    tid, aid = owned(engine, status=status, accepted=action != 'accept', requester=101)
    payload = {'expected_version': 3}
    if action == 'progress':
        payload['remaining_minutes'] = 32
    if action == 'resolve':
        payload['solution'] = 'Verified synthetic solution'
    h, key = headers(client), uuid.uuid4().hex
    assert post(client, tid, action, payload, h=h, key=key).status_code == 200
    with engine.begin() as c:
        c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
        if change == 'owner':
            previous = assignment(engine, aid)
            c.execute(update(assignments).where(assignments.c.id == aid).values(ended_at=now(), end_reason='P603_FIXTURE_REASSIGN'))
            c.execute(insert(assignments).values(ticket_id=tid, technician_id=2, source='MANUAL', assigned_by=901,
                reason='P6-03 current-owner fixture', policy_version_id=previous['policy_version_id'], input_revision=1, resource_version=1))
            c.execute(update(tickets).where(tickets.c.id == tid).values(ticket_status='ASSIGNED', row_version=5))
        elif change == 'role':
            c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'TECHNICIAN'))
        else:
            c.execute(update(users).where(users.c.id == 101).values(is_active=False))
        c.execute(update(state).values(version=state.c.version + 1))
    before = frozen(engine)
    for retry_key in (key, uuid.uuid4().hex):
        assert post(client, tid, action, payload, h=h, key=retry_key).status_code == (401 if change == 'account' else 403)
        assert frozen(engine) == before
    assert client.get(f'/api/v1/tickets/{tid}', headers=h).status_code == (401 if change == 'account' else 200)
    if change != 'account':
        assigned = client.get('/api/v1/tickets?assigned=true&page_size=100', headers=h).json()
        if change == 'owner':
            assert tid not in {item['id'] for item in assigned['items']}
    journal('p603_current_authority', action=action, change=change, own_read_survives=change != 'account', cached_and_new_denied=True)


def test_p603_waiting_progress_never_resumes(mysql, client):
    engine, _ = mysql
    tid, aid = owned(engine, status='WAITING_REQUESTER')
    owner, deadline = assignment(engine, aid), row(engine, tid)['due_at']
    response = post(client, tid, 'progress', {'expected_version': 3, 'remaining_minutes': 45})
    assert response.status_code == 200
    assert row(engine, tid)['ticket_status'] == 'WAITING_REQUESTER'
    assert row(engine, tid)['remaining_minutes'] == 45 and row(engine, tid)['due_at'] == deadline
    assert assignment(engine, aid) == owner
    assert load(engine)['workload_minutes'] >= 45
    assert post(client, tid, 'resolve', {'expected_version': 4, 'solution': 'Must not resolve while waiting'}).status_code == 409
    journal('p603_waiting_progress', ticket_id=tid, state_preserved=True, reservation_preserved=True)


@pytest.mark.parametrize('job_status', ['PENDING', 'RUNNING', 'RETRY', 'FAILED', 'DONE'])
def test_requester_projection_is_current_revision_allowlist(mysql, client, job_status):
    engine, _ = mysql
    tid, aid = owned(engine, status='RESOLVED')
    other, _ = owned(engine, requester=101)
    with engine.begin() as c:
        c.execute(update(tickets).where(tickets.c.id == tid).values(input_revision=2))
        for entity, revision, status, kind in ((tid, 2, job_status, 'NLP_ANALYZE'),
                (tid, 1, 'FAILED', 'NLP_ANALYZE'), (other, 2, 'RUNNING', 'NLP_ANALYZE'),
                (tid, 2, 'FAILED', 'DISPATCH_WAKEUP')):
            c.execute(insert(jobs).values(type=kind, entity_id=entity, input_revision=revision,
                dedupe_key=uuid.uuid4().hex, status=status, last_error='PRIVATE_TECHNICAL_SECRET',
                lease_owner='PRIVATE_LEASE', attempt_count=2))
        for entity, revision, reason in ((tid, 2, 'INCOMPLETE_INFO'), (tid, 2, 'NO_CAPACITY'),
                (tid, 2, 'NLP_ERROR'), (tid, 1, 'CRITICAL'), (other, 2, 'REOPEN_REQUEST'),
                (tid, 2, 'PRIVATE_REASON')):
            c.execute(insert(reviews).values(ticket_id=entity, input_revision=revision,
                reason_code=reason, blocker=True, dedupe_key=uuid.uuid4().hex,
                resolution_json={'private':'PRIVATE_REVIEW_SECRET'}, owner_supervisor_id=901))
        c.execute(insert(comments).values(ticket_id=tid, author_id=901, visibility='INTERNAL', body='PRIVATE_INTERNAL_SECRET'))
        c.execute(insert(comments).values(ticket_id=tid, author_id=901, visibility='PUBLIC_TO_REQUESTER', body='Public question'))
    h = headers(client, 'requester@helpdesk.demo')
    response = client.get(f'/api/v1/tickets/{tid}', headers=h)
    assert response.status_code == 200
    body = response.json()
    progress = body['requester_progress']
    assert set(progress) == {'analysis_job','reviews','pending_reopen','can_confirm_close','reopen_request'}
    assert progress['reopen_request'] is None
    assert progress['analysis_job']['status'] == job_status
    assert progress['analysis_job']['input_revision'] == 2
    assert set(progress['analysis_job']) == {'status','input_revision','created_at','finished_at'}
    assert {r['kind'] for r in progress['reviews']} == {'INFORMATION_REQUIRED','WAITING_FOR_RESOURCES','REVIEW_REQUIRED'}
    for review in progress['reviews']:
        assert set(review) == {'id','kind','status','message','created_at','requested_at'}
        assert review['created_at'].endswith(('Z','+00:00'))
    assert progress['can_confirm_close'] and not progress['pending_reopen']
    assert body['assignment']['id'] == aid and body['assignment']['accepted_at']
    assert set(body['assignment']) == {'id','technician_id','assigned_at','accepted_at'}
    assert [comment['body'] for comment in body['comments']] == ['Public question']
    assert all(field not in body for field in ('current_analysis_id','effective_data_hash','validated_by','policy_version_id'))
    assert 'PRIVATE_' not in response.text
    listing = client.get('/api/v1/tickets?mine=true&page=1&page_size=100', headers=h).json()
    assert other not in {item['id'] for item in listing['items']}
    assert next(item for item in listing['items'] if item['id'] == tid)['requester_progress'] == progress
    assert client.get(f'/api/v1/tickets/{other}', headers=h).status_code == 404
    assert client.get(f'/api/v1/tickets/{other}/comments', headers=h).status_code == 404
    assert client.get(f'/api/v1/tickets/{other}/events', headers=h).status_code == 404
    assert client.post(f'/api/v1/tickets/{tid}/comments', headers={**h, 'Idempotency-Key':uuid.uuid4().hex},
        json={'body':'Forbidden note','visibility':'INTERNAL'}).status_code == 403
    journal('requester_projection', job_status=job_status, current_revision=2, own=True,
        cross_account_404=True, internal_filtered=True, allowlist=True)


def test_requester_pending_reopen_projection_matches_command_guard(mysql, client):
    engine, _ = mysql
    tid, _ = owned(engine, status='RESOLVED')
    h = headers(client, 'requester@helpdesk.demo')
    with engine.begin() as c:
        c.execute(update(tickets).where(tickets.c.id == tid).values(input_revision=2))
        c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='REOPEN_REQUEST',
            blocker=True, status='IN_REVIEW', dedupe_key=uuid.uuid4().hex, requested_at=now(),
            resolution_json={'private':'PRIVATE_REOPEN_SECRET'}))
    body = client.get(f'/api/v1/tickets/{tid}', headers=h).json()
    assert body['requester_progress']['pending_reopen']
    assert not body['requester_progress']['can_confirm_close']
    assert body['requester_progress']['reviews'][0]['kind'] == 'PENDING_REOPEN'
    before = frozen(engine)
    assert post(client, tid, 'confirm-close', {'expected_version':3}, h=h).status_code == 409
    assert before == frozen(engine)


def test_requester_projection_has_no_job_or_assignment_from_other_ticket(mysql, client):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    other, _ = owned(engine)
    with engine.begin() as c:
        c.execute(insert(jobs).values(type='NLP_ANALYZE', entity_id=other, input_revision=1,
            dedupe_key=uuid.uuid4().hex, status='RUNNING'))
    h = headers(client, 'requester@helpdesk.demo')
    body = client.get(f'/api/v1/tickets/{tid}', headers=h).json()
    assert body['assignment'] is None and body['requester_progress']['analysis_job'] is None
    assert not body['requester_progress']['can_confirm_close']
    for email in ('manager@helpdesk.demo','admin@helpdesk.demo'):
        assert client.get(f'/api/v1/tickets/{tid}', headers=headers(client,email)).status_code == 404


def frozen(engine):
    with engine.connect() as c:
        return {t.name:[tuple(r) for r in c.execute(select(t).order_by(*t.primary_key.columns))]
                for t in (tickets,assignments,events,notifications,comments,reviews,jobs,state,idempotency)}


def test_accept_separate_start_and_full_wait_information_cycle(mysql,client):
    engine,_ = mysql
    only_one_tech(engine)
    tid,aid = owned(engine)
    h,requester = headers(client),headers(client,'requester@helpdesk.demo')
    original,original_owner = row(engine,tid),assignment(engine,aid)
    initial_load = load(engine)
    assert post(client,tid,'start',{'expected_version':3},h=h).status_code == 409
    response = post(client,tid,'accept',{'expected_version':3},h=h)
    assert response.status_code == 200 and response.json()['ticket_status'] == 'ASSIGNED'
    accepted = assignment(engine,aid)['accepted_at']
    assert accepted is not None and load(engine)['workload_minutes'] == initial_load['workload_minutes']
    response = post(client,tid,'start',{'expected_version':4},h=h)
    assert response.status_code == 200 and response.json()['ticket_status'] == 'IN_PROGRESS'
    assert post(client,tid,'request-info',{'expected_version':5,'reason':'Need reproduction details',
        'question':'Please provide the public error code.'},h=h).status_code == 200
    waiting,owner_before,load_before = row(engine,tid),assignment(engine,aid),load(engine)
    assert waiting['ticket_status'] == 'WAITING_REQUESTER'
    response = client.post(f'/api/v1/tickets/{tid}/comments',headers={**requester,'Idempotency-Key':uuid.uuid4().hex},
        json={'body':'The error code is NET-01.','visibility':'PUBLIC_TO_REQUESTER'})
    assert response.status_code == 201
    assert row(engine,tid)['ticket_status'] == 'WAITING_REQUESTER'
    assert post(client,tid,'start',{'expected_version':6},h=h).status_code == 409
    assert post(client,tid,'progress',{'expected_version':6,'remaining_minutes':30,'confirm_information':True},h=h).status_code == 422
    result = post(client,tid,'confirm-information',{'expected_version':6,'reason':'I checked the supplied information.'},h=h)
    assert result.status_code == 200 and result.json()['ticket_status'] == 'IN_PROGRESS'
    resumed = row(engine,tid)
    assert resumed['row_version'] == 7 and resumed['remaining_minutes'] == waiting['remaining_minutes']
    assert resumed['due_at'] == waiting['due_at'] == original['due_at']
    assert assignment(engine,aid) == owner_before and owner_before['accepted_at'] == accepted
    after_load = load(engine)
    for field in ('workload_minutes','active_count','slots','residual_minutes'):
        assert after_load[field] == load_before[field],field
    assert original_owner['technician_id'] == owner_before['technician_id']
    with engine.connect() as c:
        audit = c.execute(select(events).where(events.c.ticket_id == tid,events.c.type == 'INFORMATION_CONFIRMED')).mappings().one()
        assert audit['reason'] == 'I checked the supplied information.'
    journal('wait_confirm_cycle',ticket_id=tid,assignment_id=aid,accepted_at=accepted,
        load_before=load_before['workload_minutes'],load_after=after_load['workload_minutes'],
        slots_before=load_before['slots'],slots_after=after_load['slots'],deadline_preserved=True,assignment_unchanged=True)


def test_progress_actual_overload_then_resolve_close_and_attempt_history(mysql,client):
    engine,_ = mysql
    only_one_tech(engine,capacity=60,slots=2)
    tid,aid = owned(engine,status='IN_PROGRESS')
    h,requester = headers(client),headers(client,'requester@helpdesk.demo')
    deadline,old_owner = row(engine,tid)['due_at'],assignment(engine,aid)
    response = post(client,tid,'progress',{'expected_version':3,'remaining_minutes':150,'note':'Actual work larger than estimated'},h=h)
    assert response.status_code == 200 and response.json()['warnings'] == ['OVERLOAD']
    assert row(engine,tid)['remaining_minutes'] == 150 and assignment(engine,aid) == old_owner
    overloaded = load(engine)
    assert overloaded['workload_minutes'] == 150 and overloaded['overloaded'] and overloaded['residual_minutes'] == 0
    assert post(client,tid,'progress',{'expected_version':4,'remaining_minutes':-1},h=h).status_code == 422
    assert post(client,tid,'resolve',{'expected_version':4,'solution':'   '},h=h).status_code == 422
    response = post(client,tid,'resolve',{'expected_version':4,'solution':'Replaced the faulty connection and verified recovery.'},h=h)
    assert response.status_code == 200 and response.json()['ticket_status'] == 'RESOLVED'
    resolved = row(engine,tid)
    assert resolved['solution'] and resolved['resolved_at'] and resolved['remaining_minutes'] == 0 and resolved['due_at'] == deadline
    assert assignment(engine,aid) == old_owner
    released = load(engine)
    assert released['workload_minutes'] == 0 and released['active_count'] == 0 and released['slots'] == 2
    with engine.connect() as c:
        evt = c.execute(select(events).where(events.c.ticket_id == tid,events.c.type == 'RESOLVED')).mappings().one()
        attempt = evt['before_after_json']['after']['resolution_attempt']
        assert attempt['attempt_no'] == resolved['attempt_no'] and attempt['solution'] == resolved['solution']
        assert c.execute(select(jobs.c.id).where(jobs.c.dedupe_key == f'lifecycle-event:{evt["id"]}')).scalar_one()
    response = post(client,tid,'confirm-close',{'expected_version':5},h=requester)
    assert response.status_code == 200
    closed = row(engine,tid)
    assert closed['ticket_status'] == 'CLOSED' and closed['dispatch_status'] == 'FINISHED' and closed['closed_at']
    assert closed['resolved_at'] == resolved['resolved_at'] and closed['solution'] == resolved['solution'] and closed['due_at'] == deadline
    assert assignment(engine,aid)['ended_at'] and assignment(engine,aid)['end_reason'] == 'CLOSED'
    journal('progress_resolve_close',ticket_id=tid,overload_load=150,resolved_load=0,resolved_active=0,
        slots_released=2,assignment_preserved_until_close=True,attempt_event=True)


@pytest.mark.parametrize('action',['accept','start','progress','resolve','confirm-information','confirm-close'])
@pytest.mark.parametrize('email',['supervisor@helpdesk.demo','manager@helpdesk.demo','admin@helpdesk.demo'])
def test_no_default_staff_processing_or_close_authority(mysql,client,action,email):
    engine,_ = mysql
    statuses = {'accept':'ASSIGNED','start':'ASSIGNED','progress':'IN_PROGRESS','resolve':'IN_PROGRESS',
                'confirm-information':'WAITING_REQUESTER','confirm-close':'RESOLVED'}
    tid,_ = owned(engine,status=statuses[action],accepted=action != 'accept')
    payload = {'expected_version':3}
    if action == 'progress':payload['remaining_minutes'] = 20
    if action == 'resolve':payload['solution'] = 'Should not be allowed'
    if action == 'confirm-information':payload['reason'] = 'Should not be allowed'
    before = frozen(engine)
    assert post(client,tid,action,payload,h=headers(client,email)).status_code in (403,404)
    assert frozen(engine) == before


@pytest.mark.parametrize('action,payload',[('accept',{}),('start',{}),
    ('progress',{'remaining_minutes':20}),('request-info',{'reason':'Need data','question':'Provide code'}),('resolve',{'solution':'Fixed'}),
    ('confirm-information',{'reason':'Confirmed'}),('confirm-close',{})])
def test_wrong_source_state_and_stale_version_are_atomic(mysql,client,action,payload):
    engine,_ = mysql
    tid,_ = owned(engine,status='IN_PROGRESS')
    h = headers(client,'requester@helpdesk.demo' if action=='confirm-close' else 'requester2@helpdesk.demo')
    if action in ('resolve','request-info','progress'):
        invalid = 'RESOLVED' if action=='progress' else 'WAITING_REQUESTER'
        with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id == tid).values(ticket_status=invalid))
    before = frozen(engine)
    assert post(client,tid,action,{'expected_version':2,**payload},h=h).status_code == 409
    assert post(client,tid,action,{'expected_version':3,**payload},h=h).status_code == 409
    assert frozen(engine) == before


@pytest.mark.parametrize('action',['accept','start','progress','request-info','resolve','confirm-information'])
def test_same_key_replay_after_state_change_and_payload_reuse(mysql,client,action):
    engine,_ = mysql
    status = 'ASSIGNED' if action in ('accept','start') else 'WAITING_REQUESTER' if action=='confirm-information' else 'IN_PROGRESS'
    tid,_ = owned(engine,status=status,accepted=action!='accept')
    payload = {'expected_version':3}
    if action=='progress':payload.update(remaining_minutes=31,note='Verified actual remaining')
    elif action=='request-info':payload.update(reason='Need data',question='Please provide the code.')
    elif action=='resolve':payload['solution'] = 'Fixed and verified'
    elif action=='confirm-information':payload['reason'] = 'Information now complete'
    key = uuid.uuid4().hex
    h = headers(client)
    first = post(client,tid,action,payload,h=h,key=key)
    assert first.status_code == 200,first.text
    before = frozen(engine)
    replay = post(client,tid,action,payload,h=h,key=key)
    assert replay.status_code == 200 and replay.json() == first.json() and frozen(engine) == before
    assert post(client,tid,action,{**payload,'expected_version':4},h=h,key=key).status_code == 409
    assert frozen(engine) == before
    journal('lifecycle_replay',action=action,ticket_id=tid,exact_response=True,no_business_mutation=True)


@pytest.mark.parametrize('change',['account','role','owner'])
def test_current_authority_before_confirm_information_cached_response(mysql,client,change):
    engine,_ = mysql
    tid,aid = owned(engine,status='WAITING_REQUESTER',requester=101)
    payload,key,h = {'expected_version':3,'reason':'Confirmed'},uuid.uuid4().hex,headers(client)
    assert post(client,tid,'confirm-information',payload,h=h,key=key).status_code == 200
    with engine.begin() as c:
        c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
        if change == 'account':c.execute(update(users).where(users.c.id == 101).values(is_active=False))
        elif change == 'role':c.execute(delete(user_roles).where(user_roles.c.user_id == 101,user_roles.c.role_code == 'TECHNICIAN'))
        else:
            previous = assignment(engine,aid)
            c.execute(update(assignments).where(assignments.c.id == aid).values(ended_at=now(),end_reason='FIXTURE_REASSIGNED'))
            c.execute(insert(assignments).values(ticket_id=tid,technician_id=2,source='MANUAL',assigned_by=901,
                reason='Current owner changed fixture',policy_version_id=previous['policy_version_id'],input_revision=1,resource_version=1))
            c.execute(update(tickets).where(tickets.c.id == tid).values(row_version=5,ticket_status='ASSIGNED'))
        c.execute(update(state).values(version=state.c.version+1))
    before = frozen(engine)
    assert post(client,tid,'confirm-information',payload,h=h,key=key).status_code in (401,403,404)
    assert frozen(engine) == before
    journal('authorization_before_replay',change=change,ticket_id=tid,cached_response_denied=True)


def test_request_info_supervisor_open_and_pending_reopen_blocks_close(mysql,client):
    engine,_ = mysql
    tid = fresh_ticket(engine)
    h = headers(client,'supervisor@helpdesk.demo')
    result = post(client,tid,'request-info',{'expected_version':3,'reason':'Need confirmation','question':'Please supply the affected device.'},h=h)
    assert result.status_code == 200
    assert row(engine,tid)['ticket_status'] == 'OPEN' and row(engine,tid)['dispatch_status'] == 'REVIEW_REQUIRED'
    with engine.connect() as c:
        assert c.execute(select(assignments.c.id).where(assignments.c.ticket_id == tid)).first() is None
        review = c.execute(select(reviews).where(reviews.c.ticket_id == tid)).mappings().one()
        assert review['reason_code'] == 'INCOMPLETE_INFO' and review['blocker']
    closed_tid,_ = owned(engine,status='RESOLVED')
    with engine.begin() as c:
        c.execute(insert(reviews).values(ticket_id=closed_tid,input_revision=1,reason_code='REOPEN_REQUEST',blocker=True,dedupe_key=uuid.uuid4().hex))
    before = frozen(engine)
    assert post(client,closed_tid,'confirm-close',{'expected_version':3},h=headers(client,'requester@helpdesk.demo')).status_code == 409
    assert frozen(engine) == before


@pytest.mark.parametrize('stage',['ticket','event','notification','response'])
@pytest.mark.parametrize('action',['accept','resolve','confirm-close','confirm-information'])
def test_lifecycle_fault_rolls_back_all_state(mysql,client,monkeypatch,stage,action):
    from app.modules.tickets import service as lifecycle
    engine,_ = mysql
    status={'accept':'ASSIGNED','resolve':'IN_PROGRESS','confirm-close':'RESOLVED','confirm-information':'WAITING_REQUESTER'}[action]
    tid,_ = owned(engine,status=status)
    h = headers(client,'requester@helpdesk.demo' if action=='confirm-close' else 'requester2@helpdesk.demo')
    payload={'expected_version':3}
    if action=='resolve':payload['solution']='Verified fix'
    if action=='confirm-information':payload['reason']='Confirmed'
    before = frozen(engine)
    if stage=='ticket':target,name = repository,'lifecycle_update'
    elif stage=='event':target,name = lifecycle,'event'
    elif stage=='notification' and action!='accept':target,name = lifecycle,'notify'
    elif stage=='notification':target,name = repository,'lifecycle_accept'
    else:target,name = lifecycle,'_response'
    original = getattr(target,name)
    def fault(*args,**kwargs):
        original(*args,**kwargs)
        raise RuntimeError('P6_01_ROLLBACK_FAULT')
    with monkeypatch.context() as patch:
        patch.setattr(target,name,fault)
        with pytest.raises(RuntimeError,match='P6_01_ROLLBACK_FAULT'):
            post(client,tid,action,payload,h=h)
    assert frozen(engine) == before
    journal('lifecycle_rollback',action=action,stage=stage,all_atomic=True)


@pytest.mark.parametrize('same_key',[False,True])
def test_confirm_information_concurrency_load_slots_unchanged(mysql,same_key):
    engine,_ = mysql
    only_one_tech(engine)
    tid,aid = owned(engine,status='WAITING_REQUESTER')
    before,owner = load(engine),assignment(engine,aid)
    service = LifecycleService(engine,SETTINGS)
    payload = ConfirmInformation(expected_version=3,reason='Confirmed')
    keys = [uuid.uuid4().hex,uuid.uuid4().hex]
    if same_key:keys[1] = keys[0]
    barrier,results,failures = Barrier(2),[],[]
    def call(key):
        try:
            barrier.wait(5)
            results.append(service.command(101,tid,'confirm-information',key,payload,uuid.uuid4().hex))
        except DomainError as error:failures.append(error.status)
    threads = [Thread(target=call,args=(key,)) for key in keys]
    for thread in threads:thread.start()
    for thread in threads:thread.join(15)
    assert all(not thread.is_alive() for thread in threads)
    assert len(results) == (2 if same_key else 1) and failures == ([] if same_key else [409])
    if same_key:assert results[0] == results[1]
    assert assignment(engine,aid) == owner
    after = load(engine)
    assert all(before[field] == after[field] for field in ('workload_minutes','active_count','slots'))
    with engine.connect() as c:
        assert c.execute(select(func.count()).select_from(events).where(events.c.ticket_id == tid,events.c.type == 'INFORMATION_CONFIRMED')).scalar_one() == 1
    journal('confirm_information_concurrency',same_key=same_key,successes=len(results),conflicts=failures,
        load_before=before['workload_minutes'],load_after=after['workload_minutes'],slots_unchanged=True,one_event=True)


def test_confirm_close_replay_and_requester_change_authorization(mysql,client):
    engine,_ = mysql
    tid,_ = owned(engine,status='RESOLVED')
    h,key,payload = headers(client,'requester@helpdesk.demo'),uuid.uuid4().hex,{'expected_version':3}
    first = post(client,tid,'confirm-close',payload,h=h,key=key)
    assert first.status_code == 200
    before = frozen(engine)
    assert post(client,tid,'confirm-close',payload,h=h,key=key).json() == first.json()
    assert frozen(engine) == before
    with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id == tid).values(requester_id=101))
    before = frozen(engine)
    assert post(client,tid,'confirm-close',payload,h=h,key=key).status_code == 404
    assert frozen(engine) == before


@pytest.mark.parametrize('missing',['expected_version','reason','key','blank_reason'])
def test_confirm_information_required_contract_has_no_mutation(mysql,client,missing):
    engine,_=mysql
    tid,_=owned(engine,status='WAITING_REQUESTER')
    h={**headers(client),'Idempotency-Key':uuid.uuid4().hex}
    payload={'expected_version':3,'reason':'Confirmed'}
    if missing=='key':h.pop('Idempotency-Key')
    elif missing=='blank_reason':payload['reason']='   '
    else:payload.pop(missing)
    before=frozen(engine)
    response=client.post(f'/api/v1/tickets/{tid}/confirm-information',headers=h,json=payload)
    assert response.status_code==422 and frozen(engine)==before


def test_confirm_information_crash_after_commit_before_ack(mysql,client,tmp_path):
    engine,_=mysql
    tid,aid=owned(engine,status='WAITING_REQUESTER')
    owner,before_load=assignment(engine,aid),load(engine)
    key=uuid.uuid4().hex
    config=tmp_path/'owned-lifecycle-crash.json'
    with config.open('x',encoding='utf-8') as stream:
        json.dump({'url':engine.url.render_as_string(hide_password=False),'ticket_id':tid,'key':key},stream)
    code='''
import json,os,sys
from sqlalchemy import create_engine,event
from app.modules.tickets.service import LifecycleService
from app.modules.tickets.schemas import ConfirmInformation
from app.platform.config import Settings
value=json.load(open(sys.argv[1],encoding="utf-8"))
engine=create_engine(value["url"],hide_parameters=True)
@event.listens_for(engine,"before_cursor_execute")
def guard(connection,cursor,statement,parameters,context,executemany):
    assert connection.engine.url.database==engine.url.database
result=LifecycleService(engine,Settings(_env_file=None)).command(101,value["ticket_id"],"confirm-information",value["key"],ConfirmInformation(expected_version=3,reason="Crash ACK test"),"p6-crash-ack")
assert result[0]==200
os._exit(91)
'''
    try:
        child=subprocess.run([sys.executable,'-B','-c',code,str(config)],capture_output=True,timeout=30)
    finally:
        config.unlink()
    assert child.returncode==91,child.stderr.decode(errors='replace')
    committed=frozen(engine)
    response=post(client,tid,'confirm-information',{'expected_version':3,'reason':'Crash ACK test'},key=key)
    assert response.status_code==200 and response.json()['row_version']==4
    assert frozen(engine)==committed and assignment(engine,aid)==owner
    after=load(engine)
    assert all(before_load[f]==after[f] for f in ('workload_minutes','active_count','slots'))
    with engine.connect() as c:
        assert c.execute(select(func.count()).select_from(events).where(events.c.ticket_id==tid,events.c.type=='INFORMATION_CONFIRMED')).scalar_one()==1
        assert c.execute(select(func.count()).select_from(notifications).where(notifications.c.ticket_id==tid)).scalar_one()==1
    journal('lifecycle_crash_after_commit_before_ack',exit_code=91,exact_replay=True,one_event=True,one_notification=True,assignment_unchanged=True,load_slots_unchanged=True)


def test_lock_order_internal_content_and_release_auto_dispatch(mysql,client):
    engine,_ = mysql
    only_one_tech(engine,capacity=30,slots=1)
    first = fresh_ticket(engine,priority='P2_HIGH')
    second = fresh_ticket(engine)
    dispatched = DispatchService(engine,queue_enabled=True).dispatch(key=uuid.uuid4().hex)
    assert dispatched.ticket_ids == (first,)
    assert row(engine,second)['dispatch_status'] == 'QUEUED'
    h,requester = headers(client),headers(client,'requester@helpdesk.demo')
    locks = []
    def observe(connection,cursor,sql,parameters,context,executemany):
        if 'FOR UPDATE' in sql:locks.append(sql)
    sql_event.listen(engine,'before_cursor_execute',observe)
    try:
        assert post(client,first,'accept',{'expected_version':4},h=h).status_code == 200
    finally:sql_event.remove(engine,'before_cursor_execute',observe)
    assert all('FROM '+name in locks[index] for index,name in enumerate(('dispatch_state','tickets','technicians','ticket_assignments')))
    assert post(client,first,'start',{'expected_version':5},h=h).status_code == 200
    assert post(client,first,'progress',{'expected_version':6,'remaining_minutes':30,'note':'INTERNAL private investigation note'},h=h).status_code == 200
    view = client.get(f'/api/v1/tickets/{first}/events',headers=requester)
    assert view.status_code == 200 and 'INTERNAL private' not in view.text
    assert post(client,first,'resolve',{'expected_version':7,'solution':'Connection restored and confirmed'},h=h).status_code == 200
    again = DispatchService(engine,queue_enabled=True).rescan(key=uuid.uuid4().hex)
    assert again.ticket_ids == (second,)
    assert row(engine,first)['ticket_status'] == 'RESOLVED'
    assert post(client,first,'confirm-close',{'expected_version':8},h=requester).status_code == 200
    assert load(engine)['workload_minutes'] == 30 and load(engine)['active_count'] == 1
    journal('auto_dispatch_lifecycle_release',first_ticket=first,second_ticket=second,
        auto_runs=[dispatched.run_id,again.run_id],lock_order=True,internal_hidden=True,remaining_load=30,active=1)
