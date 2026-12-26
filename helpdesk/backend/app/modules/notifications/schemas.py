"""Own-inbox wire types. No recipient, event payload or INTERNAL content fields."""
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PositiveInt


class NotificationView(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: PositiveInt
    ticket_id: PositiveInt | None
    kind: str
    message: str
    created_at: datetime
    read_at: datetime | None


class NotificationPage(BaseModel):
    items: tuple[NotificationView, ...]
    page: PositiveInt
    page_size: Annotated[int, Field(ge=1, le=100)]
    total: Annotated[int, Field(ge=0)]


class MarkNotificationsRead(BaseModel):
    model_config = ConfigDict(extra='forbid')
    notification_ids: Annotated[tuple[PositiveInt, ...], Field(min_length=1, max_length=100)]
