# Increment cuối: hồ sơ bàn giao

Bộ tài liệu cho mục **11. Increment cuối** của checklist nhóm 8 (website trao tặng đồ cũ **Cho & Nhận**).
Số liệu kiểm tra trên nhánh `main` sau khi merge Feature 12 (PR #13, commit `1a967d3`; mã nguồn giống hệt commit `7e6f392` của nhánh `feat/reviews`) ngày 11/12/2026.

| Mục trong checklist | File | Tóm tắt |
|---|---|---|
| Traceability matrix | [traceability-matrix.md](traceability-matrix.md) | 52 US → API → backend → frontend → test |
| Deployment Guide | [deployment-guide.md](deployment-guide.md) | Dựng database, cấu hình, chạy, dữ liệu mẫu, xử lý lỗi |
| Source code + Build | [source-and-build.md](source-and-build.md), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | Cấu trúc mã, thư viện, lệnh build, kết quả test, CI |
| Môi trường Deploy | [deploy-environment.md](deploy-environment.md) | Các môi trường, phiên bản, cổng, biến môi trường |
| DB + account | [database-and-accounts.md](database-and-accounts.md) | 7 bảng, file SQL, tài khoản mẫu, cách tạo admin |
| Link demo + account | [demo.md](demo.md) | Link, tài khoản, kịch bản demo 12 bước |

## Điền vào checklist

| Đầu mục | Số lượng yêu cầu | Đã hoàn thành | Tỷ lệ | Ghi chú | Link sản phẩm |
|---|---|---|---|---|---|
| Traceability matrix | 1 | 1 | 100% | Ma trận 52 US (Sprint 1: 9, Sprint 2: 22, Sprint 3: 21) nối tới 44 API, hàm backend, 14 trang và 78 test tự động. 44/52 US có test tự động; 8 US thông báo (US11.1–11.8) mới kiểm thử tay | `docs/increment/traceability-matrix.md` |
| Deployment Guide | 1 | 1 | 100% | Hướng dẫn dựng từ đầu: Supabase/PostgreSQL (`init.sql` hoặc 3 migration), `backend/.env`, `start.sh`/`start.bat`, `seed_demo`, kiểm tra sau triển khai, xử lý lỗi, các bước đưa lên Internet | `docs/increment/deployment-guide.md`; `README.md`; `start.sh`; `start.bat` |
| Source code + Build | 1 | 1 | 100% | Frontend HTML/CSS/JS thuần + backend FastAPI (9 nhóm API, 44 API) + PostgreSQL. Build: `pip install -r requirements.txt`; test 78/78 backend, 20/20 frontend. CI GitHub Actions chạy cả hai bộ test | `docs/increment/source-and-build.md`; `.github/workflows/ci.yml`; `backend/requirements.txt` |
| Môi trường Deploy | 1 | 1 | 100% | Chạy trên máy: frontend :5500, backend :3000, database Supabase (SSL :5432); test trên schema tạm; CI trên PostgreSQL 16 của GitHub. Chưa có môi trường công khai | `docs/increment/deploy-environment.md`; `backend/.env.example` |
| DB + account | 1 | 1 | 100% | 7 bảng (`database/init.sql`, migration Sprint 2–3); 4 tài khoản mẫu `admin@`, `a@`, `b@`, `c@gmail.com`, mật khẩu `matkhau123`, tạo bằng `seed_demo.py` | `docs/increment/database-and-accounts.md`; `database/`; `backend/scripts/seed_demo.py` |
| Link demo + account | 1 | 0 | 0% | Chưa có link công khai; demo chạy trên máy ở `http://localhost:5500`, tài khoản như trên, kịch bản demo 12 bước đã chạy thử | `docs/increment/demo.md`; <https://github.com/DevVoid-echoi/group_8_software_engineering> |

## Việc còn lại trước khi nộp

Đã xong: Feature 12 đã merge vào `main` (PR #13); Supabase của nhóm đã chạy đủ migration, kể cả
`sprint3_reviews.sql` (đã có trigger `trg_reviews_rules`, kiểm tra ngày 11/12/2026).

1. Merge pull request chứa bộ tài liệu này và `.github/workflows/ci.yml` vào `main`, kiểm tra CI chạy đạt ở tab **Actions**.
2. Nếu thầy yêu cầu link công khai: làm theo mục 8 của [deployment-guide.md](deployment-guide.md), rồi điền link vào [demo.md](demo.md) và checklist.
3. Có thể viết thêm test cho US11.1–11.8 (thông báo) để ma trận truy vết đủ 52/52 US có test tự động.
