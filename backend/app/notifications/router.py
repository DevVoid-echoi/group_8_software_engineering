"""API thông báo (doc 8.21, 8.26)."""
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from psycopg import Connection

from app.auth.dependencies import get_current_user
from app.core.db import get_conn
from app.core.schemas import PG_INT_MAX
from app.notifications import service
from app.notifications.schemas import (
    NotificationListQuery,
    NotificationListResponse,
    NotificationSingleResponse,
    ReadAllResponse,
    UnreadCountResponse,
)

router = APIRouter(prefix="/api", tags=["notifications"])
NotifId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]


@router.get("/users/me/notifications", response_model=NotificationListResponse)
def list_my_notifications(
    query: Annotated[NotificationListQuery, Query()],
    user: Annotated[dict, Depends(get_current_user)],
    conn: Annotated[Connection, Depends(get_conn)],
):
    return service.list_my_notifications(conn, user, query)


@router.get("/users/me/notifications/unread-count", response_model=UnreadCountResponse)
def get_unread_count(
    user: Annotated[dict, Depends(get_current_user)],
    conn: Annotated[Connection, Depends(get_conn)],
):
    return service.get_unread_count(conn, user)


@router.patch("/notifications/read-all", response_model=ReadAllResponse)
def read_all_notifications(
    user: Annotated[dict, Depends(get_current_user)],
    conn: Annotated[Connection, Depends(get_conn)],
):
    return service.read_all_notifications(conn, user)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationSingleResponse)
def read_notification(
    notification_id: NotifId,
    user: Annotated[dict, Depends(get_current_user)],
    conn: Annotated[Connection, Depends(get_conn)],
):
    return service.read_notification(conn, user, notification_id)