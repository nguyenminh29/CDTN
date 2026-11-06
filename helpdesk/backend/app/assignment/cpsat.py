"""P3-02/03: bounded integer CP-SAT objective, without SLA deadline constraints."""
from dataclasses import asdict, dataclass
from math import isfinite
from time import perf_counter

from ortools.sat.python import cp_model

from .snapshot import skill_cost

# Leave headroom for CP-SAT expression/domain arithmetic and exact float reporting.
SAFE_INTEGER = (1 << 53) - 1


@dataclass(frozen=True)
class Bounds:
    z_max: int
    V_max: int
    M: int
    F_max: int


def checked_bounds(tickets, state, config):
    q = config.ratio_scale_Q
    z_max = max(((q * (r.workload + r.residual) + r.horizon - 1) // r.horizon
        for r in state.values() if r.ratio_eligible), default=0)
    weights = sum(config.priority_weights[t.effective.priority] for t in tickets)
    v_max = config.alpha * len(tickets) * 1000 + config.beta * z_max + config.gamma * weights * 1000
    m = v_max + 1
    f_max = m * weights + v_max
    magnitudes = [z_max, v_max, m, f_max, q, config.alpha, config.beta, config.gamma,
        sum(t.effective.estimated_minutes for t in tickets)]
    magnitudes += [q * (r.workload + r.residual) for r in state.values()]
    magnitudes += [r.horizon * z_max for r in state.values()]
    magnitudes += [v for r in state.values() for v in (r.workload, r.residual, r.slots, r.horizon)]
    if any(v > SAFE_INTEGER for v in magnitudes) or config.seed > 2147483647 or not isfinite(config.time_limit_seconds):
        raise ValueError('unsafe solver integer bound/parameters')
    return Bounds(z_max, v_max, m, f_max)


def components(tickets, assignments, state, skill, risk, config, bounds):
    chosen = {a.ticket_id: a.technician_id for a in assignments}
    added = {jid: 0 for jid in state}
    for t in tickets:
        if t.ticket_id in chosen:
            added[chosen[t.ticket_id]] += t.effective.estimated_minutes
    q = config.ratio_scale_Q
    z = max(((q*(r.workload + added[jid]) + r.horizon - 1)//r.horizon
        for jid,r in state.items() if r.ratio_eligible), default=0)
    u = sum(config.priority_weights[t.effective.priority] for t in tickets if t.ticket_id not in chosen)
    skill_sum = sum(skill[i,j] for i,j in chosen.items())
    weighted_risk = sum(config.priority_weights[t.effective.priority] * risk[t.ticket_id,chosen[t.ticket_id]]
        for t in tickets if t.ticket_id in chosen)
    v = config.alpha * skill_sum + config.beta * z + config.gamma * weighted_risk
    return dict(U=u, V=v, M=bounds.M, F=bounds.M*u+v, z=z, skill_sum=skill_sum, weighted_risk=weighted_risk)


def solve(snapshot, tickets, pairs, state, config, risk, *, solver_factory=cp_model.CpSolver):
    bounds = checked_bounds(tickets, state, config)
    model = cp_model.CpModel()
    techs = {t.technician_id:t for t in snapshot.technicians}
    skill = {(t.ticket_id,j):skill_cost(t, techs[j]) for t in tickets for j in pairs[t.ticket_id]}
    x = {(t.ticket_id,j):model.new_bool_var(f'x_{t.ticket_id}_{j}') for t in tickets for j in pairs[t.ticket_id]}
    u = {t.ticket_id:model.new_bool_var(f'u_{t.ticket_id}') for t in tickets}
    for t in tickets:
        model.add(sum(x[t.ticket_id,j] for j in pairs[t.ticket_id]) + u[t.ticket_id] == 1)
    z = model.new_int_var(0, bounds.z_max, 'max_normalized_load')
    for jid,r in state.items():
        new_load = sum(t.effective.estimated_minutes * x[t.ticket_id,jid] for t in tickets if (t.ticket_id,jid) in x)
        model.add(new_load <= r.residual)
        model.add(sum(x[t.ticket_id,jid] for t in tickets if (t.ticket_id,jid) in x) <= r.slots)
        if r.ratio_eligible:
            model.add(config.ratio_scale_Q * (r.workload + new_load) <= r.horizon * z)
    U = sum(config.priority_weights[t.effective.priority] * u[t.ticket_id] for t in tickets)
    V = config.alpha * sum(skill[key]*var for key,var in x.items()) + config.beta*z
    V += config.gamma*sum(config.priority_weights[t.effective.priority]*risk[t.ticket_id,j]*x[t.ticket_id,j]
        for t in tickets for j in pairs[t.ticket_id])
    model.minimize(bounds.M*U + V)
    solver = solver_factory()
    solver.parameters.max_time_in_seconds = config.time_limit_seconds
    solver.parameters.num_search_workers = config.search_workers
    solver.parameters.random_seed = config.seed
    started = perf_counter()
    validation_error = model.validate()
    status = cp_model.MODEL_INVALID if validation_error else solver.solve(model)
    elapsed = (perf_counter() - started)*1000
    status_name = {cp_model.OPTIMAL:'OPTIMAL', cp_model.FEASIBLE:'FEASIBLE', cp_model.UNKNOWN:'UNKNOWN',
        cp_model.INFEASIBLE:'INFEASIBLE', cp_model.MODEL_INVALID:'MODEL_INVALID'}[status]
    meta = dict(bounds=asdict(bounds), validation_error=validation_error, status=status_name, solve_ms=elapsed,
        variables=dict(x=len(x), u=len(u)), parameters=dict(time_limit_seconds=config.time_limit_seconds,
            search_workers=config.search_workers, seed=config.seed))
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return [], None, None, meta
    # Never query values/bounds on UNKNOWN, INFEASIBLE or MODEL_INVALID.
    assignments = [dict(ticket_id=i,technician_id=j) for (i,j),var in x.items() if solver.value(var)]
    z_value = solver.value(z)
    U_value = sum(config.priority_weights[t.effective.priority]*solver.value(u[t.ticket_id]) for t in tickets)
    V_value = config.alpha*sum(skill[key]*solver.value(var) for key,var in x.items()) + config.beta*z_value
    V_value += config.gamma*sum(config.priority_weights[t.effective.priority]*risk[t.ticket_id,j]*solver.value(x[t.ticket_id,j])
        for t in tickets for j in pairs[t.ticket_id])
    # FEASIBLE may contain slack in z. Preserve the actual incumbent objective;
    # independently recomputed minimum z is additionally reported by the caller.
    meta['solver_z'] = z_value
    meta['solver_objective'] = solver.objective_value
    return assignments, dict(U=U_value,V=V_value,M=bounds.M,F=bounds.M*U_value+V_value), solver.best_objective_bound, meta
