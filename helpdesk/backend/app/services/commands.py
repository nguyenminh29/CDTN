"""One short transaction per command. No inference or solver dependency here."""
from datetime import timedelta
from sqlalchemy import select,insert,update,delete
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.exc import OperationalError
from app.core.auth import DomainError,principal
from app.models import state,tickets,technicians,assignments,idempotency,events,notifications,now
from app.services.seed import canonical_hash


def lock_resources(c,ticket_ids=(),technician_ids=()):
    # All callers lock the singleton first, then monotonically increasing IDs.
    for tab,ids in ((tickets,ticket_ids),(technicians,technician_ids)):
        if ids: c.execute(select(tab).where(tab.c.id.in_(sorted(set(ids)))).order_by(tab.c.id).with_for_update()).all()
    if ticket_ids or technician_ids:
        from sqlalchemy import or_
        c.execute(select(assignments).where(or_(assignments.c.ticket_id.in_(ticket_ids),
            assignments.c.technician_id.in_(technician_ids))).order_by(assignments.c.id).with_for_update()).all()


def expected(row,version,field='row_version'):
    if row[field]!=version: raise DomainError(409,'VERSION_CONFLICT',reasons=('STALE_SNAPSHOT',))


def event(c,actor,event_type,correlation,ticket_id=None,before=None,after=None,reason=None):
    return c.execute(insert(events).values(ticket_id=ticket_id,actor_id=actor,type=event_type,
        before_after_json={'before':before,'after':after},reason=reason,correlation_id=correlation)).inserted_primary_key[0]


def notify(c,user_id,ticket_id,event_id,kind,message):
    key=f'event:{event_id}:user:{user_id}:kind:{kind}'
    c.execute(insert(notifications).values(user_id=user_id,ticket_id=ticket_id,event_id=event_id,
        kind=kind,message=message,dedupe_key=key))


def execute(engine,settings,uid,operation,key,payload,authorize,mutate,*,resource=True,ticket_ids=(),technician_ids=()):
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


