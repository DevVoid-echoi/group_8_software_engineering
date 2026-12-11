# Thiết kế Cơ sở dữ liệu (PostgreSQL) - Sprint 1 + 2

Thư mục này chứa mã nguồn khởi tạo cơ sở dữ liệu và dữ liệu mẫu cho **Sprint 1 và Sprint 2**.

## 1. Danh sách các file
- **`schema.sql`**: Khởi tạo cấu trúc 5 bảng, các khóa ngoại, ràng buộc kiểm tra dữ liệu (`CHECK`), chỉ mục (`INDEX`) và `TRIGGER` tự động cập nhật `updated_at`.
  - Sprint 1: `users`, `categories`, `posts`.
  - Sprint 2 (doc 8.18): `posts.deleted_at` (bài bị ẩn), `receive_requests` (yêu cầu nhận đồ), `handovers` (lượt bàn giao).
- **`migrations/sprint2.sql`**: Nâng cấp DB **đang chạy Sprint 1 và có dữ liệu thật** lên Sprint 2. Chỉ thêm bảng/cột, không xóa dữ liệu, chạy lại nhiều lần vẫn an toàn (xem mục 4).
- **`seed.sql`**: Chứa 5 danh mục. Tài khoản và bài đăng mẫu **không** nằm ở đây mà được tạo bằng `backend/scripts/seed_demo.py` (xem mục 3).
- **`init.sql`**: File gộp cả `schema.sql` và `seed.sql` để chạy 1 lần duy nhất.

## 2. Hướng dẫn khởi chạy
### Cách 1: Dùng dòng lệnh `psql`
1. Tạo database (ví dụ tên là `giveaway_db`):
   ```bash
   createdb -U postgres giveaway_db
   ```
2. Chạy file `init.sql` (chạy 1 lần có cả bảng và dữ liệu mẫu):
   ```bash
   psql -U postgres -d giveaway_db -f init.sql
   ```
   *(Hoặc chạy lần lượt `schema.sql` rồi đến `seed.sql`)*.

### Cách 2: Dùng pgAdmin 4 hoặc DBeaver
1. Tạo database mới tên `giveaway_db`.
2. Mở **Query Tool** (pgAdmin 4) hoặc **SQL Editor** (DBeaver).
3. Mở file **`init.sql`** và nhấn **Execute / Run (F5)**.

## 3. Tài khoản mẫu để kiểm thử API & Frontend
Sau khi chạy `init.sql` (hoặc migration ở mục 4), tạo tài khoản, bài đăng và luồng trao nhận mẫu bằng backend (trong thư mục `backend/`):
```bash
.venv/bin/python -m scripts.seed_demo
```
Script băm mật khẩu bằng bcrypt giống lúc đăng ký thật, mỗi tài khoản một salt ngẫu nhiên. Chạy lại nhiều lần không bị trùng.

Mật khẩu chung (dùng cho `POST /api/auth/login`): **`matkhau123`**

| Họ tên | Email | Vai trò (`role`) |
| :--- | :--- | :-: |
| Quản Trị Viên | `admin@gmail.com` | `admin` |
| Trần Thị B | `b@gmail.com` | `user` |
| Nguyễn Văn A | `a@gmail.com` | `user` |
| Lê Hoàng C | `c@gmail.com` | `user` |

## 4. Nâng cấp DB Sprint 1 lên Sprint 2

DB tạo mới bằng `init.sql` đã có sẵn bảng Sprint 2. DB **đang chạy** (như Supabase của nhóm) thì **không chạy lại
`init.sql`** vì file đó xóa bảng cũ. Thay vào đó chạy migration:

1. Supabase → **SQL Editor** → **New query**.
2. Dán nội dung `migrations/sprint2.sql` → **Run**.
3. Kiểm tra: mục **Table Editor** có thêm `receive_requests`, `handovers`, và bảng `posts` có cột `deleted_at`.

Migration chạy trong 1 transaction: lỗi giữa chừng thì không thay đổi gì. Thay đổi dữ liệu duy nhất:
bài `reserved` chưa có người được chọn (do Sprint 1 cho đổi trạng thái bằng tay) được mở lại thành `available`,
nếu không chủ bài sẽ không sửa trạng thái hay xóa bài đó được nữa.

### Nâng cấp Sprint 2 lên Sprint 3

Chạy `migrations/sprint3.sql` theo cách tương tự, **trước khi** chạy backend mới (backend đọc cột `users.status`).
File thêm cột khóa tài khoản (`users`), cột ẩn bài (`posts`), bảng `reviews` và `notifications`.
DB đã chạy bản cũ của file này (chỉ có `notifications`) vẫn phải chạy lại.

Sau đó chạy tiếp `migrations/sprint3_reviews.sql` (luật đánh giá, Feature 12). File chỉ thêm hàm `check_review_rules()`
và trigger `trg_reviews_rules` trên bảng `reviews`, không đổi dữ liệu, chạy lại nhiều lần vẫn an toàn.

| Trigger `trg_reviews_rules` chặn | Câu báo lỗi (mã 23514) |
|---|---|
| Đánh giá lượt bàn giao còn `pending` | Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy |
| Người viết / người được đánh giá không phải người cho và người nhận của lượt đó | Chỉ người cho và người nhận của lượt bàn giao được đánh giá nhau |
| Sửa số sao, nhận xét, người viết, người được đánh giá của đánh giá đã gửi (admin vẫn ẩn/hiện được) | Đánh giá đã gửi không sửa được |

Cùng với `uq_reviews_handover_reviewer` (mỗi người đánh giá một lượt một lần), `chk_reviews_rating` (1–5 sao)
và `chk_reviews_not_self` (không tự đánh giá), luật đánh giá được giữ ở cả backend lẫn DB như các bảng Sprint 2.

## 5. Các ràng buộc Sprint 2 trong DB

Backend kiểm tra trước để trả lỗi rõ ràng, DB chặn thêm một lớp kể cả khi hai request tới cùng lúc:

| Ràng buộc | Ý nghĩa |
|---|---|
| `uq_requests_active_per_requester` | Mỗi người tối đa 1 yêu cầu `pending`/`accepted`/`rejected` cho mỗi bài (đã hủy thì gửi lại được) |
| `uq_requests_one_accepted_per_post` | Mỗi bài tối đa 1 yêu cầu được chấp nhận |
| `uq_handovers_active_per_post` | Mỗi bài tối đa 1 lượt bàn giao đang chạy hoặc đã xong |
| `handovers.request_id UNIQUE` | Mỗi yêu cầu tạo tối đa 1 lượt bàn giao |
| `fk_handovers_request_post` | `post_id` của bàn giao luôn khớp `post_id` của yêu cầu |
| `chk_requests_cancelled_by_status` | `cancelled_by` có giá trị khi và chỉ khi yêu cầu đã hủy |
| `chk_handovers_completed_at` | `completed_at` có giá trị khi và chỉ khi đã bàn giao xong |
| `ON DELETE RESTRICT` | Bài/người dùng đã có yêu cầu thì không xóa hẳn được, để giữ lịch sử |
