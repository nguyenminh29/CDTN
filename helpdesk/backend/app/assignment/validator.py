"""Independent hard-constraint validator. Does not import solver/filter/resource helpers."""
from collections import Counter

from app.schemas.contracts import DispatchSnapshot, Proposal
from app.schemas.enums import DispatchStatus, Priority, Role, SolverStatus, TicketStatus


class InvalidProposal(ValueError):
    pass


def validate_proposal_independently(proposal, snapshot):
    s = DispatchSnapshot.model_validate(snapshot.model_dump(mode='json'))
    p = Proposal.model_validate(proposal.model_dump(mode='json'))
    errors = []
    if (p.snapshot_id, p.dispatch_version, p.config_hash, p.proposed_at) != (s.snapshot_id, s.dispatch_version, s.config_hash, s.as_of):
        errors.append('snapshot binding/stale')
    tickets = {t.ticket_id: t for t in s.tickets}
    techs = {t.technician_id: t for t in s.technicians}
    assigned_ids = [a.ticket_id for a in p.assignments]
    all_ids = assigned_ids + [u.ticket_id for u in p.unassigned]
    if Counter(all_ids) != Counter(tickets.keys()):
        errors.append('output must partition every decision ticket exactly once')
    usable = p.algorithm != 'OR_TOOLS' or p.solver_status in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE}
    if not usable and p.assignments:
        errors.append('no solution status cannot assign')
    minutes, slots = Counter(), Counter()
    for a in p.assignments:
        if a.ticket_id not in tickets or a.technician_id not in techs:
            errors.append('unknown ticket/technician or existing owner changed')
            continue
        ticket, tech = tickets[a.ticket_id], techs[a.technician_id]
        if (ticket.review_blockers or ticket.dispatch_status not in {DispatchStatus.READY, DispatchStatus.QUEUED}
            or ticket.effective.priority == Priority.P1_CRITICAL or not any(r.mandatory for r in ticket.effective.required_skills)):
            errors.append('information gate')
        if not (tech.account_active and Role.TECHNICIAN in tech.roles and tech.department_id == s.department_id
            and tech.available and not tech.on_leave and tech.shift_start <= s.as_of < tech.shift_end):
            errors.append('availability/account/role/department')
        levels = {v.code: v.level for v in tech.skills}
        if any(levels.get(r.code, 0) < r.min_level for r in ticket.effective.required_skills if r.mandatory):
            errors.append('mandatory skill')
        minutes[a.technician_id] += ticket.effective.estimated_minutes
        slots[a.technician_id] += 1
    for jid, tech in techs.items():
        old = [a for a in s.existing_assignments if a.technician_id == jid and a.ticket_status in
            {TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_REQUESTER}]
        load = sum(a.remaining_minutes for a in old)
        remaining_shift = max(0, int((min(s.horizon_end, tech.shift_end) - max(s.as_of, tech.shift_start)).total_seconds() // 60))
        horizon = min(tech.capacity_minutes, remaining_shift)
        if minutes[jid] > max(0, horizon - load):
            errors.append('batch capacity minutes')
        if slots[jid] > max(0, tech.max_active - len(old)):
            errors.append('batch active slots')
    if errors:
        raise InvalidProposal('; '.join(sorted(set(errors))))
    return {'hard_violations': 0, 'existing_owners': [[a.ticket_id, a.technician_id] for a in s.existing_assignments]}
