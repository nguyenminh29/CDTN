"""NEW proposal only: deadline constraints under a fixed nonpreemptive queue."""
import json,statistics
from pathlib import Path
from assignment_experiment import propose,metrics
from guard_experiment import guarded
ROOT=Path(__file__).resolve().parent
def main():
    snapshots=json.loads((ROOT/'assignment_snapshots.json').read_text());raw=[];withguard=[]
    for s in snapshots:
        o=propose(s,'OR_queue_deadline');o.update(snapshot_id=s['id'],regime=s.get('regime','controlled'))
        o['late_if_25pct_longer']=metrics(s,o['assignment'],1.25)['projected_late_assigned']
        assert o['projected_late_assigned']==0
        raw.append(o)
        if s.get('regime'):withguard.append(guarded(s,'OR_queue_deadline',0))
    summary=[]
    for regime in ['normal','scarce','overloaded']:
        a=[o for o in raw if o['regime']==regime];b=[o for o in withguard if o['regime']==regime]
        summary.append(dict(regime=regime,snapshots=len(a),assigned_rate=statistics.mean(o['assigned_rate'] for o in a),
            weighted_coverage=statistics.mean(o['weighted_coverage'] for o in a),
            projected_late=sum(o['projected_late_assigned'] for o in a),hard_violations=sum(o['hard_violations'] for o in a),
            mean_ms=statistics.mean(o['total_ms'] for o in a),max_ms=max(o['total_ms'] for o in a),
            guarded_assigned_rate=statistics.mean(o['assigned_rate'] for o in b),
            guarded_weighted_coverage=statistics.mean(o['weighted_coverage'] for o in b),
            guarded_mean_ms=statistics.mean(o['total_ms'] for o in b),
            guarded_mean_late_if_25pct_longer=statistics.mean(o['projected_late_if_25pct_longer'] for o in b)))
    result=dict(status='NEW_PROPOSAL_PENDING_USER_APPROVAL',summary=summary,
        controlled=[o for o in raw if o['regime']=='controlled'])
    for name,data in [('queue_candidate_results.json',result),('queue_candidate_raw_outcomes.json',raw),('queue_candidate_guarded_outcomes.json',withguard)]:
        (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
