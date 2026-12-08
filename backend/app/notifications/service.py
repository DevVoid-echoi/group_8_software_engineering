"""Nghiệp vụ thông báo (doc 8.21): tự sinh trong transaction & các API đọc/đánh dấu đã đọc."""
from psycopg import Connection

from app.core.errors import ApiError
from app.core.schemas import paged
from app.notifications import repository
from app.notifications.schemas import NotificationListQuery

NOTIFICATION_NOT_FOUND = "Không tìm thấy thông báo"
NOT_NOTIFICATION_OWNER = "Bạn không có quyền thao tác với thông báo này"


def notify(
    conn: Connection,
    *,
    user_id: int,
    notif_type: str,
    message: str,
    actor_id: int | None = None,
    post_id: int | None = None,
    request_id: int | None = None,
    handover_id: int | None = None,
    review_id: int | None = None,
) -> int | None:
    """Gọi bên trong `with conn.transaction():` của thao tác gây ra sự kiện.
    Quy tắc doc 8.21: không bao giờ gửi thông báo cho chính người thực hiện thao tác.
    """
    if actor_id is not None and user_id == actor_id:
        return None
    return repository.create(
        conn,
        user_id=user_id,
        notif_type=notif_type,
        message=message,
        actor_id=actor_id,
        post_id=post_id,
        request_id=request_id,
        handover_id=handover_id,
        review_id=review_id,
    )


def list_my_notifications(conn: Connection, user: dict, query: NotificationListQuery) -> dict:
    items, total = repository.list_for_user(
        conn, user["id"], is_read=query.is_read, limit=query.limit, offset=query.offset
    )
    res = paged(items, total, query)
    res["unread_count"] = repository.count_unread(conn, user["id"])
    return res


def get_unread_count(conn: Connection, user: dict) -> dict:
    return {"unread_count": repository.count_unread(conn, user["id"])}


def read_notification(conn: Connection, user: dict, notification_id: int) -> dict:
    notif = repository.get(conn, notification_id)
    if notif is None:
        raise ApiError(404, NOTIFICATION_NOT_FOUND)
    if notif["user_id"] != user["id"]:
        raise ApiError(403, NOT_NOTIFICATION_OWNER)
    if not notif["is_read"]:
        repository.mark_read(conn, notification_id)
        notif = repository.get(conn, notification_id)
    return {"notification": notif}


def read_all_notifications(conn: Connection, user: dict) -> dict:
    updated = repository.mark_all_read(conn, user["id"])
    return {"updated": updated}