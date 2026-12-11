# Mã nguồn và build (Source code + Build)

## 1. Mã nguồn

- Repo: <https://github.com/DevVoid-echoi/group_8_software_engineering>
- Nhánh nộp: `main`. Feature 12 (nhánh `feat/reviews`) đã merge ở PR #13.
- Bản được kiểm tra trong tài liệu này: `main` tại commit `1a967d3` ngày 11/12/2026 (mã nguồn giống hệt commit `7e6f392`, đầu nhánh `feat/reviews`).

| Thư mục | Nội dung | Ngôn ngữ |
|---|---|---|
| `frontend/` | 14 trang HTML (`index.html` + 13 trang trong `pages/`), JS chia theo `api/`, `components/`, `pages/`, `utils/` | HTML, CSS, JavaScript (ES modules) |
| `backend/app/` | 9 nhóm chức năng: `auth`, `users`, `categories`, `posts`, `receive_requests`, `handovers`, `notifications`, `reviews`, `admin`; mỗi nhóm gồm `router.py` → `service.py` → `repository.py`, `schemas.py` | Python 3.11+ |
| `backend/tests/` | 79 test tự động | Python, pytest |
| `backend/scripts/seed_demo.py` | Tạo dữ liệu mẫu | Python |
| `database/` | `schema.sql`, `seed.sql`, `init.sql`, `migrations/` | SQL (PostgreSQL) |
| `apispec.md`, `docs/` | API spec, danh sách mã lỗi, tài liệu bàn giao | Markdown |
| `start.sh`, `start.bat` | Chạy cả hệ thống bằng một lệnh | Bash, Batch |
| `.github/workflows/ci.yml` | Build và test tự động trên GitHub | YAML |

Quy mô: 44 API nghiệp vụ + `GET /api/health`, 14 trang giao diện, 7 bảng.

## 2. Thư viện

Backend (`backend/requirements.txt`, đã khóa phiên bản):

| Thư viện | Phiên bản | Dùng để |
|---|---|---|
| fastapi | 0.162.7 | Web framework, sinh trang `/docs` |
| uvicorn[standard] | 0.54.0 | Máy chủ chạy app |
| psycopg[binary], psycopg-pool | 3.3.9, 3.3.3 | Kết nối PostgreSQL, pool kết nối |
| pydantic, pydantic-settings | 2.14.3, 2.16.3 | Kiểm tra dữ liệu, đọc `.env` |
| PyJWT | 2.15.1 | Token đăng nhập |
| bcrypt | 5.0.0 | Băm mật khẩu |
| pytest, httpx | 9.2.0, 0.28.1 | Chạy test |

Frontend không dùng thư viện ngoài và không có bước build: trình duyệt chạy trực tiếp file trong `frontend/`.

## 3. Build

Không có bước biên dịch. "Build" gồm cài thư viện backend và chạy test:

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q          # cần backend/.env, xem bên dưới
cd ../frontend && npm run test:posts    # Node.js 18+, không cần backend
```

Test backend chạy trên database trong `backend/.env` nhưng **không đụng dữ liệu thật**: mỗi lần chạy tạo một schema
tạm `pytest_<thời gian>_<mã>`, dựng bảng từ `database/schema.sql`, chạy xong thì xóa.

## 4. Kết quả build và test (11/12/2026, `main` tại commit `1a967d3` cộng 1 test bổ sung cho US14.7)

| Bộ test | File | Số ca | Kết quả |
|---|---|---|---|
| API Sprint 1 | `test_api.py` | 28 | Đạt |
| API Sprint 2 | `test_sprint2.py` | 20 | Đạt |
| Đánh giá (Feature 12) | `test_reviews.py` | 12 | Đạt |
| Quản trị (Feature 14) | `test_admin.py` | 17 | Đạt |
| Tài liệu mã lỗi | `test_docs.py` | 1 | Đạt |
| Dữ liệu mẫu | `test_seed.py` | 1 | Đạt |
| **Backend** | | **79** | **79/79 đạt** (khoảng 1 phút với PostgreSQL 16 trên máy) |
| Frontend: hợp đồng API bài đăng | `frontend/posts/tests/api-contract.test.mjs` | 20 kiểm tra | 20/20 đạt |
| Frontend: giao diện Feature 12 trên trình duyệt (Playwright) | `frontend/tests/reviews.ui.mjs` | 15 ca | 15/15 đạt; cần backend, frontend và dữ liệu mẫu, xem [feature-12-danh-gia](../feature-12-danh-gia/README.md) |

Môi trường chạy: Python 3.13, PostgreSQL 16, Node.js 22, Linux. Khi nối tới Supabase, test chạy lâu hơn do mỗi
câu lệnh đi qua mạng.

## 5. Build tự động (CI)

`.github/workflows/ci.yml` chạy mỗi lần push hoặc mở pull request, gồm 2 job:

| Job | Làm gì |
|---|---|
| `backend` | Dựng PostgreSQL 16 tạm của GitHub, cài `requirements.txt` bằng Python 3.13, chạy `pytest` |
| `frontend` | Cài Node.js 20, chạy `npm run test:posts` |

Job không cần `.env` hay mật khẩu Supabase: CI dùng database tạm và một `JWT_SECRET` chỉ dùng cho test.
Kết quả xem ở tab **Actions** của repo.
