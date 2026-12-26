"""Catalog compatibility and minimal resource configuration, no ticket contents."""
from typing import Any

from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import IntegrityError

from app.core.auth import principal, require
from app.modules.identity.administration import assert_hash
from app.modules.resources import repository
from app.platform.config import APP_ROOT
from app.schemas.configuration import load_configuration
from app.services.commands import event, execute
from app.shared.errors import DomainError
from app.shared.hashing import canonical_hash


def absent_hash(kind: str) -> str:
    return canonical_hash({'kind': kind, 'state': 'ABSENT'})


def catalog_projection(kind: str, row: Any) -> dict[str, Any]:
    result = {k: row[k] for k in ('id', 'code', 'name', 'is_active')}
    return {**result, 'state_hash': canonical_hash({'kind': kind, **result})}


def read_catalog(engine: Engine, uid: int, kind: str, page: int, page_size: int) -> dict[str, Any]:
    with engine.connect() as c:
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        require(principal(c, uid), 'taxonomy.manage')
        rows, total = repository.catalog_rows(c, kind, page, page_size)
        result = dict(items=[catalog_projection(kind, row) for row in rows], total=total,
                      page=page, page_size=page_size, create_state_hash=absent_hash(kind))
        c.rollback()
        return result


def compatible(c: Connection, kind: str, identifier: int, code: str, active: bool) -> None:
    taxonomy, _ = load_configuration(APP_ROOT / 'configs')
    entries = taxonomy.categories if kind == 'categories' else taxonomy.skills
    pinned = {entry.id: entry.code.value for entry in entries}
    if (identifier in pinned and pinned[identifier] != code) or (code in pinned.values() and pinned.get(identifier) != code):
        raise DomainError(409, 'CATALOG_ID_CODE_RESERVED')
    if not active and identifier in pinned:
        raise DomainError(409, 'CATALOG_PINNED', reasons=('CANDIDATE_REFERENCES_CATALOG',))
    if active and pinned.get(identifier) != code:
        raise DomainError(409, 'CATALOG_INCOMPATIBLE', reasons=('BASELINE_ENUM_NOT_EXTENDED',))
    if not active and repository.policy_references(c, kind, identifier, code):
        raise DomainError(409, 'CATALOG_REFERENCED_BY_POLICY')


def command(engine, settings, uid, kind, selected, action, payload, key, correlation):
    def authorize(c, p):
        require(p, 'taxonomy.manage')
        if selected is None:
            return None
        row = repository.catalog_one(c, kind, selected, lock=True)
        if row is None:
            raise DomainError(404, 'CATALOG_NOT_FOUND')
        return row

    def mutate(c, p, row):
        if action == 'create':
            assert_hash(absent_hash(kind), payload.expected_state_hash)
            if repository.catalog_collision(c, kind, payload.id, payload.code):
                raise DomainError(409, 'CATALOG_ALREADY_EXISTS')
            identifier, code, before = payload.id, payload.code, None
        else:
            identifier, code = row['id'], row['code']
            before = catalog_projection(kind, row)
            assert_hash(before['state_hash'], payload.expected_state_hash)
        active = False if action == 'deactivate' else payload.is_active
        compatible(c, kind, identifier, code, active)
        if action == 'create':
            repository.catalog_insert(c, kind, identifier, code, payload.name, active)
        else:
            repository.catalog_update(c, kind, identifier, row['name'] if action == 'deactivate' else payload.name, active)
        after = catalog_projection(kind, repository.catalog_one(c, kind, identifier, lock=True))
        eid = event(c, p.id, 'CATALOG_' + action.upper(), correlation,
                    before=before, after={'catalog': kind, **after}, reason=payload.reason)
        repository.administration_wakeup(c, eid)
        return (201 if action == 'create' else 200), after

    try:
        return execute(engine, settings, uid, f'admin:{kind}:{selected or "new"}:{action}', key,
                       payload.model_dump(mode='json'), authorize, mutate)
    except IntegrityError:
        raise DomainError(409, 'CATALOG_ALREADY_EXISTS') from None


def read_configuration(engine: Engine, uid: int) -> dict[str, Any]:
    with engine.connect() as c:
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        require(principal(c, uid), 'resource.manage')
        rows = repository.configuration_technicians(c)
        result = dict(items=rows, skills=repository.configuration_skills(c), department_id=1)
        c.rollback()
        return result
