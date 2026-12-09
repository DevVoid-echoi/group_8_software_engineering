"""Schema dữ liệu cho API thông báo (doc 8.20, 8.21)."""
from typing import Literal

from pydantic import field_validator

from app.core.schemas import CamelModel, ListQuery, Pagination, UserBrief, UtcDatetime, vi_error

NotificationType = Literal[
    "request_received",
    "request_cancelled",
    "request_accepted",
    "request_rejected",
    "handover_updated",
    "handover_completed",
    "handover_cancelled",
    "review_received",
    "post_hidden",
    "post_restored",
]


class NotificationListQuery(ListQuery):
    is_read: bool | None = None

    @field_validator("is_read", mode="before")
    @classmethod
    def _parse_bool(cls, v):
        if v is None or isinstance(v, bool):
            return v
        if isinstance(v, str):
            low = v.strip().lower()
            if low == "true":
                return True
            if low == "false":
                return False
        raise vi_error("isRead phải là true hoặc false")


class NotificationOut(CamelModel):
    id: int
    type: NotificationType
    message: str
    actor: UserBrief | None = None
    post_id: int | None = None
    request_id: int | None = None
    handover_id: int | None = None
    review_id: int | None = None
    is_read: bool
    read_at: UtcDatetime | None = None
    created_at: UtcDatetime


class NotificationListResponse(CamelModel):
    data: list[NotificationOut]
    pagination: Pagination
    unread_count: int


class NotificationSingleResponse(CamelModel):
    notification: NotificationOut


class UnreadCountResponse(CamelModel):
    unread_count: int


class ReadAllResponse(CamelModel):
    updated: int