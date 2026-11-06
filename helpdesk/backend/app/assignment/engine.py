"""Snapshot -> proposal orchestration. No DB, NLP, commit, worker or API calls."""
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import ortools

from app.schemas.configuration import load_configuration
from app.schemas.contracts import Proposal
from app.schemas.enums import Reason
from .cpsat import checked_bounds, components, solve
from .sla import before_solve, pair_risks, project
from .snapshot import filter_candidates, fingerprint, information_reasons, resources, skill_cost, validate_snapshot
from .validator import validate_proposal_independently

ENGINE_VERSION='assignment-p3-v1'
STATUS_REASON={'UNKNOWN':Reason.SOLVER_UNKNOWN,'INFEASIBLE':Reason.SOLVER_INFEASIBLE,'MODEL_INVALID':Reason.SOLVER_MODEL_INVALID}


@dataclass
class DispatchResult:
    proposal: Proposal | None
    run_outcome: str
    has_solution: bool
    diagnostics: dict = field(default_factory=dict)

    def to_dict(self):
        return dict(proposal=self.proposal.model_dump(mode='json') if self.proposal else None,
            run_outcome=self.run_outcome,has_solution=self.has_solution,diagnostics=self.diagnostics)


class AssignmentEngine:
    def __init__(self, config_dir: Path):
        self.taxonomy,self.policy=load_configuration(config_dir)
        self.config_hash=hashlib.sha256((config_dir/'policy-v1.json').read_bytes()).hexdigest()

    def propose(self, snapshot, algorithm='OR_TOOLS', *, baseline_state=None, solver_factory=None):
        started=perf_counter()
        result=self._propose(snapshot,algorithm,baseline_state=baseline_state,solver_factory=solver_factory)
        result.diagnostics['total_propose_ms']=(perf_counter()-started)*1000
        return result

    def _propose(self, snapshot, algorithm='OR_TOOLS', *, baseline_state=None, solver_factory=None):
        s=validate_snapshot(snapshot,self.policy,self.taxonomy,self.config_hash)
        config=self.policy.solver
        state=resources(s)
        pairs,exclusions,reasons=filter_candidates(s,state)
        diag=dict(engine_version=ENGINE_VERSION,policy_version=s.policy_version,input_hash=fingerprint(s),
            ortools_version=ortools.__version__,config=config.model_dump(mode='json'),
            proposed_at=s.as_of.isoformat(),exclusions=exclusions,attempts=[],
            resource_state={j:vars(r) for j,r in state.items()},
            overloads=[j for j,r in state.items() if r.workload>r.horizon or r.active>next(t.max_active for t in s.technicians if t.technician_id==j)])
        if not s.tickets:
            return DispatchResult(None,'NO_WORK',False,diag)
        if algorithm not in {'OR_TOOLS','RANDOM','ROUND_ROBIN','LEAST_WORKLOAD','SKILL_FIRST'}:
            raise ValueError('unknown algorithm')
        blocked={t.ticket_id:information_reasons(t) for t in s.tickets if information_reasons(t)}
        candidates=[t for t in s.tickets if t.ticket_id not in blocked]
        risk=pair_risks(s,candidates,pairs,state,config)
        pre=before_solve(s,candidates,pairs,risk,config)
        for i,rs in pre.items():
            # Keep resource reason when deadline is already breached and no candidate exists.
            blocked[i]=tuple(dict.fromkeys(rs+(reasons[i] if not pairs[i] else ())))
        diag['pre_gate']=dict(blocked)
        diag['pair_risk']=[dict(ticket_id=i,technician_id=j,cost=v) for (i,j),v in risk.items()]
        rebuilds=0
        # Baseline cursor/PRNG state is committed only for the accepted proposal.
        if algorithm!='OR_TOOLS':
            from .baselines import BaselineState
            baseline_state=baseline_state if baseline_state is not None else BaselineState(config.seed)
            checkpoint=baseline_state.checkpoint()
        while True:
            tickets=[t for t in s.tickets if t.ticket_id not in blocked]
            if algorithm=='OR_TOOLS':
                kwargs={} if solver_factory is None else {'solver_factory':solver_factory}
                assignments,costs,best,meta=solve(s,tickets,pairs,state,config,risk,**kwargs)
                status=meta['status']; solve_ms=meta['solve_ms']
                usable=status in {'OPTIMAL','FEASIBLE'}
            else:
                from .baselines import greedy
                baseline_state.restore(checkpoint)
                assignments,meta=greedy(s,tickets,pairs,state,algorithm,baseline_state)
                status='NOT_APPLICABLE'; solve_ms=meta['solve_ms']; usable=True; best=None; costs=None
            chosen={a['ticket_id'] for a in assignments}
            missing=[]
            for t in s.tickets:
                if t.ticket_id in chosen:
                    continue
                rs=blocked.get(t.ticket_id) or ((STATUS_REASON[status],) if not usable else reasons[t.ticket_id])
                missing.append(dict(ticket_id=t.ticket_id,reasons=rs))
            p=Proposal(run_id=str(uuid4()),snapshot_id=s.snapshot_id,dispatch_version=s.dispatch_version,
                config_hash=s.config_hash,proposed_at=s.as_of,algorithm=algorithm,solver_status=status,
                assignments=assignments,unassigned=missing,weighted_unassigned_U=costs['U'] if costs else None,
                secondary_cost_V=costs['V'] if costs else None,objective_M=costs['M'] if costs else None,
                objective=costs['F'] if costs else None,best_bound=best,solve_ms=solve_ms)
            validation=validate_proposal_independently(p,s)
            projection=project(s,p.assignments) if usable else []
            newly_risky={r['ticket_id'] for r in projection if r['risk'] and not r['existing']}
            meta.update(proposal=p.model_dump(mode='json'),objective_ticket_ids=[t.ticket_id for t in tickets],
                validation=validation,projection=projection)
            if usable:
                techs={t.technician_id:t for t in s.technicians}
                skill={(t.ticket_id,j):skill_cost(t,techs[j]) for t in tickets for j in pairs[t.ticket_id]}
                meta['recomputed_costs']=components(tickets,p.assignments,state,skill,risk,config,checked_bounds(tickets,state,config))
            diag['attempts'].append(meta)
            if not usable:
                return DispatchResult(p,'NO_SOLUTION',False,diag)
            if not config.block_sla_risk or not newly_risky:
                diag['review_required']=dict(blocked)
                diag['rebuilds']=rebuilds
                return DispatchResult(p,'COMPUTED',True,diag)
            for tid in newly_risky:
                blocked[tid]=(Reason.SLA_RISK,)
            if rebuilds>=config.max_rebuilds_per_wakeup:
                if algorithm!='OR_TOOLS':
                    baseline_state.restore(checkpoint)
                diag.update(review_required=blocked,rebuilds=rebuilds,reason='SLA projection rebuild limit; discard last proposal and retry next wakeup')
                return DispatchResult(None,'REBUILD_LIMIT',False,diag)
            rebuilds+=1
