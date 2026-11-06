"""Headless pre/post SLA gate; independent snapshots, no database commits."""
import copy,json,statistics,time
from pathlib import Path
from collections import Counter
from assignment_experiment import propose,metrics,costs,eligible,ticket,tech
ROOT=Path(__file__).resolve().parent
def dump(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

def late_ids(s,a):
    ti={i['id']:i for i in s['tickets']};late=[]
    for j in s['techs']:
        clock=j['load']
        for i in sorted([ti[iid] for iid,jid in a.items() if jid==j['id']],key=lambda i:(i['p'],i['due'],i['id'])):
            clock+=i['d']
            if clock>i['due']:late.append(i['id'])
    return late

def guarded(s,algorithm,seed):
    start=time.perf_counter();blocked={}
    for i in s['tickets']:
        candidates=[j for j in s['techs'] if eligible(i,j)]
        if i['due']<=0:blocked[i['id']]='SLA_BREACHED'
        elif candidates and min(costs(i,j)[1] for j in candidates)>250:blocked[i['id']]='SLA_RISK_PRE'
    current=copy.deepcopy(s);assignment={};runs=[]
    for iteration in range(3):
        current['tickets']=[i for i in s['tickets'] if i['id'] not in blocked]
        if not current['tickets']:break
        out=propose(current,algorithm,seed);runs.append(out['solver_status'])
        # A proposal has not been committed; reject and rebuild when projection fails.
        failed=late_ids(current,out['assignment'])
        if not failed:assignment=out['assignment'];break
        blocked.update({iid:'SLA_RISK_POST' for iid in failed})
    result=metrics(s,assignment)
    result.update(assignment=assignment,blocked=blocked,iterations=len(runs),statuses=runs,
        algorithm=algorithm,seed=seed,snapshot_id=s['id'],regime=s.get('regime','controlled'),
        total_ms=(time.perf_counter()-start)*1000,
        projected_late_if_25pct_longer=metrics(s,assignment,1.25)['projected_late_assigned'])
    assert result['hard_violations']==0
    assert result['projected_late_assigned']==0
    return result

def main():
    snaps=json.loads((ROOT/'assignment_snapshots.json').read_text())
    outcomes=[]
    for s in [s for s in snaps if s.get('regime') in ['normal','scarce','overloaded']]:
        for algo in ['random','round_robin','least_workload','skill_first','OR_full']:
            for seed in (range(10) if algo=='random' else [0]):outcomes.append(guarded(s,algo,seed))
    summary=[]
    for regime in ['normal','scarce','overloaded']:
        for algo in ['random','round_robin','least_workload','skill_first','OR_full']:
            sub=[o for o in outcomes if o['regime']==regime and o['algorithm']==algo]
            summary.append(dict(regime=regime,algorithm=algo,runs=len(sub),
                assigned_rate=statistics.mean(o['assigned_rate'] for o in sub),
                weighted_coverage=statistics.mean(o['weighted_coverage'] for o in sub),
                mean_blocked=statistics.mean(len(o['blocked']) for o in sub),
                mean_total_ms=statistics.mean(o['total_ms'] for o in sub),
                projected_late=sum(o['projected_late_assigned'] for o in sub),
                mean_late_if_25pct_longer=statistics.mean(o['projected_late_if_25pct_longer'] for o in sub)))
    trap=next(s for s in snaps if s['id']=='batch_sla_proxy_blindspot')
    example=guarded(trap,'OR_full',0)
    dump('guarded_assignment_outcomes.json',outcomes)
    dump('guarded_assignment_results.json',dict(config=dict(pair_risk_threshold=250,max_rebuilds=3,post_gate='predicted finish <= due; estimates assumed exact'),total_runs=len(outcomes),summary=summary,blindspot_example=example))
    print(json.dumps(dict(total_runs=len(outcomes),summary=summary,blindspot_example=example),indent=2))
if __name__=='__main__':main()
