"""Public ticket access without a runtime dependency on identity/auth composition."""
from typing import AbstractSet, Any, Mapping, Protocol

from sqlalchemy.engine import Connection
from sqlalchemy.sql.elements import ColumnElement

from app.modules.tickets import repository
from app.shared.errors import DomainError


class TicketPrincipal(Protocol):
    @property
    def id(self) -> int: ...

    @property
    def permissions(self) -> AbstractSet[str]: ...


def scope(p: TicketPrincipal) -> ColumnElement[bool]:
    return repository.ticket_scope(p.id, p.permissions)


def get_ticket(
    c: Connection, p: TicketPrincipal, tid: int, lock: bool = False,
) -> dict[str, Any]:
    row = repository.visible_ticket(c, tid, scope(p), lock)
    if not row:
        raise DomainError(404, "TICKET_NOT_FOUND")
    return dict(row)


def is_staff(c: Connection, p: TicketPrincipal, t: Mapping[str, Any]) -> bool:
    if "ticket.read_dept" in p.permissions:
        return True
    if "ticket.read_assigned" not in p.permissions:
        return False
    return repository.has_active_assignment(c, t["id"], p.id)
