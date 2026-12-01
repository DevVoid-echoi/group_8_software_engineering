"""Nghiệp vụ yêu cầu nhận đồ (doc 8.13) và xét duyệt (doc 8.14).

Thứ tự kiểm tra ở mọi API: 404 (không có) -> 403 (không có quyền) -> 409 (trạng thái không cho phép).
Thao tác đổi trạng thái chạy trong transaction và khóa bài trước, để hai người bấm cùng lúc
không thể làm sai luật (vd. hai yêu cầu cùng được chấp nhận). DB còn có ràng buộc chặn lần nữa.
"""
from psycopg import Connection, errors as pg_errors

from app.core.errors import ApiError
from app.core.schemas import paged
from app.handovers import repository as handovers_repo
from app.posts import repository as posts_repo
from app.posts.service import POST_NOT_FOUND
from app.receive_requests import repository
from app.receive_requests.schemas import CreateRequestBody, RejectBody, RequestListQuery

REQUEST_NOT_FOUND = "Không tìm thấy yêu cầu nhận đồ"
OWN_POST = "Bạn không thể xin nhận món đồ của chính mình"
POST_UNAVAILABLE = "Món đồ không còn ở trạng thái có thể nhận"
ALREADY_REQUESTED = "Bạn đã gửi yêu cầu nhận món đồ này"
ALREADY_ACCEPTED = "Yêu cầu nhận món đồ này của bạn đã được chấp nhận"
REJECTED_BEFORE = "Yêu cầu nhận món đồ này của bạn đã bị từ chối nên không gửi lại được"
NOT_REQUESTER = "Bạn chỉ có thể hủy yêu cầu do mình gửi"
CANCEL_NOT_PENDING = "Chỉ hủy được yêu cầu đang chờ duyệt"
NOT_POST_OWNER = "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này"
REVIEW_NOT_PENDING = "Yêu cầu này không còn ở trạng thái chờ duyệt"


# ---------- Người xin nhận ----------

def create_request(conn: Connection, user: dict, post_id: int, data: CreateRequestBody) -> dict:
    try:
        with conn.transaction():
            # FOR SHARE: nếu chủ bài đang chấp nhận/xóa bài thì chờ xong rồi mới kiểm tra.
            post = posts_repo.lock(conn, post_id, share=True)
            if post is None:
                raise ApiError(404, POST_NOT_FOUND)
            if post["owner_id"] == user["id"]:
                raise ApiError(403, OWN_POST)
            active = repository.find_active_status(conn, post_id, user["id"])
            if active == "rejected":
                raise ApiError(409, REJECTED_BEFORE)
            if active == "accepted":
                raise ApiError(409, ALREADY_ACCEPTED)
            if active == "pending":
                raise ApiError(409, ALREADY_REQUESTED)
            if post["status"] != "available":
                raise ApiError(409, POST_UNAVAILABLE)
            request_id = repository.create(
                conn, post_id=post_id, requester_id=user["id"],
                message=data.message, receive_method=data.receive_method,
            )
    except pg_errors.UniqueViolation:  # bấm gửi 2 lần thật nhanh: DB chặn bản thứ hai
        raise ApiError(409, ALREADY_REQUESTED)
    return repository.get(conn, request_id)


def list_my_requests(conn: Connection, user: dict, query: RequestListQuery) -> dict:
    items, total = repository.list_for_requester(
        conn, user["id"], status=query.status, limit=query.limit, offset=query.offset
    )
    return paged(items, total, query)


def cancel_request(conn: Connection, user: dict, request_id: int) -> dict:
    current = repository.get_brief(conn, request_id)
    if current is None:
        raise ApiError(404, REQUEST_NOT_FOUND)
    if current["requester_id"] != user["id"]:
        raise ApiError(403, NOT_REQUESTER)
    if not repository.cancel_if_pending(conn, request_id):
        raise ApiError(409, CANCEL_NOT_PENDING)
    return repository.get(conn, request_id)


# ---------- Chủ bài xét duyệt ----------

def list_post_requests(conn: Connection, user: dict, post_id: int, query: RequestListQuery) -> dict:
    post = posts_repo.get_brief(conn, post_id)
    if post is None:
        raise ApiError(404, POST_NOT_FOUND)
    if post["owner_id"] != user["id"]:
        raise ApiError(403, NOT_POST_OWNER)
    items, total = repository.list_for_post(
        conn, post_id, status=query.status, limit=query.limit, offset=query.offset
    )
    return paged(items, total, query)


def _check_reviewer(conn: Connection, user: dict, request_id: int, *, lock: bool) -> tuple[dict, dict]:
    """Trả (yêu cầu, bài) sau khi kiểm tra 404/403. lock=True: khóa bài rồi khóa yêu cầu."""
    current = repository.get_brief(conn, request_id)
    if current is None:
        raise ApiError(404, REQUEST_NOT_FOUND)
    # include_deleted: bài đã ẩn thì không còn yêu cầu chờ, sẽ ra 409 ở bước sau thay vì 404.
    post = (posts_repo.lock(conn, current["post_id"], include_deleted=True) if lock
            else posts_repo.get_brief(conn, current["post_id"], include_deleted=True))
    if post["owner_id"] != user["id"]:
        raise ApiError(403, NOT_POST_OWNER)
    if lock:
        current = repository.get_brief(conn, request_id, lock=True)  # đọc lại sau khi đã khóa
    return current, post


def accept_request(conn: Connection, user: dict, request_id: int) -> dict:
    """Doc 8.14: yêu cầu -> accepted, bài -> reserved, tạo bàn giao pending; yêu cầu khác vẫn chờ."""
    try:
        with conn.transaction():
            request, post = _check_reviewer(conn, user, request_id, lock=True)
            if request["status"] != "pending":
                raise ApiError(409, REVIEW_NOT_PENDING)
            if post["status"] != "available" or post["deleted_at"] is not None:
                raise ApiError(409, POST_UNAVAILABLE)
            repository.set_accepted(conn, request_id)
            posts_repo.set_status(conn, post["id"], "reserved")
            handover_id = handovers_repo.create(
                conn, request_id=request_id, post_id=post["id"], receive_method=request["receive_method"]
            )
    except pg_errors.UniqueViolation:  # đề phòng: DB không cho 2 yêu cầu accepted cùng một bài
        raise ApiError(409, POST_UNAVAILABLE)
    return {
        "request": repository.get(conn, request_id),
        "post": posts_repo.get_detail(conn, post["id"]),
        "handover": handovers_repo.get(conn, handover_id),
    }


def reject_request(conn: Connection, user: dict, request_id: int, data: RejectBody | None) -> dict:
    _check_reviewer(conn, user, request_id, lock=False)
    reason = data.reason if data else None
    # Đổi có điều kiện ngay trong câu UPDATE: nếu yêu cầu vừa được chấp nhận/hủy thì không đổi gì.
    if not repository.reject_if_pending(conn, request_id, reason):
        raise ApiError(409, REVIEW_NOT_PENDING)
    return repository.get(conn, request_id)
