"""Truy cập bảng posts. Mọi giá trị đều truyền qua tham số %s, không ghép chuỗi trực tiếp vào SQL.

Bài đã ẩn (deleted_at khác NULL, doc 8.17) coi như không tồn tại: mọi hàm đọc đều bỏ qua,
trừ khi ghi rõ include_deleted=True.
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

# Chỉ những cột này được phép sửa qua PATCH. status đổi qua set_status (luồng xét duyệt, bàn giao).
UPDATABLE_COLUMNS = {"title", "category_id", "description", "item_condition", "location", "image_url"}


def _escape_like(text: str) -> str:
    """Để ký tự % và _ người dùng gõ được tìm đúng nghĩa đen trong ILIKE."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _nest(row: dict, *, with_owner: bool) -> dict:
    """Gom các cột phẳng category_id/category_name... thành object lồng nhau như spec."""
    post = {k: v for k, v in row.items() if not k.startswith(("category_", "owner_"))}
    post["category"] = {"id": row["category_id"], "name": row["category_name"]}
    if with_owner:
        post["owner"] = {"id": row["owner_id"], "full_name": row["owner_full_name"]}
    return post


def get_detail(conn: Connection, post_id: int) -> dict | None:
    row = conn.execute(_DETAIL_SELECT + " WHERE p.id = %s AND p.deleted_at IS NULL", (post_id,)).fetchone()
    return _nest(row, with_owner=True) if row else None


def get_brief(conn: Connection, post_id: int, *, include_deleted: bool = False) -> dict | None:
    """id, owner_id, status, deleted_at của bài, không khóa."""
    hidden = "" if include_deleted else " AND deleted_at IS NULL"
    return conn.execute(
        f"SELECT id, owner_id, status, deleted_at FROM posts WHERE id = %s{hidden}", (post_id,)
    ).fetchone()


def lock(conn: Connection, post_id: int, *, share: bool = False, include_deleted: bool = False) -> dict | None:
    """Như get_brief nhưng khóa dòng tới hết transaction (phải gọi trong `with conn.transaction()`).

    - FOR UPDATE: đổi trạng thái bài (chấp nhận, bàn giao, xóa). Các thao tác như vậy trên
      cùng một bài phải chờ nhau, nên không bao giờ có 2 người cùng được chấp nhận.
    - FOR SHARE (share=True): gửi yêu cầu nhận. Nhiều người gửi cùng lúc không chặn nhau,
      nhưng phải chờ nếu chủ bài đang chấp nhận hoặc xóa bài.
    Thứ tự khóa luôn là bài trước, rồi mới tới yêu cầu/bàn giao, để không bị deadlock.
    """
    hidden = "" if include_deleted else " AND deleted_at IS NULL"
    mode = "FOR SHARE" if share else "FOR UPDATE"
    return conn.execute(
        f"SELECT id, owner_id, status, deleted_at FROM posts WHERE id = %s{hidden} {mode}", (post_id,)
    ).fetchone()


def list_summaries(conn: Connection, *, limit: int, offset: int, owner_id: int | None = None,
                   category_id: int | None = None, location: str | None = None, status: str | None = None,
                   q: str | None = None) -> tuple[list[dict], int]:
    conditions: list[str] = ["p.deleted_at IS NULL"]
    params: list = []
    if owner_id is not None:
        conditions.append("p.owner_id = %s")
        params.append(owner_id)
    if category_id is not None:
        conditions.append("p.category_id = %s")
        params.append(category_id)
    if location:
        conditions.append("p.location ILIKE %s")
        params.append(f"%{_escape_like(location)}%")
    if status:
        conditions.append("p.status = %s")
        params.append(status)
    if q:
        conditions.append("p.title ILIKE %s")
        params.append(f"%{_escape_like(q)}%")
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
    """changes: {tên_cột: giá_trị_mới}. updated_at do trigger trong DB tự cập nhật."""
    if not changes:
        return
    unknown = set(changes) - UPDATABLE_COLUMNS
    if unknown:
        raise ValueError(f"Không được sửa cột: {unknown}")
    assignments = ", ".join(f"{column} = %s" for column in changes)  # tên cột đã kiểm tra ở trên
    conn.execute(
        f"UPDATE posts SET {assignments} WHERE id = %s AND deleted_at IS NULL",
        [*changes.values(), post_id],
    )


def set_status(conn: Connection, post_id: int, status: str) -> None:
    """Chỉ dùng trong luồng xét duyệt/bàn giao, sau khi đã khóa bài bằng lock()."""
    conn.execute("UPDATE posts SET status = %s WHERE id = %s", (status, post_id))


def hide(conn: Connection, post_id: int) -> None:
    """Xóa mềm: bài từng có yêu cầu thì chỉ ẩn để giữ lịch sử yêu cầu và bàn giao."""
    conn.execute("UPDATE posts SET deleted_at = now() WHERE id = %s", (post_id,))


def delete(conn: Connection, post_id: int) -> None:
    """Xóa hẳn: chỉ dùng cho bài chưa từng có yêu cầu nào."""
    conn.execute("DELETE FROM posts WHERE id = %s", (post_id,))
