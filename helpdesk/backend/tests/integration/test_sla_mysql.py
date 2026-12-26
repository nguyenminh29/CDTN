"""Real MySQL deadline dedupe, atomic delivery, ownership and pending reopen."""
from datetime import timedelta,timezone
from threading import Barrier,Thread
import uuid

import pytest
from sqlalchemy import delete,event as sql_event,insert,select,update

from app.models import assignments,events,notifications,now,reviews,state,tickets,user_roles,users
from app.modules.tickets.sla import SlaService
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs,isolate,business
from test_ticket_lifecycle_mysql import owned,row,assignment,load
from test_reopen_mysql import reopen


def test_resolve_vs_scan_preserves_owner_and_resolution_and_stops_further_warning(mysql):
    from app.modules.tickets.service import LifecycleService
    from app.modules.tickets.schemas import ResolveTicket
    from test_ticket_lifecycle_mysql import SETTINGS
    engine,_=mysql
    tid,aid,at=fixture(engine,left=0)
    barrier=Barrier(2);errors=[]
    def monitor():
        try:barrier.wait();scan(engine,at)
        except BaseException as error:errors.append(type(error).__name__)
    def resolve():
        try:
            barrier.wait()
            LifecycleService(engine,SETTINGS,clock=lambda:at).command(101,tid,'resolve',uuid.uuid4().hex,
                ResolveTicket(expected_version=3,solution='Resolved concurrently without losing owner'),uuid.uuid4().hex)
        except BaseException as error:errors.append(type(error).__name__)
    threads=[Thread(target=monitor),Thread(target=resolve)]
    for thread in threads:thread.start()
    for thread in threads:thread.join(timeout=20);assert not thread.is_alive()
    assert not errors
    scan(engine,at+timedelta(seconds=1))
    current=row(engine,tid)
    assert current['ticket_status']=='RESOLVED' and current['remaining_minutes']==0 and current['resolved_at']==at
    assert assignment(engine,aid)['ended_at'] is None and assignment(engine,aid)['technician_id']==1
    assert all(r['status']=='RESOLVED' for r in records(engine,tid)['reviews'])


def fixture(engine,*,status='IN_PROGRESS',left=60):
    tid,aid=owned(engine,status=status)
    at=now()
    with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id==tid).values(due_at=at+timedelta(minutes=left)))
    return tid,aid,at


def scan(engine,at,*,key=None,guard=None):
    return SlaService(engine,clock=lambda:at).scan(key=key or uuid.uuid4().hex,guard=guard)


def records(engine,tid):
    with engine.connect() as c:
        return dict(reviews=[dict(r) for r in c.execute(select(reviews).where(reviews.c.ticket_id==tid).order_by(reviews.c.id)).mappings()],
            events=[dict(r) for r in c.execute(select(events).where(events.c.ticket_id==tid).order_by(events.c.id)).mappings()],
            notifications=[dict(r) for r in c.execute(select(notifications).where(notifications.c.ticket_id==tid).order_by(notifications.c.id)).mappings()])


@pytest.mark.parametrize('offset,expected',[(-1,0),(0,1),(1,1)])
def test_clock_before_exact_after_sixty_minute_warning_mysql(mysql,offset,expected):
    engine,_=mysql
    tid,aid,at=fixture(engine)
    prior,owner=row(engine,tid),assignment(engine,aid)
    scan(engine,at+timedelta(microseconds=offset))
    data=records(engine,tid)
    assert len(data['reviews'])==expected
    assert len(data['notifications'])==expected*2
    assert row(engine,tid)==prior and assignment(engine,aid)==owner


@pytest.mark.parametrize('offset,expected',[(-1,'WARNING'),(0,'BREACHED'),(1,'BREACHED')])
def test_clock_before_exact_after_due_mysql(mysql,offset,expected):
    engine,_=mysql
    tid,_,at=fixture(engine,left=0)
    scan(engine,at+timedelta(microseconds=offset))
    data=records(engine,tid)
    roots=[r for r in data['events'] if r['type'].startswith('SLA_DEADLINE_')]
    assert len(roots)==1 and roots[0]['before_after_json']['after']['level']==expected


def test_replay_restart_row_version_remaining_and_reassignment_do_not_duplicate_warning(mysql):
    engine,_=mysql
    tid,aid,at=fixture(engine)
    first=scan(engine,at,key='same')
    before=business(engine)
    assert scan(engine,at+timedelta(hours=2),key='same')==first and business(engine)==before
    initial=records(engine,tid)
    with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id==tid).values(row_version=10,remaining_minutes=40))
    scan(engine,at,key='after-restart')
    assert records(engine,tid)==initial
    with engine.begin() as c:c.execute(update(assignments).where(assignments.c.id==aid).values(technician_id=2))
    scan(engine,at)
    data=records(engine,tid)
    roots=[e for e in data['events'] if e['type']=='SLA_DEADLINE_WARNING']
    assert len(roots)==1 and len(data['reviews'])==1
    assert {n['user_id'] for n in data['notifications']}=={101,102,901}
    delivery=next(e for e in data['events'] if e['type']=='SLA_ALERT_DELIVERED' and e['before_after_json']['after']['recipient_id']==102)
    assert delivery['before_after_json']['after']['owner_user_id']==102
    assert assignment(engine,aid)['technician_id']==2


def test_breach_is_separate_level_and_new_deadline_is_separate_identity(mysql):
    engine,_=mysql
    tid,_,at=fixture(engine)
    scan(engine,at)
    scan(engine,at+timedelta(hours=1))
    data=records(engine,tid)
    assert len([e for e in data['events'] if e['type'].startswith('SLA_DEADLINE_')])==2
    assert sorted(r['status'] for r in data['reviews'])==['OPEN','RESOLVED']
    with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id==tid).values(due_at=at+timedelta(minutes=30)))
    scan(engine,at)
    changed=records(engine,tid)
    assert len(changed['reviews'])==3 and len(changed['notifications'])==6
    assert len({r['dedupe_key'] for r in changed['reviews']})==3


def test_resolved_stops_warnings_pending_reopen_tracks_original_deadline_and_history(mysql):
    engine,_=mysql
    tid,aid,at=fixture(engine,status='RESOLVED',left=0)
    prior,owner=row(engine,tid),assignment(engine,aid)
    scan(engine,at)
    assert not records(engine,tid)['reviews']
    request=reopen(engine,tid,at=at-timedelta(minutes=1))[1]
    pending=records(engine,tid)['reviews'][0]
    scan(engine,at)
    current=row(engine,tid)
    for field in ('solution','resolved_at','attempt_no','due_at','remaining_minutes','ticket_status'):
        assert current[field]==prior[field]
    data=records(engine,tid)
    request_case=next(r for r in data['reviews'] if r['id']==pending['id'])
    assert request_case==pending and request['requested_at'].replace('+00:00','')==pending['requested_at'].isoformat()
    assert assignment(engine,aid)==owner and load(engine)['workload_minutes']==0
    root=next(e for e in data['events'] if e['type']=='SLA_DEADLINE_BREACHED')['before_after_json']['after']
    assert root['pending_reopen'] and root['reopen_requested_at']==request['requested_at']


def test_unassigned_warning_blocks_by_bound_policy_and_notifies_only_current_supervisors(mysql):
    engine,_=mysql
    tid,aid,at=fixture(engine,status='OPEN')
    with engine.begin() as c:
        c.execute(update(assignments).where(assignments.c.id==aid).values(ended_at=at,end_reason='INPUT_FIXTURE'))
        c.execute(update(tickets).where(tickets.c.id==tid).values(dispatch_status='READY'))
    scan(engine,at)
    data=records(engine,tid)
    assert data['reviews'][0]['blocker'] and {n['user_id'] for n in data['notifications']}=={901}
    assert row(engine,tid)['dispatch_status']=='REVIEW_REQUIRED' and row(engine,tid)['row_version']==4
    assert assignment(engine,aid)['ended_at']==at


@pytest.mark.parametrize('stage',['review','root','delivery','notification','ticket','state'])
def test_review_event_notification_and_related_mutations_rollback_together(mysql,stage):
    engine,_=mysql
    tid,aid,at=fixture(engine,status='OPEN')
    with engine.begin() as c:
        c.execute(update(assignments).where(assignments.c.id==aid).values(ended_at=at,end_reason='INPUT_FIXTURE'))
        c.execute(update(tickets).where(tickets.c.id==tid).values(dispatch_status='READY'))
    before=business(engine)
    prefix=dict(review='INSERT INTO review_cases',root='INSERT INTO ticket_events',delivery='INSERT INTO ticket_events',
        notification='INSERT INTO notifications',ticket='UPDATE tickets',state='UPDATE dispatch_state')[stage]
    hits=0
    def fail(c,cursor,statement,parameters,context,many):
        nonlocal hits
        if statement.startswith(prefix):
            hits+=1
            if stage!='delivery' or hits==2:raise RuntimeError('SLA_ATOMIC_FAILURE')
    sql_event.listen(engine,'before_cursor_execute',fail)
    try:
        with pytest.raises(RuntimeError,match='SLA_ATOMIC_FAILURE'):scan(engine,at)
    finally:sql_event.remove(engine,'before_cursor_execute',fail)
    assert business(engine)==before


def test_expired_lease_fence_rolls_back_warning_and_receipt(mysql):
    engine,_=mysql
    tid,_,at=fixture(engine)
    before=business(engine)
    calls=0
    def fence(c):
        nonlocal calls
        calls+=1
        return calls<3
    with pytest.raises(DomainError,match='LEASE_EXPIRED'):scan(engine,at,guard=fence)
    assert business(engine)==before and not records(engine,tid)['notifications']


def test_concurrent_scans_create_one_deadline_level_and_delivery_per_recipient(mysql):
    engine,_=mysql
    tid,_,at=fixture(engine)
    barrier=Barrier(2);errors=[]
    def run():
        try:barrier.wait();scan(engine,at)
        except BaseException as error:errors.append(type(error).__name__)
    threads=[Thread(target=run) for _ in range(2)]
    for thread in threads:thread.start()
    for thread in threads:thread.join(timeout=20);assert not thread.is_alive()
    assert not errors
    data=records(engine,tid)
    assert len(data['reviews'])==1 and len(data['notifications'])==2
    assert len([e for e in data['events'] if e['type']=='SLA_DEADLINE_WARNING'])==1


def test_resolve_clears_monitor_review_without_erasing_warning_receipt(mysql):
    engine,_=mysql
    tid,_,at=fixture(engine)
    scan(engine,at)
    with engine.begin() as c:c.execute(update(tickets).where(tickets.c.id==tid).values(ticket_status='RESOLVED',solution='Fixed',resolved_at=at,remaining_minutes=0))
    scan(engine,at+timedelta(seconds=1))
    data=records(engine,tid)
    assert data['reviews'][0]['status']=='RESOLVED'
    assert data['reviews'][0]['resolution_json']['action']=='SLA_MONITOR_CLEARED'
    assert len(data['notifications'])==2


def test_more_than_one_batch_and_crash_before_final_scan_receipt_retry_is_idempotent(mysql):
    engine,_=mysql
    fixtures=[fixture(engine) for _ in range(21)]
    at=fixtures[-1][2]
    def fail(c,cursor,statement,parameters,context,many):
        if statement.startswith('INSERT INTO ticket_events') and 'SLA_SCAN_COMPLETED' in repr(parameters):
            raise RuntimeError('SLA_RECEIPT_FAILURE')
    sql_event.listen(engine,'before_cursor_execute',fail)
    try:
        with pytest.raises(RuntimeError,match='SLA_RECEIPT_FAILURE'):scan(engine,at,key='retry-batches')
    finally:sql_event.remove(engine,'before_cursor_execute',fail)
    before=[records(engine,tid) for tid,_,_ in fixtures]
    scan(engine,at,key='retry-batches')
    assert [records(engine,tid) for tid,_,_ in fixtures]==before
    assert all(len(r['reviews'])==1 and len(r['notifications'])==2 for r in before)
