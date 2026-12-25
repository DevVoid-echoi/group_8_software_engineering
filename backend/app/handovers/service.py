"""Nghiệp vụ bàn giao (doc 8.15)."""
from datetime import datetime, timedelta, timezone

from psycopg import Connection

from app.core.errors import ApiError, field_error
from app.core.schemas import paged
from app.handovers import repository
from app.handovers.schemas import HandoverUpdateRequest, HistoryQuery
from app.notifications.service import notify
from app.posts import repository as posts_repo
from app.posts.service import POST_NOT_FOUND
from app.receive_requests import repository as requests_repo
from app.users import repository as users_repo

HANDOVER_NOT_FOUND = "Không tìm thấy lượt bàn giao"
NO_HANDOVER = "Bài đăng này chưa có lượt bàn giao"
NOT_PARTY = "Chỉ chủ bài và người nhận được chọn mới xem được lượt bàn giao này"
NOT_PARTY_CANCEL = "Chỉ chủ bài và người nhận được chọn mới hủy được lượt bàn giao này"
NOT_GIVER_UPDATE = "Chỉ chủ bài được cập nhật thông tin bàn giao"
NOT_GIVER_COMPLETE = "Chỉ chủ bài được xác nhận đã bàn giao"
NOT_PENDING = "Lượt bàn giao không còn ở trạng thái chờ bàn giao"
PAST_TIME = "Thời gian không được ở trong quá khứ"
GIVEN_REASON = "Món đồ đã được trao"

# Giờ Việt Nam (UTC+7, không đổi giờ theo mùa) để ghi giờ hẹn vào câu thông báo (doc 8.21, mẫu "08:00 25/11/2026").
# Không dùng giờ của máy chạy server: máy chủ cloud, Docker, CI thường đặt UTC, sẽ ghi lệch 7 tiếng (BUG-02).
# Không dùng ZoneInfo("Asia/Ho_Chi_Minh") vì Windows cần cài thêm gói tzdata.
VN_TZ = timezone(timedelta(hours=7))


def _is_party(handover: dict, user: dict) -> bool:
    return user["id"] in (handover["giver_id"], handover["receiver_id"])


def _get(conn: Connection, handover_id: int) -> dict:
    handover = repository.get(conn, handover_id)
    if handover is None:
        raise ApiError(404, HANDOVER_NOT_FOUND)
    return handover


def _format_handover_detail(method: str, m_time: datetime | None, m_loc: str | None) -> str:
    parts = ["nhận trực tiếp" if method == "direct" else "giao hàng"]
    if m_time is not None:
        parts.append(m_time.astimezone(VN_TZ).strftime("%H:%M %d/%m/%Y"))
    if m_loc:
        parts.append(f"tại {m_loc}")
    return " - ".join(parts)


def get_post_handover(conn: Connection, user: dict, post_id: int) -> dict:
    # Bài đã trao rồi bị admin ẩn vẫn xem được bàn giao: lịch sử được giữ (doc 8.24).
    post = posts_repo.get_brief(conn, post_id, include_deleted=True)
    if post is None or post["deleted_at"] is not None:
        raise ApiError(404, POST_NOT_FOUND)
    handover = repository.get_current_for_post(conn, post_id)
    if handover is None:
        raise ApiError(404, NO_HANDOVER)
    if not _is_party(handover, user):
        raise ApiError(403, NOT_PARTY)
    return handover


def get_contact(conn: Connection, user: dict, handover_id: int) -> dict:
    """Liên hệ của bên kia, chỉ khi bàn giao còn pending."""
    handover = _get(conn, handover_id)
    if not _is_party(handover, user):
        raise ApiError(403, NOT_PARTY)
    if handover["status"] != "pending":
        raise ApiError(409, NOT_PENDING)
    partner_id = handover["receiver_id"] if user["id"] == handover["giver_id"] else handover["giver_id"]
    partner = users_repo.get_by_id(conn, partner_id)
    return {k: partner[k] for k in ("id", "full_name", "email", "phone", "address")}


def update_handover(conn: Connection, user: dict, handover_id: int, data: HandoverUpdateRequest) -> dict:
    with conn.transaction():
        # Khóa theo thứ tự bài -> bàn giao như hủy/hoàn thành để không bị deadlock.
        current = _get(conn, handover_id)
        posts_repo.lock(conn, current["post_id"], include_deleted=True)
        handover = repository.lock(conn, handover_id)
        if user["id"] != handover["giver_id"]:
            raise ApiError(403, NOT_GIVER_UPDATE)
        if handover["status"] != "pending":
            raise ApiError(409, NOT_PENDING)
        changes = data.model_dump(exclude_unset=True)
        new_time = changes.get("meeting_time")
        if new_time is not None and new_time != handover["meeting_time"] and new_time < datetime.now(timezone.utc):
            raise field_error("meetingTime", PAST_TIME)
        repository.update(conn, handover_id, changes)

        changed = any(changes.get(k) != handover.get(k) for k in changes)
        if changed:
            post = posts_repo.get_brief(conn, handover["post_id"], include_deleted=True)
            final_method = changes.get("receive_method", handover["receive_method"])
            final_time = changes.get("meeting_time", handover["meeting_time"])
            final_loc = changes.get("meeting_location", handover["meeting_location"])
            detail = _format_handover_detail(final_method, final_time, final_loc)
            if post is not None:
                notify(
                    conn,
                    user_id=handover["receiver_id"],
                    notif_type="handover_updated",
                    message=f'Thông tin bàn giao "{post["title"]}" đã thay đổi: {detail}',
                    actor_id=user["id"],
                    post_id=post["id"],
                    handover_id=handover_id,
                )
    return repository.get(conn, handover_id)


def _lock_for_finish(conn: Connection, handover_id: int) -> tuple[dict, dict, dict]:
    current = _get(conn, handover_id)
    post = posts_repo.lock(conn, current["post_id"], include_deleted=True)
    handover = repository.lock(conn, handover_id)
    request = requests_repo.get_brief(conn, handover["request_id"])
    return handover, post, request


def _can_finish(handover: dict, post: dict, request: dict) -> bool:
    return handover["status"] == "pending" and post["status"] == "reserved" and request["status"] == "accepted"


def complete_handover(conn: Connection, user: dict, handover_id: int) -> dict:
    """Doc 8.15: bàn giao -> completed, bài -> given, các yêu cầu còn chờ -> rejected."""
    with conn.transaction():
        handover, post, request = _lock_for_finish(conn, handover_id)
        if user["id"] != handover["giver_id"]:
            raise ApiError(403, NOT_GIVER_COMPLETE)
        if not _can_finish(handover, post, request):
            raise ApiError(409, NOT_PENDING)

        pending_reqs = conn.execute(
            "SELECT id, requester_id FROM receive_requests WHERE post_id = %s AND status = 'pending'",
            (post["id"],),
        ).fetchall()

        repository.set_status(conn, handover_id, "completed")
        posts_repo.set_status(conn, post["id"], "given")
        requests_repo.reject_all_pending(conn, post["id"], GIVEN_REASON)

        notify(
            conn,
            user_id=handover["receiver_id"],
            notif_type="handover_completed",
            message=f'Bàn giao "{post["title"]}" đã hoàn thành. Hãy đánh giá người cho!',
            actor_id=user["id"],
            post_id=post["id"],
            handover_id=handover_id,
        )
        for req in pending_reqs:
            notify(
                conn,
                user_id=req["requester_id"],
                notif_type="request_rejected",
                message=f'Yêu cầu nhận "{post["title"]}" đã bị từ chối. Lý do: {GIVEN_REASON}',
                actor_id=user["id"],
                post_id=post["id"],
                request_id=req["id"],
            )
    return {
        "handover": repository.get(conn, handover_id),
        "post": posts_repo.get_detail(conn, post["id"], include_deleted=True),
    }


def cancel_handover(conn: Connection, user: dict, handover_id: int) -> dict:
    """Doc 8.15 (US9.4): bàn giao -> cancelled, yêu cầu được chọn -> cancelled, bài -> available."""
    with conn.transaction():
        handover, post, request = _lock_for_finish(conn, handover_id)
        if not _is_party(handover, user):
            raise ApiError(403, NOT_PARTY_CANCEL)
        if not _can_finish(handover, post, request):
            raise ApiError(409, NOT_PENDING)
        cancelled_by = "owner" if user["id"] == handover["giver_id"] else "requester"
        repository.set_status(conn, handover_id, "cancelled")
        requests_repo.cancel_accepted(conn, request["id"], cancelled_by)
        posts_repo.set_status(conn, post["id"], "available")

        other_user_id = handover["receiver_id"] if user["id"] == handover["giver_id"] else handover["giver_id"]
        notify(
            conn,
            user_id=other_user_id,
            notif_type="handover_cancelled",
            message=f'{user["full_name"]} đã hủy bàn giao "{post["title"]}"',
            actor_id=user["id"],
            post_id=post["id"],
            handover_id=handover_id,
        )
    return {
        "handover": repository.get(conn, handover_id),
        "request": requests_repo.get(conn, request["id"]),
        "post": posts_repo.get_detail(conn, post["id"], include_deleted=True),
    }


def list_history(conn: Connection, user: dict, query: HistoryQuery) -> dict:
    items, total = repository.list_history(
        conn, user["id"], role=query.role, limit=query.limit, offset=query.offset
    )
    return paged(items, total, query)