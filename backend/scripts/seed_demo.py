"""Tạo dữ liệu mẫu để demo và test bằng tay: 4 tài khoản, 5 bài đăng và luồng trao nhận Sprint 2.

Chạy trong thư mục backend/ (DB phải đã có bảng Sprint 2, xem database/README.md):
    .venv/bin/python -m scripts.seed_demo

- Mật khẩu được băm bằng chính hàm của backend, nên mỗi tài khoản có salt ngẫu nhiên riêng.
- Chạy lại nhiều lần không bị trùng:
  - tài khoản nào đã có (theo email) thì bỏ qua, bài của tài khoản đó cũng không tạo lại;
  - luồng trao nhận chỉ tạo cho bài mẫu còn hiển thị và chưa có yêu cầu nào.
- Cần có sẵn danh mục trong bảng categories (database/seed.sql).
"""
from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.rows import dict_row

from app.core.db import _conninfo
from app.core.security import hash_password

DEMO_PASSWORD = "matkhau123"

USERS = [
    # (họ tên, email, sđt, địa chỉ, role)
    ("Quản Trị Viên", "admin@gmail.com", "0901234567", "Đống Đa, Hà Nội", "admin"),
    ("Trần Thị B", "b@gmail.com", "0987654321", "Cầu Giấy, Hà Nội", "user"),
    ("Nguyễn Văn A", "a@gmail.com", "0912345678", "Hai Bà Trưng, Hà Nội", "user"),
    ("Lê Hoàng C", "c@gmail.com", None, "Thanh Xuân, Hà Nội", "user"),
]

POSTS = [
    # (email chủ bài, tên danh mục, tiêu đề, mô tả, tình trạng, khu vực, ảnh). Bài mới luôn "available".
    ("a@gmail.com", "Quần áo", "Áo khoác mùa đông",
     "Size M, còn mới 80%, ấm áp, phù hợp cho các bạn sinh viên.", "used", "Cầu Giấy, Hà Nội",
     "https://images.unsplash.com/photo-1551028719-00167b16eac5?auto=format&fit=crop&w=600&q=80"),
    ("b@gmail.com", "Sách vở", "Giáo trình Giải tích 1 và Đại số tuyến tính",
     "Sách in màu, không viết vẽ bậy, tặng lại cho bạn nào học năm nhất.", "like_new", "Hai Bà Trưng, Hà Nội",
     "https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?auto=format&fit=crop&w=600&q=80"),
    ("a@gmail.com", "Đồ gia dụng", "Nồi cơm điện mini 1.2L",
     "Mình chuyển trọ nên tặng lại nồi cơm điện vẫn nấu tốt, kèm muôi xới cơm.", "used", "Hai Bà Trưng, Hà Nội",
     "https://images.unsplash.com/photo-1584269600464-37b1b58a9fe7?auto=format&fit=crop&w=600&q=80"),
    ("c@gmail.com", "Đồ điện tử", "Chuột máy tính có dây Logitech",
     "Chuột mới nguyên hộp được tặng kèm khi mua laptop nhưng không dùng tới.", "new", "Thanh Xuân, Hà Nội",
     "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=600&q=80"),
    ("b@gmail.com", "Đồ dùng học tập", "Bàn học gấp gọn gỗ thông",
     "Bàn gấp gọn kích thước 60x40cm, chân sắt chắc chắn.", "like_new", "Cầu Giấy, Hà Nội", None),
]

# Luồng trao nhận mẫu, đi đúng các bước như khi bấm trên web, để thấy đủ mọi trạng thái:
# (email chủ bài, tiêu đề bài, email người xin, hình thức, lời nhắn, kết quả)
FLOWS = [
    ("a@gmail.com", "Áo khoác mùa đông", "c@gmail.com", "direct",
     "Em đang cần áo khoác cho mùa đông, cuối tuần em qua lấy được ạ.", "pending"),
    ("c@gmail.com", "Chuột máy tính có dây Logitech", "b@gmail.com", "shipping",
     "Mình xin chuột cho em trai học online.", "rejected"),
    ("a@gmail.com", "Nồi cơm điện mini 1.2L", "b@gmail.com", "direct",
     "Mình mới chuyển phòng, đang cần nồi cơm.", "handover_pending"),
    ("b@gmail.com", "Bàn học gấp gọn gỗ thông", "c@gmail.com", "direct",
     "Em xin bàn để học ở phòng trọ ạ.", "handover_completed"),
]


def _create_users_and_posts(conn) -> tuple[int, int]:
    categories = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM categories")}
    missing = {p[1] for p in POSTS} - categories.keys()
    if missing:
        raise SystemExit(f"Thiếu danh mục {sorted(missing)}. Chạy database/seed.sql trước.")

    new_user_ids: dict[str, int] = {}
    for full_name, email, phone, address, role in USERS:
        row = conn.execute(
            """
            INSERT INTO users (full_name, email, password_hash, phone, address, role)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (email) DO NOTHING
            RETURNING id
            """,
            (full_name, email, hash_password(DEMO_PASSWORD), phone, address, role),
        ).fetchone()
        if row:
            new_user_ids[email] = row["id"]

    post_count = 0
    for email, category, title, description, condition, location, image_url in POSTS:
        if email not in new_user_ids:
            continue
        conn.execute(
            """
            INSERT INTO posts (owner_id, category_id, title, description, item_condition, location, image_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (new_user_ids[email], categories[category], title, description, condition, location, image_url),
        )
        post_count += 1
    return len(new_user_ids), post_count


def _create_flows(conn) -> int:
    user_ids = {r["email"]: r["id"] for r in conn.execute("SELECT id, email FROM users")}
    created = 0
    for owner_email, title, requester_email, method, message, outcome in FLOWS:
        post = conn.execute(
            """
            SELECT p.id, p.status FROM posts p
            WHERE p.owner_id = %s AND p.title = %s AND p.deleted_at IS NULL
              AND NOT EXISTS (SELECT 1 FROM receive_requests r WHERE r.post_id = p.id)
            ORDER BY p.id LIMIT 1
            """,
            (user_ids.get(owner_email), title),
        ).fetchone()
        requester_id = user_ids.get(requester_email)
        if post is None or requester_id is None or post["status"] != "available":
            continue  # bài không còn, đã có yêu cầu, hoặc trạng thái đã bị đổi tay: không đụng tới

        request_id = conn.execute(
            "INSERT INTO receive_requests (post_id, requester_id, message, receive_method) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (post["id"], requester_id, message, method),
        ).fetchone()["id"]
        if outcome == "rejected":
            conn.execute("UPDATE receive_requests SET status = 'rejected', rejection_reason = %s WHERE id = %s",
                         ("Mình đã hẹn tặng cho bạn khác rồi, xin lỗi bạn nhé.", request_id))
        elif outcome.startswith("handover_"):
            conn.execute("UPDATE receive_requests SET status = 'accepted' WHERE id = %s", (request_id,))
            meeting = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(days=2, hours=1)
            done = outcome == "handover_completed"
            conn.execute(
                """
                INSERT INTO handovers (request_id, post_id, receive_method, meeting_time, meeting_location,
                                       status, completed_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (request_id, post["id"], method, meeting - timedelta(days=4) if done else meeting,
                 "Cổng trường Đại học Bách khoa Hà Nội",
                 "completed" if done else "pending", datetime.now(timezone.utc) if done else None),
            )
            conn.execute("UPDATE posts SET status = %s WHERE id = %s", ("given" if done else "reserved", post["id"]))
        created += 1
    return created


def main() -> None:
    with psycopg.connect(_conninfo(), row_factory=dict_row, prepare_threshold=None) as conn:
        users, posts = _create_users_and_posts(conn)
        flows = _create_flows(conn)
        # psycopg mặc định mở transaction: tới đây mới lưu tất cả, lỗi giữa chừng thì không lưu gì.

    print(f"Đã tạo {users} tài khoản, {posts} bài đăng, {flows} luồng trao nhận. Mật khẩu chung: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
