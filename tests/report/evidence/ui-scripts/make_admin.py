"""Nâng một tài khoản thành admin trong schema tạm của bộ máy UI riêng (không đụng schema public).
python make_admin.py <repo> <schema> <email>"""
import pathlib, sys
ROOT, SCHEMA, EMAIL = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
assert SCHEMA.startswith("pytest_"), SCHEMA
sys.path.insert(0, str(ROOT / "backend"))
import psycopg
from psycopg.conninfo import make_conninfo
from app.core.db import _conninfo
with psycopg.connect(make_conninfo(_conninfo(), options=f"-c search_path={SCHEMA}"), autocommit=True, prepare_threshold=None) as c:
    n = c.execute("UPDATE users SET role = 'admin' WHERE email = %s", (EMAIL,)).rowcount
    assert n == 1, n
print("admin", EMAIL)
