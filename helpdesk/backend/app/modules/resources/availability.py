"""Shift and leave arithmetic without persistence or HTTP dependencies."""
from datetime import datetime, time, timedelta, timezone
from typing import Any, Mapping
from zoneinfo import ZoneInfo


def utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def availability_at(
    technician: Mapping[str, Any],
    user_active: bool,
    technician_role: bool,
    at: datetime,
    horizon_minutes: int,
) -> tuple[bool, int]:
    cfg = technician["availability_json"]
    zone = ZoneInfo(cfg["timezone"])
    local = at.astimezone(zone)
    start = datetime.combine(local.date(), time.fromisoformat(cfg["start"]), zone).astimezone(timezone.utc)
    end = datetime.combine(local.date(), time.fromisoformat(cfg["end"]), zone).astimezone(timezone.utc)
    lf = datetime.fromisoformat(cfg["leave_from"]) if cfg.get("leave_from") else None
    lt = datetime.fromisoformat(cfg["leave_to"]) if cfg.get("leave_to") else None
    on_leave = bool(lf and lf <= at < lt)
    if lf and at < lf < end:
        end = lf
    available = bool(
        user_active and technician_role and technician["available"] and not on_leave
        and local.weekday() in cfg["weekdays"] and start <= at < end
    )
    horizon = min(
        technician["capacity_minutes"],
        max(0, int((min(end, at + timedelta(minutes=horizon_minutes)) - at).total_seconds() // 60)),
    ) if available else 0
    return available, horizon
