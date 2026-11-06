import copy
import json
from pathlib import Path

import pytest

from app.assignment.snapshot import filter_candidates, resources, validate_snapshot
from app.assignment.validator import InvalidProposal, validate_proposal_independently
from app.schemas.configuration import load_configuration
from app.schemas.contracts import DispatchSnapshot, Proposal, ProposedAssignment, effective_fingerprint

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / 'datasets/scenarios-v1/scenarios.json').read_text(encoding='utf-8'))['cases']
TAXONOMY, POLICY = load_configuration(ROOT / 'configs')
CONFIG_HASH = __import__('hashlib').sha256((ROOT / 'configs/policy-v1.json').read_bytes()).hexdigest()


def raw(name='F-S01-normal'):
    return copy.deepcopy(next(c['snapshot'] for c in CASES if c['scenario_id'] == name))


def snap(name='F-S01-normal'):
    return validate_snapshot(raw(name), POLICY, TAXONOMY, CONFIG_HASH)


def rehash(data):
    for t in data['tickets']:
        t['effective']['effective_data_hash'] = effective_fingerprint(t['effective'])
    return DispatchSnapshot.model_validate(data)


def proposal(s, pairs=(), unassigned=None):
    if unassigned is None:
        unassigned = [t.ticket_id for t in s.tickets if t.ticket_id not in dict(pairs)]
    return Proposal(run_id='test', snapshot_id=s.snapshot_id, dispatch_version=s.dispatch_version,
        config_hash=s.config_hash, proposed_at=s.as_of, algorithm='RANDOM', solver_status='NOT_APPLICABLE',
        assignments=[dict(ticket_id=i, technician_id=j) for i,j in pairs],
        unassigned=[dict(ticket_id=i, reasons=['DEFERRED_BY_BATCH']) for i in unassigned], solve_ms=0)


@pytest.mark.parametrize('name,reason', [('F-S05-off-shift','NO_AVAILABLE_TECH'),
    ('F-S05-leave-unavailable','NO_AVAILABLE_TECH'), ('F-minutes-short','NO_CAPACITY'),
    ('F-slots-full','NO_ACTIVE_SLOT'), ('F-S04-no-resources','NO_AVAILABLE_TECH')])
def test_candidate_exclusions(name, reason):
    s = snap(name)
    pairs, exclusions, reasons = filter_candidates(s, resources(s))
    assert not any(pairs.values())
    assert reason in reasons[1]


@pytest.mark.parametrize('field,value', [('account_active',False), ('roles',['REQUESTER']),
    ('department_id',2), ('available',False), ('on_leave',True)])
def test_every_resource_eligibility_layer(field, value):
    data = raw(); data['technicians'] = data['technicians'][:1]
    data['technicians'][0][field] = value
    s = rehash(data)
    assert filter_candidates(s, resources(s))[0][1] == []
    with pytest.raises(InvalidProposal):
        validate_proposal_independently(proposal(s, [(1,1)]), s)


def test_invalid_snapshot_hash_and_skill_catalog():
    data = raw(); data['config_hash'] = '0'*64
    with pytest.raises(ValueError, match='hash'):
        validate_snapshot(data, POLICY, TAXONOMY, CONFIG_HASH)
    data = raw(); data['tickets'][0]['effective']['required_skills'][0]['skill_id'] = 99
    with pytest.raises(ValueError, match='taxonomy'):
        validate_snapshot(rehash(data), POLICY, TAXONOMY, CONFIG_HASH)


def test_validator_recomputes_batch_not_only_each_pair():
    data = raw(); data['technicians'] = data['technicians'][:1]
    data['technicians'][0]['capacity_minutes'] = 50
    data['technicians'][0]['max_active'] = 2
    data['tickets'].append(copy.deepcopy(data['tickets'][0])); data['tickets'][1]['ticket_id'] = 2
    s = rehash(data)
    assert all(filter_candidates(s, resources(s))[0].values())
    with pytest.raises(InvalidProposal, match='batch capacity'):
        validate_proposal_independently(proposal(s, [(1,1),(2,1)]), s)
    data['technicians'][0]['capacity_minutes'] = 100
    data['technicians'][0]['max_active'] = 1
    s = rehash(data)
    with pytest.raises(InvalidProposal, match='active slots'):
        validate_proposal_independently(proposal(s, [(1,1),(2,1)]), s)


def test_validator_missing_output_stale_and_existing_owner():
    s = snap('F-S01-existing-fixed')
    with pytest.raises(InvalidProposal, match='partition'):
        validate_proposal_independently(proposal(s, [], []), s)
    p = proposal(s, [(1,2)]).model_copy(update={'dispatch_version':2})
    with pytest.raises(InvalidProposal, match='stale'):
        validate_proposal_independently(p, s)
    with pytest.raises(InvalidProposal):
        validate_proposal_independently(proposal(s, [(901,2)]), s)
    assert validate_proposal_independently(proposal(s, [(1,2)]), s)['existing_owners'] == [[901,1]]


def test_overload_clamped_and_waiting_reserves():
    s = snap('F-S11-existing-overload'); r = resources(s)
    assert r[1].workload > r[1].horizon and r[1].residual == 0
    assert validate_proposal_independently(proposal(s, [(1,2)]), s)['hard_violations'] == 0
    s = snap('F-S11-waiting-reservation')
    assert resources(s)[1].active == 1 and resources(s)[1].workload > 0
from app.assignment.cpsat import checked_bounds, solve


def hard_solve(s, config=None):
    state = resources(s); pairs = filter_candidates(s,state)[0]
    risk = {(i,j):0 for i,js in pairs.items() for j in js}
    return solve(s, list(s.tickets), pairs, state, config or POLICY.solver, risk)


@pytest.mark.parametrize('case', [c for c in CASES if c['expected']['stage']=='dispatch'], ids=lambda c:c['scenario_id'])
def test_cpsat_P1_gold_dispatch(case):
    s = snap(case['scenario_id'])
    assignments, costs, bound, meta = hard_solve(s)
    assert meta['status']=='OPTIMAL'
    p = proposal(s, [(a['ticket_id'],a['technician_id']) for a in assignments])
    validate_proposal_independently(p,s)
    expected = case['expected']
    assert len(assignments)==expected['assigned_count']
    if expected['assignments'] is not None:
        assert sorted((a['ticket_id'],a['technician_id']) for a in assignments)==sorted(map(tuple,expected['assignments']))
    assert costs['F']==pytest.approx(bound,abs=1e-7)


def test_batch_objective_balance_is_not_total_workload():
    data = raw('F-S01-existing-fixed')
    for t in data['technicians']:
        t['capacity_minutes']=120; t['max_active']=3
    data['existing_assignments'][0]['remaining_minutes']=60
    data['tickets'][0]['effective']['estimated_minutes']=60
    s = rehash(data)
    assignments, costs, _, meta = hard_solve(s)
    assert assignments==[dict(ticket_id=1,technician_id=2)]
    assert meta['solver_z']==500


def test_no_resources_is_optimal_all_unassigned():
    s = snap('F-S04-no-resources')
    assignments, costs, _, meta = hard_solve(s)
    assert meta['status']=='OPTIMAL' and assignments==[] and costs['U']==3
    assert meta['bounds']['z_max']==0


def test_weighted_priority_is_not_strict_tiers():
    data = raw(); data['technicians']=data['technicians'][:1]
    data['technicians'][0].update(capacity_minutes=100,max_active=11)
    ticket=data['tickets'][0]; ticket['effective'].update(priority='P2_HIGH',estimated_minutes=100)
    data['tickets']=[ticket]+[dict(copy.deepcopy(ticket),ticket_id=i) for i in range(2,12)]
    for t in data['tickets'][1:]:
        t['effective'].update(priority='P4_LOW',estimated_minutes=10)
    assignments, costs, _, meta = hard_solve(rehash(data))
    assert meta['status']=='OPTIMAL' and len(assignments)==10 and costs['U']==9


def test_bound_overload_and_overflow():
    state=resources(snap('F-S11-existing-overload'))
    assert checked_bounds(snap('F-S11-existing-overload').tickets,state,POLICY.solver).z_max>1000
    config=POLICY.solver.model_copy(update={'alpha':10**18})
    with pytest.raises(ValueError,match='unsafe'):
        hard_solve(snap(),config)

from datetime import timedelta
from app.assignment.engine import AssignmentEngine
from app.assignment.sla import pair_risks, project
from ortools.sat.python import cp_model


def engine():
    return AssignmentEngine(ROOT/'configs')


@pytest.mark.parametrize('case',[c for c in CASES if c['expected']['stage'] in {'dispatch','review'}],ids=lambda c:c['scenario_id'])
def test_public_engine_P1_gold(case):
    s=snap(case['scenario_id']); before=s.model_dump(mode='json')
    result=engine().propose(s); p=result.proposal
    assert result.has_solution and result.run_outcome=='COMPUTED'
    validate_proposal_independently(p,s)
    assert s.model_dump(mode='json')==before
    expected=case['expected']
    if expected['assigned_count'] is not None:
        assert len(p.assignments)==expected['assigned_count']
    assert set(expected['must_remain_unassigned'])<={u.ticket_id for u in p.unassigned}
    actual_reasons={r for u in p.unassigned for r in u.reasons}
    actual_reasons.update(['OVERLOAD'] if result.diagnostics['overloads'] else [])
    assert set(expected['reasons'])<=actual_reasons


def test_pair_risk_no_empty_all_and_projection_rebuild():
    result=engine().propose(snap('F-S04-no-resources'))
    assert 'SLA_RISK' not in result.proposal.unassigned[0].reasons
    result=engine().propose(snap('F-S06-near-deadline'))
    assert result.diagnostics['pair_risk'][0]['cost']==208
    assert len(result.diagnostics['attempts'])==2 and result.diagnostics['rebuilds']==1
    assert result.diagnostics['attempts'][0]['proposal']['assignments']
    assert not result.proposal.assignments
    assert result.proposal.unassigned[0].reasons==('SLA_RISK',)


def test_pre_sla_gate_nonempty_and_overdue_independent_of_no_skill():
    data=raw('F-S06-near-deadline')
    data['tickets'][0]['effective']['estimated_minutes']=80
    for t in data['technicians']:
        t.update(capacity_minutes=120,max_active=3)
    result=engine().propose(rehash(data))
    assert result.diagnostics['pre_gate'][1]==('SLA_RISK',)
    assert not result.proposal.assignments and result.diagnostics['rebuilds']==0
    result=engine().propose(snap('F-S06-breached-no-skill'))
    assert set(result.proposal.unassigned[0].reasons)=={'SLA_BREACHED','NO_SKILL_CANDIDATE'}


def test_queue_projection_running_then_priority_and_waiting_reservation():
    data=raw('F-S01-existing-fixed'); base=copy.deepcopy(data['existing_assignments'][0])
    base.update(remaining_minutes=30,ticket_status='WAITING_REQUESTER',ticket_id=902,assignment_id=902,priority='P2_HIGH')
    data['existing_assignments'].append(base)
    data['tickets'][0]['effective'].update(priority='P2_HIGH',estimated_minutes=10)
    s=rehash(data)
    rows=project(s,[ProposedAssignment(ticket_id=1,technician_id=1)])
    assert [r['ticket_id'] for r in rows]==[901,902,1]
    assert [r['cumulative_minutes'] for r in rows]==[30,60,70]


def test_projection_detects_batch_competition_and_bounded_rebuild():
    data=raw(); data['technicians']=data['technicians'][:1]
    data['technicians'][0].update(capacity_minutes=120,max_active=3)
    data['tickets'][0]['effective'].update(estimated_minutes=30,due_at='2026-11-05T02:40:00Z')
    data['tickets'].append(dict(copy.deepcopy(data['tickets'][0]),ticket_id=2))
    s=rehash(data); result=engine().propose(s)
    assert len(result.diagnostics['attempts'][0]['proposal']['assignments'])==2
    assert len(result.proposal.assignments)==1 and result.diagnostics['rebuilds']==1
    e=engine(); e.policy=e.policy.model_copy(update={'solver':e.policy.solver.model_copy(update={'max_rebuilds_per_wakeup':0})})
    result=e.propose(s)
    assert result.run_outcome=='REBUILD_LIMIT' and result.proposal is None and not result.has_solution
    # With blocking disabled, keep the owner proposal and report warnings.
    e=engine(); e.policy=e.policy.model_copy(update={'solver':e.policy.solver.model_copy(update={'block_sla_risk':False})})
    result=e.propose(s)
    assert len(result.proposal.assignments)==2
    assert any(r['risk'] for r in result.diagnostics['attempts'][-1]['projection'])


@pytest.mark.parametrize('status',[cp_model.UNKNOWN,cp_model.INFEASIBLE,cp_model.MODEL_INVALID])
def test_no_solution_status_never_reads_values_or_bounds(status):
    class NoValues:
        parameters=type('Params',(),{})()
        def solve(self,model): return status
        def value(self,var): raise AssertionError('no incumbent')
        @property
        def objective_value(self): raise AssertionError('no objective')
        @property
        def best_objective_bound(self): raise AssertionError('no bound')
    result=engine().propose(snap(),solver_factory=NoValues)
    assert not result.has_solution and result.run_outcome=='NO_SOLUTION'
    assert not result.proposal.assignments and result.proposal.objective is None and result.proposal.best_bound is None
    assert result.proposal.unassigned[0].reasons[0].startswith('SOLVER_')


def test_real_unknown_and_empty_snapshot():
    e=engine(); e.policy=e.policy.model_copy(update={'solver':e.policy.solver.model_copy(update={'time_limit_seconds':1e-9})})
    result=e.propose(snap('F-S02-rare-skill'))
    assert result.proposal.solver_status=='UNKNOWN' and not result.has_solution
    data=raw(); data['tickets']=[]
    result=engine().propose(rehash(data))
    assert result.run_outcome=='NO_WORK' and result.proposal is None and not result.has_solution


def test_real_feasible_incumbent_is_not_labelled_optimal():
    class StopFirst(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(self): self.stop_search()
    class FirstSolver(cp_model.CpSolver):
        def solve(self,model):
            self.parameters.cp_model_presolve=False
            return super().solve(model,StopFirst())
    result=engine().propose(snap('F-S02-rare-skill'),solver_factory=FirstSolver)
    assert result.proposal.solver_status=='FEASIBLE' and result.has_solution
    validate_proposal_independently(result.proposal,snap('F-S02-rare-skill'))


def test_real_infeasible_invalid_solver_controls():
    m=cp_model.CpModel(); x=m.new_bool_var('x'); m.add(x==0); m.add(x==1)
    assert cp_model.CpSolver().solve(m)==cp_model.INFEASIBLE
    m=cp_model.CpModel(); x=m.new_int_var(0,10**18,'x'); m.minimize(100*x)
    assert cp_model.CpSolver().solve(m)==cp_model.MODEL_INVALID
from app.assignment.baselines import BaselineState

BASELINES=['RANDOM','ROUND_ROBIN','LEAST_WORKLOAD','SKILL_FIRST']


@pytest.mark.parametrize('algorithm',BASELINES)
@pytest.mark.parametrize('case',[c for c in CASES if c['expected']['stage'] in {'dispatch','review'}],ids=lambda c:c['scenario_id'])
def test_all_baselines_same_contract_and_gate(case,algorithm):
    s=snap(case['scenario_id']); before=s.model_dump(mode='json')
    result=engine().propose(s,algorithm)
    validate_proposal_independently(result.proposal,s)
    assert result.proposal.solver_status=='NOT_APPLICABLE'
    assert s.model_dump(mode='json')==before
    expected=case['expected']
    assert set(expected['must_remain_unassigned'])<={u.ticket_id for u in result.proposal.unassigned}
    if expected['stage']=='review':
        assert set(expected['reasons'])<={r for u in result.proposal.unassigned for r in u.reasons}


def test_round_robin_cursor_survives_batches_and_skips_ineligible():
    session=BaselineState(123); e=engine()
    a=e.propose(snap(),'ROUND_ROBIN',baseline_state=session)
    b=e.propose(snap(),'ROUND_ROBIN',baseline_state=session)
    c=e.propose(snap(),'ROUND_ROBIN',baseline_state=session)
    assert [r.proposal.assignments[0].technician_id for r in [a,b,c]]==[1,2,1]
    s=snap('F-S04-one-no-skill')
    assert e.propose(s,'ROUND_ROBIN',baseline_state=session).proposal.unassigned[0].ticket_id==2


def test_baseline_order_ties_and_seed_reproducibility():
    data=raw(); first=data['tickets'][0]
    data['tickets']=[dict(copy.deepcopy(first),ticket_id=i) for i in range(1,5)]
    data['tickets'][0]['effective'].update(priority='P4_LOW')
    data['tickets'][1]['effective'].update(priority='P2_HIGH')
    data['tickets'][2]['effective'].update(due_at='2026-11-05T08:00:00Z')
    data['tickets'][3]['created_at']='2026-11-05T01:00:00Z'
    for t in data['technicians']: t.update(capacity_minutes=240,max_active=10)
    s=rehash(data)
    a=engine().propose(s,'RANDOM',baseline_state=BaselineState(35))
    b=engine().propose(s,'RANDOM',baseline_state=BaselineState(35))
    assert a.proposal.assignments==b.proposal.assignments
    assert a.diagnostics['attempts'][0]['ticket_order']==[2,3,4,1]
    assert engine().propose(snap(),'LEAST_WORKLOAD').proposal.assignments[0].technician_id==1
    # Equal minutes -> utilization tie-break, rather than active count.
    data=raw('F-S01-existing-fixed')
    data['technicians'][0].update(capacity_minutes=120,max_active=5)
    data['technicians'][1].update(capacity_minutes=60,max_active=5)
    other=dict(copy.deepcopy(data['existing_assignments'][0]),assignment_id=902,ticket_id=902,technician_id=2)
    data['existing_assignments'].append(other)
    s=rehash(data)
    assert engine().propose(s,'LEAST_WORKLOAD').proposal.assignments[0].technician_id==1


def test_skill_first_uses_levels_then_workload():
    data=raw(); data['technicians'][1]['skills'][0]['level']=5
    s=rehash(data)
    assert engine().propose(s,'SKILL_FIRST').proposal.assignments[0].technician_id==2


def test_baseline_rebuild_restores_cursor_and_rng():
    e=engine(); session=BaselineState(7); before=session.checkpoint()
    result=e.propose(snap('F-S06-near-deadline'),'RANDOM',baseline_state=session)
    assert result.diagnostics['rebuilds']==1 and not result.proposal.assignments
    assert session.checkpoint()==before
import importlib.util
import random


def test_randomized_small_batches_match_independent_enumeration():
    spec=importlib.util.spec_from_file_location('independent_assignment_check',ROOT/'scripts/check-assignment-stage.py')
    oracle_module=importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle_module)
    rng=random.Random(20261106)
    for _ in range(40):
        data=raw('F-S01-existing-fixed')
        data['existing_assignments'][0]['remaining_minutes']=rng.choice([0,20,50,150])
        for tech in data['technicians']:
            tech.update(capacity_minutes=rng.choice([30,60,120]),max_active=rng.choice([1,2,4]))
            tech['skills'][0]['level']=rng.randint(2,5)
        original=data['tickets'][0]
        data['tickets']=[dict(copy.deepcopy(original),ticket_id=i) for i in range(1,5)]
        for t in data['tickets']:
            t['effective'].update(estimated_minutes=rng.choice([10,30,60]),priority=rng.choice(['P2_HIGH','P3_MEDIUM','P4_LOW']))
            t['effective']['required_skills'][0]['importance']=rng.choice([0.5,1.0,2.0])
        s=rehash(data); result=engine().propose(s); p=result.proposal
        ids=[t.ticket_id for t in s.tickets]
        gold=oracle_module.oracle(s,ids,POLICY.solver.model_dump(mode='json'))
        assert p.solver_status=='OPTIMAL' and p.objective==gold['best']['F']
        assert p.weighted_unassigned_U==gold['best']['U']


def test_model_validation_failure_does_not_solve_or_read(monkeypatch):
    monkeypatch.setattr(cp_model.CpModel,'validate',lambda _: 'controlled model validation failure')
    class NeverSolve(cp_model.CpSolver):
        def solve(self,model): raise AssertionError('invalid model must not solve')
        def value(self,var): raise AssertionError('invalid model must not read')
    r=engine().propose(snap(),solver_factory=NeverSolve)
    assert r.proposal.solver_status=='MODEL_INVALID' and not r.has_solution


def test_no_mandatory_requirement_routes_to_review():
    data=raw(); data['tickets'][0]['effective']['required_skills'][0]['mandatory']=False
    r=engine().propose(rehash(data))
    assert not r.proposal.assignments and 'UNKNOWN_SKILL' in r.proposal.unassigned[0].reasons


def test_ratio_set_includes_available_technician_without_batch_skill():
    data=raw('F-S11-existing-overload')
    data['technicians'][0]['skills']=[]
    r=engine().propose(rehash(data))
    assert r.diagnostics['resource_state'][1]['ratio_eligible']
    assert r.diagnostics['attempts'][0]['recomputed_costs']['z']>1000
    data['technicians'][0]['available']=False
    r=engine().propose(rehash(data))
    assert not r.diagnostics['resource_state'][1]['ratio_eligible']
    assert r.diagnostics['attempts'][0]['recomputed_costs']['z']<=1000


def test_snapshot_model_copy_cannot_bypass_hash_or_numeric_validation():
    s=snap(); bad=s.model_copy(update={'dispatch_version':-1})
    with pytest.raises(ValueError): engine().propose(bad)
    bad=s.model_copy(update={'config_hash':'0'*64})
    with pytest.raises(ValueError): engine().propose(bad)


def test_slots_large_integer_rejected_before_solver():
    data=raw(); data['technicians'][0]['max_active']=10**30
    with pytest.raises(ValueError,match='unsafe'): engine().propose(rehash(data))
from app.assignment.snapshot import skill_cost


def test_multiple_mandatory_importance_optional_ignored():
    data=raw(); required=data['tickets'][0]['effective']['required_skills'][0]
    required['importance']=2.0
    second=dict(copy.deepcopy(required),skill_id=2,code='LAN_TCPIP',importance=1.0)
    optional=dict(copy.deepcopy(required),skill_id=4,code='DNS_CONNECTIVITY',mandatory=False)
    data['tickets'][0]['effective']['required_skills'] += [second,optional]
    data['technicians'][0]['skills'][0]['level']=5
    s=rehash(data)
    assert skill_cost(s.tickets[0],s.technicians[0])==133
    r=engine().propose(s)
    assert r.proposal.assignments[0].technician_id==1


def test_shift_floor_and_zero_horizon_ratio():
    data=raw()
    for t in data['technicians']: t['shift_end']='2026-11-05T02:00:30Z'
    s=rehash(data); r=engine().propose(s)
    assert r.proposal.solver_status=='OPTIMAL' and not r.proposal.assignments
    assert r.diagnostics['attempts'][0]['bounds']['z_max']==0
    assert 'NO_CAPACITY' in r.proposal.unassigned[0].reasons
