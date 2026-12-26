"""Public resource workload query, shared by HTTP and command callers."""
from datetime import datetime
from typing import Any

from sqlalchemy.engine import Connection

from app.models import now
from app.modules.policies.service import active_policy
from app.modules.resources import repository
from app.modules.resources.availability import availability_at, utc

RESERVED = ("ASSIGNED", "IN_PROGRESS", "WAITING_REQUESTER")


def workload(c: Connection, at: datetime | None = None) -> list[dict[str, Any]]:
    at = utc(at or now())
    _, policy = active_policy(c)
    rows = []
    for t in repository.list_technicians(c):
        u = repository.technician_user(c, t["user_id"])
        technician_role = repository.has_technician_role(c, t["user_id"])
        available, horizon = availability_at(t, u["is_active"], technician_role, at, policy.horizon_minutes)
        current = repository.active_assignments(c, t["id"])
        reserved = [a for a in current if a["ticket_status"] in RESERVED]
        unknown = any(a["remaining_minutes"] is None for a in reserved)
        load = sum(a["remaining_minutes"] or 0 for a in reserved)
        overload = load > horizon or len(reserved) > t["max_active"] or unknown
        assessed = [dict(r) for r in repository.assessed_skills(c, t["id"])]
        rows.append(dict(
            technician_id=t["id"], user_id=t["user_id"], resource_version=t["resource_version"],
            available=available, capacity_minutes=t["capacity_minutes"], horizon_minutes=horizon,
            max_active=t["max_active"], workload_minutes=load, active_count=len(reserved),
            residual_minutes=0 if unknown else max(0, horizon - load),
            slots=max(0, t["max_active"] - len(reserved)), overloaded=overload,
            warnings=["OVERLOAD"] if overload else [],
            eligible_for_new=available and not overload and horizon > load and t["max_active"] > len(reserved),
            availability=t["availability_json"], skills=assessed,
        ))
    return rows
