"""P3-04: pair risk and conservative single-shift queue projection, not a schedule."""
from datetime import timedelta
from fractions import Fraction

from app.schemas.enums import Reason, TicketStatus
from .snapshot import RANK, RESERVED, working_minutes


def pair_risks(snapshot, tickets, pairs, state, config):
    techs = {t.technician_id:t for t in snapshot.technicians}
    return {(t.ticket_id,j):min(1000,round(Fraction(1000*max(0,
        state[j].workload + t.effective.estimated_minutes - working_minutes(techs[j],snapshot,t.effective.due_at)),
        config.risk_scale_minutes_H))) for t in tickets for j in pairs[t.ticket_id]}


def before_solve(snapshot, tickets, pairs, risk, config):
    blocked = {}
    for t in tickets:
        if t.effective.due_at <= snapshot.as_of:
            blocked[t.ticket_id] = (Reason.SLA_BREACHED,)
        elif config.block_sla_risk and pairs[t.ticket_id] and all(risk[t.ticket_id,j] > config.risk_threshold for j in pairs[t.ticket_id]):
            blocked[t.ticket_id] = (Reason.SLA_RISK,)
    return blocked


def project(snapshot, assignments):
    """Running first, then priority/due/assigned_at/id, with a common proposed_at.

    WAITING_REQUESTER reserves full remaining time. Beyond the only known shift,
    finish_at is null: future shifts are unknown, not invented by the engine.
    """
    tickets={t.ticket_id:t for t in snapshot.tickets}
    rows=[]
    for tech in snapshot.technicians:
        queue=[]
        for a in snapshot.existing_assignments:
            if a.technician_id==tech.technician_id and a.ticket_status in RESERVED:
                queue.append(dict(ticket_id=a.ticket_id, existing=True,
                    running=a.ticket_status==TicketStatus.IN_PROGRESS, priority=a.priority,
                    due_at=a.due_at, assigned_at=a.assigned_at, minutes=a.remaining_minutes))
        for a in assignments:
            if a.technician_id==tech.technician_id:
                t=tickets[a.ticket_id]
                queue.append(dict(ticket_id=t.ticket_id,existing=False,running=False,
                    priority=t.effective.priority,due_at=t.effective.due_at,
                    assigned_at=snapshot.as_of,minutes=t.effective.estimated_minutes))
        queue.sort(key=lambda r:(not r['running'], RANK[r['priority']],r['due_at'],r['assigned_at'],r['ticket_id']))
        elapsed=0
        for row in queue:
            elapsed+=row['minutes']
            start=max(snapshot.as_of,tech.shift_start)
            finish=start+timedelta(minutes=elapsed)
            within_shift=finish<=tech.shift_end
            budget=working_minutes(tech,snapshot,row['due_at'])
            rows.append(dict(ticket_id=row['ticket_id'],technician_id=tech.technician_id,
                existing=row['existing'],cumulative_minutes=elapsed,minutes_until_due=budget,
                finish_at=finish.isoformat() if within_shift else None,
                risk=elapsed>budget,projection='conservative_reservation_not_SLA_probability'))
    return rows
