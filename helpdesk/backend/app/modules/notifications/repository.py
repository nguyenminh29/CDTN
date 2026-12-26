"""Notification SQL using the existing registry and caller-owned connection."""
from sqlalchemy import func, insert, select, update
from sqlalchemy.engine import Connection

from app.models import notifications


def insert_notification(
    c: Connection, user_id: int, ticket_id: int | None, event_id: int,
    kind: str, message: str, dedupe_key: str,
) -> None:
    c.execute(insert(notifications).values(
        user_id=user_id, ticket_id=ticket_id, event_id=event_id,
        kind=kind, message=message, dedupe_key=dedupe_key,
    ))


def inbox(c, user_id, *, page, page_size, unread_only):
    scope = (notifications.c.user_id == user_id,)
    if unread_only:
        scope += (notifications.c.read_at.is_(None),)
    total = c.execute(select(func.count()).select_from(notifications).where(*scope)).scalar_one()
    rows = c.execute(select(notifications).where(*scope).order_by(
        notifications.c.created_at.desc(), notifications.c.id.desc()).limit(page_size)
        .offset((page-1)*page_size)).mappings().all()
    return rows, total


def lock_owned(c, user_id, ids):
    return c.execute(select(notifications).where(notifications.c.user_id == user_id,
        notifications.c.id.in_(ids)).order_by(notifications.c.id).with_for_update()).mappings().all()


def mark_read(c, user_id, ids):
    c.execute(update(notifications).where(notifications.c.user_id == user_id,
        notifications.c.id.in_(ids), notifications.c.read_at.is_(None)).values(read_at=func.utc_timestamp(6)))


def has_dedupe(c, key):
    return c.execute(select(notifications.c.id).where(notifications.c.dedupe_key == key)
        .with_for_update()).first() is not None
