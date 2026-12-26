"""Current-account authorization; JWT/password handling stays in compatibility auth."""
from dataclasses import dataclass

from sqlalchemy.engine import Connection

from app.modules.identity import repository
from app.shared.errors import DomainError

PERMISSIONS={
    'REQUESTER':{'ticket.create','ticket.read_own','ticket.supplement_own'},
    'TECHNICIAN':{'ticket.read_assigned','ticket.search_resolved_team','resource.availability_own','resource.read_own'},
    'SUPERVISOR':{'ticket.read_dept','ticket.supplement_dept','dispatch.review','dispatch.override','dispatch.reassign','dispatch.trigger','dispatch.read','resource.read','resource.manage','policy.read'},
    'IT_MANAGER':{'resource.read','resource.manage','policy.read','policy.manage','report.read'},
    'SYSTEM_ADMINISTRATOR':{'resource.manage','resource.availability','user.manage','taxonomy.manage'},
}


@dataclass(frozen=True)
class Principal:
    id: int
    email: str
    roles: frozenset
    permissions: frozenset


def principal(c: Connection, uid: int) -> Principal:
    u = repository.account(c, uid)
    if not u or not u["is_active"]:
        raise DomainError(401, "ACCOUNT_INACTIVE")
    rs = frozenset(repository.role_codes(c, uid))
    return Principal(u["id"], u["email"], rs, frozenset().union(*(PERMISSIONS.get(r, set()) for r in rs)))


def require(p: Principal, permission: str) -> None:
    if permission not in p.permissions:
        raise DomainError(403, "FORBIDDEN")
