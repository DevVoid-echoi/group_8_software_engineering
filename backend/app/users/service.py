from psycopg import Connection, errors as pg_errors

from app.core.errors import ApiError
from app.users import repository
from app.users.schemas import UserUpdateRequest

EMAIL_TAKEN = "Email đã được sử dụng"


def update_me(conn: Connection, user: dict, data: UserUpdateRequest) -> dict:
    changes = data.model_dump(exclude_unset=True)  # chỉ những trường FE thật sự gửi lên
    if "email" in changes and repository.email_exists(conn, changes["email"], except_user_id=user["id"]):
        raise ApiError(409, EMAIL_TAKEN)
    try:
        return repository.update(conn, user["id"], changes)
    except pg_errors.UniqueViolation:  # người khác vừa lấy email đó cùng lúc
        raise ApiError(409, EMAIL_TAKEN)
