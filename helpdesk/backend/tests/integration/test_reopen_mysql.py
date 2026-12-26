"""MySQL reopen/continuation acceptance; SQL assertions do not reuse eligibility."""
from datetime import timedelta, timezone
from threading import Barrier, Thread
import uuid

import pytest
from sqlalchemy import delete, event as sql_event, insert, select, update

from app.models import assignments, comments, events, idempotency, now, policies, reviews, technician_skills, technicians, tickets, user_roles, users
from app.modules.reviews.service import ReviewService
from app.modules.tickets.schemas import ReopenRequest, ResolveTicket, ConfirmClose
from app.modules.tickets.service import LifecycleService
from app.schemas.contracts import ReviewDecision
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate
from test_reassignment_mysql import frozen, reassign, target_two
from test_ticket_lifecycle_mysql import SETTINGS, client, owned, row, assignment, post, headers, load, journal


def reopen(engine,tid,*,version=None,key=None,uid=100,reason='The same fault remains.',at=None):
    return LifecycleService(engine,SETTINGS,clock=lambda:at or now()).command(uid,tid,'reopen',key or uuid.uuid4().hex,
        ReopenRequest(expected_version=version or row(engine,tid)['row_version'],reason=reason),uuid.uuid4().hex)


def resume(engine,tid,*,version=None,key=None,uid=901,minutes=25,at=None):
    return ReviewService(engine,SETTINGS,clock=lambda:at or now()).command(uid,tid,key or uuid.uuid4().hex,
        ReviewDecision(expected_version=version or row(engine,tid)['row_version'],action='RESUME_REOPEN',
            remaining_minutes=minutes,reason='Verified remaining work; continue with current owner including displayed SLA risk.'),uuid.uuid4().hex)


def pending(engine,tid):
    with engine.connect() as c:
        return dict(c.execute(select(reviews).where(reviews.c.ticket_id==tid,reviews.c.reason_code=='REOPEN_REQUEST',
            reviews.c.status.in_(('OPEN','IN_REVIEW')))).mappings().one())


def audit(engine,tid,kind):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(select(events).where(events.c.ticket_id==tid,events.c.type==kind).order_by(events.c.id)).mappings()]


def test_request_pending_202_receipt_timestamp_solution_owner_and_close_guard(mysql,client):
    engine,_=mysql
    tid,aid=owned(engine,status='RESOLVED')
    before,old=row(engine,tid),assignment(engine,aid)
    at=now()-timedelta(minutes=7)
    status,result=reopen(engine,tid,key='request',at=at)
    snapshot=frozen(engine)
    assert status==202 and result['review_reason']=='REOPEN_REQUEST' and not result['can_confirm_close']
    assert result['display_status']=='PENDING_REOPEN' and result['ticket_status']=='RESOLVED'
    assert reopen(engine,tid,key='request',version=3)[1]==result and frozen(engine)==snapshot
    case=pending(engine,tid)
    assert case['id']==result['review_case_id'] and case['requested_at']==at
    current=row(engine,tid)
    for name in ('ticket_status','remaining_minutes','solution','resolved_at','due_at','attempt_no'):
        assert current[name]==before[name]
    assert assignment(engine,aid)==old and load(engine)['workload_minutes']==0 and load(engine)['active_count']==0
    h=headers(client,'requester@helpdesk.demo')
    detail=client.get(f'/api/v1/tickets/{tid}',headers=h).json()
    public=detail['requester_progress']
    assert public['pending_reopen'] and not public['can_confirm_close']
    assert public['reopen_request']['review_case_id']==case['id'] and public['reopen_request']['reason']=='The same fault remains.'
    assert public['reopen_request']['requested_at'].replace('Z','+00:00')==result['requested_at']
    assert post(client,tid,'confirm-close',dict(expected_version=4),h=h).status_code==409
    assert frozen(engine)==snapshot
    journal('p703_pending',ticket_id=tid,review_case_id=case['id'],requested_at=result['requested_at'],no_reservation=True)


@pytest.mark.parametrize('state',['OPEN','ASSIGNED','IN_PROGRESS','WAITING_REQUESTER','CLOSED'])
def test_reopen_only_resolved_including_closed_409(mysql,state):
    engine,_=mysql
    tid,_=owned(engine,status=state)
    before=frozen(engine)
    with pytest.raises(DomainError) as error:reopen(engine,tid)
    assert error.value.status==409 and frozen(engine)==before


@pytest.mark.parametrize('continuation',['resume','reassign'])
def test_continuation_archives_previous_attempt_once_and_preserves_deadline_request(mysql,continuation):
    engine,_=mysql
    tid,aid=owned(engine,status='RESOLVED')
    target_two(engine)
    prior=row(engine,tid)
    request=reopen(engine,tid,key='request')[1]
    case=pending(engine,tid)
    execute=(lambda:resume(engine,tid,key='continue',version=4)) if continuation=='resume' else (lambda:reassign(engine,tid,key='continue',version=4,technician=2))
    result=execute()[1]
    snapshot=frozen(engine)
    assert execute()[1]==result and frozen(engine)==snapshot
    current=row(engine,tid)
    assert current['attempt_no']==prior['attempt_no']+1 and current['resolved_at'] is None and current['solution'] is None
    assert current['ticket_status']==('IN_PROGRESS' if continuation=='resume' else 'ASSIGNED')
    assert current['due_at']==prior['due_at'] and current['estimated_minutes']==prior['estimated_minutes']
    assert current['effective_data_hash']==prior['effective_data_hash'] and current['remaining_minutes']==25
    history=audit(engine,tid,'RESOLUTION_ATTEMPT_ARCHIVED')
    assert len(history)==1
    archived=history[0]['before_after_json']['after']
    assert archived['solution']==prior['solution'] and archived['resolved_at']==prior['resolved_at'].replace(tzinfo=timezone.utc).isoformat()
    assert archived['reopen_requested_at']==request['requested_at'] and archived['review_case_id']==case['id']
    with engine.connect() as c:
        closed=c.execute(select(reviews).where(reviews.c.id==case['id'])).mappings().one()
        active=c.execute(select(assignments).where(assignments.c.ticket_id==tid,assignments.c.ended_at.is_(None))).mappings().one()
        assert closed['status']=='RESOLVED' and closed['requested_at']==case['requested_at']
        assert active['id']==result['assignment_id']
        if continuation=='resume':assert dict(active)==assignment(engine,aid)
        else:
            old=assignment(engine,aid)
            assert old['ended_at']==active['assigned_at'] and active['accepted_at'] is None


@pytest.mark.parametrize('continuation',['resume','reassign'])
@pytest.mark.parametrize('change',['skill','account','role','available','shift','leave','minutes','slots','policy','hash','revision','validation','blocker','deadline','unknown'])
def test_continuation_rechecks_current_data_under_lock_and_failure_retains_everything(mysql,continuation,change):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    reopen(engine,tid)
    with engine.begin() as c:
        if change=='skill':c.execute(delete(technician_skills).where(technician_skills.c.technician_id==1))
        elif change=='account':c.execute(update(users).where(users.c.id==101).values(is_active=False))
        elif change=='role':c.execute(delete(user_roles).where(user_roles.c.user_id==101,user_roles.c.role_code=='TECHNICIAN'))
        elif change=='available':c.execute(update(technicians).where(technicians.c.id==1).values(available=False))
        elif change in ('shift','leave'):
            at=now().replace(tzinfo=timezone.utc)
            c.execute(update(technicians).where(technicians.c.id==1).values(availability_json=dict(timezone='UTC',
                weekdays=[] if change=='shift' else list(range(7)),start='00:00',end='23:59',
                leave_from=(at-timedelta(minutes=1)).isoformat() if change=='leave' else None,
                leave_to=(at+timedelta(hours=1)).isoformat() if change=='leave' else None)))
        elif change=='minutes':c.execute(update(technicians).where(technicians.c.id==1).values(capacity_minutes=24))
        elif change=='slots':c.execute(update(technicians).where(technicians.c.id==1).values(max_active=0))
        elif change=='policy':c.execute(update(policies).values(config_hash='a'*64))
        elif change=='hash':c.execute(update(tickets).where(tickets.c.id==tid).values(effective_data_hash='a'*64))
        elif change=='revision':c.execute(update(tickets).where(tickets.c.id==tid).values(input_revision=2))
        elif change=='validation':c.execute(update(tickets).where(tickets.c.id==tid).values(validated_revision=None))
        elif change=='deadline':c.execute(update(tickets).where(tickets.c.id==tid).values(created_at=now()-timedelta(days=7)))
        elif change=='blocker':c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code='INCOMPLETE_INFO',blocker=True,dedupe_key=uuid.uuid4().hex))
    if change=='unknown':
        other,_=owned(engine,status='IN_PROGRESS')
        with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id==other).values(remaining_minutes=None))
    before=frozen(engine)
    with pytest.raises(DomainError) as error:
        resume(engine,tid) if continuation=='resume' else reassign(engine,tid,version=4)
    assert error.value.status in (409,422) and frozen(engine)==before


@pytest.mark.parametrize('continuation',['request','resume','reassign'])
@pytest.mark.parametrize('stage',['history_or_event','ticket','review','notification','receipt'])
def test_every_write_rolls_back_including_history_request_timestamp_and_receipt(mysql,continuation,stage):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    if continuation!='request':reopen(engine,tid)
    before=frozen(engine)
    prefix=dict(history_or_event='INSERT INTO ticket_events',ticket='UPDATE tickets',
        review='INSERT INTO review_cases' if continuation=='request' else 'UPDATE review_cases',
        notification='INSERT INTO notifications',receipt='UPDATE idempotency_records')[stage]
    def fail(c,cursor,statement,parameters,context,many):
        if statement.startswith(prefix):raise RuntimeError('P703_ATOMIC_FAILURE')
    sql_event.listen(engine,'before_cursor_execute',fail)
    try:
        with pytest.raises(RuntimeError,match='P703_ATOMIC_FAILURE'):
            if continuation=='request':reopen(engine,tid,key='fault')
            elif continuation=='resume':resume(engine,tid,key='fault')
            else:reassign(engine,tid,version=4,key='fault')
    finally:sql_event.remove(engine,'before_cursor_execute',fail)
    assert frozen(engine)==before


def test_multiple_resolve_reopen_cycles_preserve_each_history_and_waiting_time(mysql):
    engine,_=mysql
    tid,aid=owned(engine,status='RESOLVED')
    deadline=row(engine,tid)['due_at']
    stamps=[]
    for cycle in range(3):
        previous=row(engine,tid)
        request=reopen(engine,tid,key=f'request-{cycle}',at=now()-timedelta(minutes=3-cycle))[1]
        stamps.append(request['requested_at'])
        result=resume(engine,tid,key=f'resume-{cycle}')[1]
        snapshot=frozen(engine)
        assert resume(engine,tid,key=f'resume-{cycle}',version=previous['row_version']+1)[1]==result
        assert frozen(engine)==snapshot
        LifecycleService(engine,SETTINGS).command(101,tid,'resolve',f'resolve-{cycle}',
            ResolveTicket(expected_version=result['row_version'],solution=f'New solution {cycle}'),uuid.uuid4().hex)
        assert load(engine)['workload_minutes']==0 and load(engine)['active_count']==0
    archived=[r['before_after_json']['after'] for r in audit(engine,tid,'RESOLUTION_ATTEMPT_ARCHIVED')]
    assert [a['attempt_no'] for a in archived]==[1,2,3]
    assert [a['solution'] for a in archived]==['Prior solution','New solution 0','New solution 1']
    assert [a['reopen_requested_at'] for a in archived]==stamps
    assert row(engine,tid)['attempt_no']==4 and row(engine,tid)['due_at']==deadline and assignment(engine,aid)['ended_at'] is None
    journal('p703_three_cycles',ticket_id=tid,attempts=4,requested_at=stamps,history=True,deadline_unchanged=True)


def race(actions):
    barrier=Barrier(len(actions));results=[]
    def run(action):
        barrier.wait()
        try:results.append(action()[0])
        except DomainError as error:results.append(error.status)
    threads=[Thread(target=run,args=(action,)) for action in actions]
    for thread in threads:thread.start()
    for thread in threads:thread.join(timeout=20);assert not thread.is_alive()
    return sorted(results)


def test_close_vs_reopen_has_one_atomic_winner(mysql):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    def close():return LifecycleService(engine,SETTINGS).command(100,tid,'confirm-close','close',ConfirmClose(expected_version=3),'race')
    result=race([close,lambda:reopen(engine,tid,version=3)])
    assert result in ([200,409],[202,409])
    if row(engine,tid)['ticket_status']=='CLOSED':assert not audit(engine,tid,'REOPEN_REQUESTED')
    else:assert pending(engine,tid) and not audit(engine,tid,'CLOSED')


def test_resume_vs_reassign_has_one_attempt_and_one_reservation(mysql):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED');target_two(engine);reopen(engine,tid)
    assert race([lambda:resume(engine,tid,version=4),lambda:reassign(engine,tid,version=4,technician=2)])==[200,409]
    assert row(engine,tid)['attempt_no']==2 and len(audit(engine,tid,'RESOLUTION_ATTEMPT_ARCHIVED'))==1


@pytest.mark.parametrize('action',['request','resume'])
def test_concurrent_same_key_replays_without_duplicate_case_history_or_attempt(mysql,action):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    if action=='resume':reopen(engine,tid)
    call=(lambda:reopen(engine,tid,version=3,key='same')) if action=='request' else (lambda:resume(engine,tid,version=4,key='same'))
    assert race([call,call])==([202,202] if action=='request' else [200,200])
    assert len(audit(engine,tid,'REOPEN_REQUESTED'))==1
    assert len(audit(engine,tid,'RESOLUTION_ATTEMPT_ARCHIVED'))==(0 if action=='request' else 1)
    assert row(engine,tid)['attempt_no']==(1 if action=='request' else 2)


@pytest.mark.parametrize('continuation',['resume','reassign'])
def test_resource_failure_then_retry_preserves_original_requested_at(mysql,continuation):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED');request=reopen(engine,tid)[1]
    with engine.begin() as c:c.execute(update(technicians).where(technicians.c.id==1).values(capacity_minutes=24))
    call=(lambda:resume(engine,tid,version=4,key='retry')) if continuation=='resume' else (lambda:reassign(engine,tid,version=4,key='retry'))
    before=frozen(engine)
    with pytest.raises(DomainError):call()
    assert frozen(engine)==before
    with engine.begin() as c:c.execute(update(technicians).where(technicians.c.id==1).values(capacity_minutes=25))
    result=call()[1]
    assert result['requested_at']==request['requested_at']
    assert audit(engine,tid,'RESOLUTION_ATTEMPT_ARCHIVED')[0]['before_after_json']['after']['reopen_requested_at']==request['requested_at']


def test_pending_reassign_real_api_requires_receiver_accept_then_start(mysql,client):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED');target_two(engine);reopen(engine,tid)
    supervisor=headers(client,'supervisor@helpdesk.demo')
    result=post(client,tid,'reassign',dict(expected_version=4,technician_id=2,remaining_minutes=25,
        reason='Confirmed new receiver',risk_acknowledged=True),h=supervisor)
    assert result.status_code==200
    tech=headers(client,'tech2@helpdesk.demo')
    start=post(client,tid,'start',dict(expected_version=5),h=tech)
    assert start.status_code==409
    accepted=post(client,tid,'accept',dict(expected_version=5),h=tech)
    assert accepted.status_code==200
    started=post(client,tid,'start',dict(expected_version=6),h=tech)
    assert started.status_code==200 and row(engine,tid)['attempt_no']==2


def test_resume_replay_rejects_replaced_owner_and_new_key_cannot_resume_twice(mysql):
    engine,_=mysql
    tid,aid=owned(engine,status='RESOLVED');target_two(engine);reopen(engine,tid)
    resume(engine,tid,key='resume',version=4)
    before=frozen(engine)
    with pytest.raises(DomainError,match='RESUME_REQUIRES_PENDING_REOPEN'):resume(engine,tid)
    with pytest.raises(DomainError,match='IDEMPOTENCY_KEY_REUSED'):resume(engine,tid,key='resume',version=4,minutes=26)
    assert frozen(engine)==before
    reassign(engine,tid,version=5,technician=2)
    before=frozen(engine)
    with pytest.raises(DomainError,match='OWNER_CHANGED'):resume(engine,tid,key='resume',version=4)
    assert frozen(engine)==before


@pytest.mark.parametrize('limit',['minutes','slots'])
def test_two_pending_tickets_cannot_overbook_current_owner(mysql,limit):
    engine,_=mysql
    tids=[owned(engine,status='RESOLVED')[0] for _ in range(2)]
    for tid in tids:reopen(engine,tid)
    with engine.begin() as c:c.execute(update(technicians).where(technicians.c.id==1).values(
        capacity_minutes=25 if limit=='minutes' else 240,max_active=1 if limit=='slots' else 5))
    assert race([lambda tid=tid:resume(engine,tid,version=4) for tid in tids])==[200,422]
    assert load(engine)['workload_minutes']==25 and load(engine)['active_count']==1
    assert sum(row(engine,tid)['attempt_no']==2 for tid in tids)==1
    assert sum(row(engine,tid)['ticket_status']=='RESOLVED' for tid in tids)==1


@pytest.mark.parametrize('action',['reopen','resume'])
@pytest.mark.parametrize('change',['scope','role','account'])
def test_current_authority_checked_before_replay_and_key_reuse(mysql,client,action,change):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    if action=='resume':reopen(engine,tid)
    uid=100 if action=='reopen' else 901
    call=(lambda:reopen(engine,tid,key='auth',version=3)) if action=='reopen' else (lambda:resume(engine,tid,key='auth',version=4))
    assert call()[0]==(202 if action=='reopen' else 200)
    with engine.begin() as c:
        if change=='account':c.execute(update(users).where(users.c.id==uid).values(is_active=False))
        elif change=='role':c.execute(delete(user_roles).where(user_roles.c.user_id==uid))
        elif action=='reopen':c.execute(update(tickets).where(tickets.c.id==tid).values(requester_id=101))
        else:c.execute(delete(user_roles).where(user_roles.c.user_id==uid,user_roles.c.role_code=='SUPERVISOR'))
    before=frozen(engine)
    with pytest.raises(DomainError) as error:call()
    assert error.value.status in (401,403,404) and frozen(engine)==before


def test_version_key_reuse_and_projection_never_publish_staff_or_other_case_reason(mysql,client):
    engine,_=mysql
    tid,_=owned(engine,status='RESOLVED')
    h=headers(client,'requester@helpdesk.demo')
    request=reopen(engine,tid,key='request')[1]
    before=frozen(engine)
    with pytest.raises(DomainError,match='IDEMPOTENCY_KEY_REUSED'):reopen(engine,tid,key='request',version=3,reason='Changed')
    with pytest.raises(DomainError,match='VERSION_CONFLICT'):reopen(engine,tid,version=3)
    assert frozen(engine)==before
    case=pending(engine,tid)
    with engine.begin() as c:
        c.execute(insert(comments).values(ticket_id=tid,author_id=901,body='INTERNAL secret',visibility='INTERNAL'))
        c.execute(insert(events).values(ticket_id=tid,actor_id=901,type='REOPEN_REQUESTED',source='API',
            correlation_id='private',reason='STAFF private',before_after_json={'after':{'review_case_id':case['id']}}))
        c.execute(insert(events).values(ticket_id=tid,actor_id=100,type='REOPEN_REQUESTED',source='API',
            correlation_id='other-case',reason='OLD case private',before_after_json={'after':{'review_case_id':case['id']+10000}}))
    for _ in range(2):
        detail=client.get(f'/api/v1/tickets/{tid}',headers=h)
        assert detail.status_code==200 and detail.json()['requester_progress']['reopen_request']['reason']=='The same fault remains.'
        assert all(text not in detail.text for text in ('STAFF private','OLD case private','INTERNAL secret'))
    outside=client.get(f'/api/v1/tickets/{tid}',headers=headers(client,'tech2@helpdesk.demo'))
    assert outside.status_code==404
    owner=client.get(f'/api/v1/tickets/{tid}',headers=headers(client))
    assert owner.status_code==200 and owner.json()['requester_progress'] is None
    denied=post(client,tid,'reopen',dict(expected_version=4,reason='owner is not requester'),h=headers(client))
    assert denied.status_code==403
    denied=post(client,tid,'reopen',dict(expected_version=4,reason='staff'),h=headers(client,'supervisor@helpdesk.demo'))
    assert denied.status_code==403
    denied=post(client,tid,'review-decision',dict(expected_version=4,action='RESUME_REOPEN',remaining_minutes=25,reason='no permission'),h=h)
    assert denied.status_code==403
