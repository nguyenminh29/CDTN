"""Genuine MySQL scope, policy/resource snapshots and read-only GET acceptance."""
from datetime import timedelta, timezone
import copy
import hashlib
import json
from threading import Thread
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event, insert, select, update

from app.main import create_app
from app.models import (assignments, comments, metadata, policies, reviews, state,
    technician_skills, technicians, tickets, user_roles, users)
from app.modules.dispatch.queries import read_candidates
from app.platform.config import Settings
from app.shared.hashing import canonical_hash
from test_dispatch_mysql import AT, manual_ticket, mysql
from test_dispatch_commit_mysql import baseline_inputs, isolate, only_one_tech
from test_ticket_lifecycle_mysql import headers, owned


@pytest.fixture
def client(mysql):
    app = create_app(Settings(_env_file=None, jwt_secret='p604-test-secret-with-at-least-32-characters'))
    app.state.database.engine = mysql[0]
    with TestClient(app) as value:
        yield value


@pytest.fixture(autouse=True)
def retire_case_policy_versions(mysql, baseline_inputs):
    yield
    ids = [r['id'] for r in baseline_inputs['policy_versions']]
    with mysql[0].begin() as c:
        c.execute(update(policies).where(policies.c.id.not_in(ids)).values(status='RETIRED'))


def snapshot(engine):
    with engine.connect() as c:
        return {table.name: sorted(json.dumps(list(r), default=str, sort_keys=True) for r in c.execute(select(table)))
                for table in metadata.sorted_tables}


@pytest.mark.parametrize('email', ['requester@helpdesk.demo', 'requester2@helpdesk.demo', 'tech2@helpdesk.demo', 'manager@helpdesk.demo', 'admin@helpdesk.demo'])
@pytest.mark.parametrize('kind', ['review', 'candidates'])
def test_supervisor_gets_deny_cross_role_even_own(mysql, client, email, kind):
    tid = manual_ticket(mysql[0])
    path = '/api/v1/supervisor/review-cases' if kind == 'review' else f'/api/v1/tickets/{tid}/candidates'
    before = snapshot(mysql[0])
    assert client.get(path, headers=headers(client, email)).status_code == 403
    assert snapshot(mysql[0]) == before


def test_reviews_pagination_status_projection_and_internal_scope(mysql, client):
    engine, _ = mysql
    tid = manual_ticket(engine)
    with engine.begin() as c:
        for index in range(12):
            c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='LOW_SCORE' if index % 2 else 'NO_CAPACITY',
                blocker=bool(index % 2), status='OPEN' if index < 11 else 'IN_REVIEW', dedupe_key=uuid.uuid4().hex,
                resolution_json={'PRIVATE_PAYLOAD': True}))
        c.execute(insert(comments).values(ticket_id=tid, author_id=901, visibility='INTERNAL', body='PRIVATE_INTERNAL_NOTE'))
    h = headers(client, 'supervisor@helpdesk.demo')
    before = snapshot(engine)
    pages = [client.get(f'/api/v1/supervisor/review-cases?page={page}&page_size=10', headers=h) for page in (1, 2)]
    assert [len(p.json()['items']) for p in pages] == [10, 2]
    assert all(p.json()['total'] == 12 for p in pages)
    assert len({r['id'] for p in pages for r in p.json()['items']}) == 12
    assert all('PRIVATE' not in p.text for p in pages)
    body = client.get('/api/v1/supervisor/review-cases?status=IN_REVIEW', headers=h).json()
    assert body['total'] == 1 and body['items'][0]['status'] == 'IN_REVIEW'
    assert body['as_of'].endswith(('Z', '+00:00')) and body['dispatch_version'] > 0
    assert client.get(f'/api/v1/tickets/{tid}/comments', headers=h).json()['items'][0]['body'] == 'PRIVATE_INTERNAL_NOTE'
    requester = headers(client, 'requester@helpdesk.demo')
    assert 'PRIVATE_INTERNAL_NOTE' not in client.get(f'/api/v1/tickets/{tid}', headers=requester).text
    assert snapshot(engine) == before


@pytest.mark.parametrize('change', ['role', 'account'])
def test_current_authority_is_checked_on_each_read(mysql, client, change):
    engine, _ = mysql
    tid = manual_ticket(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    assert client.get(f'/api/v1/tickets/{tid}/candidates', headers=h).status_code == 200
    with engine.begin() as c:
        if change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 901, user_roles.c.role_code == 'SUPERVISOR'))
        else: c.execute(update(users).where(users.c.id == 901).values(is_active=False))
    before = snapshot(engine)
    for path in ('/api/v1/supervisor/review-cases', f'/api/v1/tickets/{tid}/candidates'):
        assert client.get(path, headers=h).status_code == (403 if change == 'role' else 401)
    assert snapshot(engine) == before


def test_candidate_ticket_policy_is_retained_after_activation(mysql, client):
    engine, _ = mysql
    only_one_tech(engine, capacity=60, slots=3)
    tid = manual_ticket(engine)
    with engine.begin() as c:
        old = c.execute(select(policies).where(policies.c.status == 'ACTIVE')).mappings().one()
        config = copy.deepcopy(old['config_json'])
        config.update(version='p604-short-horizon', horizon_minutes=10)
        c.execute(update(policies).where(policies.c.id == old['id']).values(status='RETIRED'))
        c.execute(insert(policies).values(version=config['version'], config_json=config, config_hash=canonical_hash(config), status='ACTIVE'))
    value = read_candidates(engine, 901, tid, as_of=AT)
    assert value.policy['id'] == old['id'] and value.policy['status'] == 'RETIRED'
    candidate = next(r for r in value.items if r.technician_id == 1)
    assert candidate.horizon_minutes == 60 and candidate.resource_eligible and candidate.eligible_for_auto
    assert not value.gate_reasons
    short = client.get('/api/v1/technicians/workload', headers=headers(client, 'supervisor@helpdesk.demo')).json()
    assert next(r for r in short['items'] if r['technician_id'] == 1)['horizon_minutes'] == 10


@pytest.mark.parametrize('change,reason', [('skill', 'NO_SKILL_CANDIDATE'), ('off_shift', 'NO_AVAILABLE_TECH'),
    ('leave', 'NO_AVAILABLE_TECH'), ('minutes', 'NO_CAPACITY'), ('slots', 'NO_ACTIVE_SLOT'), ('role', 'NO_AVAILABLE_TECH'), ('account', 'NO_AVAILABLE_TECH')])
def test_candidate_resources_current_exclusions_and_revision(mysql, change, reason):
    engine, _ = mysql
    only_one_tech(engine, capacity=60, slots=2)
    tid = manual_ticket(engine, minutes=30)
    initial = read_candidates(engine, 901, tid, as_of=AT)
    assert next(r for r in initial.items if r.technician_id == 1).eligible_for_auto
    with engine.begin() as c:
        if change == 'skill': c.execute(update(technician_skills).where(technician_skills.c.technician_id == 1).values(level=1))
        elif change in ('off_shift', 'leave'):
            cfg = dict(timezone='UTC', weekdays=list(range(7)), start='10:00' if change == 'off_shift' else '00:00', end='23:59',
                leave_from=(AT-timedelta(hours=1)).isoformat() if change == 'leave' else None,
                leave_to=(AT+timedelta(hours=1)).isoformat() if change == 'leave' else None)
            c.execute(update(technicians).where(technicians.c.id == 1).values(availability_json=cfg))
        elif change == 'minutes': c.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=20))
        elif change == 'slots': c.execute(update(technicians).where(technicians.c.id == 1).values(max_active=0))
        elif change == 'role': c.execute(delete(user_roles).where(user_roles.c.user_id == 101, user_roles.c.role_code == 'TECHNICIAN'))
        elif change == 'account': c.execute(update(users).where(users.c.id == 101).values(is_active=False))
        c.execute(update(state).values(version=state.c.version+1))
        c.execute(update(technicians).where(technicians.c.id == 1).values(resource_version=technicians.c.resource_version+1))
    value = read_candidates(engine, 901, tid, as_of=AT)
    row = next(r for r in value.items if r.technician_id == 1)
    assert reason in row.exclusion_reasons and not row.eligible_for_auto
    assert value.dispatch_version == initial.dispatch_version+1 and row.resource_version == initial.items[0].resource_version+1


def test_ticket_blocker_and_reservation_states_are_separate(mysql):
    engine, _ = mysql
    only_one_tech(engine, capacity=60, slots=2)
    tid = manual_ticket(engine, minutes=30)
    with engine.begin() as c:
        c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='NO_CAPACITY', blocker=False, dedupe_key=uuid.uuid4().hex))
    value = read_candidates(engine, 901, tid, as_of=AT)
    assert next(r for r in value.items if r.technician_id == 1).eligible_for_auto
    with engine.begin() as c:
        c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='LOW_SCORE', blocker=True, dedupe_key=uuid.uuid4().hex))
    value = read_candidates(engine, 901, tid, as_of=AT)
    assert 'REVIEW_BLOCKER' in value.gate_reasons
    row = next(r for r in value.items if r.technician_id == 1)
    assert row.resource_eligible and not row.eligible_for_auto
    old, aid = owned(engine, status='WAITING_REQUESTER', minutes=40)
    value = read_candidates(engine, 901, tid, as_of=AT)
    row = next(r for r in value.items if r.technician_id == 1)
    assert row.workload_minutes == 40 and row.residual_minutes == 20 and row.slots == 1
    with engine.begin() as c: c.execute(update(tickets).where(tickets.c.id == old).values(ticket_status='RESOLVED', remaining_minutes=0))
    value = read_candidates(engine, 901, tid, as_of=AT)
    row = next(r for r in value.items if r.technician_id == 1)
    assert row.workload_minutes == 0 and row.slots == 2


def test_read_only_consistent_snapshot_during_resource_change(mysql):
    engine, _ = mysql
    only_one_tech(engine, capacity=60, slots=2)
    tid = manual_ticket(engine)
    fired = False
    def change_after_version(conn, cursor, statement, params, context, many):
        nonlocal fired
        if not fired and statement.startswith('SELECT dispatch_state.version'):
            fired = True
            with engine.begin() as other:
                other.execute(update(technicians).where(technicians.c.id == 1).values(capacity_minutes=10))
                other.execute(update(state).values(version=state.c.version+1))
    event.listen(engine, 'after_cursor_execute', change_after_version)
    try: before = read_candidates(engine, 901, tid, as_of=AT)
    finally: event.remove(engine, 'after_cursor_execute', change_after_version)
    after = read_candidates(engine, 901, tid, as_of=AT)
    assert fired
    assert next(r for r in before.items if r.technician_id == 1).horizon_minutes == 60
    assert next(r for r in after.items if r.technician_id == 1).horizon_minutes == 10
    assert after.dispatch_version == before.dispatch_version+1


def test_new_gets_only_select_snapshot_and_scope(mysql, client, monkeypatch):
    engine, _ = mysql
    tid = manual_ticket(engine)
    h = headers(client, 'supervisor@helpdesk.demo')
    from app.modules.dispatch.engine_adapter import EngineAdapter
    monkeypatch.setattr(EngineAdapter, 'propose', lambda *a, **k: pytest.fail('HTTP must not solve'))
    before, statements = snapshot(engine), []
    def observe(conn, cursor, statement, params, context, many): statements.append(statement.strip())
    event.listen(engine, 'before_cursor_execute', observe)
    try:
        assert client.get(f'/api/v1/tickets/{tid}/candidates?page_size=1&page=2', headers=h).status_code == 200
        assert client.get('/api/v1/supervisor/review-cases', headers=h).status_code == 200
    finally: event.remove(engine, 'before_cursor_execute', observe)
    assert all(s.split()[0].upper() in ('SELECT', 'SET', 'START') for s in statements)
    assert not any('FOR UPDATE' in s for s in statements)
    assert snapshot(engine) == before
    assert client.get('/api/v1/tickets/999999/candidates', headers=h).status_code == 404
    assert client.get(f'/api/v1/tickets/{tid}/candidates?page_size=101', headers=h).status_code == 422
    from app.modules.dispatch import queries
    from app.modules.reviews import queries as review_queries
    monkeypatch.setattr(queries, 'scope', lambda user: tickets.c.id < 0)
    monkeypatch.setattr(review_queries, 'scope', lambda user: tickets.c.id < 0)
    assert client.get(f'/api/v1/tickets/{tid}/candidates', headers=h).status_code == 404
    assert client.get('/api/v1/supervisor/review-cases', headers=h).json()['total'] == 0
