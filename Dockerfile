# Một image chạy cả backend (FastAPI) và frontend (file tĩnh) trên cùng một cổng.
# Database vẫn là PostgreSQL bên ngoài (Supabase), truyền thông tin qua biến môi trường.
#
#   docker build -t cho-nhan .
#   docker run --rm -p 8000:8000 --env-file backend/.env cho-nhan   ->  http://localhost:8000
#
# Xem deploy/README.md.

FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app/backend

# Cài thư viện trước, chép code sau: sửa code thì Docker không phải cài lại thư viện.
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt

COPY backend/app ./app
COPY deploy/serve.py ./serve.py
COPY frontend /app/frontend

# Frontend và backend cùng origin nên gọi API qua '/api', không cần CORS.
# grep để build báo lỗi ngay nếu dòng API_BASE trong config.js bị đổi cách viết.
RUN sed -i "s#^export const API_BASE = .*#export const API_BASE = '/api';#" /app/frontend/js/config.js \
 && grep -q "^export const API_BASE = '/api';" /app/frontend/js/config.js


# ---- test: thêm bộ pytest, CI chạy test ngay trong image ----
FROM base AS test
COPY backend/tests ./tests
COPY backend/scripts ./scripts
COPY database /app/database
COPY docs/api-sprint2.md docs/api-sprint3-reviews.md /app/docs/
CMD ["python", "-m", "pytest", "-q"]


# ---- runtime: image deploy thật. Để cuối nên là mặc định khi build không ghi --target ----
FROM base AS runtime
# Commit đang chạy, trả ở /api/version. CI truyền GIT_COMMIT, Render truyền RENDER_GIT_COMMIT.
ARG GIT_COMMIT=""
ARG RENDER_GIT_COMMIT=""
ENV GIT_COMMIT=${GIT_COMMIT:-$RENDER_GIT_COMMIT}

RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8000
# Render đặt cổng qua biến PORT; chạy trên máy thì mặc định 8000.
CMD ["sh", "-c", "exec uvicorn serve:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
