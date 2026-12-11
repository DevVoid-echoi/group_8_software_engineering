# Hướng dẫn cài đặt và triển khai (Deployment Guide)

Hướng dẫn dựng hệ thống **Cho & Nhận** từ đầu trên một máy mới: database, backend, frontend, dữ liệu mẫu.
Các bước dưới đây đã chạy thử lại từ đầu ngày 11/12/2026 trên database trống.

| Thành phần | Công nghệ | Chạy ở |
|---|---|---|
| Frontend | HTML, CSS, JavaScript thuần (ES modules), không cần build | `http://localhost:5500` |
| Backend | Python 3.11+ với FastAPI, Uvicorn | `http://localhost:3000` (API ở `/api`, thử API ở `/docs`) |
| Database | PostgreSQL (nhóm dùng Supabase) | Supabase, cổng 5432 (Session pooler) |

Chi tiết từng môi trường: [deploy-environment.md](deploy-environment.md). Database và tài khoản: [database-and-accounts.md](database-and-accounts.md).

## 1. Chuẩn bị (làm một lần)

| Cần có | Ghi chú |
|---|---|
| Git | Để tải mã nguồn |
| Python 3.11 trở lên | Windows: khi cài nhớ tick **Add python.exe to PATH** |
| Một database PostgreSQL | Supabase (khuyên dùng) hoặc PostgreSQL cài trên máy, bản 14 trở lên |
| Trình duyệt Chrome, Edge hoặc Firefox bản mới | |
| Node.js 18+ | Không bắt buộc, chỉ để chạy test frontend |

Tải mã nguồn:

```bash
git clone https://github.com/DevVoid-echoi/group_8_software_engineering.git
cd group_8_software_engineering
```

## 2. Dựng database

### Database mới, còn trống

**Supabase:** tạo project → **SQL Editor** → **New query** → dán toàn bộ `database/init.sql` → **Run**.
File tạo 7 bảng (`users`, `categories`, `posts`, `receive_requests`, `handovers`, `reviews`, `notifications`)
cùng ràng buộc, trigger và 5 danh mục đồ.

**PostgreSQL trên máy:**

```bash
createdb -U postgres giveaway_db
psql -U postgres -d giveaway_db -f database/init.sql
```

> `init.sql` **xóa các bảng cũ** trước khi tạo. Không chạy file này trên database đang có dữ liệu thật.

### Database đang chạy bản cũ

Chạy các migration còn thiếu theo đúng thứ tự trong SQL Editor. Mỗi file chạy trong một transaction, chỉ thêm
bảng/cột, chạy lại nhiều lần vẫn an toàn.

| Database đang ở | Chạy lần lượt |
|---|---|
| Sprint 1 | `migrations/sprint2.sql` → `sprint3.sql` → `sprint3_reviews.sql` |
| Sprint 2 | `migrations/sprint3.sql` → `sprint3_reviews.sql` |
| Sprint 3 chưa có đánh giá | `migrations/sprint3_reviews.sql` |

Đã kiểm tra: database Sprint 1 chạy đủ 3 migration cho ra cấu trúc giống hệt database tạo mới từ `init.sql`.

## 3. Cấu hình backend

```bash
cp backend/.env.example backend/.env          # Windows: copy backend\.env.example backend\.env
```

Mở `backend/.env` và điền:

| Biến | Lấy ở đâu |
|---|---|
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Supabase → **Project** → **Connect** → **Session pooler** |
| `POSTGRES_SSLMODE` | Bỏ trống (mặc định `require`) với Supabase; đặt `disable` nếu dùng PostgreSQL trên máy không có SSL |
| `JWT_SECRET` | Chuỗi ngẫu nhiên: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | Bỏ trống nếu frontend chạy ở cổng 5500 |

**Không commit file `.env`** (đã có trong `.gitignore`).

## 4. Chạy hệ thống

| Hệ điều hành | Lệnh, ở thư mục gốc repo |
|---|---|
| macOS / Linux | `./start.sh` |
| Windows | bấm đúp `start.bat` |

Lần chạy đầu, script tự tạo môi trường Python `backend/.venv` và cài thư viện (khoảng 1 phút), sau đó chạy
backend ở cổng 3000 và frontend ở cổng 5500. Tắt: Ctrl+C (macOS/Linux) hoặc đóng hai cửa sổ Backend, Frontend (Windows).

Chạy tay không dùng script:

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt                    # Windows: .venv\Scripts\pip
.venv/bin/uvicorn app.main:app --port 3000 --reload          # cửa sổ 1
cd ../frontend && python3 -m http.server 5500 --bind 127.0.0.1   # cửa sổ 2
```

## 5. Tạo dữ liệu mẫu

Sau khi đã có `backend/.venv` (chạy script ở bước 4 một lần):

```bash
cd backend && .venv/bin/python -m scripts.seed_demo          # Windows: .\.venv\Scripts\python -m scripts.seed_demo
```

Tạo 4 tài khoản (mật khẩu chung `matkhau123`), 5 bài đăng và các luồng trao nhận mẫu. Chạy lại không bị trùng.
Danh sách tài khoản: [database-and-accounts.md](database-and-accounts.md#4-tài-khoản).

## 6. Kiểm tra sau khi triển khai

| Kiểm tra | Kết quả đúng |
|---|---|
| Mở `http://localhost:3000/api/health` | `{"status":"ok","database":"ok"}` |
| Mở `http://localhost:3000/docs` | Trang liệt kê các nhóm API: auth, users, categories, posts, requests, handovers, notifications, reviews, admin, health |
| Mở `http://localhost:5500/pages/login.html`, đăng nhập `admin@gmail.com` / `matkhau123` | Vào trang chủ, thanh điều hướng có mục **Quản trị** |
| Đăng nhập `a@gmail.com` | Trang chủ có 5 bài mẫu; mục **Bài đăng của tôi** có 2 bài |

## 7. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `/api/health` báo lỗi database | Sai thông tin trong `backend/.env`, hoặc mạng chặn cổng 5432. Kiểm tra lại mục Session pooler trên Supabase |
| Frontend báo không kết nối được máy chủ, hoặc lỗi CORS | Backend chưa chạy, hoặc frontend không chạy ở cổng 5500. Đổi cổng thì thêm vào `CORS_ORIGINS` trong `.env` |
| Đăng nhập báo "Tài khoản đã bị khóa" | Tài khoản bị admin khóa. Đăng nhập admin, vào **Quản trị → Người dùng** để mở khóa |
| Lỗi thiếu cột `status` hoặc bảng `reviews` khi đăng nhập, gửi đánh giá | Database chưa chạy đủ migration ở bước 2 |
| Cổng 3000 hoặc 5500 đang bị dùng | Tắt lần chạy trước. macOS/Linux: `lsof -ti :3000 \| xargs kill`. Windows: đóng cửa sổ Backend cũ |
| Windows báo `'python' is not recognized` | Cài lại Python, tick **Add python.exe to PATH** |

## 8. Đưa lên Internet (nếu cần link công khai)

Hiện hệ thống chỉ chạy trên máy (xem [demo.md](demo.md)). Muốn có link công khai thì cần:

1. **Backend:** chạy trên một máy chủ có Python, dùng `uvicorn app.main:app --host 0.0.0.0 --port <cổng>`
   (bỏ `--reload`), đặt các biến ở bước 3 làm biến môi trường của máy chủ.
2. **Frontend:** thư mục `frontend/` là file tĩnh, đưa lên dịch vụ host web tĩnh bất kỳ.
   Trước đó sửa `API_BASE` trong `frontend/js/config.js` thành địa chỉ backend thật (đang ghi cứng `http://localhost:3000/api`).
3. **CORS:** thêm địa chỉ frontend vào `CORS_ORIGINS`, ví dụ `CORS_ORIGINS=["https://cho-nhan.example.com"]`.
4. Dùng `JWT_SECRET` mới, không dùng lại chuỗi của máy phát triển.
