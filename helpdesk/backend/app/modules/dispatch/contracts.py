"""Internal dispatch boundary; public snapshot/proposal DTOs remain unchanged."""
from dataclasses import dataclass
from typing import Any, Mapping

from app.schemas.configuration import Policy, Taxonomy
from app.schemas.contracts import DispatchSnapshot


class DispatchFailure(Exception):
    """Safe failure category without ticket text, SQL parameters or credentials."""


@dataclass(frozen=True)
class SnapshotBundle:
    snapshot: DispatchSnapshot
    policy_id: int
    policy_hash: str
    policy: Policy
    taxonomy: Taxonomy
    provenance: Mapping[str, Any]


@dataclass(frozen=True)
class ComputedRun:
    run_id: str
    outcome: str
    has_solution: bool
    replay: bool = False
