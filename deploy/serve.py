"""Chạy backend và phục vụ luôn frontend trên cùng một cổng (deploy bằng 1 container).

- /api/...  : các API của backend, giữ nguyên như app.main
- /docs     : trang thử API
- còn lại   : file tĩnh trong thư mục frontend/ (index.html, pages/, js/, css/, ...)

Chạy trên máy để code thì không cần file này, vẫn dùng ./start.sh như cũ.
Xem deploy/README.md.
"""
import os
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from app.main import app

# Trong image: /app/backend/serve.py -> /app/frontend. Trong repo: deploy/serve.py -> frontend/.
FRONTEND_DIR = Path(os.environ.get("FRONTEND_DIR") or Path(__file__).resolve().parent.parent / "frontend")


@app.get("/api/version", tags=["health"])
def version():
    """Commit đang chạy. CD gọi API này để biết bản vừa push đã lên Render chưa."""
    return {"commit": os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("GIT_COMMIT") or None}


# Gắn sau cùng: đường dẫn nào không khớp API ở trên thì tìm file trong frontend/.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
