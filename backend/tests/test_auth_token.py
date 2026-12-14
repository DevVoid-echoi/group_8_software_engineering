"""Token đăng nhập (JWT): hết hạn, bị sửa, ký sai, header sai dạng; quyền đọc từ database (US02, US03, US14.1).

Token chỉ dùng để biết "ai đang gọi" (sub). Trạng thái và role luôn đọc lại từ database ở mỗi request,
nên đổi role hay khóa tài khoản có hiệu lực ngay với token cũ, không cần cấp token mới.
"""
import base64
import json
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings

INVALID = {"message": "Phiên đăng nhập không hợp lệ hoặc đã hết hạn"}
NOT_ADMIN = {"message": "Bạn không có quyền quản trị"}


def sign(payload: dict, secret: str | None = None) -> str:
    s = get_settings()
    return jwt.encode(payload, secret or s.jwt_secret, algorithm=s.jwt_algorithm)


def claims(user_id: int, **override) -> dict:
    now = datetime.now(timezone.utc)
    return {"sub": str(user_id), "role": "user", "iat": now, "exp": now + timedelta(days=1), **override}


def b64(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()


def me(client, token: str):
    return client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})


def test_expired_token_401(client, make_user):
    user, _ = make_user()
    assert me(client, sign(claims(user["id"]))).status_code == 200  # cách tự ký trong test là đúng
    expired = sign(claims(user["id"], exp=datetime.now(timezone.utc) - timedelta(seconds=1)))
    res = me(client, expired)
    assert (res.status_code, res.json()) == (401, INVALID)


def test_tampered_token_401(client, make_user):
    """Sửa sub sang người khác và role thành admin nhưng giữ chữ ký cũ: chữ ký không còn khớp."""
    victim, _ = make_user()
    _, headers = make_user()
    header, payload, signature = headers["Authorization"].removeprefix("Bearer ").split(".")
    data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    forged = f"{header}.{b64({**data, 'sub': str(victim['id']), 'role': 'admin'})}.{signature}"
    for path in ("/api/users/me", "/api/admin/users"):
        res = client.get(path, headers={"Authorization": f"Bearer {forged}"})
        assert (res.status_code, res.json()) == (401, INVALID), path


def test_wrong_secret_and_unsigned_token_401(client, make_user):
    user, _ = make_user()
    wrong_secret = sign(claims(user["id"]), secret="khong-phai-secret-cua-server-0123456789")
    unsigned = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims(user['id'], iat=0, exp=4102444800))}."
    for token in (wrong_secret, unsigned):
        res = me(client, token)
        assert (res.status_code, res.json()) == (401, INVALID), token


def test_token_missing_claims_401(client, make_user):
    user, _ = make_user()
    no_exp = {k: v for k, v in claims(user["id"]).items() if k != "exp"}
    no_sub = {k: v for k, v in claims(user["id"]).items() if k != "sub"}
    for payload in (no_exp, no_sub, claims(user["id"], sub="abc")):
        res = me(client, sign(payload))
        assert (res.status_code, res.json()) == (401, INVALID), payload


def test_token_of_unknown_user_401(client):
    res = me(client, sign(claims(2_000_000_000)))
    assert (res.status_code, res.json()) == (401, {"message": "Tài khoản không tồn tại"})


def test_malformed_authorization_header_401(client, make_user):
    _, headers = make_user()
    token = headers["Authorization"].removeprefix("Bearer ")
    for value in (token, f"Basic {token}", "Bearer", "Bearer "):
        res = client.get("/api/users/me", headers={"Authorization": value})
        assert (res.status_code, res.json()) == (401, {"message": "Bạn cần đăng nhập để tiếp tục"}), value


def test_role_is_read_from_database_not_token(client, make_user, db):
    """Hạ quyền thì token cũ mất quyền admin ngay; nâng quyền thì token cũ (ghi role user) dùng được ngay."""
    admin, ah = make_user(role="admin")
    assert client.get("/api/admin/users", headers=ah).status_code == 200
    db.execute("UPDATE users SET role = 'user' WHERE id = %s", (admin["id"],))
    res = client.get("/api/admin/users", headers=ah)
    assert (res.status_code, res.json()) == (403, NOT_ADMIN)

    user, uh = make_user()
    token_role = jwt.decode(uh["Authorization"].removeprefix("Bearer "), options={"verify_signature": False})["role"]
    assert token_role == "user"
    assert client.get("/api/admin/users", headers=uh).status_code == 403
    db.execute("UPDATE users SET role = 'admin' WHERE id = %s", (user["id"],))
    assert client.get("/api/admin/users", headers=uh).status_code == 200
    assert client.get("/api/users/me", headers=uh).json()["user"]["role"] == "admin"
