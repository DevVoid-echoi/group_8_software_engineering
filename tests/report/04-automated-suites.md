# Kết quả các bộ test tự động có sẵn trong repo

Đặc tả: [cases/03-integration-test-cases.md](../cases/03-integration-test-cases.md). Kết quả bộ test hệ thống ở
file riêng: [02-system-test-results.md](02-system-test-results.md).

## 1. Test tích hợp backend (pytest)

| Mục | Giá trị |
|---|---|
| Ngày chạy | 12/12/2026 |
| Mã nguồn | commit `84f65a5` (`main`) |
| Lệnh | `cd backend; $env:PYTHONUTF8="1"; .venv\Scripts\python -m pytest -q` |
| Môi trường | Windows 11, Python 3.12.10, pytest 9.2.0, PostgreSQL Supabase (schema `pytest_…` tạm, xóa khi xong) |
| Thời gian | 10 phút 55 giây |
| **Kết quả** | **78/78 đạt (100%)** |

| File | Số ca | Đạt |
|---|---|---|
| `test_api.py` | 28 | 28 |
| `test_sprint2.py` | 20 | 20 |
| `test_reviews.py` | 11 | 11 |
| `test_admin.py` | 17 | 17 |
| `test_docs.py` | 1 | 1 |
| `test_seed.py` | 1 | 1 |
| **Tổng** | **78** | **78** |

Kết quả cuối của lệnh:

```text
78 passed, 1 warning in 655.22s (0:10:55)
```

Cảnh báo duy nhất đến từ thư viện (`starlette.testclient` báo API sắp đổi), không phải lỗi của dự án.

CI trên GitHub Actions chạy cùng bộ này với PostgreSQL 16 mỗi lần push (`.github/workflows/ci.yml`, job `backend`).

## 2. Hợp đồng API của frontend

| Mục | Giá trị |
|---|---|
| Ngày chạy | 12/12/2026 |
| Lệnh | `cd frontend; npm run test:posts` |
| Môi trường | Node 24.18.0, không cần backend (phản hồi giả theo `apispec.md`) |
| **Kết quả** | **20/20 đạt** |

```text
  ✓ Categories use public GET /categories
  ✓ List uses documented pagination and preserves an empty response
  ✓ Page changes use the API page parameter
  ✓ Public detail preserves the post envelope
  ✓ Registration calls the real HTTP client
  ✓ Login reads token and user from the backend response
  ✓ Account request sends the shared Bearer token
  ✓ Create payload has numeric categoryId and excludes owner/status/empty image
  ✓ Create sends POST JSON and authentication
  ✓ PATCH never sends status (spec 8.17)
  ✓ PATCH sends only changed fields
  ✓ DELETE handles 204 without reading a body
  ✓ 400 preserves backend field validation errors
  ✓ 403 preserves the backend permission decision
  ✓ 404 stays an error instead of substituting data
  ✓ Network failure is reported without a fallback request
  ✓ 401 clears the expired account session
  ✓ Protected writes without a token do not make a request
  ✓ A legacy preview token is discarded before reaching the backend
  ✓ Form validation follows field limits and rejects unsafe image URLs
```

CI chạy bộ này mỗi lần push (job `frontend`).
