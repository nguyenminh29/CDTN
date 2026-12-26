"""Public audit append using the command's connection and transaction."""
from typing import Any

from sqlalchemy.engine import Connection

from app.modules.tickets import repository


def event(
    c: Connection, actor: int | None, event_type: str, correlation: str,
    ticket_id: int | None = None, before: Any = None, after: Any = None,
    reason: str | None = None, *, source: str = 'API',
) -> int:
    return repository.insert_event(
        c, actor, event_type, correlation, ticket_id,
        {"before": before, "after": after}, reason, source=source,
    )
