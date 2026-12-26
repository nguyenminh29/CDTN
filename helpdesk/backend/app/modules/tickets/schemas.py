"""Lifecycle wire types; existing start/progress contracts remain unchanged."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field

from app.schemas.contracts import Contract, ProgressCommand, ReasonedCommand, ReopenRequest, ResolveCommand, VersionedCommand


class AcceptTicket(VersionedCommand):
    pass


class StartTicket(VersionedCommand):
    pass


class TicketProgress(ProgressCommand):
    pass


class RequestInformation(ReasonedCommand):
    question: Annotated[str, Field(min_length=1, max_length=20000)]


class ConfirmInformation(ReasonedCommand):
    pass


class UnableTicket(ReasonedCommand):
    pass


class ResolveTicket(ResolveCommand):
    pass


class ConfirmClose(VersionedCommand):
    pass


class PublicAnalysisJob(Contract):
    input_revision: int
    status: Literal['PENDING', 'RUNNING', 'DONE', 'RETRY', 'FAILED']
    created_at: datetime
    finished_at: datetime | None


class PublicReview(Contract):
    id: int
    kind: Literal['INFORMATION_REQUIRED', 'REVIEW_REQUIRED', 'WAITING_FOR_RESOURCES', 'SLA_WARNING', 'PENDING_REOPEN']
    status: Literal['OPEN', 'IN_REVIEW']
    message: str
    created_at: datetime
    requested_at: datetime | None


class RequesterProgress(Contract):
    analysis_job: PublicAnalysisJob | None
    reviews: tuple[PublicReview, ...]
    pending_reopen: bool
    can_confirm_close: bool
    reopen_request: 'PublicReopenRequest | None' = None


class PublicReopenRequest(Contract):
    review_case_id: int
    reason: str
    requested_at: datetime


RequesterProgress.model_rebuild()
