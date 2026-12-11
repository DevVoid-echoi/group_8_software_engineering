# group_8_software_engineering

Web trao tặng đồ cũ **Cho & Nhận** (Sprint 1–3): đăng và tìm đồ, xin nhận, xét duyệt, bàn giao, thông báo,
đánh giá sau trao nhận và trang quản trị.

| Thư mục | Nội dung | Hướng dẫn chi tiết |
|---|---|---|
| `apispec.md` | API spec của cả 3 sprint | [apispec.md](apispec.md) |
| `frontend/` | HTML + CSS + JS thuần | [frontend/README.md](frontend/README.md) |
| `backend/` | Python + FastAPI | [backend/README.md](backend/README.md) |
| `database/` | Schema PostgreSQL + danh mục + migration | [database/README.md](database/README.md) |
| `docs/` | Danh sách API và mã lỗi của sprint | [docs/api-sprint2.md](docs/api-sprint2.md), [docs/api-sprint3-reviews.md](docs/api-sprint3-reviews.md) (đánh giá) |
| `docs/increment/` | Hồ sơ Increment cuối: ma trận truy vết, hướng dẫn triển khai, build, môi trường, DB + tài khoản, demo | [docs/increment/README.md](docs/increment/README.md) |
| `.github/workflows/` | CI: chạy test backend và frontend mỗi lần push, mở pull request | [ci.yml](.github/workflows/ci.yml) |

## Chạy cả dự án

Có sẵn script chạy cả backend (cổng 3000) lẫn frontend (cổng 5500) bằng một lệnh:

| Hệ điều hành | Script |
|---|---|
| macOS / Linux | `./start.sh` |
| Windows | `start.bat` |

### 1. Chuẩn bị (làm một lần)

**Cài Python 3.11 trở lên** ([python.org/downloads](https://www.python.org/downloads/)).
Trên Windows, lúc cài nhớ tick **"Add python.exe to PATH"**.

**Tạo file cấu hình cho backend**, rồi mở `backend/.env` điền thông tin DB Supabase và `JWT_SECRET`
(hỏi nhóm để lấy, **không commit file này**):

```bash
# macOS / Linux
cp backend/.env.example backend/.env
```
```bat
:: Windows (Command Prompt hoặc PowerShell)
copy backend\.env.example backend\.env
```

### 2. Chạy

**macOS / Linux**, mở Terminal ở thư mục gốc repo:
```bash
./start.sh
```
Cả hai server chạy chung một cửa sổ. Nhấn **Ctrl+C** để tắt cả hai.

**Windows**: bấm đúp vào `start.bat`, hoặc mở Command Prompt / PowerShell ở thư mục gốc repo:
```bat
start.bat
```
Script mở 2 cửa sổ riêng là **Backend** và **Frontend**, rồi tự mở trình duyệt.
Muốn tắt thì đóng 2 cửa sổ đó (hoặc nhấn Ctrl+C trong từng cửa sổ).

Cả hai script đều:
- Lần đầu: tự tạo môi trường Python `backend/.venv` và cài thư viện (mất khoảng 1 phút).
- Chạy **backend** ở http://localhost:3000. Trang thử API: http://localhost:3000/docs
- Chạy **frontend** ở http://localhost:5500. Mở http://localhost:5500/pages/login.html để bắt đầu.

Tài khoản mẫu: `a@gmail.com`, `b@gmail.com`, `c@gmail.com`, `admin@gmail.com`, mật khẩu chung `matkhau123`.

### 3. Database còn trống hoặc đang ở bản cũ?

**DB đang chạy bản cũ**: chạy các migration còn thiếu theo thứ tự trong Supabase SQL Editor,
**không** chạy lại `init.sql` vì file đó xóa bảng cũ. Mỗi file chạy lại nhiều lần vẫn an toàn.

| DB đang ở | Chạy lần lượt trong `database/migrations/` |
|---|---|
| Sprint 1 (chưa có `receive_requests`, `handovers`) | `sprint2.sql` → `sprint3.sql` → `sprint3_reviews.sql` |
| Sprint 2 (chưa có `users.status`, `reviews`) | `sprint3.sql` → `sprint3_reviews.sql` |
| Sprint 3 chưa có luật đánh giá | `sprint3_reviews.sql` |

Chi tiết: [database/README.md](database/README.md), [docs/increment/deployment-guide.md](docs/increment/deployment-guide.md#2-dựng-database).

**DB trống**:

Chạy `database/init.sql` trên Supabase (SQL Editor), rồi tạo tài khoản và bài đăng mẫu.
Lệnh này cần `backend/.venv`, nên chạy script ở bước 2 một lần trước.

```bash
# macOS / Linux
cd backend && .venv/bin/python -m scripts.seed_demo
```
```bat
:: Windows
cd backend
.\.venv\Scripts\python -m scripts.seed_demo
```

### Không dùng script thì chạy tay

Mở 2 cửa sổ terminal ở thư mục gốc repo:

| | macOS / Linux | Windows |
|---|---|---|
| Backend | `cd backend`<br>`.venv/bin/uvicorn app.main:app --port 3000 --reload` | `cd backend`<br>`.\.venv\Scripts\uvicorn app.main:app --port 3000 --reload` |
| Frontend | `cd frontend`<br>`python3 -m http.server 5500 --bind 127.0.0.1` | `cd frontend`<br>`python -m http.server 5500 --bind 127.0.0.1` |

Hoặc dùng VS Code Live Server ở cổng 5500 thay cho lệnh frontend.

### Lỗi thường gặp

- **Đang mở VS Code Live Server ở cổng 5500?** Script sẽ không chạy frontend nữa mà dùng luôn Live Server.
  Khi đó Live Server phải mở từ thư mục `frontend/` thì đường dẫn `/pages/login.html` mới đúng.
- **Cổng 3000 bị chiếm**, thường do lần chạy trước chưa tắt:
  - macOS / Linux: `lsof -ti :3000 | xargs kill`
  - Windows: đóng cửa sổ "Backend" cũ. Không thấy cửa sổ nào thì tìm tiến trình bằng `netstat -ano | findstr :3000`
    rồi tắt bằng `taskkill /PID <số ở cột cuối> /F`.
- **Windows báo `'python' is not recognized`**: Python chưa được thêm vào PATH. Cài lại Python và tick "Add python.exe to PATH".
- **Windows chặn chạy `start.bat`** (SmartScreen, thường gặp khi tải repo dạng ZIP): bấm "More info" → "Run anyway". Script chỉ chạy các lệnh ghi trong file.
- **Đăng nhập hoặc tải bài đăng bị lỗi CORS**: backend chỉ cho phép frontend chạy ở `http://localhost:5500` hoặc
  `http://127.0.0.1:5500`. Đổi cổng frontend thì phải khai báo `CORS_ORIGINS` trong `backend/.env` (mẫu có trong `.env.example`).
