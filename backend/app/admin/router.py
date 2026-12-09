"""API quản trị (doc 8.24). Mọi API đều cần tài khoản admin: 401 nếu chưa đăng nhập, 403 nếu không phải admin."""
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from psycopg import Connection

from app.admin import service
from app.admin.schemas import (
    AdminPostListResponse,
    AdminPostQuery,
    AdminPostResponse,
    AdminReviewListResponse,
    AdminReviewQuery,
    AdminReviewResponse,
    AdminUserListResponse,
    AdminUserQuery,
    AdminUserResponse,
    CategoryBody,
    CategoryResponse,
    ReasonBody,
)
from app.auth.dependencies import require_admin
from app.core.db import get_conn
from app.core.schemas import PG_INT_MAX

# dependencies ở đây bảo vệ cả những API không cần dùng tới biến admin: thêm API mới vào router này là tự có quyền.
router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])

Conn = Annotated[Connection, Depends(get_conn)]
Admin = Annotated[dict, Depends(require_admin)]
PathId = Annotated[int, Path(ge=1, le=PG_INT_MAX)]


# ---------- Người dùng ----------

@router.get("/users", response_model=AdminUserListResponse)
def list_users(query: Annotated[AdminUserQuery, Query()], conn: Conn):
    """Danh sách người dùng (US14.1). q tìm theo tên hoặc email."""
    return service.list_users(conn, query)


@router.patch("/users/{user_id}/lock", response_model=AdminUserResponse)
def lock_user(user_id: PathId, data: ReasonBody, admin: Admin, conn: Conn):
    """Khóa tài khoản (US14.2). Không khóa được tài khoản admin."""
    return {"user": service.lock_user(conn, admin, user_id, data.reason)}


@router.patch("/users/{user_id}/unlock", response_model=AdminUserResponse)
def unlock_user(user_id: PathId, conn: Conn):
    """Mở khóa tài khoản (US14.2). Không cần body."""
    return {"user": service.unlock_user(conn, user_id)}


# ---------- Bài đăng ----------

@router.get("/posts", response_model=AdminPostListResponse)
def list_posts(query: Annotated[AdminPostQuery, Query()], conn: Conn):
    """Mọi bài đăng, kể cả đã xóa và bị ẩn (US14.3)."""
    return service.list_posts(conn, query)


@router.get("/posts/{post_id}", response_model=AdminPostResponse)
def get_post(post_id: PathId, conn: Conn):
    """Chi tiết một bài bất kỳ (US14.3)."""
    return {"post": service.get_post(conn, post_id)}


@router.patch("/posts/{post_id}/hide", response_model=AdminPostResponse)
def hide_post(post_id: PathId, data: ReasonBody, admin: Admin, conn: Conn):
    """Ẩn bài (US14.4): yêu cầu đang chờ bị từ chối, chủ bài và người gửi được thông báo."""
    return {"post": service.hide_post(conn, admin, post_id, data.reason)}


@router.patch("/posts/{post_id}/unhide", response_model=AdminPostResponse)
def unhide_post(post_id: PathId, admin: Admin, conn: Conn):
    """Hiện lại bài đã ẩn (US14.4). Không cần body."""
    return {"post": service.unhide_post(conn, admin, post_id)}


# ---------- Danh mục ----------

@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(data: CategoryBody, conn: Conn):
    """Thêm danh mục (US14.5)."""
    return {"category": service.create_category(conn, data.name)}


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
def rename_category(category_id: PathId, data: CategoryBody, conn: Conn):
    """Đổi tên danh mục (US14.5). Bài thuộc danh mục tự hiện tên mới."""
    return {"category": service.rename_category(conn, category_id, data.name)}


# ---------- Đánh giá ----------

@router.get("/reviews", response_model=AdminReviewListResponse)
def list_reviews(query: Annotated[AdminReviewQuery, Query()], conn: Conn):
    """Danh sách đánh giá, kể cả bị ẩn (US14.6)."""
    return service.list_reviews(conn, query)


@router.patch("/reviews/{review_id}/hide", response_model=AdminReviewResponse)
def hide_review(review_id: PathId, data: ReasonBody, admin: Admin, conn: Conn):
    """Ẩn đánh giá (US14.7)."""
    return {"review": service.hide_review(conn, admin, review_id, data.reason)}


@router.patch("/reviews/{review_id}/unhide", response_model=AdminReviewResponse)
def unhide_review(review_id: PathId, conn: Conn):
    """Hiện lại đánh giá (US14.7). Không cần body."""
    return {"review": service.unhide_review(conn, review_id)}
