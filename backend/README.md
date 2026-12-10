# Backend (FastAPI)

Backend viết bằng Python + FastAPI, dùng database PostgreSQL trên Supabase.
Các API làm theo **mục 8 "API spec chi tiết"** trong doc sprint: Sprint 1 (8.1–8.8) và Sprint 2 (8.9–8.18).

**Danh sách đủ 23 API kèm mọi mã lỗi và câu thông báo: [docs/api-sprint2.md](../docs/api-sprint2.md).**

## Cài đặt (làm một lần)

Cần Python 3.11 trở lên. Chạy trong thư mục `backend/`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env      # rồi mở .env điền thông tin DB và JWT_SECRET
```

Windows: thay `.venv/bin/` bằng `.venv\Scripts\`.

## Chạy server

```bash
.venv/bin/uvicorn app.main:app --port 3000 --reload
```

- Server chạy ở `http://localhost:3000`. Frontend (`frontend/js/config.js`) đang gọi `http://localhost:3000/api`.
- `--reload`: sửa code là server tự khởi động lại.
- Kiểm tra nhanh: mở http://localhost:3000/api/health. Thấy `{"status":"ok","database":"ok"}` là server và DB đều ổn.
- **Thử API trên trình duyệt:** mở http://localhost:3000/docs. Trang này liệt kê mọi API và có nút "Try it out" để gửi request thử.
  Với API cần đăng nhập: gọi `POST /api/auth/login`, copy `token`, bấm nút **Authorize** ở đầu trang rồi dán token vào.

CORS cho phép frontend chạy bằng Live Server ở `http://localhost:5500` và `http://127.0.0.1:5500`.

## Tạo dữ liệu mẫu

```bash
.venv/bin/python -m scripts.seed_demo
```

Tạo 4 tài khoản (mật khẩu chung `matkhau123`, mỗi tài khoản một salt riêng), 5 bài đăng và luồng trao nhận mẫu
để thấy đủ trạng thái Sprint 2:

| Bài | Chủ bài | Tình huống |
|---|---|---|
| Áo khoác mùa đông | `a@gmail.com` | `c` xin nhận, đang chờ duyệt |
| Chuột máy tính Logitech | `c@gmail.com` | `b` xin nhận, bị từ chối |
| Nồi cơm điện mini | `a@gmail.com` | `b` được chấp nhận, đang bàn giao (bài `reserved`) |
| Bàn học gấp gọn | `b@gmail.com` | `c` đã nhận xong (bài `given`, có trong lịch sử) |
| Giáo trình Giải tích | `b@gmail.com` | chưa có ai xin |

Chạy lại không bị trùng: tài khoản đã có thì bỏ qua, luồng trao nhận chỉ tạo cho bài mẫu chưa có yêu cầu nào.
DB phải đã có bảng Sprint 2 và danh mục (xem [database/README.md](../database/README.md)).

## Chạy test

```bash
.venv/bin/python -m pytest -q
```

Test dùng database trong `.env` nhưng **không đụng dữ liệu thật**: mỗi lần chạy, test tạo một schema Postgres riêng
(`pytest_<thời gian>_<mã>`), dựng bảng từ chính `database/schema.sql`, chạy xong thì xóa cả schema.
Nhờ vậy test kiểm tra luôn file SQL của repo. Schema còn sót do lần chạy bị dừng giữa chừng sẽ được dọn ở lần chạy sau.

| File | Kiểm tra |
|---|---|
| `tests/test_api.py` | API Sprint 1 (đã cập nhật luật Sprint 2), CORS, format lỗi |
| `tests/test_sprint2.py` | 14 API mới, luật chuyển trạng thái, 2 tình huống bấm cùng lúc |
| `tests/test_admin.py` | Feature 14: quyền admin, khóa tài khoản, ẩn bài, danh mục, ẩn đánh giá, bấm cùng lúc |
| `tests/test_reviews.py` | Feature 12: gửi đánh giá, lượt chờ, đánh giá đã gửi, hồ sơ công khai, bấm gửi 2 lần cùng lúc |
| `tests/test_seed.py` | `scripts/seed_demo.py` chạy 2 lần vẫn đúng |
| `tests/test_docs.py` | mọi câu thông báo trong `docs/api-sprint2.md`, `docs/api-sprint3-reviews.md` đều có thật |

## Cấu trúc

Chia theo nhóm chức năng như doc gợi ý. Mỗi nhóm gồm:
`router.py` (định nghĩa API) → `service.py` (nghiệp vụ, kiểm tra quyền) → `repository.py` (câu lệnh SQL), và `schemas.py` (dữ liệu vào/ra).

```
backend/
├── app/
│   ├── main.py            # tạo app, CORS, gắn các router, /api/health
│   ├── core/
│   │   ├── config.py      # đọc .env
│   │   ├── db.py          # pool kết nối Postgres
│   │   ├── errors.py      # đưa mọi lỗi về format { message, errors } (spec 8.3)
│   │   ├── security.py    # băm mật khẩu bcrypt, tạo/đọc JWT
│   │   └── schemas.py     # CamelModel (snake_case <-> camelCase), phân trang dùng chung
│   ├── auth/              # đăng ký, đăng nhập, dependency get_current_user
│   ├── users/             # /api/users/me: xem, sửa hồ sơ, bài của tôi
│   ├── categories/        # GET /api/categories
│   ├── posts/             # /api/posts: danh sách, chi tiết, tạo, sửa, xóa
│   ├── receive_requests/  # gửi, hủy, xem, chấp nhận, từ chối yêu cầu nhận đồ
│   ├── notifications/     # thông báo (Sprint 3)
│   ├── admin/             # /api/admin: người dùng, bài đăng, danh mục, đánh giá (Feature 14, chỉ admin)
│   └── handovers/         # xem, liên hệ, cập nhật, hoàn thành, hủy bàn giao, lịch sử
├── scripts/seed_demo.py   # tạo tài khoản, bài đăng và luồng trao nhận mẫu
└── tests/                 # test toàn bộ API theo spec
```

## Hai người bấm cùng lúc thì sao?

Các thao tác đổi trạng thái (chấp nhận, hoàn thành, hủy bàn giao, xóa bài) chạy trong **transaction** và
**khóa dòng của bài** (`SELECT ... FOR UPDATE`) trước khi kiểm tra. Thao tác thứ hai trên cùng bài phải chờ
thao tác đầu xong, rồi mới kiểm tra lại trạng thái, nên nhận 409 thay vì làm sai luật.
Thứ tự khóa luôn là **bài → yêu cầu/bàn giao** để không bị deadlock.
Database còn có ràng buộc chặn thêm một lớp (mỗi bài tối đa 1 yêu cầu `accepted` và 1 bàn giao đang chạy,
mỗi người 1 yêu cầu còn hiệu lực cho mỗi bài). Test có chạy song song thật 2 tình huống này.

## Những điểm spec chưa nói rõ, backend đang xử lý thế nào

| Chỗ chưa rõ | Backend đang làm | Sửa ở đâu nếu nhóm chốt khác |
|---|---|---|
| Ai được sửa/xóa bài | Chỉ chủ bài, admin cũng không (chức năng admin để Sprint 3) | `posts/service.py` |
| Luật xóa bài (Sprint 2, doc 8.17) | `given`/`reserved`/còn yêu cầu `pending` thì 409. Chưa từng có yêu cầu thì xóa hẳn, từng có thì ẩn (`deleted_at`) | `posts/service.py`, `delete_post` |
| PATCH bài gửi `status` | 409, dù giá trị là gì (kể cả `null`). Trạng thái bài chỉ đổi qua xét duyệt và bàn giao | `posts/service.py`, `update_post` |
| PATCH gửi `imageUrl` rỗng hoặc `null` | Xóa ảnh khỏi bài | `posts/schemas.py` |
| `page`, `limit` sai (Sprint 2) | 400, không tự điều chỉnh. `limit` tối đa 50 | `core/schemas.py`, `ListQuery` |
| `/api/posts/abc` (id không phải số) | 404, giống bài không tồn tại | `core/errors.py` |
| PATCH hồ sơ gửi `id`, `role`, `password` | Bỏ qua, không báo lỗi (giống đăng ký bỏ qua `role`) | `users/schemas.py` |
| Đổi email trong hồ sơ | Token cũ vẫn dùng được (token lưu id, không lưu email) | |
| Bị từ chối rồi xin lại cùng bài | 409, không gửi lại được. Yêu cầu đã **hủy** thì gửi lại được | `receive_requests/service.py` |
| Chủ bài hủy yêu cầu của người khác | 403: chủ bài dùng "Từ chối", chỉ người gửi mới "Hủy" | `receive_requests/service.py` |
| `meetingTime` không có múi giờ | 400, vì không biết là giờ nào. FE gửi dạng `...Z` | `handovers/schemas.py` |
| `meetingTime` trong quá khứ | 400 nếu đổi sang giờ mới trong quá khứ; gửi lại đúng giờ cũ thì vẫn nhận | `handovers/service.py` |
| Yêu cầu của bài đã ẩn | Vẫn hiện trong "Yêu cầu đã gửi" của người xin (giữ lịch sử) | `receive_requests/repository.py` |
| Người thường gọi `/api/admin/*` với dữ liệu sai | 403 trước, không kiểm tra dữ liệu hay id có tồn tại không | `auth/dependencies.py`, `require_admin` |
| Lý do ẩn bài dài làm thông báo quá 500 ký tự | Cắt bớt, thêm "…" (lý do đầy đủ vẫn lưu ở bài) | `admin/service.py` |
| Admin ẩn bài của chính mình | Không tự gửi thông báo (doc 8.21) | `admin/service.py` |
| Xem bàn giao của bài đã trao rồi bị ẩn | Hai bên vẫn xem được, vì lịch sử được giữ | `handovers/service.py` |
| Tham số lọc để trống (`?q=`) | Coi như không lọc | `posts/schemas.py` |
| Đăng nhập với email sai định dạng | 401 "Email hoặc mật khẩu không đúng" (spec chỉ báo 400 khi thiếu trường) | `auth/schemas.py` |
| Mật khẩu dài hơn 72 byte | 400, vì bcrypt chỉ dùng 72 byte đầu | `auth/schemas.py` |
