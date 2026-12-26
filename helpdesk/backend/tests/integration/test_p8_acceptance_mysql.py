"""P8-04 acceptance gaps: clean clone and real gate inputs, no holdout."""
import json
import uuid

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from app.models import metadata
from app.platform.config import APP_ROOT
from test_p7_exception_scenarios_mysql import encoder, scenario


def test_at23_clean_migration_clone_preserves_schema_and_constraints(scenario):
    s = scenario
    with s.engine.connect() as connection:
        assert connection.exec_driver_sql('SELECT version_num FROM alembic_version').scalar_one() == 'p4_002'
        assert not compare_metadata(MigrationContext.configure(connection), metadata)
        guard = connection.exec_driver_sql("SHOW CREATE TABLE ticket_assignments").one()[1]
        assert 'uq_active_assignment_ticket' in guard and 'GENERATED ALWAYS' in guard
    tid = s.create()
    s.start(tid)
    s.finish(tid)
    final = s.oracle(tid, 'AT23-clean-clone-end-to-end')
    assert final['ticket']['ticket_status'] == 'CLOSED'
    assert len(final['assignments']) == 1
    assert final['assignments'][0]['source'] == 'AUTO'
    assert final['assignments'][0]['ended_at'] is not None


@pytest.mark.parametrize('case', ['missing_impact', 'long_text'])
def test_at03_real_information_gate_blocks_incomplete_or_long_input(scenario, case):
    s = scenario
    reference = json.loads((APP_ROOT / 'configs/references-v1.json').read_text(encoding='utf-8'))['references'][0]
    payload = dict(title=reference['title'], description=reference['description'], impact='LOW', urgency='LOW')
    if case == 'missing_impact':
        payload['impact'] = None
    else:
        payload['description'] = ' '.join(['mạng nội bộ không kết nối'] * 180)
    response = s.client.post('/api/v1/tickets', json=payload, headers={**s.auth('requester@helpdesk.demo'), 'Idempotency-Key': uuid.uuid4().hex})
    if case == 'missing_impact':
        # Current CreateTicket contract requires impact. Rejection is before any
        # ticket/job mutation; incomplete descriptions are separately gated.
        assert response.status_code == 422
        assert not s.sql('SELECT id FROM tickets')
        assert not s.sql('SELECT id FROM worker_jobs')
        from test_p7_exception_scenarios_mysql import journal
        journal(dict(stage='AT03-missing-impact-rejected', expected=422, actual=response.status_code, tickets=0, jobs=0))
        return
    assert response.status_code == 201
    tid = response.json()['id']
    s.wait(tid, lambda t: t['current_analysis_id'] is not None)
    actual = s.oracle(tid, 'AT03-' + case)
    assert actual['ticket']['dispatch_status'] == 'REVIEW_REQUIRED'
    assert not actual['assignments']
    reasons = {r['reason_code'] for r in actual['reviews'] if r['status'] != 'RESOLVED'}
    assert ('INCOMPLETE_INFO' if case == 'missing_impact' else 'TEXT_TOO_LONG') in reasons
