"""Short-transaction job SQL on the caller's connection; no connection/commit here."""
from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from sqlalchemy import and_, collate, func, literal_column, or_, select, update
from sqlalchemy.engine import Connection

from app.models import events, jobs

ERROR_CODES = frozenset({'HANDLER_ERROR', 'MODEL_INVALID', 'DATA_INVALID', 'SNAPSHOT_STALE',
                         'LEASE_EXPIRED', 'ATTEMPTS_EXHAUSTED', 'HEARTBEAT_ERROR'})


@dataclass(frozen=True)
class Claim:
    id: int
    type: str
    entity_id: int | None
    input_revision: int | None
    owner: str
    attempt: int
    lease_until: datetime
    dedupe_key: str = ''


def later(seconds: float):
    return func.timestampadd(literal_column('MICROSECOND'), int(seconds * 1_000_000), func.utc_timestamp(6))


def recover_expired(connection: Connection, supported: Sequence[str], max_attempts: int, limit: int = 100) -> int:
    if not supported:
        return 0
    expired = connection.execute(select(jobs.c.id, jobs.c.attempt_count).where(
        jobs.c.type.in_(supported), jobs.c.status == 'RUNNING',
        jobs.c.lease_until <= func.utc_timestamp(6)).order_by(jobs.c.id)
        .limit(limit).with_for_update(skip_locked=True)).all()
    for job_id, attempt in expired:
        exhausted = attempt >= max_attempts
        connection.execute(update(jobs).where(jobs.c.id == job_id).values(
            status='FAILED' if exhausted else 'RETRY', lease_owner=None, lease_until=None,
            available_at=func.utc_timestamp(6), last_error='ATTEMPTS_EXHAUSTED' if exhausted else 'LEASE_EXPIRED',
            finished_at=func.utc_timestamp(6) if exhausted else None))
    return len(expired)


def claim_next(connection: Connection, owner: str, supported: Sequence[str],
               lease_seconds: float, max_attempts: int) -> Claim | None:
    if not owner or len(owner) > 64:
        raise ValueError('Invalid lease owner')
    if not supported:
        return None
    # Sort candidates with a non-locking read. Locking a filesort can lock every
    # scanned queue row on MySQL; the locking read below must be a PK lookup.
    candidates = connection.execute(select(jobs.c.id).where(
        jobs.c.type.in_(supported), jobs.c.status.in_(('PENDING', 'RETRY')),
        jobs.c.available_at <= func.utc_timestamp(6)).order_by(jobs.c.available_at, jobs.c.id)
        .limit(32)).scalars().all()
    row = None
    for candidate in candidates:
        row = connection.execute(select(jobs).with_hint(jobs, 'FORCE INDEX (PRIMARY)', dialect_name='mysql').where(
            jobs.c.id == candidate, jobs.c.type.in_(supported), jobs.c.status.in_(('PENDING', 'RETRY')),
            jobs.c.available_at <= func.utc_timestamp(6)).with_for_update(skip_locked=True)).mappings().first()
        if row is not None:
            break
    if row is None:
        return None
    if row['attempt_count'] >= max_attempts:
        connection.execute(update(jobs).where(jobs.c.id == row['id']).values(
            status='FAILED', last_error='ATTEMPTS_EXHAUSTED', finished_at=func.utc_timestamp(6),
            lease_owner=None, lease_until=None))
        return None
    attempt = row['attempt_count'] + 1
    connection.execute(update(jobs).where(jobs.c.id == row['id']).values(
        status='RUNNING', attempt_count=attempt, lease_owner=owner, lease_until=later(lease_seconds), finished_at=None))
    lease_until = connection.execute(select(jobs.c.lease_until).where(jobs.c.id == row['id'])).scalar_one()
    return Claim(row['id'], row['type'], row['entity_id'], row['input_revision'], owner, attempt, lease_until,
                 row['dedupe_key'])


def owned(claim: Claim):
    # attempt_count fences an older claim even if a worker identifier is reused.
    return and_(jobs.c.id == claim.id, jobs.c.status == 'RUNNING',
                collate(jobs.c.lease_owner, 'utf8mb4_0900_bin') == claim.owner, jobs.c.attempt_count == claim.attempt,
                jobs.c.lease_until > func.utc_timestamp(6))


def heartbeat(connection: Connection, claim: Claim, lease_seconds: float) -> bool:
    return connection.execute(update(jobs).where(owned(claim)).values(lease_until=later(lease_seconds))).rowcount == 1


def acknowledge(connection: Connection, claim: Claim) -> bool:
    return connection.execute(update(jobs).where(owned(claim)).values(
        status='DONE', finished_at=func.utc_timestamp(6), lease_owner=None, lease_until=None, last_error=None)).rowcount == 1


def fail(connection: Connection, claim: Claim, code: str, *, retryable: bool,
         max_attempts: int, backoff: Sequence[float]) -> bool:
    if code not in ERROR_CODES:
        raise ValueError('Invalid safe job error code')
    terminal = not retryable or claim.attempt >= max_attempts
    values = dict(status='FAILED' if terminal else 'RETRY', last_error=code, lease_owner=None,
                  lease_until=None, finished_at=func.utc_timestamp(6) if terminal else None)
    if not terminal:
        values['available_at'] = later(backoff[min(claim.attempt - 1, len(backoff) - 1)])
    return connection.execute(update(jobs).where(owned(claim)).values(**values)).rowcount == 1


def lock_owned(connection: Connection, claim: Claim) -> bool:
    return connection.execute(select(jobs.c.id).where(owned(claim)).with_for_update()).first() is not None


def lock_failed(connection: Connection, claim: Claim) -> bool:
    return connection.execute(select(jobs.c.id).where(jobs.c.id == claim.id,
        jobs.c.status == 'FAILED', jobs.c.attempt_count == claim.attempt,
        jobs.c.dedupe_key == claim.dedupe_key).with_for_update()).first() is not None


def acknowledge_failed_replay(connection: Connection, claim: Claim) -> bool:
    return connection.execute(update(jobs).where(jobs.c.id == claim.id,
        jobs.c.status == 'FAILED', jobs.c.attempt_count == claim.attempt,
        jobs.c.dedupe_key == claim.dedupe_key).values(status='DONE', last_error=None,
            lease_owner=None, lease_until=None, finished_at=func.utc_timestamp(6))).rowcount == 1


def failed_pending(connection: Connection, supported: Sequence[str], limit: int = 20):
    # Explicit recovery adapter: an atomic terminal business event is the durable
    # receipt. A failed callback or process crash leaves the job visible here.
    rows = connection.execute(select(jobs).where(jobs.c.type.in_(supported), jobs.c.status == 'FAILED',
        ~select(events.c.id).where(or_(and_(events.c.type == 'ANALYSIS_FAILED',
            events.c.correlation_id == func.concat('nlp-job:', jobs.c.id)),
            and_(events.c.type == 'SLA_SCAN_FAILED', events.c.correlation_id == func.concat('sla-job:', jobs.c.id)))).exists())
        .order_by(jobs.c.id).limit(limit)).mappings()
    return [Claim(row['id'], row['type'], row['entity_id'], row['input_revision'],
                  '', row['attempt_count'], row['lease_until'], row['dedupe_key']) for row in rows]


def enqueue_sla_scan(connection: Connection, window_seconds: float):
    from sqlalchemy.dialects.mysql import insert as mysql_insert
    # DB UTC, not process monotonic time, identifies this durable opportunity.
    window = connection.exec_driver_sql('SELECT UNIX_TIMESTAMP(UTC_TIMESTAMP(6))').scalar_one()
    key = 'sla-scan-window:' + str(int(float(window) // window_seconds))
    stmt = mysql_insert(jobs).values(type='SLA_SCAN', dedupe_key=key)
    connection.execute(stmt.on_duplicate_key_update(id=jobs.c.id))
    return key
