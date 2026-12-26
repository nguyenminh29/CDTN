"""Identity reads over the existing registry; the caller owns the connection."""
from typing import Any, Iterable, Mapping

from sqlalchemy import delete, exists, func, insert, select, update
from sqlalchemy.engine import Connection

from app.models import jobs, technicians, user_roles, users


def account(c: Connection, uid: int) -> Mapping[str, Any] | None:
    return c.execute(select(users).where(users.c.id == uid)).mappings().first()


def role_codes(c: Connection, uid: int, *, lock: bool = False) -> Iterable[str]:
    query = select(user_roles.c.role_code).where(user_roles.c.user_id == uid).order_by(user_roles.c.role_code)
    return c.execute(query.with_for_update() if lock else query).scalars().all()


def administration_account(c: Connection, uid: int, *, lock: bool = False):
    query = select(users).where(users.c.id == uid)
    return c.execute(query.with_for_update() if lock else query).mappings().first()


def in_configuration_scope(c: Connection, uid: int) -> bool:
    return c.execute(select(technicians.c.department_id).where(technicians.c.user_id == uid)).scalar_one_or_none() in (None, 1)


def administration_users(c: Connection, page: int, page_size: int):
    allowed = ~exists(select(technicians.c.id).where(technicians.c.user_id == users.c.id, technicians.c.department_id != 1))
    total = c.execute(select(func.count()).select_from(users).where(allowed)).scalar_one()
    rows = c.execute(select(users).where(allowed).order_by(users.c.id).offset((page - 1) * page_size).limit(page_size)).mappings().all()
    return rows, total


def email_exists(c: Connection, email: str) -> bool:
    return c.execute(select(users.c.id).where(users.c.email == email).with_for_update()).first() is not None


def create_account(c: Connection, email: str, display_name: str, password_hash: str) -> int:
    return c.execute(insert(users).values(email=email, display_name=display_name, password_hash=password_hash)).inserted_primary_key[0]


def update_account(c: Connection, uid: int, values: Mapping[str, Any]) -> None:
    c.execute(update(users).where(users.c.id == uid).values(**values))


def replace_roles(c: Connection, uid: int, codes: Iterable[str]) -> None:
    c.execute(delete(user_roles).where(user_roles.c.user_id == uid))
    for code in codes:
        c.execute(insert(user_roles).values(user_id=uid, role_code=code))


def ensure_technician(c: Connection, uid: int) -> None:
    """Identity-to-resource provisioning adapter: dormant, zero capacity, no skills."""
    if c.execute(select(technicians.c.id).where(technicians.c.user_id == uid).with_for_update()).first() is None:
        c.execute(insert(technicians).values(user_id=uid, department_id=1, available=False, max_active=0,
            capacity_minutes=0, availability_json=dict(timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59', leave_from=None, leave_to=None)))


def wakeup(c: Connection, event_id: int) -> None:
    c.execute(insert(jobs).values(type='DISPATCH_WAKEUP', dedupe_key=f'identity-event:{event_id}'))
