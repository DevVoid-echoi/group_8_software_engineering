from typing import Annotated

from pydantic import Field, StringConstraints, field_validator

from app.core.schemas import CamelModel, vi_error
from app.core.security import PASSWORD_MAX_BYTES
from app.users.schemas import Address, Email, FullName, Phone, UserOut


class RegisterRequest(CamelModel):
    full_name: FullName
    email: Email
    password: Annotated[str, Field(min_length=8)]  # không cắt khoảng trắng: mật khẩu giữ nguyên
    phone: Phone = None
    address: Address = None

    @field_validator("password")
    @classmethod
    def _password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > PASSWORD_MAX_BYTES:
            raise vi_error("Mật khẩu quá dài (tối đa 72 ký tự không dấu)")
        return value


class LoginRequest(CamelModel):
    # Spec 8.5: đăng nhập chỉ báo 400 khi thiếu trường; sai định dạng coi như sai thông tin (401).
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    password: Annotated[str, Field(min_length=1)]


class LoginResponse(CamelModel):
    token: str
    user: UserOut
