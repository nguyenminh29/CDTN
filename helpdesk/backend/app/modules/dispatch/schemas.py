"""Additive, allowlisted read contract for current candidate assessment."""
from datetime import datetime
from typing import Any

from app.schemas.contracts import Contract
from app.schemas.contracts import ManualAssign, Reassign


class CandidateRead(Contract):
    technician_id: int
    user_id: int
    resource_version: int
    account_active: bool
    technician_role: bool
    available: bool
    availability: dict[str, Any]
    skills: tuple[dict[str, Any], ...]
    workload_minutes: int
    unknown_remaining: bool
    active_count: int
    capacity_minutes: int
    horizon_minutes: int
    residual_minutes: int
    max_active: int
    slots: int
    overloaded: bool
    resource_eligible: bool
    eligible_for_auto: bool
    exclusion_reasons: tuple[str, ...]


class CandidatePage(Contract):
    items: tuple[CandidateRead, ...]
    total: int
    page: int
    page_size: int
    as_of: datetime
    dispatch_version: int
    ticket: dict[str, Any]
    policy: dict[str, Any] | None
    analysis: dict[str, Any] | None
    assignment: dict[str, Any] | None
    gate_reasons: tuple[str, ...]
    review_cases: tuple[dict[str, Any], ...]
    form_options: dict[str, Any] = {}


class ReportContext(Contract):
    as_of: datetime
    window_start: datetime
    window_end: datetime
    department_id: int
    measurement_source: str
    warning_minutes: int
    definitions: dict[str, str]


class DispatchReport(ReportContext):
    creation_cohort: dict[str, int | float | None]
    assignment_records: dict[str, int]
    auto_assignment_run_statuses: dict[str, int]
    run_solver_statuses: dict[str, int]
    run_creation_cohort: dict[str, int]


class SlaReport(ReportContext):
    due_cohort: dict[str, int | float | None]
    current_snapshot: dict[str, int]
    deadline_coverage: dict[str, int]
    risk_proxy: dict[str, int]
