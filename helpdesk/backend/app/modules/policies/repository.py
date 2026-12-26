"""Policy SQL using the caller's connection and transaction.

Catalog reads are explicit validation adapters over the compatibility registry.
"""
from datetime import datetime
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.engine import Connection, RowMapping

from app.models import categories, jobs, policies, skills


def get_active(c: Connection) -> RowMapping:
    return c.execute(select(policies).where(policies.c.status == "ACTIVE")).mappings().one()


def list_policies(c: Connection) -> list[dict[str, Any]]:
    return [dict(row) for row in c.execute(select(policies).order_by(policies.c.id)).mappings()]


def active_skill_catalog(c: Connection) -> dict[int, str]:
    """Read the active skill catalog for policy validation."""
    return {row["id"]: row["code"] for row in c.execute(
        select(skills).where(skills.c.is_active.is_(True))
    ).mappings()}


def active_category_codes(c: Connection) -> set[str]:
    """Read active category codes for policy validation."""
    return set(c.execute(select(categories.c.code).where(
        categories.c.is_active.is_(True)
    )).scalars())


def version_exists(c: Connection, version: str) -> bool:
    return c.execute(select(policies.c.id).where(
        policies.c.version == version
    )).first() is not None


def insert_draft(
    c: Connection, version: str, config: dict[str, Any], config_hash: str,
) -> int:
    return c.execute(insert(policies).values(
        version=version, config_json=config, config_hash=config_hash, status="DRAFT",
    )).inserted_primary_key[0]


def get_for_update(c: Connection, policy_id: int) -> RowMapping | None:
    return c.execute(select(policies).where(
        policies.c.id == policy_id
    ).with_for_update()).mappings().first()


def retire_active(c: Connection) -> None:
    c.execute(update(policies).where(policies.c.status == "ACTIVE").values(
        status="RETIRED", row_version=policies.c.row_version + 1,
    ))


def set_active(
    c: Connection, policy_id: int, row_version: int, actor_id: int, activated_at: datetime,
) -> None:
    c.execute(update(policies).where(policies.c.id == policy_id).values(
        status="ACTIVE", row_version=row_version,
        activated_by=actor_id, activated_at=activated_at,
    ))


def enqueue_dispatch_wakeup(c: Connection, event_id: int) -> None:
    c.execute(insert(jobs).values(
        type="DISPATCH_WAKEUP", dedupe_key=f"policy-event:{event_id}",
    ))
