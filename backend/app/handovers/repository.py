"""Truy cập bảng handovers. giverId lấy từ posts.owner_id, receiverId từ receive_requests.requester_id."""
from psycopg import Connection

_SELECT = """
    SELECT h.id, h.post_id, h.request_id, p.owner_id AS giver_id, r.requester_id AS receiver_id,
           h.receive_method, h.meeting_time, h.meeting_location, h.status,
           h.created_at, h.updated_at, h.completed_at
    FROM handovers h
    JOIN posts p ON p.id = h.post_id
    JOIN receive_requests r ON r.id = h.request_id
"""

# Chỉ những cột này được sửa qua PATCH /api/handovers/:id.
UPDATABLE_COLUMNS = {"receive_method", "meeting_time", "meeting_location"}


def get(conn: Connection, handover_id: int) -> dict | None:
    return conn.execute(_SELECT + " WHERE h.id = %s", (handover_id,)).fetchone()


def get_current_for_post(conn: Connection, post_id: int) -> dict | None:
    """Lượt đang thực hiện hoặc đã hoàn thành của bài (mỗi bài tối đa 1 lượt như vậy)."""
    return conn.execute(
        _SELECT + " WHERE h.post_id = %s AND h.status IN ('pending', 'completed') ORDER BY h.id DESC LIMIT 1",
        (post_id,),
    ).fetchone()


def lock(conn: Connection, handover_id: int) -> dict | None:
    """Khóa lượt bàn giao tới hết transaction. Gọi sau khi đã khóa bài (thứ tự: bài -> bàn giao)."""
    return conn.execute(_SELECT + " WHERE h.id = %s FOR UPDATE OF h", (handover_id,)).fetchone()


def create(conn: Connection, *, request_id: int, post_id: int, receive_method: str) -> int:
    return conn.execute(
        "INSERT INTO handovers (request_id, post_id, receive_method) VALUES (%s, %s, %s) RETURNING id",
        (request_id, post_id, receive_method),
    ).fetchone()["id"]


def update(conn: Connection, handover_id: int, changes: dict) -> None:
    if not changes:
        return
    unknown = set(changes) - UPDATABLE_COLUMNS
    if unknown:
        raise ValueError(f"Không được sửa cột: {unknown}")
    assignments = ", ".join(f"{column} = %s" for column in changes)  # tên cột đã kiểm tra ở trên
    conn.execute(f"UPDATE handovers SET {assignments} WHERE id = %s", [*changes.values(), handover_id])


def set_status(conn: Connection, handover_id: int, status: str) -> None:
    """completed thì ghi completed_at theo giờ server (doc 8.15)."""
    conn.execute(
        "UPDATE handovers SET status = %s, completed_at = CASE WHEN %s = 'completed' THEN now() END WHERE id = %s",
        (status, status, handover_id),
    )


def list_history(conn: Connection, user_id: int, *, role: str | None, limit: int, offset: int):
    """Các lượt đã hoàn thành có người dùng tham gia. role: giver (mình cho) / receiver (mình nhận)."""
    conditions = ["h.status = 'completed'"]
    if role == "giver":
        conditions.append("p.owner_id = %(uid)s")
    elif role == "receiver":
        conditions.append("r.requester_id = %(uid)s")
    else:
        conditions.append("(p.owner_id = %(uid)s OR r.requester_id = %(uid)s)")
    joins = """
        FROM handovers h
        JOIN posts p ON p.id = h.post_id
        JOIN receive_requests r ON r.id = h.request_id
    """
    where = "WHERE " + " AND ".join(conditions)
    params = {"uid": user_id, "limit": limit, "offset": offset}

    total = conn.execute(f"SELECT count(*) AS total {joins} {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"""
        SELECT h.id, h.completed_at,
               p.id AS post_id, p.title AS post_title, p.image_url AS post_image_url,
               CASE WHEN p.owner_id = %(uid)s THEN 'giver' ELSE 'receiver' END AS role,
               partner.id AS partner_id, partner.full_name AS partner_full_name
        {joins}
        JOIN users partner ON partner.id = CASE WHEN p.owner_id = %(uid)s THEN r.requester_id ELSE p.owner_id END
        {where}
        ORDER BY h.completed_at DESC, h.id DESC
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        params,
    ).fetchall()
    items = [
        {
            "id": row["id"],
            "post": {"id": row["post_id"], "title": row["post_title"], "image_url": row["post_image_url"]},
            "role": row["role"],
            "partner": {"id": row["partner_id"], "full_name": row["partner_full_name"]},
            "completed_at": row["completed_at"],
        }
        for row in rows
    ]
    return items, total
