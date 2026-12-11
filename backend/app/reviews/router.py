"""API đánh giá người cho, người nhận (doc 8.22). Mọi API đều cần đăng nhập.

Router này được gắn SAU users_router trong main.py, và trong file này các đường dẫn /users/me/...
khai báo TRƯỚC /users/{user_id}, để chữ "me" không bị hiểu là một id (doc 8.22).
"""
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from psycopg import Connection

from app.auth.dependencies import get_current_user
from app.core.db import get_conn
from app.core.schemas import PG_INT_MAX, ListQuery
from app.reviews import service
from app.reviews.schemas import (
    CreateReviewBody,
    PendingReviewListResponse,
    PublicUserResponse,
    ReviewListQuery,
    ReviewListResponse,
    ReviewResponse,
)

router = APIRouter(prefix="/api", tags=["reviews"])

Conn = Annotated[Connection, Depends(get_conn)]
CurrentUser = Annotated[dict, Depends(get_current_user)]
HandoverId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]
UserId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]


@router.post("/handovers/{handover_id}/reviews", response_model=ReviewResponse,
             status_code=status.HTTP_201_CREATED)
def create_review(handover_id: HandoverId, data: CreateReviewBody, user: CurrentUser, conn: Conn):
    """Gửi đánh giá cho lượt trao nhận đã hoàn thành hoặc đã hủy (US12.1, US12.2).
    Người được đánh giá do backend tự suy ra."""
    return {"review": service.create_review(conn, user, handover_id, data)}


@router.get("/users/me/reviews/pending", response_model=PendingReviewListResponse)
def list_pending_reviews(query: Annotated[ListQuery, Query()], user: CurrentUser, conn: Conn):
    """Các lượt trao nhận đang chờ mình đánh giá, lượt kết thúc gần nhất trước (US12.5)."""
    return service.list_pending(conn, user, query)


@router.get("/users/me/reviews", response_model=ReviewListResponse)
def list_my_reviews(query: Annotated[ListQuery, Query()], user: CurrentUser, conn: Conn):
    """Đánh giá mình đã gửi, gồm cả đánh giá bị admin ẩn (US12.4)."""
    return service.list_my_reviews(conn, user, query)


@router.get("/users/{user_id}", response_model=PublicUserResponse)
def get_public_profile(user_id: UserId, user: CurrentUser, conn: Conn):
    """Hồ sơ công khai: điểm đánh giá, số lượt cho và nhận. Không có email, SĐT, địa chỉ (US12.3)."""
    return {"user": service.get_public_profile(conn, user_id)}


@router.get("/users/{user_id}/reviews", response_model=ReviewListResponse)
def list_user_reviews(user_id: UserId, query: Annotated[ReviewListQuery, Query()], user: CurrentUser, conn: Conn):
    """Đánh giá người đó nhận được, chỉ đánh giá chưa bị ẩn; lọc theo role, rating (US12.3)."""
    return service.list_user_reviews(conn, user_id, query)
