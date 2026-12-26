"""Capability-specific reads and unchanged P4 commands/report semantics."""
import copy
import uuid

import pytest
from sqlalchemy import insert, select, update

from app.models import comments, policies, technicians, tickets, user_roles
from test_administration_mysql import client, headers, mysql, isolated_case


@pytest.mark.parametrize('email,config,workload,policy,report,users', [
    ('admin@helpdesk.demo', 200, 403, 403, 403, 200),
    ('manager@helpdesk.demo', 200, 200, 200, 200, 403),
    ('supervisor@helpdesk.demo', 200, 200, 200, 403, 403),
    ('tech2@helpdesk.demo', 403, 200, 403, 403, 403),
    ('requester@helpdesk.demo', 403, 403, 403, 403, 403),
])
def test_permission_matrix_reads(client, email, config, workload, policy, report, users):
    h = headers(client, email)
    for path, expected in [('/admin/technicians', config), ('/technicians/workload', workload), ('/policies', policy), ('/reports/sla', report), ('/admin/users', users)]:
        response = client.get('/api/v1' + path, headers=h)
        assert response.status_code == expected, (path, response.text)


def test_admin_configuration_allowlist_and_manager_report_scope_privacy(client, mysql):
    engine, _ = mysql
    with engine.begin() as c:
        c.execute(update(technicians).where(technicians.c.id == 5).values(department_id=2))
    response = client.get('/api/v1/admin/technicians', headers=headers(client)).json()
    assert {r['technician_id'] for r in response['items']} == {1, 2, 3, 4}
    workload = client.get('/api/v1/technicians/workload', headers=headers(client, 'manager@helpdesk.demo')).json()
    assert {r['technician_id'] for r in workload['items']} == {1, 2, 3, 4}
    forbidden = {'password', 'password_hash', 'title', 'description', 'solution', 'workload_minutes', 'active_count', 'raw_result_json'}
    assert not forbidden.intersection(response['items'][0])
    h = headers(client, 'manager@helpdesk.demo')
    assert client.get('/api/v1/reports/sla?department_id=2', headers=h).status_code == 403
    sla = client.get('/api/v1/reports/sla', headers=h).json()
    assert sla['due_cohort']['ticket_count'] == 0 and sla['due_cohort']['missed_deadline_rate'] is None
    assert all(k in sla for k in ('as_of', 'window_start', 'window_end', 'definitions', 'measurement_source'))
    ticket_list = client.get('/api/v1/tickets', headers=h)
    assert ticket_list.status_code == 200
    assert ticket_list.json()['items'] == []
    detail = client.get('/api/v1/tickets/99999999', headers=h)
    assert detail.status_code == 404


def test_p4_resource_commands_reused_current_scope_before_replay(client, mysql):
    engine, _ = mysql
    h = headers(client, 'manager@helpdesk.demo')
    row = client.get('/api/v1/admin/technicians', headers=h).json()['items'][0]
    path = '/api/v1/technicians/' + str(row['technician_id']) + '/capacity'
    data = dict(expected_version=row['resource_version'], capacity_minutes=210, max_active=4, reason='P7 form reuses P4')
    response = client.put(path, headers=h, json=data)
    assert response.status_code == 200 and response.json()['resource_version'] == row['resource_version'] + 1
    assert client.put(path, headers=h, json=data).json() == response.json()
    assert client.put(path, headers=headers(client, 'manager@helpdesk.demo'), json=data).status_code == 409
    with engine.begin() as c:
        c.execute(update(technicians).where(technicians.c.id == row['technician_id']).values(department_id=2))
    assert client.put(path, headers=h, json=data).status_code == 404


def test_policy_form_creates_new_version_and_activation_keeps_old_config(client, mysql):
    h = headers(client, 'manager@helpdesk.demo')
    old = client.get('/api/v1/policies', headers=h).json()['items'][0]
    config = copy.deepcopy(old['config_json'])
    config['version'] = 'p7-management-' + uuid.uuid4().hex[:12]
    data = dict(config=config, reason='Versioned P7 form')
    created = client.post('/api/v1/policies', headers=h, json=data)
    assert created.status_code == 201
    row = created.json()
    activation = dict(expected_version=row['row_version'], reason='Activate P7 draft')
    result = client.post('/api/v1/policies/' + str(row['id']) + '/activate', headers=headers(client, 'manager@helpdesk.demo'), json=activation)
    assert result.status_code == 200
    engine, _ = mysql
    with engine.connect() as c:
        assert c.execute(select(policies.c.config_json).where(policies.c.id == old['id'])).scalar_one() == old['config_json']
    assert client.post('/api/v1/policies', headers=headers(client), json=data).status_code == 403
