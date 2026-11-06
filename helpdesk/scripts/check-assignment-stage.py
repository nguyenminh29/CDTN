"""Reproducible P3 dev/gold verification. Never reads final NLP test contents.

The enumeration oracle recalculates constraints and objective without importing
production filters, resources, costs, SLA functions or validator arithmetic.
"""
import argparse
from collections import Counter
from datetime import datetime
from fractions import Fraction
import hashlib
import itertools
import json
from math import ceil
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.assignment.engine import AssignmentEngine
from app.assignment.baselines import BaselineState
from app.assignment.validator import validate_proposal_independently
from app.schemas.contracts import DispatchSnapshot, effective_fingerprint


def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value): path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def independent_score(s,chosen,objective_ids,config):
    techs={t.technician_id:t for t in s.technicians}
    tickets={t.ticket_id:t for t in s.tickets}
    old={j:[a for a in s.existing_assignments if a.technician_id==j and a.ticket_status in
        {'ASSIGNED','IN_PROGRESS','WAITING_REQUESTER'}] for j in techs}
    load={j:sum(a.remaining_minutes for a in rows) for j,rows in old.items()}
    horizon={j:min(t.capacity_minutes,max(0,int((min(s.horizon_end,t.shift_end)-max(s.as_of,t.shift_start)).total_seconds()//60))) for j,t in techs.items()}
    allowed={j for j,t in techs.items() if t.account_active and 'TECHNICIAN' in t.roles and t.department_id==s.department_id
        and t.available and not t.on_leave and t.shift_start<=s.as_of<t.shift_end}
    new=Counter(); count=Counter(); skill=0; risk=0
    for i,j in chosen.items():
        if i not in objective_ids or j not in allowed: return None
        t=tickets[i]; tech=techs[j]; levels={v.code:v.level for v in tech.skills}
        required=[r for r in t.effective.required_skills if r.mandatory]
        if not required or t.review_blockers or t.dispatch_status not in {'READY','QUEUED'} or t.effective.priority=='P1_CRITICAL': return None
        if any(levels.get(r.code,0)<r.min_level for r in required): return None
        new[j]+=t.effective.estimated_minutes; count[j]+=1
        if new[j]>max(0,horizon[j]-load[j]) or count[j]>max(0,tech.max_active-len(old[j])): return None
        weights=[Fraction(str(r.importance)) for r in required]
        fit=sum(w*Fraction(levels[r.code],5) for w,r in zip(weights,required))/sum(weights)
        skill+=round(1000*(1-fit))
        A=max(0,int((min(t.effective.due_at,tech.shift_end)-max(s.as_of,tech.shift_start)).total_seconds()//60))
        r=min(1000,round(Fraction(1000*max(0,load[j]+t.effective.estimated_minutes-A),config['risk_scale_minutes_H'])))
        risk+=config['priority_weights'][t.effective.priority]*r
    ratio_ids={j for j in allowed if horizon[j]>0}
    q=config['ratio_scale_Q']
    z=max((ceil(Fraction(q*(load[j]+new[j]),horizon[j])) for j in ratio_ids),default=0)
    zmax=max((ceil(Fraction(q*max(load[j],horizon[j]),horizon[j])) for j in ratio_ids),default=0)
    U=sum(config['priority_weights'][tickets[i].effective.priority] for i in objective_ids if i not in chosen)
    total_weight=sum(config['priority_weights'][tickets[i].effective.priority] for i in objective_ids)
    vmax=config['alpha']*len(objective_ids)*1000+config['beta']*zmax+config['gamma']*total_weight*1000
    V=config['alpha']*skill+config['beta']*z+config['gamma']*risk
    return dict(U=U,V=V,M=vmax+1,F=(vmax+1)*U+V,z=z,skill_sum=skill,weighted_risk=risk)


def oracle(s,ids,config):
    best=None; enumerated=0; legal=0
    for values in itertools.product([None]+[t.technician_id for t in s.technicians],repeat=len(ids)):
        enumerated+=1
        chosen={i:j for i,j in zip(ids,values) if j is not None}
        score=independent_score(s,chosen,ids,config)
        if score is not None:
            legal+=1
            if best is None or score['F']<best['F']: best=score
    assert best is not None
    return dict(best=best,enumerated=enumerated,legal=legal)


def independent_projection(s,assignments):
    rank={'P1_CRITICAL':0,'P2_HIGH':1,'P3_MEDIUM':2,'P4_LOW':3}
    rows=[]; tickets={t.ticket_id:t for t in s.tickets}
    for tech in s.technicians:
        jobs=[]
        for a in s.existing_assignments:
            if a.technician_id==tech.technician_id and a.ticket_status in {'ASSIGNED','IN_PROGRESS','WAITING_REQUESTER'}:
                jobs.append((a.ticket_status!='IN_PROGRESS',rank[a.priority],a.due_at,a.assigned_at,a.ticket_id,a.remaining_minutes,True))
        for a in assignments:
            if a.technician_id==tech.technician_id:
                t=tickets[a.ticket_id]
                jobs.append((True,rank[t.effective.priority],t.effective.due_at,s.as_of,t.ticket_id,t.effective.estimated_minutes,False))
        elapsed=0
        for _,_,due,_,tid,minutes,existing in sorted(jobs):
            elapsed+=minutes
            A=max(0,int((min(due,tech.shift_end)-max(s.as_of,tech.shift_start)).total_seconds()//60))
            rows.append((tid,tech.technician_id,existing,elapsed,elapsed>A))
    return rows


def metrics(s,result,config):
    p=result.proposal
    assert result.has_solution and p is not None
    validation=validate_proposal_independently(p,s)
    assigned={a.ticket_id for a in p.assignments}
    total_weight=sum(config['priority_weights'].get(t.effective.priority,0) for t in s.tickets)
    weight=sum(config['priority_weights'].get(t.effective.priority,0) for t in s.tickets if t.ticket_id in assigned)
    state=result.diagnostics['resource_state']
    new=Counter()
    tickets={t.ticket_id:t for t in s.tickets}
    for a in p.assignments: new[a.technician_id]+=tickets[a.ticket_id].effective.estimated_minutes
    utilization=[(r['workload']+new[j])/r['horizon'] for j,r in state.items() if r['ratio_eligible']]
    final=result.diagnostics['attempts'][-1]
    actual=[(r['ticket_id'],r['technician_id'],r['existing'],r['cumulative_minutes'],r['risk']) for r in final['projection']]
    assert actual==independent_projection(s,p.assignments)
    return dict(assigned=len(assigned),ticket_denominator=len(s.tickets),assigned_rate=len(assigned)/len(s.tickets),
        assigned_weight=weight,weight_denominator=total_weight,weighted_coverage=weight/total_weight if total_weight else None,
        weighted_denominator='all non-Critical input tickets, including review/unassigned',hard_violations=validation['hard_violations'],
        max_utilization=max(utilization) if utilization else None,std_utilization=statistics.pstdev(utilization) if utilization else None,
        runtime_ms=result.diagnostics['total_propose_ms'],selection_solver_ms=sum(a['solve_ms'] for a in result.diagnostics['attempts']),
        existing_risk_warnings=sum(r['risk'] and r['existing'] for r in final['projection']),
        proposed_risk_warnings=sum(r['risk'] and not r['existing'] for r in final['projection']))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,default=ROOT/'evidence/2026-11-06/P3-01-05/dev-v1')
    args=parser.parse_args(); out=args.out.resolve()
    if out.drive.lower()!='d:': raise ValueError('outputs must be on D')
    out.mkdir(parents=True,exist_ok=False)
    cases=read(ROOT/'datasets/scenarios-v1/scenarios.json')['cases']
    selected=[c for c in cases if c['expected']['stage'] in {'dispatch','review'}]
    engine=AssignmentEngine(ROOT/'configs'); config=engine.policy.solver.model_dump(mode='json')
    records=[]; checks=[]; scenarios={}; skipped=[]
    for case in cases:
        if case not in selected:
            skipped.append(dict(scenario_id=case['scenario_id'],stage=case['expected']['stage'],reason='requires later command/commit/DB work; not an engine acceptance'))
    for case in selected:
        s=DispatchSnapshot.model_validate(case['snapshot']); scenarios[s.snapshot_id]=s.model_dump(mode='json')
        expected=case['expected']
        for algorithm in ['OR_TOOLS','ROUND_ROBIN','LEAST_WORKLOAD','SKILL_FIRST','RANDOM']:
            seeds=range(10) if algorithm=='RANDOM' else [config['seed']]
            for seed in seeds:
                result=engine.propose(s,algorithm,baseline_state=BaselineState(seed))
                p=result.proposal
                score=metrics(s,result,config)
                if algorithm=='OR_TOOLS':
                    if expected['assigned_count'] is not None: assert score['assigned']==expected['assigned_count']
                    if expected['assignments'] is not None: assert sorted((a.ticket_id,a.technician_id) for a in p.assignments)==sorted(map(tuple,expected['assignments']))
                    assert set(expected['must_remain_unassigned'])<={u.ticket_id for u in p.unassigned}
                    reasons={r for u in p.unassigned for r in u.reasons}|({'OVERLOAD'} if result.diagnostics['overloads'] else set())
                    assert set(expected['reasons'])<=reasons
                    for n,attempt in enumerate(result.diagnostics['attempts']):
                        ids=attempt['objective_ticket_ids']; data=attempt['proposal']
                        chosen={a['ticket_id']:a['technician_id'] for a in data['assignments']}
                        independent=independent_score(s,chosen,ids,config)
                        assert independent==attempt['recomputed_costs']
                        gold=oracle(s,ids,config)
                        assert data['solver_status']=='OPTIMAL' and independent['F']==gold['best']['F']
                        assert abs(data['objective']-data['best_bound'])<1e-6
                        assert independent['F']==data['objective'] and independent['U']==data['weighted_unassigned_U'] and independent['V']==data['secondary_cost_V']
                        checks.append(dict(scenario_id=s.snapshot_id,attempt=n,oracle=gold,result='PASS'))
                records.append(dict(scenario_id=s.snapshot_id,algorithm=algorithm,seed=seed,metrics=score,result=result.to_dict()))
    # Additional development counterexamples derived from the P1 gold snapshot.
    # These are explicitly separate from the immutable P1 expected outcomes.
    challenge_snapshots=[]
    base=json.loads(json.dumps(next(c['snapshot'] for c in selected if c['scenario_id']=='F-S02-rare-skill')))
    base['snapshot_id']='DEV-weighted-vs-raw-count'
    for t in base['technicians']: t['max_active']=4
    for t in base['tickets']: t['effective']['priority']='P2_HIGH'
    for i in range(3,6):
        t=json.loads(json.dumps(base['tickets'][0])); t['ticket_id']=i
        t['effective'].update(priority='P4_LOW',estimated_minutes=20)
        base['tickets'].append(t)
    challenge_snapshots.append(base)
    base=json.loads(json.dumps(next(c['snapshot'] for c in selected if c['scenario_id']=='F-S01-normal')))
    base['snapshot_id']='DEV-soft-objective-projection-loss'
    for t in base['technicians']: t.update(capacity_minutes=240,max_active=4)
    base['technicians'][0]['skills'][0]['level']=5
    base['tickets'][0]['effective'].update(due_at='2026-11-05T02:40:00Z',estimated_minutes=30)
    t=json.loads(json.dumps(base['tickets'][0])); t['ticket_id']=2; base['tickets'].append(t)
    challenge_snapshots.append(base)
    challenge_records=[]
    for data in challenge_snapshots:
        for t in data['tickets']:
            t['effective']['effective_data_hash']=effective_fingerprint(t['effective'])
        s=DispatchSnapshot.model_validate(data)
        for algorithm in ['OR_TOOLS','RANDOM','ROUND_ROBIN','LEAST_WORKLOAD','SKILL_FIRST']:
            for seed in (range(10) if algorithm=='RANDOM' else [config['seed']]):
                result=engine.propose(s,algorithm,baseline_state=BaselineState(seed))
                challenge_records.append(dict(scenario_id=s.snapshot_id,algorithm=algorithm,seed=seed,
                    input=s.model_dump(mode='json'),metrics=metrics(s,result,config),result=result.to_dict()))
        cp=next(r for r in challenge_records if r['scenario_id']==s.snapshot_id and r['algorithm']=='OR_TOOLS')
        least=next(r for r in challenge_records if r['scenario_id']==s.snapshot_id and r['algorithm']=='LEAST_WORKLOAD')
        assert cp['metrics']['assigned']<least['metrics']['assigned']
        if s.snapshot_id.endswith('projection-loss'):
            assert cp['metrics']['assigned_weight']<least['metrics']['assigned_weight']
    write(out/'development-counterexamples.json',challenge_records)
    # Estimate sensitivity is a dev perturbation, not new measured ground truth.
    sensitivity=[]
    for name in ['F-S02-rare-skill','F-S03-priority-capacity','F-S11-existing-overload','F-S06-near-deadline']:
        original=next(c['snapshot'] for c in selected if c['scenario_id']==name)
        for factor in [0.75,1.0,1.25]:
            data=json.loads(json.dumps(original))
            for t in data['tickets']:
                e=t['effective']; e['estimated_minutes']=max(1,ceil(e['estimated_minutes']*factor))
                e['effective_data_hash']=effective_fingerprint(e)
            s=DispatchSnapshot.model_validate(data)
            for algorithm in ['OR_TOOLS','RANDOM','ROUND_ROBIN','LEAST_WORKLOAD','SKILL_FIRST']:
                r=engine.propose(s,algorithm,baseline_state=BaselineState(0))
                sensitivity.append(dict(scenario_id=name,factor=factor,algorithm=algorithm,input=s.model_dump(mode='json'),metrics=metrics(s,r,config),result=r.to_dict()))
    comparisons=[]
    for case in selected:
        name=case['scenario_id']; rows=[r for r in records if r['scenario_id']==name]
        cp=next(r for r in rows if r['algorithm']=='OR_TOOLS')['metrics']
        for algorithm in ['RANDOM','ROUND_ROBIN','LEAST_WORKLOAD','SKILL_FIRST']:
            subset=[r['metrics'] for r in rows if r['algorithm']==algorithm]
            assigned=[r['assigned'] for r in subset]; weights=[r['assigned_weight'] for r in subset]
            comparisons.append(dict(scenario_id=name,baseline=algorithm,runs=len(subset),
                baseline_assigned_mean=statistics.mean(assigned),baseline_assigned_std=statistics.pstdev(assigned),
                baseline_weight_mean=statistics.mean(weights),cp_assigned=cp['assigned'],cp_weight=cp['assigned_weight'],
                cp_vs_baseline_assigned='better' if cp['assigned']>statistics.mean(assigned) else 'worse' if cp['assigned']<statistics.mean(assigned) else 'equal',
                cp_vs_baseline_weight='better' if cp['assigned_weight']>statistics.mean(weights) else 'worse' if cp['assigned_weight']<statistics.mean(weights) else 'equal',
                cp_runtime_ms=cp['runtime_ms'],baseline_runtime_ms_mean=statistics.mean(r['runtime_ms'] for r in subset)))
    write(out/'snapshots.json',scenarios); write(out/'outcomes.json',records); write(out/'oracle-checks.json',checks)
    write(out/'sensitivity.json',sensitivity); write(out/'comparisons.json',comparisons)
    summary=dict(result='PASS',engine_version='assignment-p3-v1',scenario_count=len(selected),not_engine_acceptance=skipped,
        runs=len(records),oracle_checks=len(checks),hard_violations=0,random_seeds=list(range(10)),sensitivity_runs=len(sensitivity),development_counterexample_runs=len(challenge_records),
        comparison_counts={metric:dict(Counter(r[metric] for r in comparisons)) for metric in ['cp_vs_baseline_assigned','cp_vs_baseline_weight']},
        runtime_cp_ms_median=statistics.median(r['metrics']['runtime_ms'] for r in records if r['algorithm']=='OR_TOOLS'),
        runtime_baselines_ms_median=statistics.median(r['metrics']['runtime_ms'] for r in records if r['algorithm']!='OR_TOOLS'),
        limits=['Synthetic development/gold fixtures, not final experiment or enterprise results.',
            'Pair risk and queue projection are estimates, not observed SLA breach.',
            'Independent oracle is a separate implementation, not an independent human reviewer.',
            'No NLP changes, final test access, DB, API, worker, commit or P4+ implementation.'])
    write(out/'summary.json',summary)
    write(out/'manifest.json',dict(config=config,ortools_version=__import__('ortools').__version__,
        scenario_sha256=sha(ROOT/'datasets/scenarios-v1/scenarios.json'),policy_sha256=sha(ROOT/'configs/policy-v1.json'),
        files_sha256={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in sorted((ROOT/'backend/app/assignment').glob('*.py'))},
        outputs_sha256={p.name:sha(p) for p in out.glob('*.json')}))
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
