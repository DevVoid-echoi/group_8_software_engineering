# Database và tài khoản (DB + account)

## 1. Database

| Mục | Giá trị |
|---|---|
| Hệ quản trị | PostgreSQL trên Supabase |
| Kết nối | Supabase Session pooler, cổng 5432, SSL. Thông tin đăng nhập DB nằm trong `backend/.env` của từng thành viên, hỏi trưởng nhóm |
| Số bảng | 7 |
| File tạo mới | `database/init.sql` (= `schema.sql` + `seed.sql`) |
| File nâng cấp | `database/migrations/sprint2.sql`, `sprint3.sql`, `sprint3_reviews.sql` (chạy theo thứ tự, xem [deployment-guide.md](deployment-guide.md#2-dựng-database)) |

## 2. Các bảng

| Bảng | Lưu gì | Ràng buộc chính |
|---|---|---|
| `users` | Tài khoản: họ tên, email, mật khẩu đã băm bcrypt, SĐT, địa chỉ, `role` (`user`/`admin`), `status` (`active`/`locked`) | Email duy nhất, kiểm tra định dạng email và SĐT 10 số |
| `categories` | Danh mục đồ | Tên duy nhất |
| `posts` | Bài đăng: món đồ, `status` (`available`/`reserved`/`given`), `deleted_at` (chủ bài xóa), `hidden_at` (admin ẩn) | Tiêu đề 5–150 ký tự, mô tả tối đa 2000 |
| `receive_requests` | Yêu cầu nhận đồ: lời nhắn, cách nhận, `status` (`pending`/`accepted`/`rejected`/`cancelled`) | Mỗi người 1 yêu cầu còn hiệu lực cho mỗi bài; mỗi bài tối đa 1 yêu cầu được chấp nhận |
| `handovers` | Lượt bàn giao: thời gian, địa điểm, `status` (`pending`/`completed`/`cancelled`) | Mỗi bài tối đa 1 lượt đang chạy hoặc đã xong |
| `reviews` | Đánh giá 1–5 sao sau lượt bàn giao, `hidden_at` (admin ẩn) | Mỗi người 1 đánh giá cho mỗi lượt, không tự đánh giá; trigger `trg_reviews_rules` chặn đánh giá sai luật |
| `notifications` | Thông báo: loại, nội dung, đã đọc chưa | Thuộc về một người nhận |

Danh sách đầy đủ ràng buộc: `database/README.md` mục 5.

## 3. Dữ liệu ban đầu

- `seed.sql` (đã nằm trong `init.sql`): 5 danh mục **Sách vở, Quần áo, Đồ gia dụng, Đồ điện tử, Đồ dùng học tập**.
- Tài khoản và bài đăng mẫu **không** nằm trong file SQL mà tạo bằng `backend/scripts/seed_demo.py`,
  để mật khẩu được băm bcrypt thật, mỗi tài khoản một salt riêng.

## 4. Tài khoản

Tạo bằng `cd backend && .venv/bin/python -m scripts.seed_demo`. Mật khẩu chung: **`matkhau123`**.

| Email | Họ tên | Vai trò | Có sẵn để demo |
|---|---|---|---|
| `admin@gmail.com` | Quản Trị Viên | `admin` | Mục **Quản trị**: người dùng, bài đăng, danh mục, đánh giá |
| `a@gmail.com` | Nguyễn Văn A | `user` | Chủ bài "Áo khoác mùa đông" (có yêu cầu của C đang chờ duyệt) và "Nồi cơm điện mini 1.2L" (đang bàn giao cho B) |
| `b@gmail.com` | Trần Thị B | `user` | Chủ bài "Giáo trình Giải tích 1 và Đại số tuyến tính", "Bàn học gấp gọn gỗ thông" (đã trao cho C, đang chờ đánh giá C); người nhận nồi cơm; yêu cầu xin chuột bị từ chối |
| `c@gmail.com` | Lê Hoàng C | `user` | Chủ bài "Chuột máy tính có dây Logitech"; đã nhận bàn học, đang chờ đánh giá B |

Tạo thêm tài khoản:

- **Người dùng thường:** đăng ký ở trang `pages/register.html`. Đăng ký luôn tạo vai trò `user`.
- **Admin:** đăng ký như trên, rồi chạy trong Supabase SQL Editor:
  ```sql
  UPDATE users SET role = 'admin' WHERE email = '<email>';
  ```
  Có hiệu lực ngay, không cần đăng nhập lại (backend đọc vai trò từ database ở mỗi request).
- **Mở khóa tài khoản bị khóa:** đăng nhập admin → **Quản trị → Người dùng** → **Mở khóa**.

Lưu ý bảo mật: tài khoản mẫu dùng chung mật khẩu công khai, chỉ dành cho demo. Không dùng các tài khoản này nếu đưa hệ thống lên Internet.
