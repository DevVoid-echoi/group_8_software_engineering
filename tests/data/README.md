# Dữ liệu kiểm thử (Test data)

Có hai loại dữ liệu:

1. **Dữ liệu mẫu cố định**, dùng cho test giao diện và demo: có sẵn tên, mật khẩu, bài đăng và các luồng ở đủ
   mọi trạng thái, ai cũng dựng lại được giống hệt.
2. **Dữ liệu sinh khi chạy**, dùng cho test tự động: mỗi test case tự tạo người dùng, bài, yêu cầu riêng với tên
   ngẫu nhiên, nên các ca không dẫm lên nhau và chạy lại bao nhiêu lần cũng được.

Cả hai đều nằm trong một **schema PostgreSQL riêng**, không đụng vào dữ liệu chung của nhóm.

## 1. Dữ liệu mẫu cố định

Nguồn: [database/seed.sql](../../database/seed.sql) (danh mục) và
[backend/scripts/seed_demo.py](../../backend/scripts/seed_demo.py) (tài khoản, bài, luồng). Script tự băm mật khẩu
bằng bcrypt; chạy lại không tạo trùng (đã có test `test_seed.py` kiểm điều này).

### Tài khoản

Mật khẩu chung: `matkhau123`. Chỉ dùng trên máy và database thử, không dùng cho môi trường công khai.

| Mã | Họ tên | Email | SĐT | Khu vực | Vai trò | Dùng để kiểm |
|---|---|---|---|---|---|---|
| 1 | Quản Trị Viên | admin@gmail.com | 0901234567 | Đống Đa, Hà Nội | admin | Mọi chức năng quản trị |
| 2 | Trần Thị B | b@gmail.com | 0987654321 | Cầu Giấy, Hà Nội | user | Người cho có bài được xin; người nhận đang bàn giao |
| 3 | Nguyễn Văn A | a@gmail.com | 0912345678 | Hai Bà Trưng, Hà Nội | user | Chủ bài có yêu cầu chờ, đang bàn giao; tài khoản để khóa |
| 4 | Lê Hoàng C | c@gmail.com | *(trống)* | Thanh Xuân, Hà Nội | user | Người xin nhận; tài khoản thiếu SĐT (kiểm hiển thị trường rỗng) |

### Danh mục

Sách vở, Quần áo, Đồ gia dụng, Đồ điện tử, Đồ dùng học tập.

### Bài đăng và luồng có sẵn

Mỗi bài được dựng sẵn ở một trạng thái khác nhau để test giao diện không phải tự làm lại từng bước.

| Bài | Chủ bài | Danh mục | Tình trạng | Ảnh | Luồng có sẵn | Trạng thái sau khi dựng |
|---|---|---|---|---|---|---|
| Áo khoác mùa đông | A | Quần áo | Đã dùng | Có | C xin, đang chờ | Còn đồ, 1 yêu cầu chờ |
| Giáo trình Giải tích 1 và Đại số tuyến tính | B | Sách vở | Như mới | Có | – | Còn đồ |
| Nồi cơm điện mini 1.2L | A | Đồ gia dụng | Đã dùng | Có | B xin, A đã chấp nhận | Đã giữ, đang bàn giao |
| Chuột máy tính có dây Logitech | C | Đồ điện tử | Mới | Có | B xin, C từ chối | Còn đồ, 1 yêu cầu bị từ chối |
| Bàn học gấp gọn gỗ thông | B | Đồ dùng học tập | Như mới | **Không** | C xin, đã bàn giao xong | Đã trao, chờ hai bên đánh giá |

### Dữ liệu biên dùng khi test giao diện

| Trường | Giá trị thử | Mong đợi |
|---|---|---|
| Tiêu đề bài | *(trống)* | "Tên món đồ cần từ 5 đến 150 ký tự." |
| Tiêu đề bài | `<b>Quạt bàn</b><img src=x onerror=alert(1)>` | Hiện nguyên văn, không chạy script |
| Link ảnh | `javascript:alert(1)` | "Link ảnh phải bắt đầu bằng http:// hoặc https://." |
| SĐT | `12ab` | "Số điện thoại phải gồm đúng 10 chữ số" |
| Email đăng ký | b@gmail.com (đã có) | "Email đã được sử dụng" |
| Nhập lại mật khẩu | khác mật khẩu | "Mật khẩu nhập lại không khớp" |
| Lý do ẩn, khóa | *(trống)* | "Vui lòng nhập lý do" |
| Tên danh mục | `đỒ CHƠI` khi đã có "Đồ chơi" | "Danh mục đã tồn tại" |
| Khu vực tìm kiếm | Đà Nẵng | "Không tìm thấy bài phù hợp" |
| Token | sửa chữ ký | Chuyển sang đăng nhập, "Phiên đăng nhập đã hết hạn…" |

### Cách dựng

```powershell
# trên một database hoặc schema riêng, KHÔNG phải dữ liệu chung của nhóm
psql "<chuỗi kết nối tới database thử>" -f database/schema.sql -f database/seed.sql
cd backend
$env:PYTHONUTF8 = "1"; .venv\Scripts\python scripts\seed_demo.py
```

## 2. Dữ liệu sinh khi chạy test tự động

### Test hệ thống (`tests/system`)

| Dữ liệu | Cách sinh | Ví dụ |
|---|---|---|
| Schema | `system_<số giây epoch>_<6 ký tự ngẫu nhiên>`, dựng từ `schema.sql` + `seed.sql`, xóa khi xong | `system_1797085871_989b97` |
| Người dùng | `Ctx.user()` đăng ký qua API rồi đăng nhập; vai trò admin đặt bằng SQL | `sys-3f9c0e1a2b4d@example.com`, mật khẩu `matkhau-test-123` |
| Bài đăng | `Ctx.post_payload()`, tiêu đề có hậu tố ngẫu nhiên; từng ca ghi đè trường cần thử | `Áo khoác test 9e1c22ab` |
| Yêu cầu, bàn giao | `Ctx.send_request()`, `Ctx.accepted()`, `Ctx.completed()` đi qua đúng API như người dùng thật | – |
| Thời gian bàn giao | 3 ngày sau lúc chạy, UTC; ca kiểm lỗi dùng thời điểm đã qua và chuỗi không có múi giờ | – |
| Danh mục mới | Tên có hậu tố ngẫu nhiên để chạy lại không trùng | `Đồ chơi a1b2c3` |

Giá trị biên dùng trong các ca: mật khẩu 7 ký tự và 73 byte; họ tên 1 ký tự; tiêu đề 2 ký tự ("Áo"); lời nhắn và nhận xét
1001 ký tự; `page=0`, `limit=51`; số sao `0`, `6`, `"5"`, `4.5`; từ khóa `' OR 1=1 --`; mã không phải số `abc`.

### Test tích hợp backend (`backend/tests`)

`conftest.py` tạo schema `pytest_…` cho mỗi lần chạy, dữ liệu sinh trong từng test, xóa schema khi xong.

### Test hợp đồng frontend

Không cần database: dùng phản hồi giả đúng theo `apispec.md`, viết sẵn trong
`frontend/posts/tests/api-contract.test.mjs`.

## 3. Bảo vệ dữ liệu thật

- Không commit `backend/.env` (chứa chuỗi kết nối Supabase).
- Bộ chạy test đặt `search_path` về schema tạm trước khi dựng bảng, và xóa schema khi xong, kể cả khi test lỗi.
- Tài khoản và mật khẩu ở trên chỉ là dữ liệu thử, không phải tài khoản thật của ai.
