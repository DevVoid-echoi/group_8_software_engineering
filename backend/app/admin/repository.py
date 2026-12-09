"""Câu lệnh SQL cho trang quản trị. Khác với các repository khác, ở đây đọc được cả bài đã xóa/bị ẩn,
tài khoản bị khóa và đánh giá bị ẩn."""
from psycopg import Connection

from app.posts.repository import escape_like


def _page(conn: Connection, select: str, source: str, alias: str, conditions: list[str], params: list,
          limit: int, offset: int) -> tuple[list[dict], int]:
    """Đếm tổng và lấy một trang, mới nhất trước. Các đoạn SQL đều viết sẵn trong file này."""
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    total = conn.execute(f"SELECT count(*) AS total {source} {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"{select} {source} {where} ORDER BY {alias}.created_at DESC, {alias}.id DESC LIMIT %s OFFSET %s",
        [*params, limit, offset],
    ).fetchall()
    return rows, total


# ---------- Người dùng ----------

_USER_SELECT = """
    SELECT u.id, u.full_name, u.email, u.phone, u.address, u.role, u.created_at,
           u.status, u.locked_at, u.lock_reason,
           (SELECT count(*) FROM posts p WHERE p.owner_id = u.id) AS post_count
"""
_USER_FROM = "FROM users u"


def list_users(conn: Connection, *, q: str | None, role: str | None, status: str | None, limit: int, offset: int):
    conditions, params = [], []
    if q:
        conditions.append("(u.full_name ILIKE %s OR u.email ILIKE %s)")
        params += [f"%{escape_like(q)}%"] * 2
    if role:
        conditions.append("u.role = %s")
        params.append(role)
    if status:
        conditions.append("u.status = %s")
        params.append(status)
    return _page(conn, _USER_SELECT, _USER_FROM, "u", conditions, params, limit, offset)


def get_user(conn: Connection, user_id: int) -> dict | None:
    return conn.execute(f"{_USER_SELECT} {_USER_FROM} WHERE u.id = %s", (user_id,)).fetchone()


def lock_user_row(conn: Connection, user_id: int) -> dict | None:
    """Khóa dòng trong DB (FOR UPDATE), không phải khóa tài khoản."""
    return conn.execute("SELECT id, role, status FROM users WHERE id = %s FOR UPDATE", (user_id,)).fetchone()


def set_user_locked(conn: Connection, user_id: int, reason: str) -> None:
    conn.execute("UPDATE users SET status = 'locked', locked_at = now(), lock_reason = %s WHERE id = %s",
                 (reason, user_id))


def set_user_active(conn: Connection, user_id: int) -> None:
    conn.execute("UPDATE users SET status = 'active', locked_at = NULL, lock_reason = NULL WHERE id = %s", (user_id,))


# ---------- Bài đăng ----------

_POST_SELECT = """
    SELECT p.id, p.title, p.description, p.item_condition, p.location, p.image_url, p.status,
           p.created_at, p.updated_at, p.deleted_at, p.hidden_at, p.hidden_reason,
           CASE WHEN p.deleted_at IS NOT NULL THEN 'deleted'
                WHEN p.hidden_at IS NOT NULL THEN 'hidden'
                ELSE 'visible' END AS visibility,
           (SELECT count(*) FROM receive_requests r WHERE r.post_id = p.id) AS request_count,
           c.id AS category_id, c.name AS category_name,
           u.id AS owner_id, u.full_name AS owner_full_name, u.email AS owner_email, u.status AS owner_status
"""
_POST_FROM = "FROM posts p JOIN categories c ON c.id = p.category_id JOIN users u ON u.id = p.owner_id"

_VISIBILITY = {
    "visible": "p.deleted_at IS NULL AND p.hidden_at IS NULL",
    "hidden": "p.deleted_at IS NULL AND p.hidden_at IS NOT NULL",
    "deleted": "p.deleted_at IS NOT NULL",
}


def _nest_post(row: dict) -> dict:
    post = {k: v for k, v in row.items() if not k.startswith(("category_", "owner_"))}
    post["category"] = {"id": row["category_id"], "name": row["category_name"]}
    post["owner"] = {"id": row["owner_id"], "full_name": row["owner_full_name"],
                     "email": row["owner_email"], "status": row["owner_status"]}
    return post


def list_posts(conn: Connection, *, q: str | None, category_id: int | None, status: str | None,
               owner_id: int | None, visibility: str | None, limit: int, offset: int):
    conditions, params = [], []
    if q:
        conditions.append("p.title ILIKE %s")
        params.append(f"%{escape_like(q)}%")
    for column, value in (("p.category_id", category_id), ("p.status", status), ("p.owner_id", owner_id)):
        if value is not None:
            conditions.append(f"{column} = %s")
            params.append(value)
    if visibility:
        conditions.append(_VISIBILITY[visibility])
    rows, total = _page(conn, _POST_SELECT, _POST_FROM, "p", conditions, params, limit, offset)
    return [_nest_post(r) for r in rows], total


def get_post(conn: Connection, post_id: int) -> dict | None:
    row = conn.execute(f"{_POST_SELECT} {_POST_FROM} WHERE p.id = %s", (post_id,)).fetchone()
    return _nest_post(row) if row else None


def hide_post(conn: Connection, post_id: int, reason: str, admin_id: int) -> None:
    conn.execute("UPDATE posts SET hidden_at = now(), hidden_reason = %s, hidden_by = %s WHERE id = %s",
                 (reason, admin_id, post_id))


def unhide_post(conn: Connection, post_id: int) -> None:
    conn.execute("UPDATE posts SET hidden_at = NULL, hidden_reason = NULL, hidden_by = NULL WHERE id = %s", (post_id,))


# ---------- Danh mục ----------

def lock_categories(conn: Connection) -> list[dict]:
    """Chặn admin khác thêm/sửa danh mục tới hết transaction, rồi trả mọi danh mục.
    Người dùng vẫn xem danh mục và đăng bài bình thường."""
    conn.execute("LOCK TABLE categories IN SHARE ROW EXCLUSIVE MODE")
    return conn.execute("SELECT id, name FROM categories").fetchall()


def create_category(conn: Connection, name: str) -> dict:
    return conn.execute("INSERT INTO categories (name) VALUES (%s) RETURNING id, name", (name,)).fetchone()


def rename_category(conn: Connection, category_id: int, name: str) -> dict:
    return conn.execute("UPDATE categories SET name = %s WHERE id = %s RETURNING id, name",
                        (name, category_id)).fetchone()


# ---------- Đánh giá ----------

_REVIEW_SELECT = """
    SELECT v.id, v.handover_id, h.status AS handover_status, v.rating, v.comment, v.created_at,
           v.hidden_at IS NOT NULL AS is_hidden, v.hidden_at, v.hidden_reason,
           CASE WHEN v.reviewee_id = p.owner_id THEN 'giver' ELSE 'receiver' END AS reviewee_role,
           p.id AS p_id, p.title AS p_title, p.image_url AS p_image_url,
           w.id AS w_id, w.full_name AS w_full_name, e.id AS e_id, e.full_name AS e_full_name
"""
_REVIEW_FROM = """
    FROM reviews v
    JOIN handovers h ON h.id = v.handover_id
    JOIN posts p ON p.id = h.post_id
    JOIN users w ON w.id = v.reviewer_id
    JOIN users e ON e.id = v.reviewee_id
"""


def _nest_review(row: dict) -> dict:
    review = {k: v for k, v in row.items() if not k.startswith(("p_", "w_", "e_"))}
    review["post"] = {"id": row["p_id"], "title": row["p_title"], "image_url": row["p_image_url"]}
    review["reviewer"] = {"id": row["w_id"], "full_name": row["w_full_name"]}
    review["reviewee"] = {"id": row["e_id"], "full_name": row["e_full_name"]}
    return review


def list_reviews(conn: Connection, *, reviewee_id: int | None, reviewer_id: int | None, rating: int | None,
                 is_hidden: bool | None, limit: int, offset: int):
    conditions, params = [], []
    for column, value in (("v.reviewee_id", reviewee_id), ("v.reviewer_id", reviewer_id), ("v.rating", rating)):
        if value is not None:
            conditions.append(f"{column} = %s")
            params.append(value)
    if is_hidden is not None:
        conditions.append("v.hidden_at IS NOT NULL" if is_hidden else "v.hidden_at IS NULL")
    rows, total = _page(conn, _REVIEW_SELECT, _REVIEW_FROM, "v", conditions, params, limit, offset)
    return [_nest_review(r) for r in rows], total


def get_review(conn: Connection, review_id: int) -> dict | None:
    row = conn.execute(f"{_REVIEW_SELECT} {_REVIEW_FROM} WHERE v.id = %s", (review_id,)).fetchone()
    return _nest_review(row) if row else None


# Đổi trạng thái có điều kiện ngay trong UPDATE: hai admin bấm cùng lúc thì chỉ một người thành công.

def hide_review_if_visible(conn: Connection, review_id: int, reason: str, admin_id: int) -> bool:
    row = conn.execute(
        "UPDATE reviews SET hidden_at = now(), hidden_reason = %s, hidden_by = %s "
        "WHERE id = %s AND hidden_at IS NULL RETURNING id",
        (reason, admin_id, review_id),
    ).fetchone()
    return row is not None


def unhide_review_if_hidden(conn: Connection, review_id: int) -> bool:
    row = conn.execute(
        "UPDATE reviews SET hidden_at = NULL, hidden_reason = NULL, hidden_by = NULL "
        "WHERE id = %s AND hidden_at IS NOT NULL RETURNING id",
        (review_id,),
    ).fetchone()
    return row is not None
