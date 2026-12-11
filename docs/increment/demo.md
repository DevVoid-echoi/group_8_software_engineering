# Link demo và tài khoản

## 1. Link

| Mục | Link |
|---|---|
| Mã nguồn | <https://github.com/DevVoid-echoi/group_8_software_engineering> |
| Bản chạy công khai | **Chưa có.** Hệ thống chạy trên máy theo [deployment-guide.md](deployment-guide.md); mục 8 của file đó ghi các việc cần làm để đưa lên Internet |
| Trang chủ khi chạy trên máy | <http://localhost:5500/> |
| Đăng nhập | <http://localhost:5500/pages/login.html> |
| Thử API (Swagger) | <http://localhost:3000/docs> |
| Kiểm tra server | <http://localhost:3000/api/health> |

## 2. Tài khoản demo

Mật khẩu chung **`matkhau123`**. Chi tiết dữ liệu sẵn có của từng tài khoản: [database-and-accounts.md](database-and-accounts.md#4-tài-khoản).

| Email | Vai trò |
|---|---|
| `admin@gmail.com` | Quản trị viên |
| `a@gmail.com` | Người dùng (chủ bài) |
| `b@gmail.com` | Người dùng |
| `c@gmail.com` | Người dùng |

Để demo song song hai vai, mở hai cửa sổ trình duyệt khác nhau (ví dụ một cửa sổ thường và một cửa sổ ẩn danh),
vì token đăng nhập lưu theo trình duyệt.

## 3. Kịch bản demo (khoảng 10 phút)

Chạy `seed_demo` trên database mới trước khi demo để dữ liệu đúng như dưới đây. Cả 12 bước đã chạy thử bằng trình duyệt tự động ngày 11/12/2026 trên database mới, đều cho đúng kết quả ghi ở cột "Thấy gì".

| # | Tài khoản | Thao tác | Thấy gì | US |
|---|---|---|---|---|
| 1 | Khách | Mở trang chủ, gõ "áo" vào ô tìm, chọn danh mục **Quần áo** | Chỉ còn bài "Áo khoác mùa đông"; bấm vào xem chi tiết | US04, US05, US7.1–7.5 |
| 2 | Khách | Đăng ký tài khoản mới rồi đăng nhập | Đăng ký xong chuyển sang đăng nhập, điền sẵn email | US01, US02 |
| 3 | Tài khoản mới | **+ Đăng đồ**, điền form | Bài mới ở đầu danh sách, trạng thái **Còn đồ** | US06 |
| 4 | C | Mở bài "Giáo trình Giải tích…" → **Xin xét duyệt nhận đồ**, chọn cách nhận, viết lời nhắn → **Gửi yêu cầu** | Báo gửi thành công; mục **Yêu cầu đã gửi** có yêu cầu **Chờ duyệt** | US8.1–8.3 |
| 5 | B | Chuông có thông báo mới → bấm | Mở danh sách yêu cầu của bài, thấy lời nhắn của C | US11.1, US9.1 |
| 6 | B | **Chấp nhận** yêu cầu của C | Bài chuyển **Đã giữ**, mở trang bàn giao có liên hệ của C | US9.2, US10.1 |
| 7 | B | Ghi thời gian, địa điểm → **Lưu thông tin** | C nhận thông báo thay đổi bàn giao, thấy liên hệ của B | US10.3, US10.2, US11.3 |
| 8 | B | **Đã bàn giao thành công** | Bài chuyển **Đã trao**; có trong **Lịch sử trao nhận** của B và C | US10.4, US10.5, US11.7 |
| 9 | C | Vào **Lịch sử trao nhận** → **Chờ đánh giá** → chấm 5 sao | B nhận thông báo; hồ sơ công khai của B có đánh giá mới | US12.1, US12.3, US12.5, US11.9 |
| 10 | Admin | **Quản trị → Bài đăng**, ẩn bài "Áo khoác mùa đông" kèm lý do | Bài biến khỏi trang chủ; A nhận thông báo kèm lý do; yêu cầu của C bị từ chối | US14.3, US14.4, US11.2 |
| 11 | Admin | **Quản trị → Người dùng**, khóa tài khoản A | A bị đăng xuất, đăng nhập lại báo "Tài khoản đã bị khóa"; mở khóa thì đăng nhập lại được | US14.1, US14.2 |
| 12 | Admin | **Quản trị → Danh mục**, thêm "Đồ chơi"; **Đánh giá**, ẩn một đánh giá | Danh mục mới có trong form đăng bài; đánh giá bị ẩn biến khỏi hồ sơ công khai | US14.5–14.7 |

Sau buổi demo, dữ liệu đã đổi. Muốn demo lại từ đầu, dựng lại database theo bước 2 và 5 của [deployment-guide.md](deployment-guide.md) (chỉ làm trên database dành riêng cho demo).
