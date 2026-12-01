"""Test chạy với database trong backend/.env, nhưng trong một schema Postgres riêng.

Mỗi lần chạy test:
1. Tạo schema tạm tên pytest_<thời gian>_<mã>, dựng bảng từ database/schema.sql + danh mục từ seed.sql.
2. Trỏ backend vào schema đó (search_path), nên test không đọc/ghi dữ liệu thật của nhóm.
3. Chạy xong thì xóa cả schema.
Nhờ vậy test còn kiểm tra luôn file schema.sql của repo.
"""
import pathlib
import time
import uuid

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from app.core import db as db_module

DATABASE_DIR = pathlib.Path(__file__).resolve().parents[2] / "database"
PASSWORD = "matkhau-test-123"
STALE_AFTER_SECONDS = 3600  # schema test cũ hơn 1 giờ (lần chạy bị dừng giữa chừng) thì dọn luôn

_real_conninfo = db_module._conninfo
TEST_SCHEMA = f"pytest_{int(time.time())}_{uuid.uuid4().hex[:6]}"


def schema_conninfo() -> str:
    return make_conninfo(_real_conninfo(), options=f"-c search_path={TEST_SCHEMA}")


def _drop_stale_schemas(admin: psycopg.Connection) -> None:
    rows = admin.execute(r"SELECT schema_name FROM information_schema.schemata WHERE schema_name LIKE 'pytest\_%'").fetchall()
    for (name,) in rows:
        parts = name.split("_")
        if len(parts) == 3 and parts[1].isdigit() and time.time() - int(parts[1]) > STALE_AFTER_SECONDS:
            admin.execute(f'DROP SCHEMA "{name}" CASCADE')


@pytest.fixture(scope="session")
def db():
    """Kết nối tới schema test (autocommit, dict_row), dùng để chuẩn bị hoặc kiểm tra dữ liệu."""
    with psycopg.connect(_real_conninfo(), autocommit=True, prepare_threshold=None) as admin:
        _drop_stale_schemas(admin)
        admin.execute(f'CREATE SCHEMA "{TEST_SCHEMA}"')
        try:
            with psycopg.connect(schema_conninfo(), autocommit=True, prepare_threshold=None, row_factory=dict_row) as conn:
                # An toàn: chỉ dựng bảng khi chắc chắn đang ở schema test, không phải public.
                assert conn.execute("SHOW search_path").fetchone()["search_path"] == TEST_SCHEMA
                conn.execute((DATABASE_DIR / "schema.sql").read_text())
                conn.execute((DATABASE_DIR / "seed.sql").read_text())
                yield conn
        finally:
            admin.execute(f'DROP SCHEMA IF EXISTS "{TEST_SCHEMA}" CASCADE')


@pytest.fixture(scope="session")
def client(db):
    db_module._conninfo = schema_conninfo  # pool của app mở kết nối vào schema test
    try:
        with TestClient(app_instance()) as c:
            yield c
    finally:
        db_module._conninfo = _real_conninfo


def app_instance():
    from app.main import app
    return app


def new_email() -> str:
    return f"pytest-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture
def make_user(client, db):
    """Tạo user mới, đăng nhập, trả về (user, headers có token)."""

    def _make(role: str = "user", full_name: str = "Người Test"):
        email = new_email()
        res = client.post("/api/auth/register", json={"fullName": full_name, "email": email, "password": PASSWORD})
        assert res.status_code == 201, res.text
        if role != "user":
            db.execute("UPDATE users SET role = %s WHERE email = %s", (role, email))
        res = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert res.status_code == 200, res.text
        body = res.json()
        return body["user"], {"Authorization": f"Bearer {body['token']}"}

    return _make


@pytest.fixture
def post_payload():
    return {
        "title": f"Áo khoác test {uuid.uuid4().hex[:8]}",
        "categoryId": 2,
        "description": "Size M, còn mới 80%",
        "itemCondition": "used",
        "location": "Cầu Giấy, Hà Nội",
        "imageUrl": "https://example.com/ao.jpg",
    }
