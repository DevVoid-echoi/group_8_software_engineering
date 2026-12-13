"""Ký một token đúng secret của server cho bộ máy UI riêng, hết hạn sau <giây> (giả lập token 7 ngày sắp hết).
In ra token, không in secret. python make_token.py <repo> <user_id> <giây>"""
import pathlib, sys, time
ROOT, USER_ID, SECONDS = pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
sys.path.insert(0, str(ROOT / "backend"))
import jwt
from app.core.config import get_settings
now = int(time.time())
print(jwt.encode({"sub": str(USER_ID), "role": "user", "iat": now, "exp": now + SECONDS},
                 get_settings().jwt_secret, algorithm="HS256"))
