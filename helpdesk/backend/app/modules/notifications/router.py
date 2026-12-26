"""HTTP adapter for the authenticated user's inbox."""
from fastapi import APIRouter, Depends, Query

from app.modules.notifications import service
from app.modules.notifications.schemas import MarkNotificationsRead, NotificationPage, NotificationView


def install_notifications(app, actor, engine):
    router = APIRouter(prefix='/api/v1/notifications', tags=['notifications'])

    @router.get('', response_model=NotificationPage)
    def inbox(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
              unread_only: bool = False, p=Depends(actor)):
        return service.inbox(engine(), p.id, page=page, page_size=page_size, unread_only=unread_only)

    @router.patch('', response_model=tuple[NotificationView, ...])
    def mark_read(payload: MarkNotificationsRead, p=Depends(actor)):
        return service.mark_read(engine(), p.id, payload.notification_ids)

    app.include_router(router)
