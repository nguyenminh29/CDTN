"""P5-04 canonical boundary and explicit runtime/configuration guards."""
import copy
import hashlib
import json

import pytest
from sqlalchemy import create_engine

from app.modules.dispatch.commit import commit_proposal, verify_canonical
from app.modules.dispatch.contracts import DispatchFailure
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.platform.config import APP_ROOT
from app.worker.config import WorkerConfig
from test_dispatch_snapshot import bundle


def canonical_row():
    b = bundle()
    result = EngineAdapter().propose(b)
    proposal = result.proposal.model_dump(mode='json')
    proposal['run_id'] = 'test-run'
    snapshot_text = json.dumps(b.snapshot.model_dump(mode='json'), sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    proposal_text = json.dumps(proposal, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return dict(id='test-run', snapshot_id=b.snapshot.snapshot_id, dispatch_version=b.snapshot.dispatch_version,
        input_hash=hashlib.sha256(snapshot_text.encode()).hexdigest(), solver_status=proposal['solver_status'],
        policy_version_id=b.policy_id, metadata_json=dict(snapshot_json=snapshot_text, proposal_json=proposal_text,
            proposal_hash=hashlib.sha256(proposal_text.encode()).hexdigest(), policy_id=b.policy_id,
            policy_hash=b.policy_hash, policy_version=b.policy.version, has_solution=True, outcome='COMPUTED',
            diagnostics=result.diagnostics, provenance=dict(policy_config=b.policy.model_dump(mode='json'),
                taxonomy=b.taxonomy.model_dump(mode='json'))))


def test_verified_bytes_survive_lossy_or_unused_mysql_structured_views():
    row = canonical_row()
    row['input_json'] = {'unused': 'convenience mirror'}
    row['metadata_json']['proposal'] = {'solve_ms': -1}
    before = copy.deepcopy(row)
    parsed = verify_canonical(row)
    assert parsed.proposal.run_id == row['id'] and parsed.proposal.solve_ms >= 0
    assert row == before


@pytest.mark.parametrize('field', ['snapshot_json', 'proposal_json', 'proposal_hash', 'policy_hash', 'policy_id'])
def test_canonical_checksum_and_metadata_binding_reject_corruption(field):
    row = canonical_row()
    row['metadata_json'][field] = 999 if field == 'policy_id' else 'corrupt'
    with pytest.raises(DispatchFailure, match='DATA_INVALID'):
        verify_canonical(row)


@pytest.mark.parametrize('database', ['helpdesk_dev', 'helpdesk_p5_test_other', 'helpdesk_p5_test_0123456789ab_extra'])
def test_commit_entrypoint_rejects_unowned_schema_before_any_connection(database):
    engine = create_engine('mysql+pymysql://test@127.0.0.1:3307/' + database)
    try:
        with pytest.raises(DispatchFailure, match='DATA_INVALID'):
            commit_proposal(engine, 'never-connect')
    finally:
        engine.dispose()


def test_commit_mode_is_explicit_and_retries_bounded(tmp_path):
    args = dict(db_config_file=tmp_path/'db.json', runtime_dir=tmp_path/'runtime',
                schema_name='helpdesk_p5_test_0123456789ab')
    assert not WorkerConfig(**args).dispatch_commit_enabled
    for extra in ({'dispatch_commit_enabled': True}, {'dispatch_max_retries': -1}, {'dispatch_max_retries': 4}):
        with pytest.raises(ValueError):
            WorkerConfig(**args, **extra)
    assert WorkerConfig(**args, dispatch_enabled=True, dispatch_commit_enabled=True).dispatch_max_retries == 2
