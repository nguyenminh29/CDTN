"""Internal analysis boundary. No dependency on HTTP or worker runtime."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy.engine import Connection

from app.schemas.configuration import Policy


class AnalysisFailure(Exception):
    def __init__(self, code: str, *, retryable: bool):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class AnalysisJob:
    id: int
    ticket_id: int
    revision: int
    dedupe_key: str


@dataclass(frozen=True)
class Snapshot:
    ticket: Mapping[str, Any]
    policy_id: int
    policy_hash: str
    config_hash: str
    policy: Policy


@dataclass(frozen=True)
class Outcome:
    state: str
    analysis_id: int | None = None
    applied: bool = False


ClaimGuard = Callable[[Connection], bool]
