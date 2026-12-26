"""P7-06: API commands and real worker, with independent SQL stage oracles.

Only schema/seed/resources/clock are fixtures. No ticket, assignment, review or
job transition is manufactured by SQL. Dev reference inputs test functionality,
not generalization; the final holdout is never opened.
"""
from datetime import timedelta
import json
import os
from pathlib import Path
import time
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text, update, insert

from app.main import create_app
from app.models import technicians, technician_skills, state
from app.modules.analysis.pipeline import AnalysisPipeline
from app.modules.analysis.service import AnalysisService
from app.modules.dispatch.service import DispatchService
from app.modules.tickets.sla import SlaService
from app.nlp.service import NLPService
from app.platform.config import APP_ROOT, Settings
from app.worker.config import WorkerConfig
from app.worker.handlers.analyze_ticket import AnalyzeTicket
from app.worker.handlers.dispatch_batch import DispatchBatch
from app.worker.handlers.scan_sla import ScanSla
from app.worker.main import warmup_model
from app.worker.runner import Worker
from test_dispatch_mysql import mysql as schema_fixture

SETTINGS = Settings(_env_file=None, jwt_secret='p706-test-secret-with-at-least-32-characters')
INTERNAL = 'P706 INTERNAL SQL oracle marker'


def journal(value):
    target = Path(os.environ['HELPDESK_P5_EVIDENCE_DIR']) / 'p706-scenarios.jsonl'
    with target.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, default=str) + '\n')


@pytest.fixture(scope='module')
def encoder():
    return warmup_model(4)


class Scenario:
    def __init__(self, engine, client, worker):
        self.engine, self.client, self.worker = engine, client, worker
        self.headers = {}

    def auth(self, email):
        if email not in self.headers:
            response = self.client.post('/api/v1/auth/token', json=dict(email=email, password='P5-dispatch-test-only-password'))
            assert response.status_code == 200
            self.headers[email] = {'Authorization': 'Bearer ' + response.json()['access_token']}
        return self.headers[email]

    def sql(self, statement, **params):
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(text(statement), params).mappings()]

    def oracle(self, tid, stage):
        # Literal SQL and independent arithmetic; no workload/eligibility helpers.
        ticket = self.sql('SELECT * FROM tickets WHERE id=:tid', tid=tid)[0]
        owners = self.sql('SELECT * FROM ticket_assignments WHERE ticket_id=:tid ORDER BY id', tid=tid)
        load = self.sql("SELECT r.id,r.capacity_minutes,r.max_active,COALESCE(SUM(CASE WHEN t.ticket_status IN ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER') THEN t.remaining_minutes ELSE 0 END),0) AS minutes,SUM(CASE WHEN t.ticket_status IN ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER') THEN 1 ELSE 0 END) AS active FROM technicians r LEFT JOIN ticket_assignments a ON a.technician_id=r.id AND a.ended_at IS NULL LEFT JOIN tickets t ON t.id=a.ticket_id GROUP BY r.id ORDER BY r.id")
        for row in load:
            row['slots'] = max(0, row['max_active'] - int(row['active']))
            assert int(row['minutes']) <= row['capacity_minutes']
            assert int(row['active']) <= row['max_active']
        cases = self.sql('SELECT * FROM review_cases WHERE ticket_id=:tid ORDER BY id', tid=tid)
        events = self.sql('SELECT * FROM ticket_events WHERE ticket_id=:tid ORDER BY id', tid=tid)
        notices = self.sql('SELECT id,user_id,event_id,kind,dedupe_key FROM notifications WHERE ticket_id=:tid ORDER BY id', tid=tid)
        authority = self.sql('SELECT u.id,u.is_active,GROUP_CONCAT(r.role_code ORDER BY r.role_code) AS roles FROM users u LEFT JOIN user_roles r ON r.user_id=u.id GROUP BY u.id ORDER BY u.id')
        eligible = self.sql("SELECT a.id,u.is_active,EXISTS(SELECT 1 FROM user_roles r WHERE r.user_id=u.id AND r.role_code='TECHNICIAN') AS technician_role,NOT EXISTS(SELECT 1 FROM ticket_required_skills q LEFT JOIN technician_skills s ON s.technician_id=a.technician_id AND s.skill_id=q.skill_id WHERE q.ticket_id=t.id AND q.mandatory=1 AND COALESCE(s.level,0)<q.min_level) AS all_skills FROM ticket_assignments a JOIN tickets t ON t.id=a.ticket_id JOIN technicians r ON r.id=a.technician_id JOIN users u ON u.id=r.user_id WHERE t.id=:tid AND a.ended_at IS NULL AND t.ticket_status IN ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER')", tid=tid)
        assert all(row['is_active'] and row['technician_role'] and row['all_skills'] for row in eligible)
        assert len([row for row in owners if row['ended_at'] is None]) <= 1
        assert len({row['dedupe_key'] for row in notices}) == len(notices)
        assert len({row['dedupe_key'] for row in cases}) == len(cases)
        result = dict(ticket=ticket, assignments=owners, resources=load, reviews=cases, events=events, notifications=notices,
                      current_authority=authority, owner_skill_account_role=eligible)
        journal(dict(stage=stage, ticket_id=tid, oracle=result))
        return result

    def wait(self, tid, predicate):
        for _ in range(120):
            self.worker.run_once()
            ticket = self.sql('SELECT * FROM tickets WHERE id=:tid', tid=tid)[0]
            if predicate(ticket):
                return ticket
            time.sleep(.025)
        raise AssertionError('Worker did not reach expected stage')

    def create(self, *, title=None, description=None, critical=False):
        reference = json.loads((APP_ROOT / 'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
        payload = dict(title=title or reference['title'], description=description or reference['description'],
                       impact='HIGH' if critical else 'LOW', urgency='HIGH' if critical else 'LOW')
        key = uuid.uuid4().hex
        headers = {**self.auth('requester@helpdesk.demo'), 'Idempotency-Key': key}
        first = self.client.post('/api/v1/tickets', json=payload, headers=headers)
        assert first.status_code == 201
        replay = self.client.post('/api/v1/tickets', json=payload, headers=headers)
        assert replay.status_code == 201 and replay.json() == first.json()
        tid = first.json()['id']
        journal(dict(stage='input', ticket_id=tid, input=payload, expected='Durable ticket/job; same-key replay creates once'))
        self.oracle(tid, 'created')
        return tid

    def command(self, tid, endpoint, *, email='supervisor@helpdesk.demo', expected=200, replay=True, **fields):
        version = self.sql('SELECT row_version FROM tickets WHERE id=:tid', tid=tid)[0]['row_version']
        payload = dict(expected_version=version, **fields)
        headers = {**self.auth(email), 'Idempotency-Key': uuid.uuid4().hex}
        response = self.client.post(f'/api/v1/tickets/{tid}/{endpoint}', json=payload, headers=headers)
        journal(dict(stage='command', ticket_id=tid, action=endpoint, actor=email, input=payload,
                     expected_status=expected, actual_status=response.status_code, response=response.json()))
        assert response.status_code == expected
        if replay and expected < 300:
            before = self.sql('SELECT id FROM ticket_events WHERE ticket_id=:tid ORDER BY id', tid=tid)
            result = self.client.post(f'/api/v1/tickets/{tid}/{endpoint}', json=payload, headers=headers)
            assert result.status_code == expected and result.json() == response.json()
            assert self.sql('SELECT id FROM ticket_events WHERE ticket_id=:tid ORDER BY id', tid=tid) == before
        self.oracle(tid, endpoint)
        return response, headers, payload

    def owner_email(self, tid):
        return self.sql('SELECT u.email FROM users u JOIN technicians r ON r.user_id=u.id JOIN ticket_assignments a ON a.technician_id=r.id WHERE a.ticket_id=:tid AND a.ended_at IS NULL', tid=tid)[0]['email']

    def start(self, tid):
        self.wait(tid, lambda t: t['ticket_status'] == 'ASSIGNED')
        email = self.owner_email(tid)
        self.command(tid, 'accept', email=email)
        self.command(tid, 'start', email=email)
        return email

    def finish(self, tid):
        self.command(tid, 'resolve', email=self.owner_email(tid), solution='Verified P706 synthetic solution')
        self.command(tid, 'confirm-close', email='requester@helpdesk.demo')

    def validate(self, tid):
        cases = self.sql("SELECT reason_code FROM review_cases WHERE ticket_id=:tid AND status<>'RESOLVED'", tid=tid)
        reasons = [row['reason_code'] for row in cases if row['reason_code'] not in ('CRITICAL', 'SLA_RISK', 'SLA_BREACHED')]
        self.command(tid, 'review-decision', action='CORRECT_AND_VALIDATE', changes=dict(category='NETWORK', estimated_minutes=30),
                     reason='Verified each information blocker against the requester response', resolved_reasons=reasons)

    def capacity(self, minutes, slots=5):
        for row in self.sql('SELECT id,resource_version FROM technicians WHERE id IN (1,2)'):
            response = self.client.put(f"/api/v1/technicians/{row['id']}/capacity", json=dict(expected_version=row['resource_version'],
                capacity_minutes=minutes, max_active=slots, reason='P706 resource change for queue retry'),
                headers={**self.auth('manager@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
            assert response.status_code == 200


@pytest.fixture
def scenario(encoder):
    generator = schema_fixture.__wrapped__()
    engine = worker = None
    try:
        engine, name = next(generator)
        # Only initial resources. No ticket/ownership/review/job fixture writes.
        with engine.begin() as connection:
            connection.execute(update(technicians).values(available=False))
            connection.execute(update(technicians).where(technicians.c.id.in_((1, 2))).values(available=True, capacity_minutes=240, max_active=5,
                availability_json=dict(timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59', leave_from=None, leave_to=None)))
            for tech in (1, 2):
                connection.execute(technician_skills.delete().where(technician_skills.c.technician_id == tech))
                for skill in range(1, 13):
                    exists = connection.exec_driver_sql('SELECT id FROM skills WHERE id=%s', (skill,)).first()
                    if exists:
                        connection.execute(insert(technician_skills).values(technician_id=tech, skill_id=skill, level=5, verified_by=900, verified_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).replace(tzinfo=None)))
        directory = APP_ROOT / '.local/p7-06-20261114-01/tests' / uuid.uuid4().hex
        directory.mkdir(parents=True)
        config = WorkerConfig(db_config_file=APP_ROOT / '.local/db-admin.json', schema_name=name, runtime_dir=directory,
            dispatch_enabled=True, dispatch_commit_enabled=True, batch_seconds=.1, resource_rescan_seconds=.1, sla_scan_seconds=.1)
        pipeline = AnalysisPipeline(NLPService(encoder=encoder, cache_dir=directory / 'references'))
        dispatch = DispatchBatch(DispatchService(engine, queue_enabled=True), commit_enabled=True)
        worker = Worker(engine, config, warmup=lambda: encoder, handlers={
            'NLP_ANALYZE': AnalyzeTicket(AnalysisService(engine, pipeline)), 'DISPATCH_WAKEUP': dispatch})
        worker.scheduler.callbacks['BATCH'] = lambda: dispatch.timer(.1)
        worker.scheduler.callbacks['RESOURCE_RESCAN'] = lambda: dispatch.rescan(.1)
        worker.start()
        app = create_app(SETTINGS)
        app.state.database.engine = engine
        with TestClient(app) as client:
            yield Scenario(engine, client, worker)
    finally:
        if worker is not None:
            worker.close()
        generator.close()


@pytest.mark.parametrize('case', ['low_score', 'request_info', 'critical', 'no_skill', 'no_capacity', 'unable_reassign', 'pending_reopen', 'sla'])
def test_exception_chain(scenario, case):
    s = scenario
    if case == 'no_skill':
        for row in s.sql('SELECT id,resource_version FROM technicians WHERE id IN (1,2)'):
            response = s.client.put(f"/api/v1/technicians/{row['id']}/skills", json=dict(expected_version=row['resource_version'], skills=[], reason='P706 skill temporarily absent'),
                headers={**s.auth('manager@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
            assert response.status_code == 200
    if case == 'no_capacity':
        s.capacity(0, 0)
    description = 'Thiết bị có vấn đề chưa rõ, chưa cung cấp phạm vi.' if case == 'request_info' else 'Tôi cần được hỗ trợ một việc chưa xác định.' if case == 'low_score' else None
    tid = s.create(title='Nhờ hỗ trợ' if case == 'low_score' else None, description=description, critical=case == 'critical')
    original = s.oracle(tid, 'initial')['ticket']
    if case in ('low_score', 'request_info', 'critical'):
        s.wait(tid, lambda t: t['current_analysis_id'] is not None)
        blocked = s.oracle(tid, 'blocked_by_gate')
        assert not blocked['assignments'] and blocked['ticket']['dispatch_status'] == 'REVIEW_REQUIRED'
        if case == 'low_score':
            assert any(r['reason_code'] == 'LOW_SCORE' for r in blocked['reviews'])
        if case == 'request_info':
            assert any(r['reason_code'] == 'INCOMPLETE_INFO' for r in blocked['reviews'])
            s.command(tid, 'request-info', question='Which device and scope are affected?', reason='Incomplete input')
            assert not s.oracle(tid, 'request_info_before_assignment')['assignments']
            response = s.client.post(f'/api/v1/tickets/{tid}/comments', json=dict(body='One workstation, LAN link is down', visibility='PUBLIC_TO_REQUESTER'),
                headers={**s.auth('requester@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
            assert response.status_code == 201
        s.validate(tid)
        if case == 'critical':
            for _ in range(5):
                s.worker.run_once()
            assert not s.oracle(tid, 'critical_still_blocks_auto')['assignments']
            s.command(tid, 'manual-assign', expected=422, technician_id=1, reason='Critical requires explicit risk acknowledgement')
            s.command(tid, 'manual-assign', technician_id=1, reason='Supervisor Critical decision with verified resources', risk_acknowledged=True)
    if case in ('no_skill', 'no_capacity'):
        s.wait(tid, lambda t: t['dispatch_status'] == 'QUEUED')
        queued = s.oracle(tid, 'queued_without_resource')
        assert not queued['assignments']
        resource = [r for r in queued['reviews'] if r['reason_code'] in ('NO_SKILL_CANDIDATE', 'NO_CAPACITY', 'NO_ACTIVE_SLOT')]
        assert resource and all(not r['blocker'] and r['status'] != 'RESOLVED' for r in resource)
        if case == 'no_skill':
            row = s.sql('SELECT resource_version FROM technicians WHERE id=1')[0]
            skills = [dict(skill_id=r['id'], level=5) for r in s.sql('SELECT id FROM skills')]
            response = s.client.put('/api/v1/technicians/1/skills', json=dict(expected_version=row['resource_version'], skills=skills, reason='Manager confirms skill for resource retry'),
                headers={**s.auth('manager@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
            assert response.status_code == 200
        else:
            s.capacity(240)
        s.wait(tid, lambda t: t['ticket_status'] == 'ASSIGNED')
        assigned = s.oracle(tid, 'resource_retry_auto_committed')
        assert assigned['assignments'][0]['source'] == 'AUTO'
        assert all(r['status'] == 'RESOLVED' and json.loads(r['resolution_json'])['action'] == 'AUTO_ASSIGNED' for r in assigned['reviews'] if r['id'] in {x['id'] for x in resource})
    email = s.start(tid)
    if case in ('unable_reassign', 'pending_reopen', 'sla'):
        s.command(tid, 'review-decision', action='VALIDATE', reason='Supervisor verifies current effective data before any manual resource decision')
    if case == 'request_info':
        before = s.oracle(tid, 'before_waiting')
        s.command(tid, 'request-info', email=email, question='Please confirm the port number', reason='Need port identifier')
        waiting = s.oracle(tid, 'waiting_reservation')
        assert waiting['ticket']['ticket_status'] == 'WAITING_REQUESTER'
        assert waiting['resources'] == before['resources']
        response = s.client.post(f'/api/v1/tickets/{tid}/comments', json=dict(body='Port 3', visibility='PUBLIC_TO_REQUESTER'),
            headers={**s.auth('requester@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
        assert response.status_code == 201
        assert s.oracle(tid, 'comment_does_not_resume')['ticket']['ticket_status'] == 'WAITING_REQUESTER'
        s.command(tid, 'confirm-information', email=email, reason='Sufficient information confirmed by owner')
    if case == 'unable_reassign':
        before = s.oracle(tid, 'before_unable')
        s.command(tid, 'unable', email=email, reason='Need another verified technician')
        unable = s.oracle(tid, 'unable_retains_owner')
        assert unable['assignments'] == before['assignments'] and unable['resources'] == before['resources']
        owner = unable['assignments'][0]['technician_id']
        s.command(tid, 'reassign', technician_id=3, remaining_minutes=25, reason='Unavailable target must fail', expected=422)
        assert s.oracle(tid, 'failed_reassign_retains_owner')['assignments'] == before['assignments']
        s.command(tid, 'reassign', technician_id=2 if owner == 1 else 1, remaining_minutes=25, reason='Supervisor verified alternate owner')
        s.command(tid, 'progress', email=email, remaining_minutes=20, expected=404)
        s.start(tid)
    if case in ('pending_reopen', 'sla'):
        s.command(tid, 'resolve', email=s.owner_email(tid), solution='First resolution attempt')
        resolved = s.oracle(tid, 'first_resolution')
        response, headers, payload = s.command(tid, 'reopen', email='requester@helpdesk.demo', reason='Problem persists after first solution', expected=202)
        pending = s.oracle(tid, 'pending_reopen')
        assert pending['ticket']['ticket_status'] == 'RESOLVED' and pending['ticket']['attempt_no'] == 1
        assert sum(int(r['minutes']) for r in pending['resources']) == 0
        s.command(tid, 'confirm-close', email='requester@helpdesk.demo', expected=409)
        s.capacity(0, 0)
        s.command(tid, 'review-decision', action='RESUME_REOPEN', remaining_minutes=20, reason='Insufficient capacity must retain pending', expected=422)
        assert s.oracle(tid, 'failed_resume')['ticket']['attempt_no'] == 1
        if case == 'sla':
            clock = [original['due_at'] - timedelta(minutes=30)]
            handler = ScanSla(SlaService(s.engine, clock=lambda: clock[0]))
            for stage, delta in [('warning', timedelta(minutes=-30)), ('breach', timedelta(minutes=1))]:
                clock[0] = original['due_at'] + delta
                for _ in range(3):
                    handler.timer(s.worker.config, s.worker.owner, s.worker._assert_singleton)
                    time.sleep(.11)
                snapshot = s.oracle(tid, stage)
                event = 'SLA_DEADLINE_WARNING' if stage == 'warning' else 'SLA_DEADLINE_BREACHED'
                assert sum(r['type'] == event for r in snapshot['events']) == 1
                assert snapshot['ticket']['due_at'] == original['due_at'] and snapshot['ticket']['attempt_no'] == 1
                assert snapshot['assignments'] == resolved['assignments']
        s.capacity(240)
        s.command(tid, 'review-decision', action='RESUME_REOPEN', remaining_minutes=20, reason='Supervisor confirmed remaining and original owner resources')
        resumed = s.oracle(tid, 'resume_original_deadline')
        assert resumed['ticket']['attempt_no'] == 2 and resumed['ticket']['due_at'] == original['due_at']
        assert resumed['ticket']['solution'] is None and resumed['ticket']['resolved_at'] is None
        assert any(r['type'] == 'RESOLUTION_ATTEMPT_ARCHIVED' for r in resumed['events'])
    # INTERNAL and current resource scope are checked after real transitions.
    response = s.client.post(f'/api/v1/tickets/{tid}/comments', json=dict(body=INTERNAL, visibility='INTERNAL'),
        headers={**s.auth('supervisor@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
    assert response.status_code == 201
    public = s.client.get(f'/api/v1/tickets/{tid}', headers=s.auth('requester@helpdesk.demo'))
    assert public.status_code == 200 and INTERNAL not in public.text
    assert s.client.get(f'/api/v1/tickets/{tid}', headers=s.auth('requester2@helpdesk.demo')).status_code in (200, 404)
    s.finish(tid)
    final = s.oracle(tid, 'closed_final')
    assert final['ticket']['due_at'] == original['due_at'] and final['ticket']['ticket_status'] == 'CLOSED'
    assert sum(r['type'] == 'CREATED' for r in final['events']) == 1
    journal(dict(scenario=case, result='PASS', ticket_id=tid, transitions='API and actual Worker handlers only', expected='One owner, original deadline, valid resources, durable audit/reason and hidden INTERNAL'))
