"""P3-05: four greedy baselines with identical input, gate and final validator."""
import hashlib
from fractions import Fraction
import random
from time import perf_counter

from .snapshot import fit, ordered_tickets


class BaselineState:
    """Retain one instance per simulation; cursor and PRNG persist across batches."""
    def __init__(self, seed):
        self.seed=seed
        self.rng=random.Random(seed)
        self.last_technician_id=None
        self.draws=0

    def checkpoint(self):
        return self.rng.getstate(),self.last_technician_id,self.draws

    def restore(self, checkpoint):
        rng,self.last_technician_id,self.draws=checkpoint
        self.rng.setstate(rng)

    def summary(self):
        return dict(seed=self.seed,last_technician_id=self.last_technician_id,draws=self.draws,
            rng_state_hash=hashlib.sha256(repr(self.rng.getstate()).encode()).hexdigest())


def greedy(snapshot,tickets,pairs,state,algorithm,session):
    start=perf_counter(); before=session.summary()
    techs={t.technician_id:t for t in snapshot.technicians}
    ids=sorted(techs)
    minutes={j:r.residual for j,r in state.items()}
    slots={j:r.slots for j,r in state.items()}
    loads={j:r.workload for j,r in state.items()}
    assignments=[]; trace=[]
    for t in ordered_tickets(tickets):
        tid=t.ticket_id; duration=t.effective.estimated_minutes
        candidates=sorted(j for j in pairs[tid] if minutes[j]>=duration and slots[j]>=1)
        if not candidates:
            trace.append(dict(ticket_id=tid,candidates=[],chosen=None))
            continue
        if algorithm=='RANDOM':
            chosen=session.rng.choice(candidates); session.draws+=1
        elif algorithm=='ROUND_ROBIN':
            after=[j for j in ids if session.last_technician_id is None or j>session.last_technician_id]
            order=after+[j for j in ids if j not in after]
            chosen=next(j for j in order if j in candidates)
            session.last_technician_id=chosen
        elif algorithm=='LEAST_WORKLOAD':
            chosen=min(candidates,key=lambda j:(loads[j],Fraction(loads[j],state[j].horizon),j))
        elif algorithm=='SKILL_FIRST':
            chosen=min(candidates,key=lambda j:(-fit(t,techs[j]),loads[j],j))
        else:
            raise ValueError('unknown baseline')
        assignments.append(dict(ticket_id=tid,technician_id=chosen))
        trace.append(dict(ticket_id=tid,candidates=candidates,chosen=chosen))
        minutes[chosen]-=duration; slots[chosen]-=1; loads[chosen]+=duration
    return assignments,dict(solve_ms=(perf_counter()-start)*1000,trace=trace,
        state_before=before,state_after=session.summary(),ticket_order=[t.ticket_id for t in ordered_tickets(tickets)],
        tie_rule={'RANDOM':'PRNG seed; candidate IDs ascending','ROUND_ROBIN':'IDs ascending; cursor advances after selection',
            'LEAST_WORKLOAD':'remaining minutes, utilization, ID','SKILL_FIRST':'mandatory fit descending, remaining minutes, ID'}[algorithm])
