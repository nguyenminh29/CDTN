"""MySQL report cohorts, current pending demand and aggregate-only authorization."""
from datetime import timedelta,timezone
import uuid

import pytest
from sqlalchemy import delete,event as sql_event,insert,select,update

from app.models import assignments,comments,now,policies,reviews,runs,tickets,user_roles,users
from app.modules.dispatch.reports import read_report
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs,isolate
from test_ticket_lifecycle_mysql import client,headers,owned,fresh_ticket


@pytest.fixture(autouse=True)
def keep_prior_cases_outside_report_window(mysql,isolate):
    # Existing module cases remain historical rows. Put their timestamps outside
    # the next test's creation/due window instead of treating them as new tickets.
    at=now()
    with mysql[0].begin() as c:
        c.execute(update(tickets).values(created_at=at-timedelta(days=365),due_at=at-timedelta(days=364),
            resolved_at=at-timedelta(days=364)))
        c.execute(update(runs).values(created_at=at-timedelta(days=365)))


def cohort(engine):
    at=now().replace(tzinfo=timezone.utc)
    definitions=[('review','OPEN',-30,None),('queued','OPEN',-10,None),('assigned','ASSIGNED',0,None),
        ('on_time','RESOLVED',-60,0),('late','CLOSED',-50,5),('pending','RESOLVED',-40,-1),
        ('resolved','RESOLVED',-20,-2),('missing','OPEN',None,None),('invalid','OPEN',-180,None),('future','OPEN',60,None)]
    ids={}
    for name,status,left,completion in definitions:
        tid,aid=owned(engine,status=status) if status!='OPEN' else (fresh_ticket(engine),None)
        ids[name]=tid
        due=at+timedelta(minutes=left) if left is not None else None
        with engine.begin() as c:
            c.execute(update(tickets).where(tickets.c.id==tid).values(title='PRIVATE_INTERNAL_SENTINEL',description='PRIVATE_TEXT_SENTINEL',
                created_at=(at-timedelta(minutes=90)).replace(tzinfo=None),due_at=due.replace(tzinfo=None) if due else None,
                resolved_at=(due+timedelta(minutes=completion)).replace(tzinfo=None) if completion is not None else None,
                dispatch_status='QUEUED' if name=='queued' else 'REVIEW_REQUIRED' if name=='review' else 'ASSIGNED' if aid else 'READY'))
            if name=='late':c.execute(update(assignments).where(assignments.c.id==aid).values(ended_at=at.replace(tzinfo=None),end_reason='CLOSED'))
            if name in ('review','queued','pending'):
                c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code={'review':'LOW_SCORE','queued':'NO_CAPACITY','pending':'REOPEN_REQUEST'}[name],
                    blocker=name!='queued',dedupe_key=uuid.uuid4().hex,created_at=(at-timedelta(minutes=10)).replace(tzinfo=None),
                    requested_at=(at-timedelta(minutes=5)).replace(tzinfo=None) if name=='pending' else None,
                    resolution_json={'PRIVATE_REVIEW_SECRET':'hidden'}))
            if name=='review':c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code='SLA_RISK',blocker=True,
                dedupe_key='risk-proxy:'+uuid.uuid4().hex,created_at=(at-timedelta(minutes=10)).replace(tzinfo=None)))
            if name=='pending':c.execute(insert(reviews).values(ticket_id=tid,input_revision=1,reason_code='SLA_RISK',blocker=False,
                dedupe_key='sla-monitor:v1:'+uuid.uuid4().hex,created_at=(at-timedelta(minutes=10)).replace(tzinfo=None)))
            c.execute(insert(comments).values(ticket_id=tid,author_id=901,body='PRIVATE_COMMENT_SENTINEL',visibility='INTERNAL'))
    return ids,at


def test_all_due_tickets_denominator_pending_exclusion_and_actual_lateness(mysql):
    engine,_=mysql
    ids,at=cohort(engine)
    report=read_report(engine,900,'sla',clock=lambda:at,window_start=at-timedelta(hours=2))
    counts=report.due_cohort
    assert counts['ticket_count']==7 and counts['completed_count']==3 and counts['current_demand_count']==4
    assert counts['completed_on_time_count']==2 and counts['completed_late_count']==1 and counts['pending_reopen_count']==1
    assert counts['missed_deadline_count']==5 and counts['missed_deadline_rate']==pytest.approx(5/7)
    assert counts['on_time_rate']==pytest.approx(2/7) and counts['unassigned_current_demand_count']==2
    assert counts['late_completed_mean_minutes']==counts['late_completed_max_minutes']==5
    assert report.current_snapshot['near_deadline_count']==1 and report.current_snapshot['breached_count']==4
    assert report.deadline_coverage['missing_deadline_count']==report.deadline_coverage['invalid_deadline_count']==1
    assert report.risk_proxy['open_risk_proxy_ticket_count']==1
    assert 'PRIVATE_' not in report.model_dump_json()
    dispatch=read_report(engine,900,'dispatch',clock=lambda:at,window_start=at-timedelta(hours=2))
    assert dispatch.creation_cohort['ticket_count']==10 and dispatch.creation_cohort['assigned_ticket_count']==5
    assert dispatch.creation_cohort['unassigned_ticket_count']==5 and dispatch.creation_cohort['assigned_rate']==.5
    assert dispatch.assignment_records['total']==dispatch.assignment_records['manual']==5


def test_persisted_auto_manual_and_run_status_are_separate_from_computed_proposals(mysql):
    engine,_=mysql
    at=now().replace(tzinfo=timezone.utc)
    tids=[owned(engine)[0] for _ in range(3)]+[fresh_ticket(engine)]
    with engine.begin() as c:
        policy=c.execute(select(policies.c.id).where(policies.c.status=='ACTIVE')).scalar_one()
        for tid,status in zip(tids[:2],('COMMITTED','COMPUTED')):
            rid=str(uuid.uuid4())
            c.execute(insert(runs).values(id=rid,snapshot_id=rid,dispatch_version=1,input_hash='a'*64,input_json={},
                solver_status='OPTIMAL',run_status=status,policy_version_id=policy,metadata_json={'PRIVATE_RUN_SECRET':'hidden'},
                created_at=(at-timedelta(minutes=2)).replace(tzinfo=None)))
            c.execute(update(assignments).where(assignments.c.ticket_id==tid).values(source='AUTO',run_id=rid,assigned_by=None,reason=None))
    report=read_report(engine,900,'dispatch',clock=lambda:at)
    assert report.creation_cohort['ticket_count']==4 and report.creation_cohort['assigned_ticket_count']==3
    assert report.creation_cohort['first_assignment_auto_count']==2 and report.creation_cohort['first_assignment_manual_count']==1
    assert report.assignment_records['auto']==2 and report.assignment_records['manual']==1
    assert report.assignment_records['auto_committed']==report.assignment_records['auto_uncommitted_or_missing_run']==1
    assert report.auto_assignment_run_statuses=={'COMMITTED':1,'COMPUTED':1}
    assert report.run_creation_cohort=={'COMMITTED':1,'COMPUTED':1}
    assert report.run_solver_statuses=={'OPTIMAL':2}
    assert 'PRIVATE_' not in report.model_dump_json()


def test_empty_cohort_null_and_time_boundaries(mysql):
    engine,_=mysql
    at=now().replace(tzinfo=timezone.utc)
    end=at-timedelta(days=365)
    report=read_report(engine,900,'sla',clock=lambda:at,window_start=end-timedelta(days=1),window_end=end)
    assert report.due_cohort['ticket_count']==0 and report.due_cohort['missed_deadline_rate'] is None
    assert report.due_cohort['on_time_rate'] is None


@pytest.mark.parametrize('email',['requester@helpdesk.demo','requester2@helpdesk.demo','supervisor@helpdesk.demo','admin@helpdesk.demo'])
def test_report_read_not_granted_by_other_roles(mysql,client,email):
    h=headers(client,email)
    for kind in ('dispatch','sla'):
        response=client.get('/api/v1/reports/'+kind,headers=h)
        assert response.status_code==403


def test_api_current_authority_scope_timezone_and_read_only_aggregate_projection(mysql,client):
    engine,_=mysql
    cohort(engine)
    h=headers(client,'manager@helpdesk.demo')
    statements=[]
    def observe(c,cursor,statement,parameters,context,many):
        verb=statement.strip().split()[0].upper();statements.append(verb)
        assert verb in ('SELECT','SHOW','SET','START','ROLLBACK')
    sql_event.listen(engine,'before_cursor_execute',observe)
    try:
        for kind in ('dispatch','sla'):
            response=client.get('/api/v1/reports/'+kind,headers=h)
            assert response.status_code==200 and 'PRIVATE_' not in response.text
            assert response.json()['department_id']==1 and response.json()['as_of'].endswith('Z')
            assert 'definitions' in response.json() and response.json()['measurement_source']=='APPLICATION_DATABASE'
        outside=client.get('/api/v1/reports/sla?department_id=2',headers=h)
        assert outside.status_code==403
        naive=client.get('/api/v1/reports/sla?window_start=2026-01-01T00:00:00',headers=h)
        assert naive.status_code==422
        future=client.get('/api/v1/reports/sla?window_end=2099-01-01T00:00:00Z',headers=h)
        assert future.status_code==422
    finally:sql_event.remove(engine,'before_cursor_execute',observe)
    assert 'START' in statements and 'SET' in statements
    with engine.begin() as c:c.execute(delete(user_roles).where(user_roles.c.user_id==900,user_roles.c.role_code=='IT_MANAGER'))
    denied=client.get('/api/v1/reports/sla',headers=h)
    assert denied.status_code==403
    with engine.begin() as c:c.execute(update(users).where(users.c.id==900).values(is_active=False))
    disabled=client.get('/api/v1/reports/sla',headers=h)
    assert disabled.status_code==401
