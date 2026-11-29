"""API yêu cầu nhận đồ (doc 8.13) và xét duyệt (doc 8.14). Mọi API đều cần đăng nhập."""
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query, status
from psycopg import Connection

from app.auth.dependencies import get_current_user
from app.core.db import get_conn
from app.core.schemas import PG_INT_MAX
from app.handovers.schemas import AcceptResponse
from app.receive_requests import service
from app.receive_requests.schemas import (
    CreateRequestBody,
    MyRequestListResponse,
    ReceiveRequestListResponse,
    ReceiveRequestResponse,
    RejectBody,
    RequestListQuery,
)

router = APIRouter(prefix="/api", tags=["requests"])

Conn = Annotated[Connection, Depends(get_conn)]
CurrentUser = Annotated[dict, Depends(get_current_user)]
PostId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]
RequestId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]


@router.post("/posts/{post_id}/requests", response_model=ReceiveRequestResponse,
             status_code=status.HTTP_201_CREATED)
def create_request(post_id: PostId, data: CreateRequestBody, user: CurrentUser, conn: Conn):
    """Gửi yêu cầu nhận đồ (US8.1–8.2). Bài phải còn đồ và không phải của mình."""
    return {"request": service.create_request(conn, user, post_id, data)}


@router.get("/users/me/requests", response_model=MyRequestListResponse)
def list_my_requests(query: Annotated[RequestListQuery, Query()], user: CurrentUser, conn: Conn):
    """Yêu cầu mình đã gửi và kết quả xét duyệt (US8.3, US8.5)."""
    return service.list_my_requests(conn, user, query)


@router.patch("/requests/{request_id}/cancel", response_model=ReceiveRequestResponse)
def cancel_request(request_id: RequestId, user: CurrentUser, conn: Conn):
    """Người gửi hủy yêu cầu đang chờ (US8.4). Không cần body."""
    return {"request": service.cancel_request(conn, user, request_id)}


@router.get("/posts/{post_id}/requests", response_model=ReceiveRequestListResponse)
def list_post_requests(post_id: PostId, query: Annotated[RequestListQuery, Query()], user: CurrentUser, conn: Conn):
    """Chủ bài xem các yêu cầu gửi tới bài của mình (US9.1)."""
    return service.list_post_requests(conn, user, post_id, query)


@router.patch("/requests/{request_id}/accept", response_model=AcceptResponse)
def accept_request(request_id: RequestId, user: CurrentUser, conn: Conn):
    """Chủ bài chấp nhận yêu cầu (US9.2): bài chuyển sang reserved và mở lượt bàn giao. Không cần body."""
    return service.accept_request(conn, user, request_id)


@router.patch("/requests/{request_id}/reject", response_model=ReceiveRequestResponse)
def reject_request(request_id: RequestId, user: CurrentUser, conn: Conn,
                   data: Annotated[RejectBody | None, Body()] = None):
    """Chủ bài từ chối yêu cầu (US9.3). Body tùy chọn: { "reason": "..." }."""
    return {"request": service.reject_request(conn, user, request_id, data)}
