"""Chạy backend của repo trên cổng riêng, trỏ vào một schema Postgres tạm (dựng từ schema.sql + seed.sql), xóa khi tắt.
Đặt tên pytest_<giờ>_<mã> để nếu lỡ sót, lần chạy pytest sau (conftest) tự dọn."""
import pathlib, sys, time, uuid
ROOT = pathlib.Path(sys.argv[1]).resolve()
PORT = int(sys.argv[2])
sys.path.insert(0, str(ROOT / "backend"))
import psycopg
from psycopg.conninfo import make_conninfo
from app.core import db as db_module

real = db_module._conninfo
schema = f"pytest_{int(time.time())}_{uuid.uuid4().hex[:6]}"
in_schema = lambda: make_conninfo(real(), options=f"-c search_path={schema}")
with psycopg.connect(real(), autocommit=True, prepare_threshold=None) as admin:
    admin.execute(f'CREATE SCHEMA "{schema}"')
print("SCHEMA", schema, flush=True)
try:
    with psycopg.connect(in_schema(), autocommit=True, prepare_threshold=None) as c:
        assert c.execute("SHOW search_path").fetchone()[0] == schema
        c.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        c.execute((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
    db_module._conninfo = in_schema
    import uvicorn
    from app.main import app
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
finally:
    with psycopg.connect(real(), autocommit=True, prepare_threshold=None) as admin:
        admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
    print("DROPPED", schema, flush=True)
