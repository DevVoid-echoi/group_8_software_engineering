"""API bàn giao (doc 8.15). Mọi API đều cần đăng nhập."""
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from psycopg import Connection

from app.auth.dependencies import get_current_user
from app.core.db import get_conn
from app.core.schemas import PG_INT_MAX
from app.handovers import service
from app.handovers.schemas import (
    CancelResponse,
    CompleteResponse,
    ContactResponse,
    HandoverResponse,
    HandoverUpdateRequest,
    HistoryListResponse,
    HistoryQuery,
)

router = APIRouter(prefix="/api", tags=["handovers"])

Conn = Annotated[Connection, Depends(get_conn)]
CurrentUser = Annotated[dict, Depends(get_current_user)]
PostId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]
HandoverId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]


@router.get("/posts/{post_id}/handover", response_model=HandoverResponse)
def get_post_handover(post_id: PostId, user: CurrentUser, conn: Conn):
    """Lượt bàn giao đang thực hiện hoặc đã xong của bài (US10.1–10.3). Chỉ chủ bài và người nhận."""
    return {"handover": service.get_post_handover(conn, user, post_id)}


@router.get("/handovers/{handover_id}/contact", response_model=ContactResponse)
def get_contact(handover_id: HandoverId, user: CurrentUser, conn: Conn):
    """Liên hệ của bên kia (US10.1–10.2), chỉ khi bàn giao còn chờ."""
    return {"contact": service.get_contact(conn, user, handover_id)}


@router.patch("/handovers/{handover_id}", response_model=HandoverResponse)
def update_handover(handover_id: HandoverId, data: HandoverUpdateRequest, user: CurrentUser, conn: Conn):
    """Chủ bài ghi/cập nhật cách trao nhận, thời gian, địa điểm (US10.3)."""
    return {"handover": service.update_handover(conn, user, handover_id, data)}


@router.patch("/handovers/{handover_id}/complete", response_model=CompleteResponse)
def complete_handover(handover_id: HandoverId, user: CurrentUser, conn: Conn):
    """Chủ bài xác nhận đã bàn giao (US10.4): bài chuyển sang given. Không cần body."""
    return service.complete_handover(conn, user, handover_id)


@router.patch("/handovers/{handover_id}/cancel", response_model=CancelResponse)
def cancel_handover(handover_id: HandoverId, user: CurrentUser, conn: Conn):
    """Chủ bài hoặc người nhận hủy bàn giao (US9.4): bài mở lại. Không cần body."""
    return service.cancel_handover(conn, user, handover_id)


@router.get("/users/me/handovers", response_model=HistoryListResponse)
def list_history(query: Annotated[HistoryQuery, Query()], user: CurrentUser, conn: Conn):
    """Lịch sử trao nhận đã hoàn thành (US10.5). role=giver|receiver, bỏ trống = cả hai."""
    return service.list_history(conn, user, query)
