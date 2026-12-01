from typing import Annotated, Literal

from pydantic import BeforeValidator, StringConstraints

from app.core.schemas import CamelModel, ListQuery, Pagination, ReceiveMethod, UserBrief, UtcDatetime
from app.users.schemas import optional_text

RequestStatus = Literal["pending", "accepted", "rejected", "cancelled"]

# Lời nhắn / lý do: tùy chọn, tối đa 1000 ký tự; rỗng = null.
LongText = Annotated[Annotated[str, StringConstraints(max_length=1000)] | None, BeforeValidator(optional_text)]


# ---------- Request ----------

class CreateRequestBody(CamelModel):
    """POST /api/posts/:id/requests (doc 8.13)."""

    message: LongText = None
    receive_method: ReceiveMethod


class RejectBody(CamelModel):
    """PATCH /api/requests/:id/reject: body tùy chọn (doc 8.14)."""

    reason: LongText = None


class RequestListQuery(ListQuery):
    status: RequestStatus | None = None


# ---------- Response ----------

class ReceiveRequestOut(CamelModel):
    """Object ReceiveRequest theo doc 8.12. Không có thông tin liên hệ của người gửi."""

    id: int
    post_id: int
    requester: UserBrief
    message: str | None
    receive_method: str
    status: str
    rejection_reason: str | None
    cancelled_by: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class RequestPostOut(CamelModel):
    id: int
    title: str
    image_url: str | None
    status: str


class MyRequestOut(CamelModel):
    """Một dòng trong GET /api/users/me/requests: kèm bài, không kèm requester (là chính mình)."""

    id: int
    post: RequestPostOut
    message: str | None
    receive_method: str
    status: str
    rejection_reason: str | None
    cancelled_by: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class ReceiveRequestResponse(CamelModel):
    request: ReceiveRequestOut


class ReceiveRequestListResponse(CamelModel):
    data: list[ReceiveRequestOut]
    pagination: Pagination


class MyRequestListResponse(CamelModel):
    data: list[MyRequestOut]
    pagination: Pagination
