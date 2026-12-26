"""User commands in the shared dispatch transaction, with current authority."""
import hashlib
import hmac
from typing import Any

from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import IntegrityError

from app.core.auth import PASSWORD, principal, require, secret
from app.modules.identity import repository
from app.modules.identity.schemas import StateCommand, UserCreate, UserUpdate
from app.platform.config import Settings
from app.services.commands import event, execute
from app.shared.errors import DomainError
from app.shared.hashing import canonical_hash

CREATE_STATE_HASH = canonical_hash({'kind': 'user', 'state': 'ABSENT'})


def user_projection(row: Any, role_codes: Any) -> dict[str, Any]:
    visible = {name: row[name] for name in ('id', 'email', 'display_name', 'is_active')}
    visible['roles'] = sorted(role_codes)
    # Salted Argon2 state participates privately, including password-only updates.
    # Neither it nor its separate fingerprint is returned, audited or logged.
    visible['state_hash'] = canonical_hash({'kind': 'user', **visible, 'credential_state': row['password_hash']})
    return visible


def assert_hash(current: str, expected: str) -> None:
    if not hmac.compare_digest(current, expected):
        raise DomainError(409, 'STATE_CONFLICT', reasons=('STALE_STATE_HASH',))


def target(c: Connection, uid: int, *, lock: bool = False) -> Any:
    row = repository.administration_account(c, uid, lock=lock)
    if row is None or not repository.in_configuration_scope(c, uid):
        raise DomainError(404, 'USER_NOT_FOUND')
    return row


def read_users(engine: Engine, uid: int, page: int, page_size: int) -> dict[str, Any]:
    with engine.connect() as c:
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        require(principal(c, uid), 'user.manage')
        rows, total = repository.administration_users(c, page, page_size)
        result = dict(items=[user_projection(r, repository.role_codes(c, r['id'])) for r in rows],
                      total=total, page=page, page_size=page_size, create_state_hash=CREATE_STATE_HASH)
        c.rollback()
        return result


def read_user(engine: Engine, uid: int, selected: int) -> dict[str, Any]:
    with engine.connect() as c:
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        require(principal(c, uid), 'user.manage')
        row = target(c, selected)
        result = user_projection(row, repository.role_codes(c, selected))
        c.rollback()
        return result


def command(engine: Engine, settings: Settings, uid: int, selected: int | None, action: str,
            payload: UserCreate | UserUpdate | StateCommand, key: str, correlation: str) -> tuple[int, Any]:
    password = getattr(payload, 'password', None)
    # Argon2 runs outside the write transaction. Plain password never enters the
    # canonical request/audit. A keyed digest supports exact retry and key reuse.
    password_hash = PASSWORD.hash(password.get_secret_value()) if password is not None else None
    data = payload.model_dump(mode='json', exclude={'password'})
    if password is not None:
        data['credential_request'] = hmac.new(secret(settings).encode(),
            ('administration-password-v1\0' + password.get_secret_value()).encode(), hashlib.sha256).hexdigest()

    def authorize(c, p):
        require(p, 'user.manage')
        return target(c, selected, lock=True) if selected is not None else None

    def mutate(c, p, row):
        if action == 'create':
            assert_hash(CREATE_STATE_HASH, payload.expected_state_hash)
            if repository.email_exists(c, payload.email):
                raise DomainError(409, 'USER_ALREADY_EXISTS')
            user_id = repository.create_account(c, payload.email, payload.display_name, password_hash)
            before = None
        else:
            user_id = row['id']
            before = user_projection(row, repository.role_codes(c, user_id, lock=True))
            assert_hash(before['state_hash'], payload.expected_state_hash)
        if action == 'deactivate':
            repository.update_account(c, user_id, {'is_active': False})
        else:
            values = dict(email=payload.email, display_name=payload.display_name,
                          is_active=payload.is_active if action == 'update' else True)
            if password_hash is not None:
                values['password_hash'] = password_hash
            repository.update_account(c, user_id, values)
            repository.replace_roles(c, user_id, payload.roles)
            if 'TECHNICIAN' in payload.roles:
                repository.ensure_technician(c, user_id)
        after = user_projection(repository.administration_account(c, user_id, lock=True), repository.role_codes(c, user_id, lock=True))
        audit = lambda v: {k: x for k, x in v.items() if k != 'state_hash'} if v else None
        eid = event(c, p.id, 'USER_' + action.upper(), correlation, before=audit(before),
                    after={**audit(after), 'password_changed': password is not None}, reason=payload.reason)
        repository.wakeup(c, eid)
        return (201 if action == 'create' else 200), after

    try:
        return execute(engine, settings, uid, f'admin:users:{selected or "new"}:{action}', key, data, authorize, mutate)
    except IntegrityError:
        raise DomainError(409, 'USER_ALREADY_EXISTS') from None
