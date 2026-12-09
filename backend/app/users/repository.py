"""Truy cập bảng users. Không hàm nào trả password_hash ra ngoài, trừ get_login_row dùng để kiểm tra mật khẩu."""
from psycopg import Connection

PUBLIC_COLUMNS = "id, full_name, email, phone, address, role, status, created_at"


def get_by_id(conn: Connection, user_id: int) -> dict | None:
    return conn.execute(f"SELECT {PUBLIC_COLUMNS} FROM users WHERE id = %s", (user_id,)).fetchone()


def get_login_row(conn: Connection, email: str) -> dict | None:
    """Lấy user kèm password_hash để kiểm tra đăng nhập. Email so sánh không phân biệt hoa thường."""
    return conn.execute(
        f"SELECT {PUBLIC_COLUMNS}, password_hash FROM users WHERE lower(email) = lower(%s)",
        (email,),
    ).fetchone()


def email_exists(conn: Connection, email: str, *, except_user_id: int | None = None) -> bool:
    """Email đã có người dùng chưa. except_user_id: bỏ qua chính người đó (khi sửa hồ sơ)."""
    row = conn.execute(
        "SELECT 1 FROM users WHERE lower(email) = lower(%s) AND id IS DISTINCT FROM %s",
        (email, except_user_id),
    ).fetchone()
    return row is not None


# Chỉ những cột này được sửa qua PATCH /api/users/me (doc 8.10: không sửa id, role, mật khẩu).
UPDATABLE_COLUMNS = {"full_name", "email", "phone", "address"}


def update(conn: Connection, user_id: int, changes: dict) -> dict:
    unknown = set(changes) - UPDATABLE_COLUMNS
    if unknown:
        raise ValueError(f"Không được sửa cột: {unknown}")
    if not changes:
        return get_by_id(conn, user_id)
    assignments = ", ".join(f"{column} = %s" for column in changes)  # tên cột đã kiểm tra ở trên
    return conn.execute(
        f"UPDATE users SET {assignments} WHERE id = %s RETURNING {PUBLIC_COLUMNS}",
        [*changes.values(), user_id],
    ).fetchone()


def create(conn: Connection, *, full_name: str, email: str, password_hash: str,
           phone: str | None, address: str | None) -> dict:
    # role không truyền vào: DB mặc định 'user' (spec 8.2: đăng ký luôn tạo user).
    return conn.execute(
        f"""
        INSERT INTO users (full_name, email, password_hash, phone, address)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING {PUBLIC_COLUMNS}
        """,
        (full_name, email, password_hash, phone, address),
    ).fetchone()
