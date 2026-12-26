"""Immutable analysis SQL. Connection and transaction belong to the service."""
from sqlalchemy import insert, select
from sqlalchemy.engine import Connection

from app.models import analyses


def find(c: Connection, ticket_id: int, revision: int, config_hash: str):
    return c.execute(select(analyses).where(analyses.c.ticket_id == ticket_id,
        analyses.c.input_revision == revision, analyses.c.config_hash == config_hash)).mappings().first()


def append(c: Connection, snapshot, result) -> int:
    return c.execute(insert(analyses).values(ticket_id=snapshot.ticket['id'],
        input_revision=snapshot.ticket['input_revision'], config_hash=snapshot.config_hash,
        versions_json={**result.analysis.versions.model_dump(mode='json'),
                       'policy_version': snapshot.policy.version, 'policy_hash': snapshot.policy_hash},
        raw_result_json=result.model_dump(mode='json'),
        analyzed_at=result.analysis.analyzed_at.replace(tzinfo=None))).inserted_primary_key[0]
