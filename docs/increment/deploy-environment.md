# Môi trường triển khai (Môi trường Deploy)

Hệ thống chạy theo mô hình 3 lớp: trình duyệt tải trang tĩnh từ frontend, gọi API của backend, backend đọc ghi PostgreSQL.

```
Trình duyệt ──HTTP──▶ Frontend tĩnh (:5500)
     │
     └──fetch JSON + JWT──▶ Backend FastAPI (:3000/api) ──SSL :5432──▶ PostgreSQL trên Supabase
```

## 1. Các môi trường

| Môi trường | Frontend | Backend | Database | Dùng cho |
|---|---|---|---|---|
| Phát triển và demo (máy từng thành viên) | `python -m http.server 5500` hoặc VS Code Live Server, `http://localhost:5500` | Uvicorn `--reload`, `http://localhost:3000` | Supabase chung của nhóm | Lập trình, chạy thử, demo trên lớp |
| Kiểm thử tự động trên máy | Không cần | FastAPI `TestClient`, không mở cổng | Schema tạm `pytest_…` trong database của `.env`, tự xóa sau khi chạy | `pytest` trước khi mở pull request |
| CI (GitHub Actions) | Node.js 20 chạy test hợp đồng API | Python 3.13 trên `ubuntu-latest` | PostgreSQL 16 tạm, mất khi job kết thúc | Kiểm tra mỗi lần push và pull request |
| Công khai trên Internet | Chưa có | Chưa có | | Xem mục 8 của [deployment-guide.md](deployment-guide.md) |

## 2. Yêu cầu phần mềm

| Thành phần | Phiên bản |
|---|---|
| Hệ điều hành | Windows 10/11, macOS, Linux (có `start.bat` cho Windows và `start.sh` cho macOS/Linux) |
| Python | 3.11 trở lên (đã chạy với 3.13) |
| PostgreSQL | Supabase; đã chạy toàn bộ test với PostgreSQL 16 |
| Node.js | 18 trở lên, chỉ để chạy test frontend |
| Trình duyệt | Chrome, Edge, Firefox bản mới (cần ES modules và thẻ `<dialog>`) |

## 3. Cổng mạng

| Cổng | Dịch vụ | Ghi chú |
|---|---|---|
| 5500 | Frontend | Backend chỉ cho phép (CORS) `http://localhost:5500` và `http://127.0.0.1:5500` |
| 3000 | Backend | `API_BASE` trong `frontend/js/config.js` trỏ tới `http://localhost:3000/api` |
| 5432 | Supabase Session pooler | Kết nối có SSL (`sslmode=require`) |

## 4. Biến môi trường của backend (`backend/.env`)

| Biến | Bắt buộc | Mặc định | Ý nghĩa |
|---|---|---|---|
| `POSTGRES_HOST` | Có | | Máy chủ database |
| `POSTGRES_PORT` | | `5432` | |
| `POSTGRES_DB` | | `postgres` | |
| `POSTGRES_USER` | Có | | Supabase có dạng `postgres.<mã-project>` |
| `POSTGRES_PASSWORD` | Có | | |
| `POSTGRES_SSLMODE` | | `require` | `disable` khi dùng PostgreSQL trên máy |
| `JWT_SECRET` | Có | | Khóa ký token đăng nhập |
| `JWT_EXPIRE_DAYS` | | `7` | Hạn token |
| `CORS_ORIGINS` | | `["http://localhost:5500","http://127.0.0.1:5500"]` | Địa chỉ frontend được gọi API |

Mẫu: `backend/.env.example`. Giá trị thật hỏi trưởng nhóm, không gửi qua kênh công khai và không commit.

## 5. Giới hạn đã biết

- Pool kết nối tối đa 5, hợp với gói miễn phí của Supabase. Nhiều người dùng cùng lúc thì nâng `max_size` trong `backend/app/core/db.py`.
- Cả nhóm dùng chung một database Supabase: dữ liệu ai tạo khi chạy thử thì người khác cũng thấy.
- Chưa có môi trường công khai, nên chưa có HTTPS và tên miền.
