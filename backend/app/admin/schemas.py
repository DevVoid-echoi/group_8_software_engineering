"""Schema dữ liệu cho API quản trị (doc 8.20, 8.24)."""
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, StringConstraints, field_validator

from app.categories.schemas import CategoryOut
from app.core.schemas import (
    PG_INT_MAX,
    CamelModel,
    ListQuery,
    Pagination,
    UserBrief,
    UtcDatetime,
    reject_null,
    vi_error,
)
from app.posts.schemas import PostOut, PostStatus
from app.users.schemas import UserOut

Id = Annotated[int, Field(ge=1, le=PG_INT_MAX)]


def _true_or_false(value):
    """Query chỉ nhận đúng true/false (Pydantic mặc định còn nhận 1, yes, on...)."""
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    raise vi_error("Giá trị phải là true hoặc false")


# ---------- Request ----------

class ReasonBody(CamelModel):
    """Lý do khóa tài khoản, ẩn bài, ẩn đánh giá: bắt buộc, 1–500 ký tự."""

    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]

    _no_null = field_validator("reason", mode="before")(reject_null)


class CategoryBody(CamelModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

    _no_null = field_validator("name", mode="before")(reject_null)


class AdminUserQuery(ListQuery):
    q: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=255)] = None
    role: Literal["user", "admin"] | None = None
    status: Literal["active", "locked"] | None = None


class AdminPostQuery(ListQuery):
    q: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=150)] = None
    category_id: Id | None = None
    status: PostStatus | None = None
    owner_id: Id | None = None
    visibility: Literal["visible", "hidden", "deleted"] | None = None


class AdminReviewQuery(ListQuery):
    reviewee_id: Id | None = None
    reviewer_id: Id | None = None
    rating: Annotated[int, Field(ge=1, le=5)] | None = None
    is_hidden: Annotated[bool, BeforeValidator(_true_or_false)] | None = None


# ---------- Response ----------

class AdminUserOut(UserOut):
    status: str
    locked_at: UtcDatetime | None
    lock_reason: str | None
    post_count: int


class AdminPostOwnerOut(UserBrief):
    email: str
    status: str


class AdminPostSummaryOut(CamelModel):
    """Một bài trong danh sách của admin: không có mô tả và lý do ẩn."""

    id: int
    title: str
    image_url: str | None
    location: str
    status: str
    category: CategoryOut
    owner: AdminPostOwnerOut
    visibility: str
    hidden_at: UtcDatetime | None
    deleted_at: UtcDatetime | None
    request_count: int
    created_at: UtcDatetime


class AdminPostOut(PostOut):
    owner: AdminPostOwnerOut
    visibility: str
    hidden_at: UtcDatetime | None
    hidden_reason: str | None
    deleted_at: UtcDatetime | None
    request_count: int


class ReviewPostOut(CamelModel):
    id: int
    title: str
    image_url: str | None


class AdminReviewOut(CamelModel):
    """Object Review (doc 8.20) thêm hiddenAt, hiddenReason."""

    id: int
    handover_id: int
    handover_status: str
    post: ReviewPostOut
    reviewer: UserBrief
    reviewee: UserBrief
    reviewee_role: str
    rating: int
    comment: str | None
    is_hidden: bool
    hidden_at: UtcDatetime | None
    hidden_reason: str | None
    created_at: UtcDatetime


class AdminUserResponse(CamelModel):
    user: AdminUserOut


class AdminUserListResponse(CamelModel):
    data: list[AdminUserOut]
    pagination: Pagination


class AdminPostResponse(CamelModel):
    post: AdminPostOut


class AdminPostListResponse(CamelModel):
    data: list[AdminPostSummaryOut]
    pagination: Pagination


class CategoryResponse(CamelModel):
    category: CategoryOut


class AdminReviewResponse(CamelModel):
    review: AdminReviewOut


class AdminReviewListResponse(CamelModel):
    data: list[AdminReviewOut]
    pagination: Pagination
