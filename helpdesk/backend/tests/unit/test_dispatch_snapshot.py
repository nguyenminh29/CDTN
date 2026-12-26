"""Pure dispatch adapter tests; the real MySQL suite verifies DB boundaries."""
import ast
import copy
from datetime import datetime, timedelta, timezone
import json

import pytest

from app.assignment.snapshot import resources
from app.assignment.validator import validate_proposal_independently
from app.modules.dispatch.contracts import SnapshotBundle
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.modules.dispatch.snapshot_builder import resource
from app.platform.config import APP_ROOT
from app.schemas.configuration import load_configuration
from app.schemas.contracts import DispatchSnapshot
from app.shared.hashing import canonical_hash
from app.worker.config import WorkerConfig

AT = datetime(2026, 11, 9, 9, tzinfo=timezone.utc)


def bundle():
    scenarios = json.loads((APP_ROOT / 'datasets/scenarios-v1/scenarios.json').read_text(encoding='utf-8'))
    raw = copy.deepcopy(next(c['snapshot'] for c in scenarios['cases'] if c['scenario_id'] == 'F-S01-normal'))
    taxonomy, policy = load_configuration(APP_ROOT / 'configs')
    value = canonical_hash(policy.model_dump(mode='json'))
    raw['config_hash'] = value
    return SnapshotBundle(DispatchSnapshot.model_validate(raw), 1, value, policy, taxonomy, {})


def test_adapter_uses_real_cpsat_and_independent_validator():
    b = bundle()
    result = EngineAdapter().propose(b)
    assert result.has_solution and result.proposal.solver_status in ('OPTIMAL', 'FEASIBLE')
    assert result.proposal.assignments
    assert validate_proposal_independently(result.proposal, b.snapshot)['hard_violations'] == 0
    assert result.diagnostics['adapter_validation']['hard_violations'] == 0


def test_empty_snapshot_no_work_without_solution():
    from dataclasses import replace
    b = bundle()
    b = replace(b, snapshot=b.snapshot.model_copy(update={'tickets': ()}))
    result = EngineAdapter().propose(b)
    assert result.run_outcome == 'NO_WORK' and not result.has_solution and result.proposal is None


def test_real_solver_timeout_has_no_readable_solution():
    from dataclasses import replace
    b = bundle()
    solver = b.policy.solver.model_copy(update={'time_limit_seconds': 1e-9})
    b = replace(b, policy=b.policy.model_copy(update={'solver': solver}))
    result = EngineAdapter().propose(b)
    assert result.run_outcome == 'NO_SOLUTION' and not result.has_solution
    assert result.proposal.solver_status == 'UNKNOWN' and not result.proposal.assignments
    assert result.proposal.objective is None and result.proposal.weighted_unassigned_U is None


@pytest.mark.parametrize('change', ['normal', 'off_shift', 'leave', 'future_leave', 'weekend', 'inactive', 'role', 'unavailable'])
def test_resource_adapter_calendar_matches_existing_public_availability(change):
    cfg = dict(timezone='UTC', weekdays=[0, 1, 2, 3, 4], start='08:00', end='17:00',
               leave_from=None, leave_to=None)
    row = dict(id=1, user_id=101, department_id=1, account_active=True, available=True,
               capacity_minutes=240, max_active=3, resource_version=7, availability_json=cfg)
    at, roles = AT, ['TECHNICIAN']
    if change == 'off_shift':
        at = AT.replace(hour=18)
    elif change == 'leave':
        cfg.update(leave_from=(AT-timedelta(hours=1)).isoformat(), leave_to=(AT+timedelta(hours=1)).isoformat())
    elif change == 'future_leave':
        cfg.update(leave_from=(AT+timedelta(minutes=20)).isoformat(), leave_to=(AT+timedelta(hours=1)).isoformat())
    elif change == 'weekend':
        at = AT+timedelta(days=5)
    elif change == 'inactive':
        row['account_active'] = False
    elif change == 'role':
        roles = ['REQUESTER']
    elif change == 'unavailable':
        row['available'] = False
    output = resource(row, roles, (), at, 240)
    assert output.resource_version == 7 and output.available == (change in ('normal', 'future_leave'))
    if change == 'future_leave':
        assert output.shift_end == AT+timedelta(minutes=20)


def test_dispatch_modules_do_not_import_worker_api_or_copy_solver():
    folder = APP_ROOT / 'backend/app/modules/dispatch'
    for path in folder.glob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        imports = [n.module or '' for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        assert not any(name.startswith(('app.worker', 'app.api', 'fastapi')) for name in imports), path
        assert not any('cp_model' in name for name in imports), path
        if path.name == 'repository.py':
            assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute) and n.func.attr in ('connect', 'commit', 'begin', 'rollback')]
    assert not (folder / 'snapshot.py').exists() and not (folder / 'engine.py').exists()


def test_resource_skill_adapter_keeps_existing_contract_shape():
    row = dict(id=1, user_id=101, department_id=1, account_active=True, available=True,
        capacity_minutes=240, max_active=3, resource_version=1,
        availability_json=dict(timezone='UTC', weekdays=list(range(7)), start='08:00', end='17:00',
                               leave_from=None, leave_to=None))
    skills = [dict(skill_id=1, skill_code='NET_BASIC', level=3, verified_by=900,
                   verified_at=AT-timedelta(days=1))]
    output = resource(row, ['TECHNICIAN'], skills, AT, 240)
    assert output.skills[0].code=='NET_BASIC' and output.skills[0].level==3
    assert 'skill_id' not in output.skills[0].model_dump()


def test_config_preserves_old_defaults_and_explicit_dispatch_limits(tmp_path):
    config = WorkerConfig(db_config_file=tmp_path/'db.json', schema_name='helpdesk_p5_test_0123456789ab',
                          runtime_dir=tmp_path/'runtime')
    assert config.analysis_enabled and not config.dispatch_enabled and config.max_batch_size == 20
    for size in (0, 21):
        with pytest.raises(ValueError):
            WorkerConfig(db_config_file=tmp_path/'db.json', schema_name=config.schema_name,
                         runtime_dir=tmp_path/'runtime', max_batch_size=size)


def test_dispatch_only_status_reports_zero_model_warmups(tmp_path):
    from app.worker.main import runtime_report
    from app.worker.runner import Worker
    config = WorkerConfig(db_config_file=tmp_path/'db.json', schema_name='helpdesk_p5_test_0123456789ab',
                         runtime_dir=tmp_path/'runtime', analysis_enabled=False, dispatch_enabled=True)
    worker = Worker(None, config, warmup=lambda: None)
    worker.warmup_count = 1
    report = runtime_report(worker, config)
    assert report['startup_warmup_count']==1 and report['model_warmup_count']==0
    assert not report['analysis_enabled'] and report['dispatch_compute_enabled']
