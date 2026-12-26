"""Read adapters over the shared registry; the caller owns the connection.

User/role and active-assignment reads are explicit cross-domain adapters.
No transaction, owner or reservation is changed here.
"""
from typing import Any, Iterable, Mapping

from sqlalchemy import func, insert, or_, select, update
from sqlalchemy.engine import Connection

from app.models import assignments, categories, jobs, policies, skills, technician_skills, technicians, tickets, user_roles, users


def list_technicians(c: Connection) -> Iterable[Mapping[str, Any]]:
    return c.execute(select(technicians).where(technicians.c.department_id == 1).order_by(technicians.c.id)).mappings()


def technician_user(c: Connection, user_id: int) -> Mapping[str, Any]:
    return c.execute(select(users).where(users.c.id == user_id)).mappings().one()


def has_technician_role(c: Connection, user_id: int) -> bool:
    return c.execute(select(user_roles).where(
        user_roles.c.user_id == user_id, user_roles.c.role_code == "TECHNICIAN",
    )).first() is not None


def active_assignments(c: Connection, technician_id: int) -> list[Mapping[str, Any]]:
    return c.execute(
        select(tickets.c.ticket_status, tickets.c.remaining_minutes)
        .join(assignments, assignments.c.ticket_id == tickets.c.id)
        .where(assignments.c.technician_id == technician_id, assignments.c.ended_at.is_(None))
    ).mappings().all()


def assessed_skills(c: Connection, technician_id: int) -> Iterable[Mapping[str, Any]]:
    return c.execute(select(technician_skills).where(
        technician_skills.c.technician_id == technician_id,
    )).mappings()


def catalog_table(kind: str):
    return {'categories': categories, 'skills': skills}[kind]


def catalog_rows(c: Connection, kind: str, page: int, page_size: int):
    table = catalog_table(kind)
    total = c.execute(select(func.count()).select_from(table)).scalar_one()
    rows = c.execute(select(table).order_by(table.c.id).offset((page - 1) * page_size).limit(page_size)).mappings().all()
    return rows, total


def catalog_one(c: Connection, kind: str, identifier: int, *, lock: bool = False):
    table = catalog_table(kind)
    query = select(table).where(table.c.id == identifier)
    return c.execute(query.with_for_update() if lock else query).mappings().first()


def catalog_collision(c: Connection, kind: str, identifier: int, code: str) -> bool:
    table = catalog_table(kind)
    return c.execute(select(table.c.id).where(or_(table.c.id == identifier, table.c.code == code)).with_for_update()).first() is not None


def catalog_insert(c: Connection, kind: str, identifier: int, code: str, name: str, active: bool) -> None:
    c.execute(insert(catalog_table(kind)).values(id=identifier, code=code, name=name, is_active=active))


def catalog_update(c: Connection, kind: str, identifier: int, name: str, active: bool) -> None:
    table = catalog_table(kind)
    c.execute(update(table).where(table.c.id == identifier).values(name=name, is_active=active))


def policy_references(c: Connection, kind: str, identifier: int, code: str) -> bool:
    """Explicit policy validation adapter; retired history remains untouched."""
    for config in c.execute(select(policies.c.config_json).where(policies.c.status.in_(('DRAFT', 'ACTIVE'))).with_for_update()).scalars():
        if kind == 'categories' and (code in config['category_defaults'] or any(t['category'] == code for t in config['tasks'].values())):
            return True
        if kind == 'skills' and any(s['skill_id'] == identifier or s['code'] == code for t in config['tasks'].values() for s in t['required_skills']):
            return True
    return False


def administration_wakeup(c: Connection, event_id: int) -> None:
    c.execute(insert(jobs).values(type='DISPATCH_WAKEUP', dedupe_key=f'catalog-event:{event_id}'))


def configuration_technicians(c: Connection) -> list[dict[str, Any]]:
    rows = c.execute(select(technicians, users.c.email, users.c.display_name, users.c.is_active)
        .join(users, users.c.id == technicians.c.user_id).where(technicians.c.department_id == 1).order_by(technicians.c.id)).mappings()
    return [dict(technician_id=r['id'], user_id=r['user_id'], email=r['email'], display_name=r['display_name'],
        account_active=r['is_active'], technician_role=has_technician_role(c, r['user_id']),
        resource_version=r['resource_version'], available=r['available'], max_active=r['max_active'],
        capacity_minutes=r['capacity_minutes'], availability=r['availability_json'],
        skills=[dict(s) for s in assessed_skills(c, r['id'])]) for r in rows]


def configuration_skills(c: Connection) -> list[dict[str, Any]]:
    return [dict(r) for r in c.execute(select(skills).where(skills.c.is_active.is_(True)).order_by(skills.c.id)).mappings()]
