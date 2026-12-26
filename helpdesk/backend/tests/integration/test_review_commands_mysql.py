"""P7-01 review decisions through real commands and HTTP on exact run schemas."""
from datetime import timedelta, timezone
import json
from threading import Barrier, Thread
import uuid

import pytest
from sqlalchemy import delete, event as sql_event, insert, select, update

from app.models import analyses, assignments, comments, events, idempotency, jobs, notifications, policies, reviews, state, tickets, user_roles, users
from app.modules.dispatch.service import DispatchService
from app.modules.reviews.service import ReviewService
from app.schemas.contracts import ReviewDecision
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate, business
from test_ticket_lifecycle_mysql import SETTINGS, client, fresh_ticket, headers, owned, post, row
from test_analysis_mysql import pipeline, intake, claim, run_claim


def decide(engine, tid, *, action='VALIDATE', version=3, changes=None, reasons=(), key=None):
    payload = ReviewDecision(expected_version=version, action=action, changes=changes,
        resolved_reasons=reasons, reason='Đã đối chiếu thông tin và từng lý do cần xem xét.')
    return ReviewService(engine, SETTINGS).command(901, tid, key or uuid.uuid4().hex, payload, uuid.uuid4().hex)


def add_reviews(engine, tid, reasons):
    with engine.begin() as c:
        for reason in reasons:
            c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code=reason,
                blocker=True, dedupe_key=f'ticket:{tid}:reason:{reason}:revision:1'))


def test_each_reason_is_explicit_and_validation_alone_cannot_bypass_blocker(mysql):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    add_reviews(engine, tid, ('LOW_SCORE', 'LOW_MARGIN', 'INCOMPLETE_INFO'))
    result = decide(engine, tid)[1]
    assert result['dispatch_status'] == 'REVIEW_REQUIRED' and len(result['remaining_blockers']) == 3
    first = decide(engine, tid, version=4, reasons=('LOW_SCORE',))[1]
    assert first['resolved_reasons'] == ['LOW_SCORE'] and set(first['remaining_blockers']) == {'LOW_MARGIN', 'INCOMPLETE_INFO'}
    last = decide(engine, tid, version=5, reasons=('LOW_MARGIN', 'INCOMPLETE_INFO'))[1]
    assert last['dispatch_status'] == 'READY' and last['remaining_blockers'] == []
    with engine.connect() as c:
        cases = c.execute(select(reviews).where(reviews.c.ticket_id == tid)).mappings().all()
        assert all(r['status'] == 'RESOLVED' and r['resolution_json']['reason_code'] == r['reason_code']
            and r['resolution_json']['actor_id'] == 901 and r['resolution_json']['policy_hash'] for r in cases)


def test_correct_invalidates_marker_and_correct_and_validate_binds_exact_data(mysql):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    before = row(engine, tid)
    first = decide(engine, tid, action='CORRECT', changes={'estimated_minutes': 45})[1]
    changed = row(engine, tid)
    assert changed['input_revision'] == 1 and changed['row_version'] == 4
    assert changed['information_source'] == 'MANUAL' and changed['validated_revision'] is None
    assert changed['validated_by'] is changed['validated_at'] is None and first['dispatch_status'] == 'REVIEW_REQUIRED'
    assert changed['effective_data_hash'] != before['effective_data_hash'] and changed['due_at'] <= before['due_at']
    second = decide(engine, tid, version=4, action='CORRECT_AND_VALIDATE', changes={'estimated_minutes': 50})[1]
    current = row(engine, tid)
    assert current['information_source'] == 'MANUAL_VALIDATED' and current['validated_revision'] == 1
    assert current['effective_data_hash'] == second['effective_data_hash'] and current['validated_by'] == 901
    assert DispatchService(engine).snapshot(snapshot_id=uuid.uuid4().hex).snapshot.tickets[0].effective.estimated_minutes == 50


def test_form_requirement_order_roundtrips_into_auto_gate_and_manual_assignment(mysql):
    from app.models import skills as catalog
    from app.modules.dispatch.manual_assignment import ManualAssignmentService
    from app.schemas.contracts import ManualAssign
    engine, _ = mysql
    tid = fresh_ticket(engine)
    with engine.connect() as c:
        rows = list(c.execute(select(catalog.c.id, catalog.c.code).where(catalog.c.code.in_(('NET_BASIC', 'LAN_TCPIP')))
            .order_by(catalog.c.id)).mappings())
    assert len(rows) == 2
    skills = [dict(skill_id=r['id'], code=r['code'], min_level=2,
        mandatory=True, importance=1.0, source='MANUAL', evidence='Verified reversed form order') for r in reversed(rows)]
    decision = decide(engine, tid, action='CORRECT_AND_VALIDATE', changes={'required_skills': skills})[1]
    bundle = DispatchService(engine).snapshot(snapshot_id=uuid.uuid4().hex)
    assert bundle.snapshot.tickets[0].effective.effective_data_hash == decision['effective_data_hash']
    result = ManualAssignmentService(engine, SETTINGS).command(901, tid, uuid.uuid4().hex,
        ManualAssign(expected_version=4, technician_id=1, reason='Verified persisted requirements'), uuid.uuid4().hex)
    assert result[0] == 200 and row(engine, tid)['ticket_status'] == 'ASSIGNED'


def test_input_changes_revision_policy_deadline_and_immediate_critical(mysql):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    before = row(engine, tid)
    result = decide(engine, tid, action='CORRECT_AND_VALIDATE', changes={'impact': 'HIGH', 'urgency': 'HIGH'})[1]
    current = row(engine, tid)
    assert current['input_revision'] == current['validated_revision'] == 2 and current['row_version'] == 4
    assert current['priority'] == 'P1_CRITICAL' and current['current_analysis_id'] is None
    assert current['due_at'] == before['created_at'] + timedelta(minutes=120)
    assert result['dispatch_status'] == 'REVIEW_REQUIRED' and result['remaining_blockers'] == ['CRITICAL']
    with engine.connect() as c:
        assert c.execute(select(notifications.c.kind).where(notifications.c.ticket_id == tid)).scalars().all() == ['CRITICAL']
    assert not DispatchService(engine).snapshot(snapshot_id=uuid.uuid4().hex).snapshot.tickets


@pytest.mark.parametrize('status', ['ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'])
def test_after_assignment_correction_preserves_owner_accepted_reservation(mysql, status):
    engine, _ = mysql
    tid, aid = owned(engine, status=status, minutes=17)
    with engine.connect() as c:
        old_assignment = dict(c.execute(select(assignments).where(assignments.c.id == aid)).mappings().one())
    decide(engine, tid, action='CORRECT_AND_VALIDATE', changes={'estimated_minutes': 90})
    current = row(engine, tid)
    assert current['ticket_status'] == status and current['dispatch_status'] == 'ASSIGNED' and current['remaining_minutes'] == 17
    with engine.connect() as c:
        assert dict(c.execute(select(assignments).where(assignments.c.id == aid)).mappings().one()) == old_assignment
        assert c.execute(select(reviews.c.reason_code).where(reviews.c.ticket_id == tid)).scalar_one() == 'DATA_CHANGED_AFTER_ASSIGNMENT'


@pytest.mark.parametrize('reasons', [('LOW_SCORE', 'LOW_SCORE'), ('AMBIGUOUS',), ('SLA_RISK',), ('CRITICAL',)])
def test_invalid_reason_resolution_rolls_back(mysql, reasons):
    engine, _ = mysql
    tid = fresh_ticket(engine, priority='P1_CRITICAL' if reasons == ('CRITICAL',) else 'P3_MEDIUM')
    add_reviews(engine, tid, ('LOW_SCORE', 'SLA_RISK', 'CRITICAL'))
    before = business(engine)
    with pytest.raises(DomainError):
        decide(engine, tid, reasons=reasons)
    assert business(engine) == before


def test_request_info_uses_public_question_and_private_reason(mysql, client):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    result = post(client, tid, 'request-info', dict(expected_version=3, question='Máy nào gặp lỗi?', reason='PRIVATE_REVIEW_REASON'), h=h)
    assert result.status_code == 200
    public = client.get(f'/api/v1/tickets/{tid}/comments', headers=headers(client, 'requester@helpdesk.demo'))
    assert 'Máy nào gặp lỗi?' in public.text and 'PRIVATE_REVIEW_REASON' not in public.text
    invalid = post(client, tid, 'review-decision', dict(expected_version=4, action='REQUEST_INFO', reason='private'), h=h)
    assert invalid.status_code == 422 and row(engine, tid)['row_version'] == 4
    assert row(engine, tid)['ticket_status'] == 'OPEN'


def test_new_request_info_reopens_resolved_reason_and_preserves_previous_decision_audit(mysql, client):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    add_reviews(engine, tid, ('INCOMPLETE_INFO',))
    decide(engine, tid, reasons=('INCOMPLETE_INFO',))
    h = headers(client, 'supervisor@helpdesk.demo')
    assert post(client, tid, 'request-info', dict(expected_version=4, question='Một câu hỏi mới cần làm rõ.', reason='New evidence requires clarification'), h=h).status_code == 200
    with engine.connect() as c:
        case = c.execute(select(reviews).where(reviews.c.ticket_id == tid)).mappings().one()
        assert case['status'] == 'OPEN' and case['blocker'] and case['resolution_json'] is None
        audit = c.execute(select(events.c.before_after_json).where(events.c.ticket_id == tid, events.c.type == 'REVIEW_REOPENED')).scalar_one()
        assert audit['before']['resolution']['action'] == 'VALIDATE'
    assert decide(engine, tid, version=5)[1]['dispatch_status'] == 'REVIEW_REQUIRED'
    assert decide(engine, tid, version=6, reasons=('INCOMPLETE_INFO',))[1]['dispatch_status'] == 'READY'


@pytest.mark.parametrize('email', ['requester@helpdesk.demo', 'requester2@helpdesk.demo', 'tech2@helpdesk.demo', 'manager@helpdesk.demo', 'admin@helpdesk.demo'])
def test_review_http_deny_cross_roles(mysql, client, email):
    tid = fresh_ticket(mysql[0])
    assert post(client, tid, 'review-decision', dict(expected_version=3, action='VALIDATE', reason='valid'),
        h=headers(client, email)).status_code == 403


@pytest.mark.parametrize('authority_change', ['role', 'account'])
def test_review_http_key_reuse_stale_missing_and_authority_before_replay(mysql, client, authority_change):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    payload = dict(expected_version=3, action='VALIDATE', reason='checked')
    first = post(client, tid, 'review-decision', payload, h=h, key='same')
    assert first.status_code == 200, first.text
    assert post(client, tid, 'review-decision', payload, h=h, key='same').json() == first.json()
    assert post(client, tid, 'review-decision', {**payload, 'reason': 'different'}, h=h, key='same').status_code == 409
    assert post(client, tid, 'review-decision', payload, h=h).status_code == 409
    assert post(client, 999999, 'review-decision', payload, h=h).status_code == 404
    with engine.begin() as c:
        if authority_change == 'role':
            c.execute(delete(user_roles).where(user_roles.c.user_id == 901, user_roles.c.role_code == 'SUPERVISOR'))
        else:
            c.execute(update(users).where(users.c.id == 901).values(is_active=False))
    assert post(client, tid, 'review-decision', payload, h=h, key='same').status_code == (403 if authority_change == 'role' else 401)


def test_review_event_failure_rolls_back_marker_reviews_and_receipt(mysql):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    add_reviews(engine, tid, ('LOW_SCORE',))
    before = business(engine)
    def fail(c, cursor, statement, parameters, context, many):
        if statement.startswith('UPDATE review_cases'):
            raise RuntimeError('INJECTED_REVIEW_FAILURE')
    sql_event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='INJECTED_REVIEW_FAILURE'):
            decide(engine, tid, reasons=('LOW_SCORE',), key='rollback')
    finally:
        sql_event.remove(engine, 'before_cursor_execute', fail)
    assert business(engine) == before
    assert decide(engine, tid, reasons=('LOW_SCORE',), key='rollback')[0] == 200


def test_two_review_commands_cannot_overwrite_same_version(mysql):
    engine, _ = mysql
    tid = fresh_ticket(engine)
    barrier, results = Barrier(2), []
    def run(minutes):
        barrier.wait()
        try:
            results.append(decide(engine, tid, action='CORRECT_AND_VALIDATE', changes={'estimated_minutes': minutes})[0])
        except DomainError as error:
            results.append(error.status)
    threads = [Thread(target=run, args=(n,)) for n in (40, 50)]
    for t in threads: t.start()
    for t in threads: t.join(20); assert not t.is_alive()
    assert sorted(results) == [200, 409] and row(engine, tid)['row_version'] == 4


def test_late_real_nlp_and_old_proposal_do_not_overwrite_correction(mysql, pipeline):
    engine, _ = mysql
    tid, _ = intake(engine)
    item = claim(engine)
    class CorrectDuringInference:
        def run(self, snapshot):
            result = pipeline.run(snapshot)
            decide(engine, tid, version=1, action='CORRECT_AND_VALIDATE',
                changes={'category': 'NETWORK', 'estimated_minutes': 35})
            return result
    from app.modules.analysis.service import AnalysisService
    from app.modules.analysis.contracts import AnalysisJob, AnalysisFailure
    from app.worker.handlers.analyze_ticket import AnalyzeTicket
    from app.worker.runner import JobContext, JobFailure
    from threading import Event
    with pytest.raises(JobFailure, match='SNAPSHOT_STALE'):
        AnalyzeTicket(AnalysisService(engine, CorrectDuringInference()))(JobContext(item, Event(), None))
    protected = row(engine, tid)
    retry = run_claim(engine, pipeline, item)
    assert retry.state == 'COMMITTED' and not retry.applied and row(engine, tid) == protected
    with engine.connect() as c:
        original = dict(c.execute(select(analyses).where(analyses.c.ticket_id == tid)).mappings().one())
    computed = DispatchService(engine).compute(key=uuid.uuid4().hex)
    decide(engine, tid, version=2, action='CORRECT', changes={'estimated_minutes': 55})
    assert DispatchService(engine).commit(computed.run_id).status == 'STALE'
    with engine.connect() as c:
        assert dict(c.execute(select(analyses).where(analyses.c.id == original['id'])).mappings().one()) == original
        assert c.execute(select(assignments.c.id).where(assignments.c.ticket_id == tid)).first() is None
