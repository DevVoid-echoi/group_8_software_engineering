"""Schema dữ liệu cho API đánh giá người cho, người nhận (doc 8.20, 8.22)."""
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, StringConstraints

from app.core.schemas import CamelModel, ListQuery, Pagination, UserBrief, UtcDatetime
from app.users.schemas import optional_text

# Vai trò trong một lượt trao nhận (doc 8.19): người cho = chủ bài, người nhận = người được chọn.
HandoverRole = Literal["giver", "receiver"]

# Số sao gửi trong body: strict để "5", 5.0 hay true đều bị từ chối, chỉ nhận số nguyên 1–5.
RatingBody = Annotated[int, Field(strict=True, ge=1, le=5)]
# Số sao trong query (?rating=5) luôn đến dưới dạng chuỗi nên không dùng strict.
RatingQuery = Annotated[int, Field(ge=1, le=5)]

# Nhận xét: tùy chọn, tối đa 1000 ký tự; rỗng hoặc toàn khoảng trắng = null (doc 8.22).
Comment = Annotated[Annotated[str, StringConstraints(max_length=1000)] | None, BeforeValidator(optional_text)]


# ---------- Request ----------

class CreateReviewBody(CamelModel):
    """POST /api/handovers/:id/reviews. Người được đánh giá do backend tự suy ra, FE không gửi."""

    rating: RatingBody
    comment: Comment = None


class ReviewListQuery(ListQuery):
    """GET /api/users/:id/reviews: lọc theo vai trò của người được đánh giá và số sao."""

    role: HandoverRole | None = None
    rating: RatingQuery | None = None


# ---------- Response ----------

class ReviewPostOut(CamelModel):
    id: int
    title: str
    image_url: str | None


class ReviewOut(CamelModel):
    """Object Review (doc 8.20)."""

    id: int
    handover_id: int
    handover_status: str
    post: ReviewPostOut
    reviewer: UserBrief
    reviewee: UserBrief
    reviewee_role: HandoverRole
    rating: int
    comment: str | None
    is_hidden: bool
    created_at: UtcDatetime


class PendingReviewOut(CamelModel):
    """Một lượt trao nhận đang chờ mình đánh giá (GET /api/users/me/reviews/pending)."""

    handover_id: int
    handover_status: str
    ended_at: UtcDatetime
    post: ReviewPostOut
    role: HandoverRole        # vai trò của chính mình trong lượt đó
    partner: UserBrief        # người mình sẽ đánh giá


class RatingSummaryOut(CamelModel):
    """Điểm tổng hợp, chỉ tính đánh giá chưa bị ẩn. average = null khi chưa có đánh giá nào."""

    average: float | None
    count: int
    distribution: dict[str, int]  # {"1": 0, "2": 0, "3": 1, "4": 3, "5": 8}


class PublicUserOut(CamelModel):
    """Hồ sơ công khai (doc 8.20): không có email, số điện thoại, địa chỉ."""

    id: int
    full_name: str
    created_at: UtcDatetime
    rating: RatingSummaryOut
    given_count: int
    received_count: int


class ReviewResponse(CamelModel):
    review: ReviewOut


class ReviewListResponse(CamelModel):
    data: list[ReviewOut]
    pagination: Pagination


class PendingReviewListResponse(CamelModel):
    data: list[PendingReviewOut]
    pagination: Pagination


class PublicUserResponse(CamelModel):
    user: PublicUserOut
