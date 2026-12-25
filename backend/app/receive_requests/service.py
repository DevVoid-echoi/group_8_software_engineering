"""Nghiệp vụ yêu cầu nhận đồ (doc 8.13) và xét duyệt (doc 8.14)."""
from psycopg import Connection, errors as pg_errors

from app.core.errors import ApiError
from app.core.schemas import paged
from app.handovers import repository as handovers_repo
from app.notifications.service import notify
from app.posts import repository as posts_repo
from app.posts.service import POST_NOT_FOUND
from app.receive_requests import repository
from app.receive_requests.schemas import CreateRequestBody, RejectBody, RequestListQuery
from app.users import repository as users_repo

REQUESTER_LOCKED = "Tài khoản người xin nhận đã bị khóa, không thể chấp nhận yêu cầu"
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
            post = posts_repo.lock(conn, post_id, share=True)
            if post is None:
                raise ApiError(404, POST_NOT_FOUND)
            if post["owner_id"] == user["id"]:
                raise ApiError(403, OWN_POST)
            if users_repo.get_by_id(conn, post["owner_id"])["status"] == "locked":  # doc 8.25
                raise ApiError(404, POST_NOT_FOUND)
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
            notify(
                conn,
                user_id=post["owner_id"],
                notif_type="request_received",
                message=f'{user["full_name"]} muốn nhận "{post["title"]}"',
                actor_id=user["id"],
                post_id=post_id,
                request_id=request_id,
            )
    except pg_errors.UniqueViolation:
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
    with conn.transaction():
        # Khóa bài trước yêu cầu (thứ tự chung), nếu không sẽ deadlock khi admin ẩn bài cùng lúc.
        post = posts_repo.lock(conn, current["post_id"], share=True, include_deleted=True)
        if not repository.cancel_if_pending(conn, request_id):
            raise ApiError(409, CANCEL_NOT_PENDING)
        if post is not None:
            notify(
                conn,
                user_id=post["owner_id"],
                notif_type="request_cancelled",
                message=f'{user["full_name"]} đã hủy yêu cầu nhận "{post["title"]}"',
                actor_id=user["id"],
                post_id=post["id"],
                request_id=request_id,
            )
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
    current = repository.get_brief(conn, request_id)
    if current is None:
        raise ApiError(404, REQUEST_NOT_FOUND)
    post = (posts_repo.lock(conn, current["post_id"], include_deleted=True) if lock
            else posts_repo.get_brief(conn, current["post_id"], include_deleted=True))
    if post["owner_id"] != user["id"]:
        raise ApiError(403, NOT_POST_OWNER)
    if lock:
        current = repository.get_brief(conn, request_id, lock=True)
    return current, post


def accept_request(conn: Connection, user: dict, request_id: int) -> dict:
    """Doc 8.14: yêu cầu -> accepted, bài -> reserved, tạo bàn giao pending; yêu cầu khác vẫn chờ."""
    try:
        with conn.transaction():
            request, post = _check_reviewer(conn, user, request_id, lock=True)
            if request["status"] != "pending":
                raise ApiError(409, REVIEW_NOT_PENDING)
            if post["status"] != "available" or post["deleted_at"] or post["hidden_at"]:
                raise ApiError(409, POST_UNAVAILABLE)
            if users_repo.get_by_id(conn, request["requester_id"])["status"] == "locked":
                raise ApiError(409, REQUESTER_LOCKED)
            repository.set_accepted(conn, request_id)
            posts_repo.set_status(conn, post["id"], "reserved")
            handover_id = handovers_repo.create(
                conn, request_id=request_id, post_id=post["id"], receive_method=request["receive_method"]
            )
            notify(
                conn,
                user_id=request["requester_id"],
                notif_type="request_accepted",
                message=f'Yêu cầu nhận "{post["title"]}" của bạn đã được chấp nhận',
                actor_id=user["id"],
                post_id=post["id"],
                request_id=request_id,
                handover_id=handover_id,
            )
    except pg_errors.UniqueViolation:
        raise ApiError(409, POST_UNAVAILABLE)
    return {
        "request": repository.get(conn, request_id),
        "post": posts_repo.get_detail(conn, post["id"], include_deleted=True),
        "handover": handovers_repo.get(conn, handover_id),
    }


def reject_request(conn: Connection, user: dict, request_id: int, data: RejectBody | None) -> dict:
    current, post = _check_reviewer(conn, user, request_id, lock=False)
    reason = data.reason if data else None
    with conn.transaction():
        posts_repo.lock(conn, post["id"], share=True, include_deleted=True)  # bài trước, yêu cầu sau
        if not repository.reject_if_pending(conn, request_id, reason):
            raise ApiError(409, REVIEW_NOT_PENDING)
        msg = f'Yêu cầu nhận "{post["title"]}" đã bị từ chối'
        if reason:
            msg += f". Lý do: {reason}"
        notify(
            conn,
            user_id=current["requester_id"],
            notif_type="request_rejected",
            message=msg,
            actor_id=user["id"],
            post_id=post["id"],
            request_id=request_id,
        )
    return repository.get(conn, request_id)