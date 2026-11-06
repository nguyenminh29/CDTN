"""P3-01: snapshot checks, resource arithmetic and layered exclusions."""
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json

from app.schemas.contracts import DispatchSnapshot
from app.schemas.enums import DispatchStatus, Priority, Reason, Role, TicketStatus

RESERVED = {TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_REQUESTER}
RANK = {p: n for n, p in enumerate(Priority)}


def fingerprint(snapshot):
    return hashlib.sha256(json.dumps(snapshot.model_dump(mode='json'), sort_keys=True,
        separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def validate_snapshot(snapshot, policy, taxonomy, config_hash):
    # Reparse even model instances: model_copy(update=...) bypasses Pydantic validation.
    snapshot = DispatchSnapshot.model_validate(snapshot.model_dump(mode='json') if isinstance(snapshot, DispatchSnapshot) else snapshot)
    if snapshot.policy_version != policy.version or snapshot.config_hash != config_hash:
        raise ValueError('policy version/config hash mismatch')
    catalog = {s.code: s.id for s in taxonomy.skills}
    for ticket in snapshot.tickets:
        if ticket.created_at > snapshot.as_of:
            raise ValueError('future ticket in snapshot')
        requirements = ticket.effective.required_skills
        if len({r.skill_id for r in requirements}) != len(requirements):
            raise ValueError('duplicate required skill ID')
        if any(catalog.get(r.code) != r.skill_id for r in requirements):
            raise ValueError('requirement ID/code does not match taxonomy')
        if not set(ticket.review_blockers) <= set(policy.review_blockers):
            raise ValueError('resource reviews are not information blockers')
    for old in snapshot.existing_assignments:
        if old.assigned_at > snapshot.as_of or old.ticket_status in {TicketStatus.OPEN, TicketStatus.CLOSED}:
            raise ValueError('invalid active assignment lifecycle/time')
    return snapshot


def available(tech, snapshot):
    return (tech.account_active and Role.TECHNICIAN in tech.roles
        and tech.department_id == snapshot.department_id and tech.available
        and not tech.on_leave and tech.shift_start <= snapshot.as_of < tech.shift_end)


def working_minutes(tech, snapshot, end):
    return max(0, int((min(tech.shift_end, end) - max(tech.shift_start, snapshot.as_of)).total_seconds() // 60))


@dataclass(frozen=True)
class Resource:
    workload: int
    active: int
    horizon: int
    residual: int
    slots: int
    ratio_eligible: bool


def resources(snapshot):
    result = {}
    for tech in snapshot.technicians:
        old = [a for a in snapshot.existing_assignments if a.technician_id == tech.technician_id and a.ticket_status in RESERVED]
        load = sum(a.remaining_minutes for a in old)
        horizon = min(tech.capacity_minutes, working_minutes(tech, snapshot, snapshot.horizon_end))
        result[tech.technician_id] = Resource(load, len(old), horizon,
            max(0, horizon - load), max(0, tech.max_active - len(old)), available(tech, snapshot) and horizon > 0)
    return result


def information_reasons(ticket):
    reasons = list(ticket.review_blockers)
    if ticket.effective.priority == Priority.P1_CRITICAL:
        reasons.append(Reason.CRITICAL)
    if not any(r.mandatory for r in ticket.effective.required_skills):
        reasons.append(Reason.UNKNOWN_SKILL)
    if ticket.dispatch_status not in {DispatchStatus.READY, DispatchStatus.QUEUED} and not reasons:
        reasons.append(Reason.INCOMPLETE_INFO)
    return tuple(dict.fromkeys(reasons))


def fit(ticket, tech):
    levels = {s.code: s.level for s in tech.skills}
    requirements = [r for r in ticket.effective.required_skills if r.mandatory]
    weights = [Fraction(str(r.importance)) for r in requirements]
    return sum((w * levels.get(r.code, 0) / 5 for r, w in zip(requirements, weights)), Fraction()) / sum(weights)


def skill_cost(ticket, tech):
    # Python round: nearest integer, ties to even. Fraction avoids float tie drift.
    return round(1000 * (1 - fit(ticket, tech)))


def filter_candidates(snapshot, state):
    pairs, exclusions, reasons = {}, {}, {}
    for ticket in snapshot.tickets:
        tid = ticket.ticket_id
        pairs[tid], exclusions[tid] = [], {}
        info = information_reasons(ticket)
        for tech in snapshot.technicians:
            jid = tech.technician_id
            r = state[jid]
            levels = {s.code: s.level for s in tech.skills}
            why = []
            if not available(tech, snapshot):
                why.append(Reason.NO_AVAILABLE_TECH)
            if any(levels.get(s.code, 0) < s.min_level for s in ticket.effective.required_skills if s.mandatory):
                why.append(Reason.NO_SKILL_CANDIDATE)
            if r.residual < ticket.effective.estimated_minutes:
                why.append(Reason.NO_CAPACITY)
            if r.slots < 1:
                why.append(Reason.NO_ACTIVE_SLOT)
            why.extend(info)
            exclusions[tid][jid] = tuple(dict.fromkeys(why))
            if not why:
                pairs[tid].append(jid)
        # Summary is layered; detailed per-pair causes remain available above.
        if info:
            reasons[tid] = info
        elif pairs[tid]:
            reasons[tid] = (Reason.DEFERRED_BY_BATCH,)
        else:
            techs = list(snapshot.technicians)
            skill_ok = [t for t in techs if Reason.NO_SKILL_CANDIDATE not in exclusions[tid][t.technician_id]]
            both = [t for t in skill_ok if available(t, snapshot)]
            if not techs or (skill_ok and not both):
                reasons[tid] = (Reason.NO_AVAILABLE_TECH,)
            elif not skill_ok:
                reasons[tid] = (Reason.NO_SKILL_CANDIDATE,)
            else:
                causes = {why for t in both for why in exclusions[tid][t.technician_id]}
                reasons[tid] = tuple(r for r in (Reason.NO_CAPACITY, Reason.NO_ACTIVE_SLOT) if r in causes)
    return pairs, exclusions, reasons


def ordered_tickets(tickets):
    return sorted(tickets, key=lambda t: (RANK[t.effective.priority], t.effective.due_at, t.created_at, t.ticket_id))
