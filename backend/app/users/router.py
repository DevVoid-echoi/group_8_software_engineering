from typing import Annotated

from fastapi import APIRouter, Depends, Query
from psycopg import Connection

from app.auth.dependencies import get_current_user
from app.core.db import get_conn
from app.posts import service as posts_service
from app.posts.schemas import MyPostsQuery, PostListResponse
from app.users import service
from app.users.schemas import UserResponse, UserUpdateRequest

router = APIRouter(prefix="/api/users", tags=["users"])

Conn = Annotated[Connection, Depends(get_conn)]
CurrentUser = Annotated[dict, Depends(get_current_user)]


@router.get("/me", response_model=UserResponse)
def get_me(user: CurrentUser):
    """Lấy tài khoản hiện tại (cần đăng nhập)."""
    return {"user": user}


@router.patch("/me", response_model=UserResponse)
def update_me(data: UserUpdateRequest, user: CurrentUser, conn: Conn):
    """Sửa hồ sơ (US6.2): chỉ gửi trường muốn đổi. Không sửa được id, role, mật khẩu."""
    return {"user": service.update_me(conn, user, data)}


@router.get("/me/posts", response_model=PostListResponse)
def list_my_posts(query: Annotated[MyPostsQuery, Query()], user: CurrentUser, conn: Conn):
    """Bài đăng của mình (US6.3), mới nhất trước. Bài đã ẩn không hiện."""
    return posts_service.list_my_posts(conn, user, query)
