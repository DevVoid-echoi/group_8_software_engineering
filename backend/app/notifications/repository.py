"""Truy cập bảng notifications."""
from psycopg import Connection

_SELECT = """
    SELECT n.id, n.user_id, n.type, n.message, n.post_id, n.request_id, n.handover_id, n.review_id,
           n.is_read, n.read_at, n.created_at,
           u.id AS actor_id, u.full_name AS actor_full_name
    FROM notifications n
    LEFT JOIN users u ON u.id = n.actor_id
"""


def _nest(row: dict) -> dict:
    item = {k: v for k, v in row.items() if not k.startswith("actor_")}
    item["actor"] = (
        {"id": row["actor_id"], "full_name": row["actor_full_name"]}
        if row["actor_id"] is not None
        else None
    )
    return item


def create(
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
) -> int:
    row = conn.execute(
        """
        INSERT INTO notifications (
            user_id, type, message, actor_id, post_id, request_id, handover_id, review_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (user_id, notif_type, message[:500], actor_id, post_id, request_id, handover_id, review_id),
    ).fetchone()
    return row["id"]


def count_unread(conn: Connection, user_id: int) -> int:
    row = conn.execute(
        "SELECT count(*) AS total FROM notifications WHERE user_id = %s AND is_read = FALSE",
        (user_id,),
    ).fetchone()
    return row["total"]


def list_for_user(
    conn: Connection,
    user_id: int,
    *,
    is_read: bool | None,
    limit: int,
    offset: int,
) -> tuple[list[dict], int]:
    conditions = ["n.user_id = %s"]
    params: list = [user_id]
    if is_read is not None:
        conditions.append("n.is_read = %s")
        params.append(is_read)
    where = "WHERE " + " AND ".join(conditions)

    total = conn.execute(f"SELECT count(*) AS total FROM notifications n {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"{_SELECT} {where} ORDER BY n.created_at DESC, n.id DESC LIMIT %s OFFSET %s",
        [*params, limit, offset],
    ).fetchall()
    return [_nest(r) for r in rows], total


def get(conn: Connection, notification_id: int) -> dict | None:
    row = conn.execute(_SELECT + " WHERE n.id = %s", (notification_id,)).fetchone()
    return _nest(row) if row else None


def mark_read(conn: Connection, notification_id: int) -> None:
    conn.execute(
        """
        UPDATE notifications
        SET is_read = TRUE, read_at = now()
        WHERE id = %s AND is_read = FALSE
        """,
        (notification_id,),
    )


def mark_all_read(conn: Connection, user_id: int) -> int:
    cur = conn.execute(
        """
        UPDATE notifications
        SET is_read = TRUE, read_at = now()
        WHERE user_id = %s AND is_read = FALSE
        """,
        (user_id,),
    )
    return cur.rowcount or 0