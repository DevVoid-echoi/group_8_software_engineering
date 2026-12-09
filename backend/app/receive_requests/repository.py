"""Truy cập bảng receive_requests."""
from psycopg import Connection

_SELECT = """
    SELECT r.id, r.post_id, r.message, r.receive_method, r.status, r.rejection_reason, r.cancelled_by,
           r.created_at, r.updated_at,
           u.id AS requester_id, u.full_name AS requester_full_name
    FROM receive_requests r
    JOIN users u ON u.id = r.requester_id
"""

# Yêu cầu còn hiệu lực: chặn người đó gửi thêm yêu cầu cho cùng bài (đã hủy thì được gửi lại).
ACTIVE_STATUSES = ("pending", "accepted", "rejected")


def _nest(row: dict) -> dict:
    request = {k: v for k, v in row.items() if not k.startswith("requester_")}
    request["requester"] = {"id": row["requester_id"], "full_name": row["requester_full_name"]}
    return request


def get(conn: Connection, request_id: int) -> dict | None:
    row = conn.execute(_SELECT + " WHERE r.id = %s", (request_id,)).fetchone()
    return _nest(row) if row else None


def get_brief(conn: Connection, request_id: int, *, lock: bool = False) -> dict | None:
    """id, post_id, requester_id, status, receive_method. lock=True: khóa dòng (trong transaction)."""
    return conn.execute(
        "SELECT id, post_id, requester_id, status, receive_method FROM receive_requests WHERE id = %s"
        + (" FOR UPDATE" if lock else ""),
        (request_id,),
    ).fetchone()


def find_active_status(conn: Connection, post_id: int, requester_id: int) -> str | None:
    row = conn.execute(
        "SELECT status FROM receive_requests WHERE post_id = %s AND requester_id = %s AND status = ANY(%s) LIMIT 1",
        (post_id, requester_id, list(ACTIVE_STATUSES)),
    ).fetchone()
    return row["status"] if row else None


def post_has_requests(conn: Connection, post_id: int, *, status: str | None = None) -> bool:
    sql = "SELECT 1 FROM receive_requests WHERE post_id = %s"
    params: list = [post_id]
    if status:
        sql += " AND status = %s"
        params.append(status)
    return conn.execute(sql + " LIMIT 1", params).fetchone() is not None


def create(conn: Connection, *, post_id: int, requester_id: int, message: str | None, receive_method: str) -> int:
    return conn.execute(
        """
        INSERT INTO receive_requests (post_id, requester_id, message, receive_method)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (post_id, requester_id, message, receive_method),
    ).fetchone()["id"]


def list_for_post(conn: Connection, post_id: int, *, status: str | None, limit: int, offset: int):
    where, params = "WHERE r.post_id = %s", [post_id]
    if status:
        where += " AND r.status = %s"
        params.append(status)
    total = conn.execute(f"SELECT count(*) AS total FROM receive_requests r {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"{_SELECT} {where} ORDER BY r.created_at DESC, r.id DESC LIMIT %s OFFSET %s",
        [*params, limit, offset],
    ).fetchall()
    return [_nest(r) for r in rows], total


def list_for_requester(conn: Connection, requester_id: int, *, status: str | None, limit: int, offset: int):
    """Yêu cầu của một người, kèm thông tin rút gọn của bài (kể cả bài đã ẩn, để giữ lịch sử)."""
    where, params = "WHERE r.requester_id = %s", [requester_id]
    if status:
        where += " AND r.status = %s"
        params.append(status)
    total = conn.execute(f"SELECT count(*) AS total FROM receive_requests r {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"""
        SELECT r.id, r.message, r.receive_method, r.status, r.rejection_reason, r.cancelled_by,
               r.created_at, r.updated_at,
               p.id AS post_id, p.title AS post_title, p.image_url AS post_image_url, p.status AS post_status
        FROM receive_requests r
        JOIN posts p ON p.id = r.post_id
        {where}
        ORDER BY r.created_at DESC, r.id DESC
        LIMIT %s OFFSET %s
        """,
        [*params, limit, offset],
    ).fetchall()
    items = []
    for row in rows:
        item = {k: v for k, v in row.items() if not k.startswith("post_")}
        item["post"] = {"id": row["post_id"], "title": row["post_title"],
                        "image_url": row["post_image_url"], "status": row["post_status"]}
        items.append(item)
    return items, total


# ---------- Đổi trạng thái ----------
# Các hàm *_if_pending đổi trạng thái có điều kiện ngay trong câu UPDATE: nếu hai thao tác
# chạy cùng lúc trên một yêu cầu, chỉ một cái thành công, cái còn lại nhận False.

def cancel_if_pending(conn: Connection, request_id: int) -> bool:
    row = conn.execute(
        "UPDATE receive_requests SET status = 'cancelled', cancelled_by = 'requester' "
        "WHERE id = %s AND status = 'pending' RETURNING id",
        (request_id,),
    ).fetchone()
    return row is not None


def reject_if_pending(conn: Connection, request_id: int, reason: str | None) -> bool:
    row = conn.execute(
        "UPDATE receive_requests SET status = 'rejected', rejection_reason = %s "
        "WHERE id = %s AND status = 'pending' RETURNING id",
        (reason, request_id),
    ).fetchone()
    return row is not None


def set_accepted(conn: Connection, request_id: int) -> None:
    conn.execute("UPDATE receive_requests SET status = 'accepted' WHERE id = %s", (request_id,))


def cancel_accepted(conn: Connection, request_id: int, cancelled_by: str) -> None:
    conn.execute(
        "UPDATE receive_requests SET status = 'cancelled', cancelled_by = %s WHERE id = %s",
        (cancelled_by, request_id),
    )


def reject_all_pending(conn: Connection, post_id: int, reason: str) -> list[dict]:
    """Trả về id, requester_id của các yêu cầu vừa bị từ chối, để gửi thông báo."""
    return conn.execute(
        "UPDATE receive_requests SET status = 'rejected', rejection_reason = %s "
        "WHERE post_id = %s AND status = 'pending' RETURNING id, requester_id",
        (reason, post_id),
    ).fetchall()
