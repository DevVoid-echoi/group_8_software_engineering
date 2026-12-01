from typing import Annotated, Literal

from pydantic import AwareDatetime, StringConstraints, field_validator

from app.core.schemas import CamelModel, ListQuery, Pagination, ReceiveMethod, UserBrief, UtcDatetime, reject_null
from app.posts.schemas import PostOut
from app.receive_requests.schemas import ReceiveRequestOut


# ---------- Request ----------

class HandoverUpdateRequest(CamelModel):
    """PATCH /api/handovers/:id (doc 8.15): chỉ gửi trường muốn đổi.
    Đã ghi thời gian/địa điểm thì không đặt lại về null được."""

    receive_method: ReceiveMethod | None = None
    meeting_time: AwareDatetime | None = None
    meeting_location: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)] | None = None

    _no_null = field_validator("receive_method", "meeting_time", "meeting_location", mode="before")(reject_null)


class HistoryQuery(ListQuery):
    role: Literal["giver", "receiver"] | None = None


# ---------- Response ----------

class HandoverOut(CamelModel):
    """Object Handover theo doc 8.12."""

    id: int
    post_id: int
    request_id: int
    giver_id: int
    receiver_id: int
    receive_method: str
    meeting_time: UtcDatetime | None
    meeting_location: str | None
    status: str
    created_at: UtcDatetime
    updated_at: UtcDatetime
    completed_at: UtcDatetime | None


class ContactOut(CamelModel):
    id: int
    full_name: str
    email: str
    phone: str | None
    address: str | None


class HistoryPostOut(CamelModel):
    id: int
    title: str
    image_url: str | None


class HistoryItemOut(CamelModel):
    id: int
    post: HistoryPostOut
    role: str
    partner: UserBrief
    completed_at: UtcDatetime


class HandoverResponse(CamelModel):
    handover: HandoverOut


class ContactResponse(CamelModel):
    contact: ContactOut


class AcceptResponse(CamelModel):
    """PATCH /api/requests/:id/accept."""

    request: ReceiveRequestOut
    post: PostOut
    handover: HandoverOut


class CompleteResponse(CamelModel):
    handover: HandoverOut
    post: PostOut


class CancelResponse(CamelModel):
    handover: HandoverOut
    request: ReceiveRequestOut
    post: PostOut


class HistoryListResponse(CamelModel):
    data: list[HistoryItemOut]
    pagination: Pagination
