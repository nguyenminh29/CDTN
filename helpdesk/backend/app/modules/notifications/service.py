"""Public notification append within the caller's command transaction."""
from sqlalchemy.engine import Connection
from datetime import timezone

from app.modules.notifications import repository
from app.modules.notifications.schemas import NotificationPage, NotificationView
from app.modules.identity.authorization import principal
from app.schemas.enums import Reason
from app.shared.errors import DomainError


def notify(
    c: Connection, user_id: int, ticket_id: int | None, event_id: int,
    kind: str, message: str,
) -> None:
    key = f"event:{event_id}:user:{user_id}:kind:{kind}"
    repository.insert_notification(c, user_id, ticket_id, event_id, kind, message, key)


def public_notification(row):
    # The append API remains compatible. Never echo legacy/custom messages or
    # join event/comment JSON into this endpoint, including for staff accounts.
    allowed = {str(reason) for reason in Reason} | {'CREATED','ANALYZED','AUTO_ASSIGNED','OVERLOAD','REVIEW_REQUIRED'}
    kind = row['kind'] if row['kind'] in allowed else 'NOTICE'
    messages = {'AUTO_ASSIGNED':'Yêu cầu đã được giao xử lý.', 'CREATED':'Yêu cầu đã được tiếp nhận.',
                'OVERLOAD':'Nguồn lực đang vượt tải; cần xem xét.',
                'SLA_RISK':'Yêu cầu có nguy cơ trễ hạn; cần xem xét.',
                'SLA_BREACHED':'Yêu cầu đã đến hoặc quá hạn xử lý.'}
    def utc(value):
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value
    return NotificationView(id=row['id'], ticket_id=row['ticket_id'], kind=kind,
        message=messages.get(kind, 'Bạn có thông báo mới.'), created_at=utc(row['created_at']), read_at=utc(row['read_at']))


def inbox(engine, uid, *, page=1, page_size=20, unread_only=False):
    if page < 1 or not 1 <= page_size <= 100:
        raise DomainError(422, 'INVALID_PAGINATION')
    with engine.connect() as connection:
        principal(connection, uid)
        rows, total = repository.inbox(connection, uid, page=page, page_size=page_size, unread_only=unread_only)
        return NotificationPage(items=tuple(public_notification(row) for row in rows),
                                page=page, page_size=page_size, total=total)


def mark_read(engine, uid, notification_ids):
    ids = tuple(sorted(set(notification_ids)))
    if not ids or len(notification_ids) > 100:
        raise DomainError(422, 'INVALID_NOTIFICATION_IDS')
    with engine.begin() as connection:
        principal(connection, uid)
        rows = repository.lock_owned(connection, uid, ids)
        if {row['id'] for row in rows} != set(ids):
            raise DomainError(404, 'NOTIFICATION_NOT_FOUND')
        repository.mark_read(connection, uid, ids)
        return tuple(public_notification(row) for row in repository.lock_owned(connection, uid, ids))


def notify_sla(c, uid, ticket, alert_key, level, identity, root_event, review_id, at):
    """One delivery per deadline/level/recipient, inside the caller's state lock."""
    from app.modules.tickets.audit import event
    key = f'{alert_key}:user:{uid}'
    if repository.has_dedupe(c, key):
        return False
    kind = 'SLA_BREACHED' if level == 'BREACHED' else 'SLA_RISK'
    eid = event(c, None, 'SLA_ALERT_DELIVERED', 'sla-delivery:' + str(review_id), ticket['id'],
        after=dict(root_event_id=root_event, review_case_id=review_id, recipient_id=uid,
            deadline_identity=identity, level=level, observed_at=at.isoformat(),
            owner_assignment_id=ticket['owner_assignment_id'], owner_user_id=ticket['owner_user_id']), source='WORKER')
    repository.insert_notification(c, uid, ticket['id'], eid, kind, 'Yêu cầu cần được xem xét về hạn xử lý.', key)
    return True
