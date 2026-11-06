"""P2 composition around the unchanged contract-v1 analysis/effective DTOs."""
from typing import Annotated, Literal

from pydantic import Field

from .contracts import AnalysisResult, Contract, EffectiveTicketData, NonEmpty, PositiveInt, UTC
from .enums import DispatchStatus, Priority, Reason


class Thresholds(Contract):
    tau_score: Annotated[float, Field(ge=-1, le=1, allow_inf_nan=False)]
    tau_margin: Annotated[float, Field(ge=0, le=2, allow_inf_nan=False)]


class PolicyResult(Contract):
    policy_version: NonEmpty
    task_codes: tuple[str, ...]
    priority: Priority | None
    estimated_minutes: PositiveInt | None
    due_at: UTC | None
    effective_data: EffectiveTicketData | None


class GateResult(Contract):
    information_pass: bool
    auto_ready: bool
    dispatch_status: Literal[DispatchStatus.READY, DispatchStatus.REVIEW_REQUIRED]
    reasons: tuple[Reason, ...]
    manual_validation_used: bool = False


class PipelineResult(Contract):
    analysis: AnalysisResult
    policy_result: PolicyResult
    gate: GateResult
    token_count: int
    truncation_applied: Literal[False] = False
    signal_evidence: dict[str, tuple[str, ...]]
    thresholds: Thresholds
