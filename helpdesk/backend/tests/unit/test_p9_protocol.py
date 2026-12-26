"""Independent protocol/oracle boundary checks; no database fixture or holdout parser."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib
from pathlib import Path
import sys

import pytest

APP_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(APP_ROOT / 'experiments/p9-evaluation-v1/src'))
from common import EXP, ROOT, ratio, read, rows
from freeze import check_inventory, validate_config
from oracle import assignment_metrics, enumerate_best, score, violations
from simulate_sla import simulate, sla_metrics
from summarize import distribution, nlp_metrics


@pytest.fixture
def snapshot():
    cases = read(ROOT / 'datasets/scenarios-v1/scenarios.json')['cases']
    return deepcopy(next(c['snapshot'] for c in cases if c['scenario_id'] == 'F-S02-rare-skill'))


def test_protocol_pins_actual_config_and_at_least_ten_seeds():
    p = validate_config()
    assert p['random_seeds'] == list(range(10))
    assert p['simulator']['event_order'] == ['completion', 'availability_shift', 'arrival', 'sla_scan', 'batch_dispatch', 'start']
    assert p['solver']['deadline_hard_constraint'] is False


def test_oracle_module_cannot_import_app_helpers():
    import ast
    tree = ast.parse((EXP / 'src/oracle.py').read_text(encoding='utf-8'))
    names = [n.module or '' for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    names += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    assert not any(n.startswith('app') for n in names)


@pytest.mark.parametrize('split', ['test', '../test', 'TEST', 'other'])
def test_holdout_content_parser_is_rejected(split):
    with pytest.raises(ValueError, match='dev/validation'):
        rows(split)


def test_generic_json_reader_also_rejects_holdout_before_open():
    with pytest.raises(ValueError, match='locked'):
        read(ROOT / 'datasets/foundation-v1/test/inputs.jsonl')


@pytest.mark.parametrize('expected,actual', [({'a': '1'}, {'a': '2'}), ({'a': '1'}, {}), ({}, {'a': '1'})])
def test_drift_detects_change_removal_addition(expected, actual):
    with pytest.raises(ValueError, match='drift'):
        check_inventory(expected, actual)


def test_zero_denominators_and_population_std():
    assert ratio(0, 0)['value'] is None
    assert distribution([None]) == {'support': 0, 'missing': 1, 'mean': None, 'std_population': None, 'p95_nearest_rank': None}
    result = distribution([0, 2, None])
    assert result['mean'] == 1 and result['std_population'] == 1 and result['missing'] == 1


def test_actual_five_methods_with_independent_oracle(snapshot):
    from app.assignment.baselines import BaselineState
    from app.assignment.engine import AssignmentEngine
    engine = AssignmentEngine(ROOT / 'configs')
    protocol = validate_config()
    for algorithm in protocol['algorithms']:
        for seed in range(10) if algorithm == 'RANDOM' else [20261105]:
            result = engine.propose(deepcopy(snapshot), algorithm, baseline_state=BaselineState(seed))
            p = result.to_dict()['proposal']
            assert not violations(snapshot, p)
            if algorithm == 'OR_TOOLS':
                attempt = result.diagnostics['attempts'][-1]
                actual = score(snapshot, p['assignments'], attempt['objective_ticket_ids'], protocol['solver'])
                best = enumerate_best(snapshot, attempt['objective_ticket_ids'], protocol['solver'])
                assert actual['F'] == best['best']['F'] == p['objective']


@pytest.mark.parametrize('mutation,expected', [('skill', 'skill'), ('availability', 'availability'),
                                            ('role', 'availability'), ('capacity', 'minutes'),
                                            ('slots', 'slots'), ('gate', 'gate'), ('owner', 'partition')])
def test_oracle_rejects_mutated_real_proposal(snapshot, mutation, expected):
    from app.assignment.engine import AssignmentEngine
    p = AssignmentEngine(ROOT / 'configs').propose(snapshot).to_dict()['proposal']
    assignment = p['assignments'][0]
    tech = next(t for t in snapshot['technicians'] if t['technician_id'] == assignment['technician_id'])
    ticket = next(t for t in snapshot['tickets'] if t['ticket_id'] == assignment['ticket_id'])
    if mutation == 'skill':
        tech['skills'] = []
    elif mutation == 'availability':
        tech['available'] = False
    elif mutation == 'role':
        tech['roles'] = []
    elif mutation == 'capacity':
        tech['capacity_minutes'] = 0
    elif mutation == 'slots':
        tech['max_active'] = 0
    elif mutation == 'gate':
        ticket['review_blockers'] = ['CRITICAL']
    elif mutation == 'owner':
        p['assignments'].append(deepcopy(assignment))
    assert expected in violations(snapshot, p)


def test_empty_engine_metrics_are_null(snapshot):
    snapshot['tickets'] = []
    metrics = assignment_metrics(snapshot, None, validate_config()['solver']['priority_weights'])
    assert metrics['assigned_rate']['value'] is None
    assert metrics['weighted_coverage']['value'] is None
    assert metrics['fit_mean'] is None


def sample_prediction(name, category, passed, skills=None, ready=None):
    return {'sample_id': name, 'failure': None, 'total_ms': 1,
            'output': {'analysis': {'category': category, 'required_skills': skills or []},
                       'gate': {'information_pass': passed, 'auto_ready': passed if ready is None else ready}}}


def label(name, category, review=False, skills=None, critical=False):
    return {'ticket_sample_id': name, 'gold_category': category, 'gold_required_skills': skills or [],
            'gold_review_reasons': ['AMBIGUOUS'] if review else [], 'critical_label': critical}


def test_nlp_full_denominator_null_gold_and_no_auto():
    predictions = [sample_prediction('a', 'OTHER', False), sample_prediction('b', 'OTHER', False)]
    metrics = nlp_metrics(predictions, [label('a', 'OTHER'), label('b', None, True)], ['OTHER', 'NETWORK'])
    assert metrics['category_accuracy_all_conservative'] == ratio(1, 2)
    assert metrics['category_accuracy_defined'] == ratio(1, 1)
    assert metrics['null_gold_category'] == 1
    assert metrics['selective_category_error']['value'] is None
    assert metrics['skill_exact'] == ratio(1, 1)


def test_nlp_minimum_level_mismatch_and_unsafe_critical():
    skill = {'skill_id': 1, 'min_level': 3, 'mandatory': True}
    prediction = sample_prediction('a', 'NETWORK', True, [{**skill, 'min_level': 2}])
    metrics = nlp_metrics([prediction], [label('a', 'NETWORK', True, [skill], True)], ['NETWORK'])
    assert metrics['skill_micro_f1']['value'] == 1
    assert metrics['skill_exact']['count'] == 0
    assert metrics['min_level_mismatch'] == ratio(1, 1)
    assert metrics['unsafe_gate_pass'] == ratio(1, 1)


def test_nlp_failure_kept_in_denominator_and_runtime():
    prediction = {'sample_id': 'a', 'output': None, 'failure': 'RuntimeError', 'total_ms': 2}
    metrics = nlp_metrics([prediction], [label('a', 'NETWORK')], ['NETWORK'])
    assert metrics['failures'] == {'RuntimeError': 1}
    assert metrics['category_accuracy_all_conservative'] == ratio(0, 1)
    assert metrics['full_inference_ms']['support'] == 1


def test_critical_information_pass_is_separate_from_auto_safety():
    prediction = sample_prediction('a', 'NETWORK', True, ready=False)
    metrics = nlp_metrics([prediction], [label('a', 'NETWORK', critical=True)], ['NETWORK'])
    assert metrics['information_auto_coverage'] == ratio(1, 1)
    assert metrics['auto_ready_coverage'] == ratio(0, 1)
    assert metrics['manual_review_rate'] == ratio(1, 1)
    assert metrics['unsafe_gate_pass'] == ratio(0, 1)


START = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)


def job(tid, minutes, priority='P3_MEDIUM', due=60, created=0, review=False):
    return {'ticket_id': tid, 'created_at': (START + timedelta(minutes=created)).isoformat(),
            'ready_at': START.isoformat(), 'actual_minutes': minutes, 'estimated_minutes': minutes or 0,
            'due_at': (START + timedelta(minutes=due)).isoformat() if due is not None else None,
            'priority': priority, 'review': review, 'effective': {'priority': priority,
            'due_at': (START + timedelta(minutes=due or 60)).isoformat()}}


def tech(end_minutes=480):
    return {'technician_id': 1, 'account_active': True, 'available': True, 'on_leave': False,
            'roles': ['TECHNICIAN'], 'shift_start': START.isoformat(),
            'shift_end': (START + timedelta(minutes=end_minutes)).isoformat()}


def sim_config(end_minutes=120):
    return {**validate_config()['simulator'], 'start_at': START.isoformat(),
            'end_at': (START + timedelta(minutes=end_minutes)).isoformat(),
            'batch_window_seconds': 0, 'resource_rescan_seconds': 60}


def assign_all(now, pending, resources, existing, running):
    return [{'ticket_id': r['ticket_id'], 'technician_id': 1} for r in pending], {'at': now.isoformat()}


def test_simulator_non_preemption_and_priority_waiting_order():
    jobs = [job(1, 20), job(2, 5, priority='P2_HIGH', created=1), job(3, 5, priority='P4_LOW', created=1)]
    result = simulate(jobs, [tech()], sim_config(), assign_all)
    starts = [r['ticket_id'] for r in result['trace'] if r['event'] == 'start']
    assert starts == [1, 2, 3]
    assert result['jobs'][0]['finished_at'] == (START + timedelta(minutes=20)).isoformat()


def test_simulator_pauses_at_shift_and_resumes_same_owner():
    existing = job(1, 90, due=3000)
    existing.update(existing=True, owner=1, assigned_at=START.isoformat(), running=True)
    result = simulate([existing], [tech(60)], sim_config(1500), assign_all)
    assert result['jobs'][0]['owner'] == 1
    assert result['jobs'][0]['finished_at'] == (START + timedelta(minutes=1470)).isoformat()


def test_same_timestamp_completion_arrival_scan_dispatch_start():
    result = simulate([job(1, 1, due=1), job(2, 1, due=1, created=1)], [tech(1)], sim_config(2), assign_all)
    events = [r['event'] for r in result['trace'] if r['at'] == (START + timedelta(minutes=1)).isoformat()]
    assert events[:4] == ['completion', 'availability_shift', 'arrival', 'sla_scan']
    assert result['metrics']['sla_violation_simulated'] == ratio(1, 2)


def test_review_and_unassigned_remain_in_sla_denominator():
    rows = [job(1, 1, due=10, review=True), job(2, 1, due=10), job(3, 1, due=200), job(4, None, due=None)]
    result = simulate(rows, [tech()], sim_config(20), lambda *args: ([], {}))
    assert result['metrics']['sla_violation_simulated'] == ratio(2, 2)
    assert result['metrics']['censored_future_deadline_count'] == 1
    assert result['metrics']['missing_deadline_count'] == 1
    assert len(result['metrics']['pending_wait_censored']) == 4
    assert result['metrics']['review_rate']['denominator'] == 4
    assert result['metrics']['override_rate'] == ratio(0, 4)


def test_finish_equality_is_on_time_and_after_is_missed():
    rows = [job(1, 1, due=1), job(2, 1, due=1)]
    rows[0]['finished_at'] = (START + timedelta(minutes=1)).isoformat()
    rows[1]['finished_at'] = (START + timedelta(minutes=1, microseconds=1)).isoformat()
    for row in rows:
        row['assigned_at'] = START.isoformat()
        row['owner'] = 1
    metrics = sla_metrics(rows, START + timedelta(minutes=2))
    assert metrics['sla_violation_simulated'] == ratio(1, 2)


def test_existing_waiting_requester_keeps_owner_without_start():
    waiting = job(1, 20)
    waiting.update(existing=True, owner=1, assigned_at=START.isoformat(), waiting_requester=True)
    result = simulate([waiting], [tech()], sim_config(), assign_all)
    assert result['jobs'][0]['owner'] == 1 and result['jobs'][0]['finished_at'] is None
    assert not any(r['event'] == 'start' for r in result['trace'])


def test_existing_owner_is_not_a_dispatch_decision():
    original = job(1, 20)
    original.update(existing=True, owner=1, assigned_at=START.isoformat(), running=True)
    seen = []
    def dispatch(now, pending, resources, existing, running):
        seen.extend(r['ticket_id'] for r in pending)
        return assign_all(now, pending, resources, existing, running)
    result = simulate([original, job(2, 1)], [tech()], sim_config(), dispatch)
    assert 1 not in seen and result['jobs'][0]['owner'] == 1
