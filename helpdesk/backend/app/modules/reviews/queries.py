"""Current-authority review queue in a short, explicitly read-only snapshot."""
from datetime import datetime, timezone

from app.modules.dispatch.repository import dispatch_version
from app.modules.identity.authorization import principal, require
from app.modules.reviews import repository
from app.modules.reviews.schemas import ReviewPage, ReviewRead
from app.modules.tickets.access import get_ticket, scope


def read_reviews(engine, uid, *, page=1, page_size=20, status=None, ticket_id=None):
    at = datetime.now(timezone.utc)
    with engine.connect().execution_options(isolation_level='REPEATABLE READ') as c:
        c.exec_driver_sql('SET TRANSACTION READ ONLY')
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        try:
            version = dispatch_version(c)
            user = principal(c, uid)
            require(user, 'dispatch.review')
            if ticket_id is not None:
                get_ticket(c, user, ticket_id)
            total, rows = repository.read_page(c, scope(user), page, page_size, status, ticket_id)
            items = []
            for row in rows:
                values = dict(row)
                for key in ('created_at', 'requested_at', 'resolved_at', 'due_at'):
                    if values[key] is not None and values[key].tzinfo is None:
                        values[key] = values[key].replace(tzinfo=timezone.utc)
                items.append(ReviewRead(**values))
            return ReviewPage(items=tuple(items), total=total, page=page, page_size=page_size,
                as_of=at, dispatch_version=version)
        finally:
            c.rollback()
