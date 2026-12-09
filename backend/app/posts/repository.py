"""Truy cập bảng posts. Mọi giá trị đều truyền qua tham số %s, không ghép chuỗi trực tiếp vào SQL.

Bài chủ đã xóa (deleted_at, doc 8.17) hoặc bị admin ẩn (hidden_at, doc 8.24) coi như không tồn tại:
mọi hàm đọc đều bỏ qua, trừ khi ghi rõ include_deleted=True (lấy cả hai loại).
Bài của tài khoản bị khóa không hiện công khai (doc 8.25): chỉ lọc khi đọc, mở khóa là hiện lại.
"""
from psycopg import Connection

_DETAIL_SELECT = """
    SELECT p.id, p.title, p.description, p.item_condition, p.location, p.image_url, p.status,
           p.created_at, p.updated_at,
           c.id AS category_id, c.name AS category_name,
           u.id AS owner_id, u.full_name AS owner_full_name
    FROM posts p
    JOIN categories c ON c.id = p.category_id
    JOIN users u ON u.id = p.owner_id
"""

_OWNER_ACTIVE = "NOT EXISTS (SELECT 1 FROM users o WHERE o.id = p.owner_id AND o.status = 'locked')"

UPDATABLE_COLUMNS = {"title", "category_id", "description", "item_condition", "location", "image_url"}


def escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _nest(row: dict, *, with_owner: bool) -> dict:
    post = {k: v for k, v in row.items() if not k.startswith(("category_", "owner_"))}
    post["category"] = {"id": row["category_id"], "name": row["category_name"]}
    if with_owner:
        post["owner"] = {"id": row["owner_id"], "full_name": row["owner_full_name"]}
    return post


def get_detail(conn: Connection, post_id: int, *, include_deleted: bool = False) -> dict | None:
    """Mặc định chỉ trả bài đang hiển thị công khai. include_deleted=True: trả bài trong mọi trường hợp, dùng cho
    kết quả xét duyệt/bàn giao (vd. người nhận hủy bàn giao khi chủ bài đang bị khóa)."""
    public = "" if include_deleted else f" AND p.deleted_at IS NULL AND p.hidden_at IS NULL AND {_OWNER_ACTIVE}"
    row = conn.execute(_DETAIL_SELECT + f" WHERE p.id = %s{public}", (post_id,)).fetchone()
    return _nest(row, with_owner=True) if row else None


def get_brief(conn: Connection, post_id: int, *, include_deleted: bool = False) -> dict | None:
    """id, owner_id, title, status, deleted_at, hidden_at của bài, không khóa."""
    hidden = "" if include_deleted else " AND deleted_at IS NULL AND hidden_at IS NULL"
    return conn.execute(
        f"SELECT id, owner_id, title, status, deleted_at, hidden_at FROM posts WHERE id = %s{hidden}", (post_id,)
    ).fetchone()


def lock(conn: Connection, post_id: int, *, share: bool = False, include_deleted: bool = False) -> dict | None:
    hidden = "" if include_deleted else " AND deleted_at IS NULL AND hidden_at IS NULL"
    mode = "FOR SHARE" if share else "FOR UPDATE"
    return conn.execute(
        f"SELECT id, owner_id, title, status, deleted_at, hidden_at FROM posts WHERE id = %s{hidden} {mode}", (post_id,)
    ).fetchone()


def list_summaries(conn: Connection, *, limit: int, offset: int, owner_id: int | None = None,
                   category_id: int | None = None, location: str | None = None, status: str | None = None,
                   q: str | None = None) -> tuple[list[dict], int]:
    conditions: list[str] = ["p.deleted_at IS NULL", "p.hidden_at IS NULL", _OWNER_ACTIVE]
    params: list = []
    if owner_id is not None:
        conditions.append("p.owner_id = %s")
        params.append(owner_id)
    if category_id is not None:
        conditions.append("p.category_id = %s")
        params.append(category_id)
    if location:
        conditions.append("p.location ILIKE %s")
        params.append(f"%{escape_like(location)}%")
    if status:
        conditions.append("p.status = %s")
        params.append(status)
    if q:
        conditions.append("p.title ILIKE %s")
        params.append(f"%{escape_like(q)}%")
    where = "WHERE " + " AND ".join(conditions)

    total = conn.execute(f"SELECT count(*) AS total FROM posts p {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"""
        SELECT p.id, p.title, p.image_url, p.location, p.status, p.created_at,
               c.id AS category_id, c.name AS category_name
        FROM posts p
        JOIN categories c ON c.id = p.category_id
        {where}
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT %s OFFSET %s
        """,
        [*params, limit, offset],
    ).fetchall()
    return [_nest(r, with_owner=False) for r in rows], total


def create(conn: Connection, *, owner_id: int, title: str, category_id: int, description: str,
           item_condition: str, location: str, image_url: str | None) -> int:
    row = conn.execute(
        """
        INSERT INTO posts (owner_id, category_id, title, description, item_condition, location, image_url)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (owner_id, category_id, title, description, item_condition, location, image_url),
    ).fetchone()
    return row["id"]


def update(conn: Connection, post_id: int, changes: dict) -> None:
    if not changes:
        return
    unknown = set(changes) - UPDATABLE_COLUMNS
    if unknown:
        raise ValueError(f"Không được sửa cột: {unknown}")
    assignments = ", ".join(f"{column} = %s" for column in changes)
    conn.execute(
        f"UPDATE posts SET {assignments} WHERE id = %s AND deleted_at IS NULL AND hidden_at IS NULL",
        [*changes.values(), post_id],
    )


def set_status(conn: Connection, post_id: int, status: str) -> None:
    conn.execute("UPDATE posts SET status = %s WHERE id = %s", (status, post_id))


def hide(conn: Connection, post_id: int) -> None:
    conn.execute("UPDATE posts SET deleted_at = now() WHERE id = %s", (post_id,))


def delete(conn: Connection, post_id: int) -> None:
    conn.execute("DELETE FROM posts WHERE id = %s", (post_id,))
