"""Nghiệp vụ quản trị (doc 8.24, US14.1–14.7). Quyền admin đã được kiểm tra ở router."""
import unicodedata

from psycopg import Connection

from app.admin import repository
from app.admin.schemas import AdminPostQuery, AdminReviewQuery, AdminUserQuery
from app.core.errors import ApiError
from app.core.schemas import paged
from app.notifications.service import notify
from app.posts import repository as posts_repo
from app.posts.service import POST_NOT_FOUND
from app.receive_requests import repository as requests_repo

USER_NOT_FOUND = "Không tìm thấy người dùng"
CANNOT_LOCK_SELF = "Bạn không thể khóa tài khoản của chính mình"
CANNOT_LOCK_ADMIN = "Không thể khóa tài khoản quản trị viên"
ALREADY_LOCKED = "Tài khoản này đang bị khóa"
NOT_LOCKED = "Tài khoản này đang không bị khóa"
POST_DELETED = "Bài đăng đã bị chủ bài xóa"
POST_ALREADY_HIDDEN = "Bài đăng này đang bị ẩn"
POST_RESERVED = "Bài đăng đang được bàn giao, hãy chờ bàn giao xong hoặc bị hủy rồi mới ẩn"
POST_NOT_HIDDEN = "Bài đăng này đang không bị ẩn"
HIDDEN_REJECTION = "Bài đăng đã bị quản trị viên ẩn"
CATEGORY_NOT_FOUND = "Không tìm thấy danh mục"
CATEGORY_TAKEN = "Danh mục đã tồn tại"
REVIEW_NOT_FOUND = "Không tìm thấy đánh giá"
REVIEW_ALREADY_HIDDEN = "Đánh giá này đang bị ẩn"
REVIEW_NOT_HIDDEN = "Đánh giá này đang không bị ẩn"

MESSAGE_MAX = 500  # cột notifications.message


# ---------- Người dùng ----------

def list_users(conn: Connection, query: AdminUserQuery) -> dict:
    items, total = repository.list_users(
        conn, q=query.q, role=query.role, status=query.status, limit=query.limit, offset=query.offset
    )
    return paged(items, total, query)


def lock_user(conn: Connection, admin: dict, user_id: int, reason: str) -> dict:
    """Chỉ đổi trạng thái tài khoản. Chặn đăng nhập, chặn token cũ và ẩn bài đều dựa vào trạng thái này
    (auth/dependencies.py, auth/service.py, posts/repository.py), nên mở khóa là mọi thứ trở lại."""
    with conn.transaction():
        target = repository.lock_user_row(conn, user_id)
        if target is None:
            raise ApiError(404, USER_NOT_FOUND)
        if target["id"] == admin["id"]:
            raise ApiError(403, CANNOT_LOCK_SELF)
        if target["role"] == "admin":
            raise ApiError(403, CANNOT_LOCK_ADMIN)
        if target["status"] == "locked":
            raise ApiError(409, ALREADY_LOCKED)
        repository.set_user_locked(conn, user_id, reason)
        return repository.get_user(conn, user_id)


def unlock_user(conn: Connection, user_id: int) -> dict:
    with conn.transaction():
        target = repository.lock_user_row(conn, user_id)
        if target is None:
            raise ApiError(404, USER_NOT_FOUND)
        if target["status"] != "locked":
            raise ApiError(409, NOT_LOCKED)
        repository.set_user_active(conn, user_id)
        return repository.get_user(conn, user_id)


# ---------- Bài đăng ----------

def list_posts(conn: Connection, query: AdminPostQuery) -> dict:
    items, total = repository.list_posts(
        conn, q=query.q, category_id=query.category_id, status=query.status, owner_id=query.owner_id,
        visibility=query.visibility, limit=query.limit, offset=query.offset,
    )
    return paged(items, total, query)


def get_post(conn: Connection, post_id: int) -> dict:
    post = repository.get_post(conn, post_id)
    if post is None:
        raise ApiError(404, POST_NOT_FOUND)
    return post


def _notify_anonymously(conn: Connection, admin: dict, *, user_id: int, message: str, **kwargs) -> None:
    """Thông báo do admin gây ra: actor = null để không lộ tài khoản admin (doc 8.21).
    Admin cũng có thể là chủ bài hoặc người xin nhận; khi đó không tự gửi thông báo cho mình."""
    if user_id == admin["id"]:
        return
    if len(message) > MESSAGE_MAX:
        message = message[:MESSAGE_MAX - 1] + "…"
    notify(conn, user_id=user_id, message=message, actor_id=None, **kwargs)


def hide_post(conn: Connection, admin: dict, post_id: int, reason: str) -> dict:
    with conn.transaction():
        # Khóa bài trước, cùng thứ tự với xét duyệt và bàn giao: không ai gửi hay được chấp nhận
        # yêu cầu chen vào giữa lúc kiểm tra và lúc ẩn.
        post = posts_repo.lock(conn, post_id, include_deleted=True)
        if post is None:
            raise ApiError(404, POST_NOT_FOUND)
        if post["deleted_at"] is not None:
            raise ApiError(409, POST_DELETED)
        if post["hidden_at"] is not None:
            raise ApiError(409, POST_ALREADY_HIDDEN)
        if post["status"] == "reserved":
            raise ApiError(409, POST_RESERVED)

        repository.hide_post(conn, post_id, reason, admin["id"])
        for request in requests_repo.reject_all_pending(conn, post_id, HIDDEN_REJECTION):
            _notify_anonymously(
                conn, admin,
                user_id=request["requester_id"],
                notif_type="request_rejected",
                message=f'Yêu cầu nhận "{post["title"]}" đã bị từ chối. Lý do: {HIDDEN_REJECTION}',
                post_id=post_id,
                request_id=request["id"],
            )
        _notify_anonymously(
            conn, admin,
            user_id=post["owner_id"],
            notif_type="post_hidden",
            message=f'Bài "{post["title"]}" đã bị quản trị viên ẩn. Lý do: {reason}',
            post_id=post_id,
        )
        return repository.get_post(conn, post_id)


def unhide_post(conn: Connection, admin: dict, post_id: int) -> dict:
    """Yêu cầu đã bị từ chối lúc ẩn vẫn giữ rejected."""
    with conn.transaction():
        post = posts_repo.lock(conn, post_id, include_deleted=True)
        if post is None:
            raise ApiError(404, POST_NOT_FOUND)
        if post["hidden_at"] is None:
            raise ApiError(409, POST_NOT_HIDDEN)
        repository.unhide_post(conn, post_id)
        _notify_anonymously(
            conn, admin,
            user_id=post["owner_id"],
            notif_type="post_restored",
            message=f'Bài "{post["title"]}" đã được hiển thị lại',
            post_id=post_id,
        )
        return repository.get_post(conn, post_id)


# ---------- Danh mục ----------

def _same_name_key(name: str) -> str:
    """So tên không phân biệt hoa thường. Làm ở Python vì lower() của Postgres phụ thuộc locale của DB
    (có thể không đổi được "Đ"). NFC: chữ có dấu gõ kiểu dựng sẵn hay tổ hợp đều coi là một."""
    return unicodedata.normalize("NFC", name).casefold()


def _check_name_free(categories: list[dict], name: str, *, except_id: int | None = None) -> None:
    key = _same_name_key(name)
    if any(c["id"] != except_id and _same_name_key(c["name"]) == key for c in categories):
        raise ApiError(409, CATEGORY_TAKEN)


def create_category(conn: Connection, name: str) -> dict:
    with conn.transaction():
        _check_name_free(repository.lock_categories(conn), name)
        return repository.create_category(conn, name)


def rename_category(conn: Connection, category_id: int, name: str) -> dict:
    with conn.transaction():
        categories = repository.lock_categories(conn)
        if all(c["id"] != category_id for c in categories):
            raise ApiError(404, CATEGORY_NOT_FOUND)
        _check_name_free(categories, name, except_id=category_id)  # đổi "quần áo" -> "Quần áo" vẫn được
        return repository.rename_category(conn, category_id, name)


# ---------- Đánh giá ----------

def list_reviews(conn: Connection, query: AdminReviewQuery) -> dict:
    items, total = repository.list_reviews(
        conn, reviewee_id=query.reviewee_id, reviewer_id=query.reviewer_id, rating=query.rating,
        is_hidden=query.is_hidden, limit=query.limit, offset=query.offset,
    )
    return paged(items, total, query)


def _get_review(conn: Connection, review_id: int) -> dict:
    review = repository.get_review(conn, review_id)
    if review is None:
        raise ApiError(404, REVIEW_NOT_FOUND)
    return review


def hide_review(conn: Connection, admin: dict, review_id: int, reason: str) -> dict:
    _get_review(conn, review_id)
    if not repository.hide_review_if_visible(conn, review_id, reason, admin["id"]):
        raise ApiError(409, REVIEW_ALREADY_HIDDEN)
    return _get_review(conn, review_id)


def unhide_review(conn: Connection, review_id: int) -> dict:
    _get_review(conn, review_id)
    if not repository.unhide_review_if_hidden(conn, review_id):
        raise ApiError(409, REVIEW_NOT_HIDDEN)
    return _get_review(conn, review_id)
