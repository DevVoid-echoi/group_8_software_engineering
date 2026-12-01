import re
from typing import Annotated

from pydantic import BeforeValidator, StringConstraints, field_validator

from app.core.schemas import CamelModel, UtcDatetime, reject_null, vi_error

# Cùng regex với ràng buộc chk_users_email_format trong database/schema.sql,
# để email nào qua được đây thì DB cũng nhận.
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9]{10}$")


# ---------- Luật kiểm tra dùng chung cho đăng ký (auth) và sửa hồ sơ ----------

def normalize_email(value):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise vi_error("Vui lòng nhập email")
    if not isinstance(value, str):
        raise vi_error("Email không hợp lệ")
    email = value.strip().lower()
    if len(email) > 255 or not EMAIL_RE.fullmatch(email):
        raise vi_error("Email không đúng định dạng")
    return email


def optional_phone(value):
    """Rỗng hoặc null = không có số điện thoại."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if not isinstance(value, str) or not PHONE_RE.fullmatch(value.strip()):
        raise vi_error("Số điện thoại phải gồm đúng 10 chữ số")
    return value.strip()


def optional_text(value):
    """Cắt khoảng trắng; chuỗi rỗng = null."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Email = Annotated[str, BeforeValidator(normalize_email)]
Phone = Annotated[str | None, BeforeValidator(optional_phone)]
Address = Annotated[str | None, BeforeValidator(optional_text)]


# ---------- Request ----------

class UserUpdateRequest(CamelModel):
    """PATCH /api/users/me: chỉ gửi trường muốn đổi (doc 8.10).
    phone, address gửi null hoặc rỗng = xóa. id, role, mật khẩu không có ở đây nên gửi lên cũng bị bỏ qua."""

    full_name: FullName | None = None
    email: Email | None = None
    phone: Phone = None
    address: Address = None

    _no_null = field_validator("full_name", "email", mode="before")(reject_null)


# ---------- Response ----------

class UserOut(CamelModel):
    """Object User theo spec 8.4. Không có password_hash."""

    id: int
    full_name: str
    email: str
    phone: str | None
    address: str | None
    role: str
    created_at: UtcDatetime


class UserResponse(CamelModel):
    user: UserOut
