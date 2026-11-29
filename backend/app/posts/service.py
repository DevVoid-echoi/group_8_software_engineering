"""Nghiệp vụ bài đăng: kiểm tra quyền và dữ liệu trước khi gọi repository."""
from psycopg import Connection, errors as pg_errors

from app.categories import repository as categories_repo
from app.core.errors import ApiError, field_error
from app.core.schemas import paged
from app.posts import repository
from app.posts.schemas import MyPostsQuery, PostCreateRequest, PostListQuery, PostUpdateRequest
from app.receive_requests import repository as requests_repo

POST_NOT_FOUND = "Không tìm thấy bài đăng"
CATEGORY_NOT_FOUND = "Danh mục không tồn tại"
NOT_OWNER = "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình"
STATUS_LOCKED = "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn giao"
CANNOT_DELETE_GIVEN = "Không thể xóa bài đăng đã trao để giữ lịch sử"
CANNOT_DELETE_RESERVED = "Món đồ đang được giữ cho người nhận, hãy hủy bàn giao trước khi xóa"
CANNOT_DELETE_PENDING = "Bài đăng đang có yêu cầu chờ duyệt, hãy xử lý các yêu cầu trước khi xóa"


def list_posts(conn: Connection, query: PostListQuery) -> dict:
    items, total = repository.list_summaries(
        conn,
        category_id=query.category_id,
        location=query.location,
        status=query.status,
        q=query.q,
        limit=query.limit,
        offset=query.offset,
    )
    return paged(items, total, query)


def list_my_posts(conn: Connection, user: dict, query: MyPostsQuery) -> dict:
    items, total = repository.list_summaries(
        conn, owner_id=user["id"], status=query.status, limit=query.limit, offset=query.offset
    )
    return paged(items, total, query)


def get_post(conn: Connection, post_id: int) -> dict:
    post = repository.get_detail(conn, post_id)
    if post is None:
        raise ApiError(404, POST_NOT_FOUND)
    return post


def create_post(conn: Connection, owner: dict, data: PostCreateRequest) -> dict:
    if not categories_repo.exists(conn, data.category_id):
        raise field_error("categoryId", CATEGORY_NOT_FOUND)
    try:
        post_id = repository.create(conn, owner_id=owner["id"], **data.model_dump())
    except pg_errors.ForeignKeyViolation:  # danh mục vừa bị xóa giữa chừng
        raise field_error("categoryId", CATEGORY_NOT_FOUND)
    return get_post(conn, post_id)


def _load_own_post(conn: Connection, user: dict, post_id: int, *, lock: bool = False) -> dict:
    post = repository.lock(conn, post_id) if lock else repository.get_brief(conn, post_id)
    if post is None:
        raise ApiError(404, POST_NOT_FOUND)
    if post["owner_id"] != user["id"]:  # Sprint 2 vẫn chỉ chủ bài (admin để Sprint 3)
        raise ApiError(403, NOT_OWNER)
    return post


def update_post(conn: Connection, user: dict, post_id: int, data: PostUpdateRequest) -> dict:
    _load_own_post(conn, user, post_id)
    if "status" in data.model_fields_set:
        raise ApiError(409, STATUS_LOCKED)

    changes = data.model_dump(exclude_unset=True, exclude={"status"})  # chỉ những trường FE thật sự gửi lên
    if "category_id" in changes and not categories_repo.exists(conn, changes["category_id"]):
        raise field_error("categoryId", CATEGORY_NOT_FOUND)
    try:
        repository.update(conn, post_id, changes)
    except pg_errors.ForeignKeyViolation:
        raise field_error("categoryId", CATEGORY_NOT_FOUND)
    return get_post(conn, post_id)


def delete_post(conn: Connection, user: dict, post_id: int) -> None:
    """Doc 8.17: bài đang có yêu cầu chờ, đang giữ hoặc đã trao thì không xóa được (409).
    Bài chưa từng có yêu cầu thì xóa hẳn; bài từng có yêu cầu (đều đã từ chối/hủy) thì ẩn."""
    with conn.transaction():
        # Khóa bài để không ai gửi yêu cầu hay được chấp nhận chen vào giữa lúc kiểm tra và xóa.
        post = _load_own_post(conn, user, post_id, lock=True)
        if post["status"] == "given":
            raise ApiError(409, CANNOT_DELETE_GIVEN)
        if post["status"] == "reserved":
            raise ApiError(409, CANNOT_DELETE_RESERVED)
        if requests_repo.post_has_requests(conn, post_id, status="pending"):
            raise ApiError(409, CANNOT_DELETE_PENDING)
        if requests_repo.post_has_requests(conn, post_id):
            repository.hide(conn, post_id)
        else:
            repository.delete(conn, post_id)
