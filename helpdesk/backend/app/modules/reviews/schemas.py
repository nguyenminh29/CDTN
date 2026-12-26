"""Allowlisted Supervisor read models; never expose review resolution payloads."""
from datetime import datetime
from typing import Literal

from app.schemas.contracts import Contract
from app.schemas.contracts import ReviewDecision


class ReviewRead(Contract):
    id: int
    ticket_id: int
    input_revision: int
    reason_code: str
    blocker: bool
    status: Literal['OPEN', 'IN_REVIEW', 'RESOLVED']
    created_at: datetime
    requested_at: datetime | None
    resolved_at: datetime | None
    code: str
    title: str
    ticket_status: str
    dispatch_status: str
    row_version: int
    priority: str | None
    due_at: datetime | None


class ReviewPage(Contract):
    items: tuple[ReviewRead, ...]
    total: int
    page: int
    page_size: int
    as_of: datetime
    dispatch_version: int
