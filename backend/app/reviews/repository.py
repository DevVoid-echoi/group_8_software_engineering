"""Truy cập bảng reviews (doc 8.22, 8.27).

Người cho = posts.owner_id, người nhận = receive_requests.requester_id của lượt bàn giao,
giống handovers/repository.py: không lưu trùng ở bảng reviews ngoài reviewer_id, reviewee_id.
Đánh giá bị admin ẩn có hidden_at khác NULL.
"""
from decimal import ROUND_HALF_UP, Decimal

from psycopg import Connection

_REVIEW_SELECT = """
    SELECT v.id, v.handover_id, h.status AS handover_status, v.rating, v.comment, v.created_at,
           v.hidden_at IS NOT NULL AS is_hidden,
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

# Thời điểm kết thúc lượt: lượt hoàn thành dùng completed_at, lượt đã hủy dùng updated_at.
_ENDED_AT = "COALESCE(h.completed_at, h.updated_at)"


def _nest_review(row: dict) -> dict:
    review = {k: v for k, v in row.items() if not k.startswith(("p_", "w_", "e_"))}
    review["post"] = {"id": row["p_id"], "title": row["p_title"], "image_url": row["p_image_url"]}
    review["reviewer"] = {"id": row["w_id"], "full_name": row["w_full_name"]}
    review["reviewee"] = {"id": row["e_id"], "full_name": row["e_full_name"]}
    return review


def _list_reviews(conn: Connection, conditions: list[str], params: list, limit: int, offset: int):
    """Đếm tổng và lấy một trang đánh giá, mới nhất trước."""
    where = "WHERE " + " AND ".join(conditions)
    total = conn.execute(f"SELECT count(*) AS total {_REVIEW_FROM} {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"{_REVIEW_SELECT} {_REVIEW_FROM} {where} ORDER BY v.created_at DESC, v.id DESC LIMIT %s OFFSET %s",
        [*params, limit, offset],
    ).fetchall()
    return [_nest_review(r) for r in rows], total


# ---------- Gửi đánh giá ----------

def get_handover(conn: Connection, handover_id: int, *, lock: bool = False) -> dict | None:
    """Lượt bàn giao kèm người cho và người nhận.
    lock=True: khóa dòng handovers tới hết transaction, để hai lần bấm gửi cùng lúc phải chờ nhau."""
    lock_clause = " FOR UPDATE OF h" if lock else ""
    return conn.execute(
        f"""
        SELECT h.id, h.status, h.post_id, p.title AS post_title,
               p.owner_id AS giver_id, r.requester_id AS receiver_id
        FROM handovers h
        JOIN posts p ON p.id = h.post_id
        JOIN receive_requests r ON r.id = h.request_id
        WHERE h.id = %s{lock_clause}
        """,
        (handover_id,),
    ).fetchone()


def has_reviewed(conn: Connection, handover_id: int, reviewer_id: int) -> bool:
    """Đã đánh giá lượt này chưa, tính cả đánh giá đã bị admin ẩn (doc 8.24: không gửi lại được)."""
    row = conn.execute(
        "SELECT 1 FROM reviews WHERE handover_id = %s AND reviewer_id = %s",
        (handover_id, reviewer_id),
    ).fetchone()
    return row is not None


def create(conn: Connection, *, handover_id: int, reviewer_id: int, reviewee_id: int,
           rating: int, comment: str | None) -> int:
    return conn.execute(
        """
        INSERT INTO reviews (handover_id, reviewer_id, reviewee_id, rating, comment)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
        """,
        (handover_id, reviewer_id, reviewee_id, rating, comment),
    ).fetchone()["id"]


def get(conn: Connection, review_id: int) -> dict | None:
    row = conn.execute(f"{_REVIEW_SELECT} {_REVIEW_FROM} WHERE v.id = %s", (review_id,)).fetchone()
    return _nest_review(row) if row else None


# ---------- Danh sách ----------

def list_by_reviewer(conn: Connection, reviewer_id: int, *, limit: int, offset: int):
    """Đánh giá một người đã gửi, gồm cả đánh giá bị ẩn (US12.4)."""
    return _list_reviews(conn, ["v.reviewer_id = %s"], [reviewer_id], limit, offset)


def list_for_reviewee(conn: Connection, reviewee_id: int, *, role: str | None, rating: int | None,
                      limit: int, offset: int):
    """Đánh giá một người nhận được, chỉ đánh giá chưa bị ẩn (US12.3).
    role: lọc theo vai trò của người được đánh giá trong lượt đó (giver = khi họ là chủ bài)."""
    conditions = ["v.reviewee_id = %s", "v.hidden_at IS NULL"]
    params: list = [reviewee_id]
    if role == "giver":
        conditions.append("v.reviewee_id = p.owner_id")
    elif role == "receiver":
        conditions.append("v.reviewee_id <> p.owner_id")
    if rating is not None:
        conditions.append("v.rating = %s")
        params.append(rating)
    return _list_reviews(conn, conditions, params, limit, offset)


def list_pending(conn: Connection, user_id: int, *, limit: int, offset: int):
    """Lượt đã hoàn thành hoặc đã hủy mà người dùng có tham gia và chưa đánh giá (US12.5).
    Lượt kết thúc gần nhất đứng trước."""
    joins = """
        FROM handovers h
        JOIN posts p ON p.id = h.post_id
        JOIN receive_requests r ON r.id = h.request_id
    """
    where = """
        WHERE h.status IN ('completed', 'cancelled')
          AND (p.owner_id = %(uid)s OR r.requester_id = %(uid)s)
          AND NOT EXISTS (SELECT 1 FROM reviews v WHERE v.handover_id = h.id AND v.reviewer_id = %(uid)s)
    """
    params = {"uid": user_id, "limit": limit, "offset": offset}
    total = conn.execute(f"SELECT count(*) AS total {joins} {where}", params).fetchone()["total"]
    rows = conn.execute(
        f"""
        SELECT h.id AS handover_id, h.status AS handover_status, {_ENDED_AT} AS ended_at,
               p.id AS post_id, p.title AS post_title, p.image_url AS post_image_url,
               CASE WHEN p.owner_id = %(uid)s THEN 'giver' ELSE 'receiver' END AS role,
               partner.id AS partner_id, partner.full_name AS partner_full_name
        {joins}
        JOIN users partner ON partner.id = CASE WHEN p.owner_id = %(uid)s THEN r.requester_id ELSE p.owner_id END
        {where}
        ORDER BY {_ENDED_AT} DESC, h.id DESC
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        params,
    ).fetchall()
    items = [
        {
            "handover_id": row["handover_id"],
            "handover_status": row["handover_status"],
            "ended_at": row["ended_at"],
            "post": {"id": row["post_id"], "title": row["post_title"], "image_url": row["post_image_url"]},
            "role": row["role"],
            "partner": {"id": row["partner_id"], "full_name": row["partner_full_name"]},
        }
        for row in rows
    ]
    return items, total


# ---------- Hồ sơ công khai ----------

def get_public_user(conn: Connection, user_id: int) -> dict | None:
    """Chỉ những cột được công khai; tài khoản bị khóa vẫn xem được (doc 8.22)."""
    return conn.execute("SELECT id, full_name, created_at FROM users WHERE id = %s", (user_id,)).fetchone()


def rating_summary(conn: Connection, user_id: int) -> dict:
    """Điểm trung bình (làm tròn 1 chữ số), số đánh giá và phân bố 1–5 sao, bỏ đánh giá bị ẩn."""
    rows = conn.execute(
        """
        SELECT rating, count(*) AS n FROM reviews
        WHERE reviewee_id = %s AND hidden_at IS NULL
        GROUP BY rating
        """,
        (user_id,),
    ).fetchall()
    distribution = {str(star): 0 for star in range(1, 6)}
    for row in rows:
        distribution[str(row["rating"])] = row["n"]
    count = sum(distribution.values())
    total_stars = sum(int(star) * n for star, n in distribution.items())
    # round() của Python làm tròn kiểu "về số chẵn" (4.25 -> 4.2), nên dùng ROUND_HALF_UP.
    average = None
    if count:
        average = float((Decimal(total_stars) / count).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    return {"average": average, "count": count, "distribution": distribution}


def trade_counts(conn: Connection, user_id: int) -> dict:
    """Số lượt đã cho và đã nhận thành công (handover completed)."""
    return conn.execute(
        """
        SELECT count(*) FILTER (WHERE p.owner_id = %(uid)s) AS given_count,
               count(*) FILTER (WHERE r.requester_id = %(uid)s) AS received_count
        FROM handovers h
        JOIN posts p ON p.id = h.post_id
        JOIN receive_requests r ON r.id = h.request_id
        WHERE h.status = 'completed' AND (p.owner_id = %(uid)s OR r.requester_id = %(uid)s)
        """,
        {"uid": user_id},
    ).fetchone()
