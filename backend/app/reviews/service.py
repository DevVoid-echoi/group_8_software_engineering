"""Nghiệp vụ đánh giá người cho, người nhận (doc 8.22).

Thứ tự kiểm tra như các API khác: 404 (không có) -> 403 (không có quyền) -> 409 (trạng thái không cho phép).
Gửi đánh giá và tạo thông báo review_received nằm trong cùng một transaction:
lỗi ở bước nào thì không có đánh giá, cũng không có thông báo.
"""
from psycopg import Connection, errors as pg_errors

from app.core.errors import ApiError
from app.core.schemas import ListQuery, paged
from app.notifications.service import notify
from app.reviews import repository
from app.reviews.schemas import CreateReviewBody, ReviewListQuery

HANDOVER_NOT_FOUND = "Không tìm thấy lượt bàn giao"
USER_NOT_FOUND = "Không tìm thấy người dùng"
NOT_PARTY = "Chỉ người cho và người nhận của lượt trao nhận này mới được đánh giá"
NOT_ENDED = "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy"
ALREADY_REVIEWED = "Bạn đã đánh giá lượt trao nhận này"

ENDED_STATUSES = ("completed", "cancelled")


# ---------- Gửi đánh giá (US12.1, US12.2) ----------

def create_review(conn: Connection, user: dict, handover_id: int, data: CreateReviewBody) -> dict:
    try:
        with conn.transaction():
            # Khóa lượt bàn giao: bấm "Gửi" hai lần thật nhanh thì lần sau phải chờ lần trước xong.
            handover = repository.get_handover(conn, handover_id, lock=True)
            if handover is None:
                raise ApiError(404, HANDOVER_NOT_FOUND)
            if user["id"] not in (handover["giver_id"], handover["receiver_id"]):
                raise ApiError(403, NOT_PARTY)
            if handover["status"] not in ENDED_STATUSES:
                raise ApiError(409, NOT_ENDED)
            if repository.has_reviewed(conn, handover_id, user["id"]):
                raise ApiError(409, ALREADY_REVIEWED)

            # Người được đánh giá do backend tự suy ra: người cho đánh giá người nhận và ngược lại.
            is_giver = user["id"] == handover["giver_id"]
            reviewee_id = handover["receiver_id"] if is_giver else handover["giver_id"]

            review_id = repository.create(
                conn,
                handover_id=handover_id,
                reviewer_id=user["id"],
                reviewee_id=reviewee_id,
                rating=data.rating,
                comment=data.comment,
            )
            notify(
                conn,
                user_id=reviewee_id,
                notif_type="review_received",
                message=f'{user["full_name"]} đã đánh giá bạn {data.rating} sao',
                actor_id=user["id"],
                post_id=handover["post_id"],
                handover_id=handover_id,
                review_id=review_id,
            )
    except pg_errors.UniqueViolation:  # đề phòng: DB không cho một người đánh giá một lượt hai lần
        raise ApiError(409, ALREADY_REVIEWED)
    return repository.get(conn, review_id)


# ---------- Của chính mình (US12.4, US12.5) ----------

def list_pending(conn: Connection, user: dict, query: ListQuery) -> dict:
    items, total = repository.list_pending(conn, user["id"], limit=query.limit, offset=query.offset)
    return paged(items, total, query)


def list_my_reviews(conn: Connection, user: dict, query: ListQuery) -> dict:
    items, total = repository.list_by_reviewer(conn, user["id"], limit=query.limit, offset=query.offset)
    return paged(items, total, query)


# ---------- Hồ sơ công khai (US12.3) ----------

def _get_user_or_404(conn: Connection, user_id: int) -> dict:
    user = repository.get_public_user(conn, user_id)
    if user is None:
        raise ApiError(404, USER_NOT_FOUND)
    return user


def get_public_profile(conn: Connection, user_id: int) -> dict:
    """Không trả email, số điện thoại, địa chỉ; liên hệ vẫn chỉ lấy qua lượt bàn giao."""
    user = _get_user_or_404(conn, user_id)
    counts = repository.trade_counts(conn, user_id)
    return {
        **user,
        "rating": repository.rating_summary(conn, user_id),
        "given_count": counts["given_count"],
        "received_count": counts["received_count"],
    }


def list_user_reviews(conn: Connection, user_id: int, query: ReviewListQuery) -> dict:
    _get_user_or_404(conn, user_id)
    items, total = repository.list_for_reviewee(
        conn, user_id, role=query.role, rating=query.rating, limit=query.limit, offset=query.offset
    )
    return paged(items, total, query)
