"""Kiểu dữ liệu dùng chung cho các schema."""
import math
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationInfo, model_validator
from pydantic.alias_generators import to_camel
from pydantic_core import PydanticCustomError

from app.core.errors import FIELD_LABELS, SELECT_FIELDS

# Giới hạn của cột INTEGER trong Postgres; id lớn hơn sẽ làm câu SQL lỗi.
PG_INT_MAX = 2_147_483_647

# Phân trang dùng chung (doc 8.9): mặc định 12, tối đa 50.
DEFAULT_LIMIT = 12
MAX_LIMIT = 50

# Giá trị cố định dùng ở nhiều nhóm API (doc 8.9).
ReceiveMethod = Literal["direct", "shipping"]


class CamelModel(BaseModel):
    """Python dùng snake_case (category_id), JSON gửi/nhận dùng camelCase (categoryId)."""

    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, validate_by_alias=True)


def vi_error(message: str) -> PydanticCustomError:
    """Lỗi kiểm tra dữ liệu với câu thông báo tiếng Việt viết sẵn (xem errors._translate)."""
    return PydanticCustomError("vi", message)


def reject_null(value, info: ValidationInfo):
    """Dùng cho PATCH: trường không gửi thì giữ nguyên, nhưng trường bắt buộc mà gửi null thì báo lỗi."""
    if value is None:
        field = to_camel(info.field_name)
        verb = "chọn" if field in SELECT_FIELDS else "nhập"
        raise vi_error(f"Vui lòng {verb} {FIELD_LABELS.get(field, field)}")
    return value


# Thời gian luôn trả về theo UTC, dạng ISO 8601: "2026-11-06T00:10:00Z".
UtcDatetime = Annotated[datetime, AfterValidator(lambda d: d.astimezone(timezone.utc))]


# ---------- Danh sách có phân trang ----------

class ListQuery(CamelModel):
    """Tham số chung của mọi API danh sách. Doc 8.9: page/limit sai thì trả 400, không tự điều chỉnh.
    Tham số để trống (?status=) coi như không gửi."""

    page: Annotated[int, Field(ge=1, le=1_000_000)] = 1
    limit: Annotated[int, Field(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT

    @model_validator(mode="before")
    @classmethod
    def _blank_to_none(cls, data):
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if not (isinstance(v, str) and not v.strip())}
        return data

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit


class Pagination(CamelModel):
    page: int
    limit: int
    total: int
    total_pages: int


def paged(items: list, total: int, query: ListQuery) -> dict:
    """Gói kết quả theo format { data, pagination } (doc 8.7). Không có kết quả thì totalPages = 0."""
    return {
        "data": items,
        "pagination": {"page": query.page, "limit": query.limit, "total": total,
                       "total_pages": math.ceil(total / query.limit)},
    }


class UserBrief(CamelModel):
    """Người dùng lồng trong object khác (owner, requester, partner): chỉ { id, fullName } (doc 8.12)."""

    id: int
    full_name: str
