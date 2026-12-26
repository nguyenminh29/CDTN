"""Administration acceptance on a disposable MySQL schema, never the main DB."""
from concurrent.futures import ThreadPoolExecutor
import json
import threading
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event as sql_event, func, insert, select, update

from app.core.auth import PASSWORD
from app.main import create_app
from app.models import assignments, categories, events, idempotency, jobs, skills, state, technician_skills, technicians, tickets, user_roles, users
from app.modules.identity import administration as identity
from app.modules.identity.schemas import StateCommand, UserCreate, UserUpdate
from app.platform.config import Settings
from app.shared.errors import DomainError
from test_dispatch_mysql import mysql, isolated_case

CFG = Settings(_env_file=None, jwt_secret='p7-management-test-secret-with-at-least-32-characters')


@pytest.fixture
def client(mysql):
    engine, _ = mysql
    app = create_app(CFG)
    app.state.database.engine = engine
    with TestClient(app) as value:
        yield value


def headers(client, email='admin@helpdesk.demo', key=None):
    response = client.post('/api/v1/auth/token', json=dict(email=email, password='P5-dispatch-test-only-password'))
    assert response.status_code == 200
    return {'Authorization': 'Bearer ' + response.json()['access_token'], 'Idempotency-Key': key or uuid.uuid4().hex}


def new_user(**changes):
    data = dict(email=uuid.uuid4().hex + '@example.test', display_name='Acceptance user', roles=['REQUESTER'], password='P7-test-private-password', reason='Acceptance create', expected_state_hash=identity.CREATE_STATE_HASH)
    data.update(changes)
    return data


def create_user(client, **changes):
    data = new_user(**changes)
    h = headers(client)
    response = client.post('/api/v1/admin/users', headers=h, json=data)
    assert response.status_code == 201, response.text
    return response.json(), data, h


def update_data(row, **changes):
    value = {k: row[k] for k in ('email', 'display_name', 'is_active', 'roles')}
    value.update(expected_state_hash=row['state_hash'], reason='Acceptance update')
    value.update(changes)
    return value


def test_create_replay_key_reuse_and_safe_password_persistence(client, mysql):
    row, data, h = create_user(client, roles=['REQUESTER', 'TECHNICIAN'])
    assert row['roles'] == ['REQUESTER', 'TECHNICIAN']
    assert client.post('/api/v1/admin/users', headers=h, json=data).json() == row
    assert client.post('/api/v1/admin/users', headers=h, json={**data, 'password': 'P7-other-private-password'}).status_code == 409
    assert client.post('/api/v1/admin/users', headers=headers(client), json=data).status_code == 409
    engine, _ = mysql
    with engine.connect() as c:
        stored = c.execute(select(users).where(users.c.id == row['id'])).mappings().one()
        assert PASSWORD.verify(data['password'], stored['password_hash'])
        assert stored['password_hash'].startswith('$argon2')
        profile = c.execute(select(technicians).where(technicians.c.user_id == row['id'])).mappings().one()
        assert not profile['available'] and profile['capacity_minutes'] == profile['max_active'] == 0
        audit = c.execute(select(events.c.before_after_json).where(events.c.type == 'USER_CREATE')).scalars().all()
        replay = c.execute(select(idempotency.c.response_json).where(idempotency.c.operation.like('admin:users:%'))).scalars().all()
        assert data['password'] not in json.dumps([audit, replay, row])
        assert stored['password_hash'] not in json.dumps([audit, replay, row])


def test_password_only_update_stales_hash_and_replay_is_exact(client, mysql):
    row, _, _ = create_user(client)
    data = update_data(row, password='P7-new-private-password')
    path = '/api/v1/admin/users/' + str(row['id'])
    h = headers(client)
    response = client.put(path, headers=h, json=data)
    assert response.status_code == 200 and response.json()['state_hash'] != row['state_hash']
    assert client.put(path, headers=h, json=data).json() == response.json()
    assert client.put(path, headers=headers(client), json=update_data(row)).status_code == 409
    assert client.post(path + '/deactivate', headers=headers(client), json=dict(expected_state_hash=row['state_hash'], reason='Stale')).status_code == 409


@pytest.mark.parametrize('email', ['requester@helpdesk.demo', 'tech2@helpdesk.demo', 'supervisor@helpdesk.demo', 'manager@helpdesk.demo'])
def test_non_admin_user_mutations_and_reads_are_forbidden(client, email):
    h = headers(client, email)
    assert client.get('/api/v1/admin/users', headers=h).status_code == 403
    assert client.get('/api/v1/admin/roles', headers=h).status_code == 403
    assert client.post('/api/v1/admin/users', headers=h, json=new_user()).status_code == 403


def test_current_authority_before_cached_response_and_scope(client, mysql):
    row, data, h = create_user(client)
    engine, _ = mysql
    with engine.begin() as c:
        c.execute(delete(user_roles).where(user_roles.c.user_id == 902, user_roles.c.role_code == 'SYSTEM_ADMINISTRATOR'))
    try:
        assert client.post('/api/v1/admin/users', headers=h, json=data).status_code == 403
    finally:
        with engine.begin() as c:
            c.execute(insert(user_roles).values(user_id=902, role_code='SYSTEM_ADMINISTRATOR'))
    with engine.begin() as c:
        c.execute(update(users).where(users.c.id == 902).values(is_active=False))
    try:
        assert client.post('/api/v1/admin/users', headers=h, json=data).status_code == 401
    finally:
        with engine.begin() as c:
            c.execute(update(users).where(users.c.id == 902).values(is_active=True))
    tech, _, _ = create_user(client, roles=['TECHNICIAN'])
    change = update_data(tech, display_name='Change')
    h = headers(client)
    path = '/api/v1/admin/users/' + str(tech['id'])
    assert client.put(path, headers=h, json=change).status_code == 200
    with engine.begin() as c:
        c.execute(update(technicians).where(technicians.c.user_id == tech['id']).values(department_id=2))
    assert client.put(path, headers=h, json=change).status_code == 404
    assert client.get(path, headers=h).status_code == 404
    assert client.put('/api/v1/admin/users/99999999', headers=h, json=update_data(row)).status_code == 404


def test_deactivate_keeps_foreign_keys_and_ownership_history(client, mysql):
    engine, _ = mysql
    h = headers(client)
    original = client.get('/api/v1/admin/users/102', headers=h).json()
    with engine.begin() as c:
        tid = c.execute(insert(tickets).values(code='ADMIN-' + uuid.uuid4().hex[:20], requester_id=102, title='History', description='History', impact='LOW', urgency='LOW', ticket_status='ASSIGNED', remaining_minutes=30)).inserted_primary_key[0]
        aid = c.execute(insert(assignments).values(ticket_id=tid, technician_id=2, source='MANUAL', assigned_by=901, reason='Fixture', policy_version_id=1, input_revision=1, resource_version=1)).inserted_primary_key[0]
    path = '/api/v1/admin/users/102/deactivate'
    data = dict(expected_state_hash=original['state_hash'], reason='Deactivate without dropping owner')
    result = client.post(path, headers=h, json=data)
    assert result.status_code == 200 and result.json()['is_active'] is False
    assert client.post(path, headers=h, json=data).json() == result.json()
    with engine.connect() as c:
        assert c.execute(select(assignments.c.ended_at).where(assignments.c.id == aid)).scalar_one() is None
        assert c.execute(select(tickets.c.remaining_minutes).where(tickets.c.id == tid)).scalar_one() == 30


def test_rollback_audit_failure_restores_user_roles_jobs_and_idempotency(client, mysql):
    engine, _ = mysql
    row, _, _ = create_user(client)
    key = 'rollback-' + uuid.uuid4().hex
    with engine.connect() as c:
        version = c.execute(select(state.c.version)).scalar_one()
        job_count = c.execute(select(func.count()).select_from(jobs)).scalar_one()
    def fail(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO ticket_events'):
            raise RuntimeError('Injected audit failure')
    sql_event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='Injected audit failure'):
            identity.command(engine, CFG, 902, row['id'], 'update', UserUpdate(**update_data(row, roles=['TECHNICIAN'])), key, 'test-rollback')
    finally:
        sql_event.remove(engine, 'before_cursor_execute', fail)
    assert client.get('/api/v1/admin/users/' + str(row['id']), headers=headers(client)).json() == row
    with engine.connect() as c:
        assert c.execute(select(technicians.c.id).where(technicians.c.user_id == row['id'])).first() is None
        assert c.execute(select(idempotency.c.id).where(idempotency.c.key == key)).first() is None
        assert c.execute(select(state.c.version)).scalar_one() == version
        assert c.execute(select(func.count()).select_from(jobs)).scalar_one() == job_count


def test_concurrent_same_hash_has_one_winner_and_same_key_replays(client, mysql):
    engine, _ = mysql
    row, _, _ = create_user(client)
    barrier = threading.Barrier(2)
    def change(index):
        barrier.wait(timeout=10)
        try:
            return identity.command(engine, CFG, 902, row['id'], 'update', UserUpdate(**update_data(row, display_name='Concurrent ' + str(index))), 'race-' + str(index) + uuid.uuid4().hex, 'race')[0]
        except DomainError as exc:
            return exc.status
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(change, range(2))) == [200, 409]
    barrier = threading.Barrier(2)
    data = UserCreate(**new_user())
    key = 'same-' + uuid.uuid4().hex
    def create(_):
        barrier.wait(timeout=10)
        return identity.command(engine, CFG, 902, None, 'create', data, key, 'same-key')
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(create, range(2)))
    assert results[0] == results[1] and results[0][0] == 201


@pytest.mark.parametrize('kind', ['categories', 'skills'])
def test_catalog_create_update_stale_deactivate_and_pin_compatibility(client, mysql, kind):
    path = '/api/v1/admin/' + kind
    h = headers(client)
    listing = client.get(path, headers=h).json()
    identifier = int(uuid.uuid4().hex[:7], 16) + 1000
    data = dict(id=identifier, code='EXTRA_' + uuid.uuid4().hex[:8].upper(), name='Inactive future entry', is_active=False, expected_state_hash=listing['create_state_hash'], reason='Create inactive catalog')
    first = client.post(path, headers=h, json=data)
    assert first.status_code == 201, first.text
    assert client.post(path, headers=h, json=data).json() == first.json()
    reused = client.post(path, headers=h, json={**data, 'name': 'Same key different payload'})
    assert reused.status_code == 409
    assert client.post(path, headers=headers(client), json=data).status_code == 409
    row = first.json()
    change = dict(name='Renamed entry', is_active=False, expected_state_hash=row['state_hash'], reason='Rename')
    response = client.put(path + '/' + str(identifier), headers=headers(client), json=change)
    assert response.status_code == 200
    assert client.put(path + '/' + str(identifier), headers=headers(client), json=change).status_code == 409
    assert client.put(path + '/' + str(identifier), headers=headers(client), json={**change, 'expected_state_hash': response.json()['state_hash'], 'is_active': True}).status_code == 409
    pinned = next(r for r in listing['items'] if r['is_active'])
    assert client.post(path + '/' + str(pinned['id']) + '/deactivate', headers=headers(client), json=dict(expected_state_hash=pinned['state_hash'], reason='Unsafe pinned deactivate')).status_code == 409
    deactivated = client.post(path + '/' + str(identifier) + '/deactivate', headers=headers(client), json=dict(expected_state_hash=response.json()['state_hash'], reason='Deactivate retains row'))
    assert deactivated.status_code == 200


def test_catalog_concurrent_hash_atomicity_and_history(client, mysql):
    from app.modules.resources import administration as catalog
    from app.modules.resources.schemas import CatalogUpdate
    engine, _ = mysql
    h = headers(client)
    row = client.get('/api/v1/admin/categories', headers=h).json()['items'][0]
    barrier = threading.Barrier(2)
    def change(index):
        barrier.wait(timeout=10)
        try:
            return catalog.command(engine, CFG, 902, 'categories', row['id'], 'update', CatalogUpdate(name='Concurrent catalog ' + str(index), is_active=True, expected_state_hash=row['state_hash'], reason='Concurrency'), uuid.uuid4().hex, 'catalog-race')[0]
        except DomainError as exc:
            return exc.status
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(change, range(2))) == [200, 409]


def test_catalog_rollback_and_deactivation_retain_historical_fk(client, mysql):
    from app.modules.resources import administration as catalog
    from app.modules.resources.schemas import CatalogUpdate
    engine, _ = mysql
    identifier = int(uuid.uuid4().hex[:7], 16) + 1000
    with engine.begin() as c:
        c.execute(insert(categories).values(id=identifier, code='HISTORY_' + uuid.uuid4().hex[:8], name='Historical custom entry', is_active=True))
        tid = c.execute(insert(tickets).values(code='H-' + uuid.uuid4().hex[:20], requester_id=100, title='Historical category', description='History', impact='LOW', urgency='LOW', category_id=identifier, ticket_status='CLOSED')).inserted_primary_key[0]
        original = dict(c.execute(select(categories).where(categories.c.id == identifier)).mappings().one())
    before = catalog.catalog_projection('categories', original)
    def fail(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO ticket_events'):
            raise RuntimeError('Injected catalog audit failure')
    sql_event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='Injected catalog audit failure'):
            catalog.command(engine, CFG, 902, 'categories', identifier, 'update', CatalogUpdate(name='Renamed', is_active=False, expected_state_hash=before['state_hash'], reason='Rollback'), uuid.uuid4().hex, 'catalog-rollback')
    finally:
        sql_event.remove(engine, 'before_cursor_execute', fail)
    with engine.connect() as c:
        assert dict(c.execute(select(categories).where(categories.c.id == identifier)).mappings().one()) == original
    status, result = catalog.command(engine, CFG, 902, 'categories', identifier, 'deactivate', StateCommand(expected_state_hash=before['state_hash'], reason='Retain history'), uuid.uuid4().hex, 'deactivate')
    assert status == 200 and not result['is_active']
    with engine.connect() as c:
        assert c.execute(select(tickets.c.category_id).where(tickets.c.id == tid)).scalar_one() == identifier


@pytest.mark.parametrize('mutation', ['account', 'catalog'])
def test_administration_mutation_invalidates_computed_dispatch_proposal(client, mysql, mutation):
    from app.modules.dispatch.service import DispatchService
    from app.modules.resources import administration as catalog
    from app.modules.resources.schemas import CatalogUpdate
    from test_dispatch_mysql import AT, manual_ticket
    engine, _ = mysql
    tid = manual_ticket(engine)
    service = DispatchService(engine, clock=lambda: AT)
    computed = service.compute(key='administration-stale-' + uuid.uuid4().hex)
    if mutation == 'account':
        row = client.get('/api/v1/admin/users/102', headers=headers(client)).json()
        identity.command(engine, CFG, 902, 102, 'deactivate', StateCommand(expected_state_hash=row['state_hash'], reason='Account change during solve'), uuid.uuid4().hex, 'stale-account')
    else:
        with engine.connect() as c:
            row = catalog.catalog_projection('categories', c.execute(select(categories).where(categories.c.id == 1)).mappings().one())
        catalog.command(engine, CFG, 902, 'categories', 1, 'update', CatalogUpdate(name='Category renamed during solve', is_active=True, expected_state_hash=row['state_hash'], reason='Catalog changes dispatch version'), uuid.uuid4().hex, 'stale-catalog')
    result = service.commit(computed.run_id)
    assert result.status == 'STALE'
    with engine.connect() as c:
        assert c.execute(select(assignments.c.id).where(assignments.c.ticket_id == tid)).first() is None
