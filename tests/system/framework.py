"""Khung chạy test case hệ thống (xem tests/README.md, mục 5).

Mỗi test case khai báo bằng @case(...): mã, user story, tên, điều kiện, các bước, kết quả mong đợi.
Thân hàm là bước kiểm tra tự động gọi API thật của backend (FastAPI TestClient) trên một schema
Postgres riêng, nên kết quả trong báo cáo là kết quả chạy thật, không điền tay.
"""
import uuid
from dataclasses import dataclass, field
from typing import Callable

PASSWORD = "matkhau-test-123"

CASES: list[dict] = []


def case(cid: str, us: str, title: str, *, pre: str = "", steps: list[str], expected: str,
         priority: str = "Cao", kind: str = "Chức năng"):
    """Đăng ký một test case. kind: Chức năng, Phân quyền, Ràng buộc dữ liệu, Bảo mật, Tích hợp, E2E."""

    def deco(fn: Callable):
        CASES.append({"id": cid, "us": us, "title": title, "pre": pre, "steps": steps,
                      "expected": expected, "priority": priority, "kind": kind, "fn": fn})
        return fn

    return deco


class CheckFailed(AssertionError):
    pass


@dataclass
class User:
    id: int
    email: str
    full_name: str
    token: str
    role: str = "user"

    @property
    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}


@dataclass
class Ctx:
    """Công cụ dùng trong một test case: gọi API, tạo dữ liệu, so kết quả."""

    client: object
    db: object
    log: list[str] = field(default_factory=list)

    # ---------- gọi API ----------
    def call(self, method: str, path: str, who: User | None = None, **kwargs):
        headers = kwargs.pop("headers", {})
        if who is not None:
            headers = {**who.headers, **headers}
        res = self.client.request(method, path, headers=headers, **kwargs)
        self.log.append(f"{method} {path} -> {res.status_code}")
        return res

    def get(self, path, who=None, **kw):
        return self.call("GET", path, who, **kw)

    def post(self, path, who=None, **kw):
        return self.call("POST", path, who, **kw)

    def patch(self, path, who=None, **kw):
        return self.call("PATCH", path, who, **kw)

    def delete(self, path, who=None, **kw):
        return self.call("DELETE", path, who, **kw)

    # ---------- so kết quả ----------
    @staticmethod
    def check(condition: bool, message: str):
        if not condition:
            raise CheckFailed(message)

    def expect(self, res, status: int, message: str | None = None, error_field: str | None = None):
        """Kiểm tra mã HTTP, câu thông báo (nếu có) và trường lỗi (nếu có). Trả về JSON."""
        body = res.json() if res.content else {}
        if res.status_code != status:
            raise CheckFailed(f"Mong đợi HTTP {status}, thực tế {res.status_code}: {res.text[:300]}")
        if message is not None and body.get("message") != message:
            raise CheckFailed(f'Mong đợi thông báo "{message}", thực tế "{body.get("message")}"')
        if error_field is not None and error_field not in (body.get("errors") or {}):
            raise CheckFailed(f"Mong đợi lỗi ở trường {error_field}, thực tế errors={body.get('errors')}")
        return body

    # ---------- tạo dữ liệu ----------
    def user(self, full_name: str = "Người Test", role: str = "user", **extra) -> User:
        email = f"sys-{uuid.uuid4().hex[:12]}@example.com"
        body = self.expect(self.post("/api/auth/register",
                                     json={"fullName": full_name, "email": email, "password": PASSWORD, **extra}), 201)
        if role != "user":
            self.db.execute("UPDATE users SET role = %s WHERE email = %s", (role, email))
        login = self.expect(self.post("/api/auth/login", json={"email": email, "password": PASSWORD}), 200)
        return User(body["user"]["id"], email, full_name, login["token"], role)

    def admin(self) -> User:
        return self.user("Quản Trị Test", role="admin")

    @staticmethod
    def post_payload(**override) -> dict:
        data = {
            "title": f"Áo khoác test {uuid.uuid4().hex[:8]}",
            "categoryId": 2,
            "description": "Size M, còn mới 80%",
            "itemCondition": "used",
            "location": "Cầu Giấy, Hà Nội",
            "imageUrl": "https://example.com/ao.jpg",
        }
        data.update(override)
        return data

    def new_post(self, owner: User, **override) -> dict:
        return self.expect(self.post("/api/posts", owner, json=self.post_payload(**override)), 201)["post"]

    def send_request(self, who: User, post_id: int, method: str = "direct", message: str | None = None) -> dict:
        body = {"receiveMethod": method}
        if message is not None:
            body["message"] = message
        return self.expect(self.post(f"/api/posts/{post_id}/requests", who, json=body), 201)["request"]

    def accepted(self, giver: User | None = None, receiver: User | None = None):
        """Tạo sẵn một lượt bàn giao đang chờ: trả về (giver, receiver, post, request, handover)."""
        giver = giver or self.user("Người Cho")
        receiver = receiver or self.user("Người Nhận")
        post = self.new_post(giver)
        request = self.send_request(receiver, post["id"])
        body = self.expect(self.patch(f"/api/requests/{request['id']}/accept", giver), 200)
        return giver, receiver, post, request, body["handover"]

    def completed(self, giver: User | None = None, receiver: User | None = None):
        giver, receiver, post, request, handover = self.accepted(giver, receiver)
        self.expect(self.patch(f"/api/handovers/{handover['id']}/complete", giver), 200)
        return giver, receiver, post, request, handover

    def notifications(self, who: User, **params) -> list[dict]:
        return self.expect(self.get("/api/users/me/notifications", who, params={"limit": 50, **params}), 200)["data"]

    def notification_types(self, who: User) -> list[str]:
        return [n["type"] for n in self.notifications(who)]
