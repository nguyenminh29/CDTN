"""Shared command transaction, locking and idempotency protocol.

Event/notification business interfaces remain in the legacy service for a
separately approved ARCH-01 slice. Inference and solving stay outside writes.
"""
from datetime import timedelta
from typing import Any, Callable, Mapping

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import OperationalError

from app.core.auth import Principal, principal
from app.models import assignments, idempotency, now, state, technicians, tickets
from app.platform.config import Settings
from app.shared.errors import DomainError
from app.shared.hashing import canonical_hash

def lock_resources(c: Connection, ticket_ids: tuple[int, ...] = (), technician_ids: tuple[int, ...] = ()) -> None:
    # All callers lock the singleton first, then monotonically increasing IDs.
    for tab,ids in ((tickets,ticket_ids),(technicians,technician_ids)):
        if ids: c.execute(select(tab).where(tab.c.id.in_(sorted(set(ids)))).order_by(tab.c.id).with_for_update()).all()
    if ticket_ids or technician_ids:
        from sqlalchemy import or_
        c.execute(select(assignments).where(or_(assignments.c.ticket_id.in_(ticket_ids),
            assignments.c.technician_id.in_(technician_ids))).order_by(assignments.c.id).with_for_update()).all()


def expected(row: Mapping[str, Any], version: int, field: str = 'row_version') -> None:
    if row[field]!=version: raise DomainError(409,'VERSION_CONFLICT',reasons=('STALE_SNAPSHOT',))


def execute(
    engine: Engine, settings: Settings, uid: int, operation: str, key: str,
    payload: Any, authorize: Callable[[Connection, Principal], Any],
    mutate: Callable[[Connection, Principal, Any], tuple[int, Any]], *,
    resource: bool = True, ticket_ids: tuple[int, ...] = (),
    technician_ids: tuple[int, ...] = (),
) -> tuple[int, Any]:
    if not key or len(key)>128 or key!=key.strip() or not key.strip(): raise DomainError(422,'IDEMPOTENCY_KEY_REQUIRED')
    try:
        with engine.begin() as c:
            if resource:
                version=c.execute(select(state.c.version).where(state.c.id==1).with_for_update()).scalar_one()
                lock_resources(c,ticket_ids,technician_ids)
            p=principal(c,uid)
            # Authorize on current roles and ownership BEFORE returning cached content.
            context=authorize(c,p)
            # Bounded retention cleanup on traffic; skip rows locked by another command.
            expired=c.execute(select(idempotency.c.id).where(idempotency.c.expires_at<now()).order_by(idempotency.c.id).limit(100).with_for_update(skip_locked=True)).scalars().all()
            if expired: c.execute(delete(idempotency).where(idempotency.c.id.in_(expired)))
            digest=canonical_hash(payload)
            identity=(idempotency.c.user_id==uid)&(idempotency.c.operation==operation)&(idempotency.c.key==key)
            # Unique-key locking write serializes identical keys, including concurrent POSTs.
            c.execute(delete(idempotency).where(identity,idempotency.c.expires_at<now()))
            stmt=mysql_insert(idempotency).values(user_id=uid,operation=operation,key=key,payload_hash=digest,
                state='RUNNING',expires_at=now()+timedelta(hours=settings.idempotency_retention_hours))
            c.execute(stmt.on_duplicate_key_update(id=idempotency.c.id))
            previous=c.execute(select(idempotency).where(identity).with_for_update()).mappings().one()
            if previous['payload_hash']!=digest: raise DomainError(409,'IDEMPOTENCY_KEY_REUSED')
            if previous['state']=='DONE': return previous['response_code'],previous['response_json']
            status,body=mutate(c,p,context)
            if resource: c.execute(update(state).where(state.c.id==1).values(version=version+1,updated_at=now()))
            c.execute(update(idempotency).where(identity).values(state='DONE',response_code=status,response_json=body))
        # Returning from engine.begin means COMMIT completed, never send 201 beforehand.
        return status,body
    except OperationalError as exc:
        if exc.orig.args[0] in (1205,1213): raise DomainError(409,'COMMAND_BUSY') from None
        raise
