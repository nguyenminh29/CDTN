"""Public policy operations within the caller's command transaction."""
from typing import Any, Protocol

from sqlalchemy.engine import Connection, RowMapping

from app.core.auth import Principal
from app.models import now
from app.platform.config import APP_ROOT
from app.schemas.configuration import Policy, load_configuration
from app.services.commands import event, expected
from app.shared.errors import DomainError
from app.shared.hashing import canonical_hash

from . import repository


class PolicyCreation(Protocol):
    config: Policy
    reason: str


class PolicyActivation(Protocol):
    expected_version: int
    reason: str


def active_policy(c: Connection) -> tuple[RowMapping, Policy]:
    row = repository.get_active(c)
    return row, Policy.model_validate(row["config_json"])


def list_policies(c: Connection) -> list[dict[str, Any]]:
    return repository.list_policies(c)


def validate_policy(c: Connection, config: Policy) -> None:
    taxonomy, _ = load_configuration(APP_ROOT / "configs")
    if config.taxonomy_version != taxonomy.version:
        raise DomainError(422, "TAXONOMY_MISMATCH")
    catalog = repository.active_skill_catalog(c)
    for task in config.tasks.values():
        for skill in task.required_skills:
            if catalog.get(skill.skill_id) != skill.code:
                raise DomainError(422, "UNKNOWN_SKILL")
    if set(config.category_defaults) - repository.active_category_codes(c):
        raise DomainError(422, "UNKNOWN_CATEGORY")


def create_policy(
    c: Connection, p: Principal, payload: PolicyCreation, correlation: str,
) -> tuple[int, dict[str, Any]]:
    validate_policy(c, payload.config)
    if repository.version_exists(c, payload.config.version):
        raise DomainError(409, "POLICY_VERSION_EXISTS")
    config = payload.config.model_dump(mode="json")
    policy_id = repository.insert_draft(
        c, payload.config.version, config, canonical_hash(config),
    )
    event(c, p.id, "POLICY_CREATED", correlation,
          after={"policy_id": policy_id, "version": config["version"]},
          reason=payload.reason)
    return 201, {"id": policy_id, "version": config["version"],
                 "row_version": 1, "status": "DRAFT"}


def activate_policy(
    c: Connection, p: Principal, pid: int, payload: PolicyActivation, correlation: str,
) -> tuple[int, dict[str, Any]]:
    row = repository.get_for_update(c, pid)
    if not row:
        raise DomainError(404, "POLICY_NOT_FOUND")
    expected(row, payload.expected_version)
    if row["status"] != "DRAFT":
        raise DomainError(409, "POLICY_IMMUTABLE")
    validate_policy(c, Policy.model_validate(row["config_json"]))
    repository.retire_active(c)
    repository.set_active(c, pid, row["row_version"] + 1, p.id, now())
    event_id = event(c, p.id, "POLICY_ACTIVATED", correlation,
                     after={"policy_id": pid}, reason=payload.reason)
    repository.enqueue_dispatch_wakeup(c, event_id)
    return 200, {"id": pid, "row_version": row["row_version"] + 1, "status": "ACTIVE"}
