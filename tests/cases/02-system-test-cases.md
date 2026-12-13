# Test case hệ thống (chức năng, phân quyền, bảo mật, ràng buộc dữ liệu, E2E)

File này sinh tự động từ `tests/system/cases_*.py` bằng `run_system_tests.py --spec`, nên đặc tả luôn khớp
với bước kiểm tra tự động. Kết quả chạy: [02-system-test-results.md](../report/02-system-test-results.md).

Cột **Loại**: Chức năng, Phân quyền, Bảo mật, Ràng buộc dữ liệu, E2E. Cột **Ưu tiên**: Cao, Trung bình, Thấp.
Tất cả gọi API thật trên backend thật và PostgreSQL thật (schema tạm), không giả lập.

| Nhóm | Mã | Số ca |
|---|---|---|
| Quy ước chung của API | `CMN` | 6 |
| Tài khoản: đăng ký, đăng nhập, xem tài khoản | `AUTH` | 17 |
| Danh mục | `CAT` | 1 |
| Bài đăng và tìm kiếm | `POST` | 26 |
| F6 Hồ sơ cá nhân | `PRO` | 7 |
| F8 Yêu cầu nhận đồ | `REQ` | 13 |
| F9 Xét duyệt yêu cầu | `APR` | 10 |
| F10 Bàn giao | `HO` | 16 |
| F11 Thông báo | `NOTI` | 15 |
| F12 Đánh giá | `RVW` | 15 |
| F14 Quản trị | `ADM` | 17 |
| Ràng buộc database | `DB` | 8 |
| Kịch bản end-to-end | `E2E` | 4 |
| **Tổng** | | **155** |

## CMN: Quy ước chung của API (Sprint 1–3)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| CMN-01 | Chung | Kiểm tra server và kết nối database | – | 1. GET /api/health | 200, backend kết nối được database | Chức năng | Cao |
| CMN-02 | Chung | Gọi đường dẫn không tồn tại | – | 1. GET /api/khong-ton-tai | 404, message "Không tìm thấy dữ liệu" | Chức năng | Thấp |
| CMN-03 | Chung | Gọi sai phương thức HTTP | – | 1. DELETE /api/categories | 405, message "Phương thức không được hỗ trợ" | Chức năng | Thấp |
| CMN-04 | Chung | Gửi body không phải JSON hợp lệ | – | 1. POST /api/auth/login với body `{email:` (JSON hỏng) | 400, message "Dữ liệu không hợp lệ" | Chức năng | Trung bình |
| CMN-05 | Chung | Lỗi dữ liệu có đúng format { message, errors } | – | 1. POST /api/auth/register với body rỗng {} | 400, có message và errors theo từng trường fullName, email, password (spec 8.3) | Chức năng | Trung bình |
| CMN-06 | Chung | Mã không phải số trong đường dẫn | – | 1. GET /api/posts/abc | 404 "Không tìm thấy dữ liệu" (quy ước nhóm, không lộ lỗi kiểu dữ liệu) | Chức năng | Thấp |

## AUTH: Tài khoản: đăng ký, đăng nhập, xem tài khoản (Sprint 1)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| AUTH-01 | US01 | Đăng ký thành công | Email chưa có trong hệ thống | 1. POST /api/auth/register {fullName, email, password ≥ 8 ký tự, phone, address} | 201, trả user có role = user, không có mật khẩu hay passwordHash | Chức năng | Cao |
| AUTH-02 | US01 | Đăng ký trùng email (khác hoa thường) | Đã có tài khoản email x@example.com | 1. POST /api/auth/register với email X@EXAMPLE.COM | 409, message "Email đã được sử dụng" | Chức năng | Cao |
| AUTH-03 | US01 | Đăng ký thiếu trường bắt buộc | – | 1. POST /api/auth/register chỉ có email | 400, errors có fullName và password | Chức năng | Trung bình |
| AUTH-04 | US01 | Mật khẩu ngắn hơn 8 ký tự | – | 1. POST /api/auth/register với password = 1234567 | 400, lỗi ở trường password | Chức năng | Trung bình |
| AUTH-05 | US01 | Mật khẩu dài quá 72 byte (giới hạn bcrypt) | – | 1. POST /api/auth/register với password 73 ký tự | 400, errors.password = "Mật khẩu quá dài (tối đa 72 ký tự không dấu)" | Chức năng | Thấp |
| AUTH-06 | US01 | Email sai định dạng và số điện thoại sai | – | 1. POST /api/auth/register với email = abc, phone = 123 | 400, errors.email và errors.phone = "Số điện thoại phải gồm đúng 10 chữ số" | Chức năng | Trung bình |
| AUTH-07 | US01 | Họ tên chỉ có 1 ký tự | – | 1. POST /api/auth/register với fullName = A | 400, lỗi ở trường fullName (2–100 ký tự) | Chức năng | Thấp |
| AUTH-08 | US02 | Đăng nhập thành công | Đã có tài khoản | 1. POST /api/auth/login {email, password đúng} | 200, trả token JWT và user; dùng token gọi GET /api/users/me được 200 | Chức năng | Cao |
| AUTH-09 | US02 | Đăng nhập sai mật khẩu | – | 1. POST /api/auth/login với mật khẩu sai | 401, message "Email hoặc mật khẩu không đúng" | Chức năng | Cao |
| AUTH-10 | US02 | Đăng nhập email chưa đăng ký | – | 1. POST /api/auth/login với email không tồn tại | 401, cùng câu thông báo như sai mật khẩu (không lộ email nào đã đăng ký) | Bảo mật | Cao |
| AUTH-11 | US02 | Đăng nhập thiếu trường | – | 1. POST /api/auth/login {email: ''} | 400, lỗi ở email và password | Chức năng | Trung bình |
| AUTH-12 | US03 | Xem tài khoản khi chưa đăng nhập | – | 1. GET /api/users/me không gửi token | 401 | Phân quyền | Cao |
| AUTH-13 | US03 | Token sai hoặc bị sửa | – | 1. GET /api/users/me với token = abc.def.ghi | 401, message "Phiên đăng nhập không hợp lệ hoặc đã hết hạn" | Bảo mật | Cao |
| AUTH-14 | US01 | Mật khẩu lưu dạng băm bcrypt | Vừa đăng ký một tài khoản | 1. Đọc cột password_hash trong bảng users | Bắt đầu bằng $2b$, không chứa mật khẩu gốc | Bảo mật | Cao |
| AUTH-15 | US03 | Token thật nhưng đã hết hạn | Token ký đúng secret của server, exp sớm hơn hiện tại 1 giây | 1. GET /api/users/me với token còn hạn (đối chứng)<br>2. GET /api/users/me với token đã hết hạn | Token còn hạn: 200. Token hết hạn: 401 "Phiên đăng nhập không hợp lệ hoặc đã hết hạn" | Bảo mật | Cao |
| AUTH-16 | US03, US14.1 | Sửa nội dung token để mạo danh người khác hoặc lên admin | Có token thật của A | 1. Đổi sub trong token sang id của B, role thành admin, giữ nguyên chữ ký<br>2. GET /api/users/me<br>3. GET /api/admin/users | Cả hai 401 "Phiên đăng nhập không hợp lệ hoặc đã hết hạn": chữ ký không khớp nội dung | Bảo mật | Cao |
| AUTH-17 | US03 | Token ký bằng secret khác hoặc không có chữ ký | – | 1. GET /api/users/me với token ký bằng secret khác<br>2. GET /api/users/me với token alg = none, không có chữ ký | Cả hai 401 "Phiên đăng nhập không hợp lệ hoặc đã hết hạn" | Bảo mật | Cao |

## CAT: Danh mục (Sprint 1)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| CAT-01 | US06, US7.2 | Lấy danh sách danh mục | – | 1. GET /api/categories | 200, có 5 danh mục mẫu (Sách vở, Quần áo, Đồ gia dụng, Đồ điện tử, Đồ dùng học tập) | Chức năng | Cao |

## POST: Bài đăng và tìm kiếm (Sprint 1–2)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| POST-01 | US06 | Đăng bài thành công | Đã đăng nhập | 1. POST /api/posts {title, categoryId, description, itemCondition, location, imageUrl} | 201, bài có status = available, owner là người đăng | Chức năng | Cao |
| POST-02 | US06 | Đăng bài khi chưa đăng nhập | – | 1. POST /api/posts không gửi token | 401 | Phân quyền | Cao |
| POST-03 | US06 | Tên món đồ ngắn hơn 5 ký tự | – | 1. POST /api/posts với title = Áo | 400, lỗi ở trường title | Chức năng | Trung bình |
| POST-04 | US06 | Danh mục không tồn tại | – | 1. POST /api/posts với categoryId = 9999 | 400, lỗi ở trường categoryId | Chức năng | Trung bình |
| POST-05 | US06 | Link ảnh không phải http/https | – | 1. POST /api/posts với imageUrl = javascript:alert(1) | 400, errors.imageUrl = "Link ảnh phải bắt đầu bằng http:// hoặc https://" | Bảo mật | Cao |
| POST-06 | US06 | Tình trạng món đồ ngoài danh sách | – | 1. POST /api/posts với itemCondition = broken | 400, lỗi ở trường itemCondition | Chức năng | Thấp |
| POST-07 | US04 | Xem danh sách bài có phân trang | Có ít nhất 3 bài đăng | 1. GET /api/posts?page=1&limit=2 | 200, data có tối đa 2 bài, pagination có page, limit, total, totalPages; bài mới nhất đứng đầu | Chức năng | Cao |
| POST-08 | US04 | Tham số phân trang sai | – | 1. GET /api/posts?page=0<br>2. GET /api/posts?limit=51 | Cả hai 400: "Số trang phải là số nguyên từ 1 trở lên", "Số mục mỗi trang phải là số nguyên từ 1 đến 50" | Chức năng | Trung bình |
| POST-09 | US05, US7.5 | Xem chi tiết bài đăng | – | 1. GET /api/posts/:id | 200, có mô tả, tình trạng, khu vực, danh mục, chủ bài (không có email/SĐT chủ bài) | Chức năng | Cao |
| POST-10 | US05 | Xem chi tiết bài không tồn tại | – | 1. GET /api/posts/999999 | 404, message "Không tìm thấy bài đăng" | Chức năng | Trung bình |
| POST-11 | US7.1 | Tìm theo từ khóa, không phân biệt hoa thường | – | 1. Tạo bài tiêu đề chứa 'Quạt Điện Senko'<br>2. GET /api/posts?q=quạt điện | 200, kết quả có bài vừa tạo, mọi bài trong kết quả đều chứa từ khóa | Chức năng | Cao |
| POST-12 | US7.2 | Lọc theo danh mục | – | 1. GET /api/posts?categoryId=1 | 200, mọi bài có category.id = 1 | Chức năng | Cao |
| POST-13 | US7.3 | Lọc theo khu vực | – | 1. Tạo bài ở 'Thanh Xuân, Hà Nội'<br>2. GET /api/posts?location=thanh xuân | 200, mọi bài có location chứa 'Thanh Xuân' | Chức năng | Cao |
| POST-14 | US7.4 | Lọc theo trạng thái và giá trị trạng thái sai | – | 1. GET /api/posts?status=reserved<br>2. GET /api/posts?status=abc | Lần 1: 200, mọi bài đều reserved. Lần 2: 400 lỗi ở trường status | Chức năng | Cao |
| POST-15 | US7.1 | Từ khóa chứa ký tự SQL đặc biệt | – | 1. GET /api/posts?q=' OR 1=1 --<br>2. GET /api/posts?q=100% | 200, không lỗi 500, không trả về toàn bộ bài (từ khóa được xử lý như chữ thường) | Bảo mật | Cao |
| POST-16 | US07 | Chủ bài sửa bài | – | 1. PATCH /api/posts/:id {title mới, location mới} | 200, chỉ 2 trường đó đổi, trường khác giữ nguyên | Chức năng | Cao |
| POST-17 | US07 | Người khác sửa bài | – | 1. Người B gọi PATCH /api/posts/:id của người A | 403, message "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình" | Phân quyền | Cao |
| POST-18 | US07 | Sửa bài với giá trị null hoặc rỗng | – | 1. PATCH /api/posts/:id {title: null}<br>2. PATCH /api/posts/:id {description: '   '} | Cả hai 400, bài không đổi | Chức năng | Trung bình |
| POST-19 | US09 | Không cho đổi trạng thái bài bằng tay | – | 1. PATCH /api/posts/:id {status: given} | 409, message "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn giao" | Chức năng | Cao |
| POST-20 | US08 | Xóa bài chưa có yêu cầu | – | 1. DELETE /api/posts/:id<br>2. GET /api/posts/:id | 204, sau đó xem chi tiết trả 404 | Chức năng | Cao |
| POST-21 | US08 | Xóa bài đang có yêu cầu chờ duyệt | – | 1. Người B gửi yêu cầu<br>2. Chủ bài DELETE /api/posts/:id | 409, "Bài đăng đang có yêu cầu chờ duyệt, hãy xử lý các yêu cầu trước khi xóa" | Chức năng | Cao |
| POST-22 | US08 | Xóa bài đang giữ cho người nhận | – | 1. Chủ bài chấp nhận yêu cầu (bài reserved)<br>2. DELETE /api/posts/:id | 409, "Món đồ đang được giữ cho người nhận, hãy hủy bàn giao trước khi xóa" | Chức năng | Cao |
| POST-23 | US08 | Xóa bài đã trao | – | 1. Bàn giao hoàn thành (bài given)<br>2. DELETE /api/posts/:id | 409, "Không thể xóa bài đăng đã trao để giữ lịch sử" | Chức năng | Cao |
| POST-24 | US08 | Người khác xóa bài | – | 1. Người B gọi DELETE /api/posts/:id của người A | 403 | Phân quyền | Cao |
| POST-25 | US08 | Xóa bài có yêu cầu đã xử lý xong là xóa mềm | Bài có một yêu cầu đã bị từ chối | 1. Chủ bài DELETE /api/posts/:id<br>2. Đọc bảng posts | 204; bản ghi còn trong DB với deleted_at khác null (giữ lịch sử yêu cầu) | Ràng buộc dữ liệu | Trung bình |
| POST-26 | US06 | Nội dung có thẻ HTML được lưu nguyên dạng chữ | – | 1. POST /api/posts với title = <b>Áo</b><script>x</script><br>2. GET /api/posts/:id | 201; API trả nguyên chuỗi, không chạy mã (giao diện hiển thị dạng chữ, xem UI-POST-07) | Bảo mật | Trung bình |

## PRO: F6 Hồ sơ cá nhân (Sprint 2)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| PRO-01 | US6.1 | Xem hồ sơ cá nhân | – | 1. GET /api/users/me | 200, có họ tên, email, SĐT, địa chỉ, vai trò; không có passwordHash | Chức năng | Cao |
| PRO-02 | US6.2 | Cập nhật một phần thông tin | – | 1. PATCH /api/users/me {phone: 0911222333} | 200, phone đổi, họ tên và email giữ nguyên | Chức năng | Cao |
| PRO-03 | US6.2 | Xóa số điện thoại bằng chuỗi rỗng | Tài khoản đang có SĐT | 1. PATCH /api/users/me {phone: ''} | 200, phone = null | Chức năng | Thấp |
| PRO-04 | US6.2 | Cập nhật dữ liệu sai | – | 1. PATCH /api/users/me {phone: 12ab}<br>2. PATCH /api/users/me {fullName: null} | Cả hai 400, lỗi đúng trường | Chức năng | Trung bình |
| PRO-05 | US6.2 | Đổi sang email người khác đang dùng | – | 1. PATCH /api/users/me {email: email của B} | 409, "Email đã được sử dụng" | Chức năng | Cao |
| PRO-06 | US6.2 | Đổi email rồi đăng nhập bằng email mới | – | 1. PATCH /api/users/me {email mới}<br>2. POST /api/auth/login bằng email cũ<br>3. POST /api/auth/login bằng email mới | Email cũ 401; email mới 200 | Chức năng | Cao |
| PRO-07 | US6.3 | Xem bài đăng của mình, có lọc trạng thái | Người A có 1 bài available và 1 bài reserved; người khác có bài riêng | 1. GET /api/users/me/posts<br>2. GET /api/users/me/posts?status=reserved | Lần 1: đúng 2 bài của A. Lần 2: chỉ bài reserved | Chức năng | Cao |

## REQ: F8 Yêu cầu nhận đồ (Sprint 2)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| REQ-01 | US8.1, US8.2 | Gửi yêu cầu nhận đồ kèm lời nhắn | Bài của A đang available; B đã đăng nhập | 1. B: POST /api/posts/:id/requests {receiveMethod: direct, message} | 201, status = pending, lưu đúng lời nhắn và hình thức nhận | Chức năng | Cao |
| REQ-02 | US8.1 | Gửi yêu cầu thiếu hình thức nhận | – | 1. POST /api/posts/:id/requests {} | 400, errors.receiveMethod = "Vui lòng chọn hình thức nhận" | Chức năng | Trung bình |
| REQ-03 | US8.2 | Lời nhắn dài quá 1000 ký tự | – | 1. POST /api/posts/:id/requests với message 1001 ký tự | 400, lỗi ở trường message | Chức năng | Thấp |
| REQ-04 | US8.1 | Xin nhận đồ của chính mình | – | 1. Chủ bài gửi yêu cầu cho bài của mình | 403, "Bạn không thể xin nhận món đồ của chính mình" | Phân quyền | Cao |
| REQ-05 | US8.1 | Gửi yêu cầu lần hai khi yêu cầu cũ còn chờ | – | 1. B gửi yêu cầu<br>2. B gửi lại yêu cầu cho cùng bài | 409, "Bạn đã gửi yêu cầu nhận món đồ này" | Chức năng | Cao |
| REQ-06 | US8.1 | Gửi yêu cầu cho bài đang được giữ | – | 1. Bài đã reserved cho B<br>2. C gửi yêu cầu | 409, "Món đồ không còn ở trạng thái có thể nhận" | Chức năng | Cao |
| REQ-07 | US8.1 | Gửi yêu cầu cho bài không tồn tại | – | 1. POST /api/posts/999999/requests | 404, "Không tìm thấy bài đăng" | Chức năng | Thấp |
| REQ-08 | US8.1 | Gửi lại sau khi bị từ chối | – | 1. A từ chối yêu cầu của B<br>2. B gửi lại yêu cầu | 409, "Yêu cầu nhận món đồ này của bạn đã bị từ chối nên không gửi lại được" | Chức năng | Cao |
| REQ-09 | US8.3, US8.5 | Xem yêu cầu đã gửi và kết quả xét duyệt | B có 1 yêu cầu chờ và 1 yêu cầu bị từ chối kèm lý do | 1. GET /api/users/me/requests<br>2. GET /api/users/me/requests?status=rejected | Lần 1: 2 yêu cầu. Lần 2: 1 yêu cầu có rejectionReason đúng lý do | Chức năng | Cao |
| REQ-10 | US8.4 | Hủy yêu cầu đang chờ | – | 1. B: PATCH /api/requests/:id/cancel | 200, status = cancelled, cancelledBy = requester | Chức năng | Cao |
| REQ-11 | US8.4 | Hủy yêu cầu của người khác | – | 1. C hủy yêu cầu của B | 403, "Bạn chỉ có thể hủy yêu cầu do mình gửi" | Phân quyền | Cao |
| REQ-12 | US8.4 | Hủy yêu cầu đã được chấp nhận | – | 1. Yêu cầu của B đã accepted<br>2. B: PATCH /api/requests/:id/cancel | 409, "Chỉ hủy được yêu cầu đang chờ duyệt" (muốn thôi thì hủy bàn giao) | Chức năng | Cao |
| REQ-13 | US8.1, US8.4 | Gửi lại sau khi tự hủy | – | 1. B hủy yêu cầu<br>2. B gửi yêu cầu mới cho cùng bài | 201, yêu cầu mới ở trạng thái pending | Chức năng | Trung bình |

## APR: F9 Xét duyệt yêu cầu (Sprint 2)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| APR-01 | US9.1 | Chủ bài xem danh sách yêu cầu của bài | Bài của A có 2 yêu cầu của B và C | 1. A: GET /api/posts/:id/requests | 200, đủ 2 yêu cầu kèm lời nhắn, không có SĐT/email người gửi | Chức năng | Cao |
| APR-02 | US9.1 | Người khác xem yêu cầu của bài | – | 1. B: GET /api/posts/:id/requests (bài của A) | 403, "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này" | Phân quyền | Cao |
| APR-03 | US9.2 | Chấp nhận một yêu cầu | Bài có yêu cầu của B và C | 1. A: PATCH /api/requests/:id/accept (yêu cầu của B) | 200; yêu cầu B accepted; bài reserved; tạo bàn giao pending; yêu cầu C vẫn pending | Chức năng | Cao |
| APR-04 | US9.2 | Chấp nhận yêu cầu thứ hai khi bài đã giữ | – | 1. A chấp nhận yêu cầu B<br>2. A chấp nhận tiếp yêu cầu C | 409, "Món đồ không còn ở trạng thái có thể nhận" | Chức năng | Cao |
| APR-05 | US9.2 | Người không phải chủ bài chấp nhận yêu cầu | – | 1. C: PATCH /api/requests/:id/accept (bài của A) | 403 | Phân quyền | Cao |
| APR-06 | US9.3 | Từ chối yêu cầu kèm lý do | – | 1. A: PATCH /api/requests/:id/reject {reason} | 200, status = rejected, rejectionReason đúng | Chức năng | Cao |
| APR-07 | US9.3 | Từ chối yêu cầu đã xử lý | – | 1. A từ chối yêu cầu<br>2. A từ chối lại lần nữa | 409, "Yêu cầu này không còn ở trạng thái chờ duyệt" | Chức năng | Trung bình |
| APR-08 | US9.2 | Xét duyệt yêu cầu không tồn tại | – | 1. PATCH /api/requests/999999/accept | 404, "Không tìm thấy yêu cầu nhận đồ" | Chức năng | Thấp |
| APR-09 | US9.4 | Người cho hủy việc giữ đồ | – | 1. A: PATCH /api/handovers/:id/cancel | 200; bàn giao cancelled; yêu cầu B cancelled (cancelledBy = owner); bài về available | Chức năng | Cao |
| APR-10 | US9.4 | Hủy bàn giao xong, chấp nhận người khác | Bài có yêu cầu của B (đã chấp nhận) và C (đang chờ) | 1. A hủy bàn giao với B<br>2. A chấp nhận yêu cầu C | 200, bàn giao mới cho C ở trạng thái pending | Chức năng | Cao |

## HO: F10 Bàn giao (Sprint 2)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| HO-01 | US10.3 | Hai bên xem lượt bàn giao của bài | – | 1. A và B: GET /api/posts/:id/handover | Cả hai 200, cùng một lượt bàn giao pending | Chức năng | Cao |
| HO-02 | US10.3 | Người ngoài xem lượt bàn giao | – | 1. C: GET /api/posts/:id/handover | 403, "Chỉ chủ bài và người nhận được chọn mới xem được lượt bàn giao này" | Phân quyền | Cao |
| HO-03 | US10.3 | Xem bàn giao của bài chưa chấp nhận ai | – | 1. A: GET /api/posts/:id/handover (bài chưa có bàn giao) | 404, "Bài đăng này chưa có lượt bàn giao" | Chức năng | Thấp |
| HO-04 | US10.1, US10.2 | Hai bên xem liên hệ của nhau | A (có SĐT) cho, B (có SĐT) nhận | 1. A: GET /api/handovers/:id/contact<br>2. B: GET /api/handovers/:id/contact | A thấy email, SĐT của B; B thấy email, SĐT của A | Chức năng | Cao |
| HO-05 | US10.1 | Người ngoài xem liên hệ | – | 1. C: GET /api/handovers/:id/contact | 403, không lộ liên hệ | Bảo mật | Cao |
| HO-06 | US10.3 | Người cho cập nhật thời gian, địa điểm | – | 1. A: PATCH /api/handovers/:id {meetingTime (tương lai, có múi giờ), meetingLocation} | 200, lưu đúng thời gian và địa điểm | Chức năng | Cao |
| HO-07 | US10.3 | Người nhận cập nhật thông tin bàn giao | – | 1. B: PATCH /api/handovers/:id | 403, "Chỉ chủ bài được cập nhật thông tin bàn giao" | Phân quyền | Cao |
| HO-08 | US10.3 | Thời gian hẹn ở quá khứ hoặc thiếu múi giờ | – | 1. PATCH {meetingTime: 2020-01-01T08:00:00Z}<br>2. PATCH {meetingTime: 2030-01-01T08:00:00} | Cả hai 400 ở trường meetingTime: "Thời gian không được ở trong quá khứ" / yêu cầu ISO 8601 có múi giờ | Chức năng | Trung bình |
| HO-09 | US10.3 | Xóa địa điểm đã ghi bằng null | – | 1. PATCH /api/handovers/:id {meetingLocation: null} | 400 (đã ghi thì không đặt lại về null) | Chức năng | Thấp |
| HO-10 | US10.4 | Xác nhận đã bàn giao | Bài còn yêu cầu của C đang chờ | 1. A: PATCH /api/handovers/:id/complete | 200; bàn giao completed; bài given; yêu cầu của C tự bị từ chối với lý do "Món đồ đã được trao" | Chức năng | Cao |
| HO-11 | US10.4 | Người nhận tự xác nhận đã bàn giao | – | 1. B: PATCH /api/handovers/:id/complete | 403, "Chỉ chủ bài được xác nhận đã bàn giao" | Phân quyền | Cao |
| HO-12 | US10.4, US9.4 | Thao tác trên bàn giao đã kết thúc | – | 1. A xác nhận hoàn thành<br>2. A xác nhận lại<br>3. B hủy bàn giao | Cả hai lần sau 409, "Lượt bàn giao không còn ở trạng thái chờ bàn giao" | Chức năng | Cao |
| HO-13 | US9.4 | Người ngoài hủy bàn giao | – | 1. C: PATCH /api/handovers/:id/cancel | 403, "Chỉ chủ bài và người nhận được chọn mới hủy được lượt bàn giao này" | Phân quyền | Cao |
| HO-14 | US9.4 | Người nhận hủy bàn giao | – | 1. B: PATCH /api/handovers/:id/cancel | 200, cancelledBy = requester, bài về available | Chức năng | Trung bình |
| HO-15 | US10.5 | Xem lịch sử trao nhận theo vai trò | A đã cho 1 món (hoàn thành), đã nhận 1 món (hoàn thành); 1 lượt khác của A đang chờ | 1. A: GET /api/users/me/handovers<br>2. ?role=giver<br>3. ?role=receiver | Lần 1: 2 lượt (chỉ lượt completed). role=giver: 1 lượt; role=receiver: 1 lượt, có partner đúng | Chức năng | Cao |
| HO-16 | US10.3 | Lượt bàn giao không tồn tại | – | 1. GET /api/handovers/999999/contact | 404, "Không tìm thấy lượt bàn giao" | Chức năng | Thấp |

## NOTI: F11 Thông báo (Sprint 3)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| NOTI-01 | US11.1 | Chủ bài nhận thông báo khi có yêu cầu mới | – | 1. B gửi yêu cầu cho bài của A<br>2. A: GET /api/users/me/notifications | Có thông báo request_received, nội dung "<tên B> muốn nhận "<tên bài>"", chưa đọc | Chức năng | Cao |
| NOTI-02 | US11.2 | Người gửi nhận thông báo được chấp nhận | – | 1. A chấp nhận yêu cầu của B<br>2. B xem thông báo | request_accepted: "Yêu cầu nhận "<tên bài>" của bạn đã được chấp nhận", có handoverId | Chức năng | Cao |
| NOTI-03 | US11.2 | Người gửi nhận thông báo bị từ chối kèm lý do | – | 1. A từ chối yêu cầu của B với lý do<br>2. B xem thông báo | request_rejected: "Yêu cầu nhận "<tên bài>" đã bị từ chối. Lý do: <lý do>" | Chức năng | Cao |
| NOTI-04 | US11.3 | Người nhận được báo khi thông tin bàn giao đổi | – | 1. A cập nhật địa điểm bàn giao<br>2. B xem thông báo | handover_updated, nội dung có địa điểm mới; A không tự nhận thông báo của mình | Chức năng | Cao |
| NOTI-05 | US11.7 | Thông báo khi bàn giao hoàn thành | – | 1. A xác nhận đã bàn giao<br>2. B xem thông báo | handover_completed: "Bàn giao "<tên bài>" đã hoàn thành. Hãy đánh giá người cho!" | Chức năng | Cao |
| NOTI-06 | US11.7 | Thông báo khi bàn giao bị hủy | – | 1. B hủy bàn giao<br>2. A xem thông báo | handover_cancelled: "<tên B> đã hủy bàn giao "<tên bài>"" | Chức năng | Cao |
| NOTI-07 | US11.8 | Chủ bài được báo khi yêu cầu bị hủy | – | 1. B hủy yêu cầu đang chờ<br>2. A xem thông báo | request_cancelled: "<tên B> đã hủy yêu cầu nhận "<tên bài>"" | Chức năng | Cao |
| NOTI-08 | US11.2 | Yêu cầu còn chờ bị từ chối tự động khi đồ đã trao | Bài có yêu cầu của B (được chấp nhận) và C (đang chờ) | 1. A xác nhận đã bàn giao cho B<br>2. C xem thông báo | C nhận request_rejected với lý do "Món đồ đã được trao" | Chức năng | Cao |
| NOTI-09 | US11.4 | Xem danh sách, số chưa đọc và lọc theo đã đọc | B có 2 thông báo chưa đọc | 1. B: GET /api/users/me/notifications<br>2. GET /api/users/me/notifications/unread-count<br>3. GET /api/users/me/notifications?isRead=false | Danh sách mới nhất trước, unreadCount = 2 ở cả hai API; lọc isRead=false trả đúng 2 | Chức năng | Cao |
| NOTI-10 | US11.5, US11.6 | Đánh dấu một thông báo đã đọc | – | 1. B: PATCH /api/notifications/:id/read<br>2. GET unread-count | 200, isRead = true, có readAt; số chưa đọc giảm 1 | Chức năng | Cao |
| NOTI-11 | US11.5 | Đánh dấu tất cả đã đọc | B có 2 thông báo chưa đọc | 1. B: PATCH /api/notifications/read-all | 200, updated = 2, số chưa đọc về 0 | Chức năng | Cao |
| NOTI-12 | US11.5 | Đánh dấu thông báo của người khác | – | 1. C: PATCH /api/notifications/:id/read (thông báo của B) | 403, "Bạn không có quyền thao tác với thông báo này" | Phân quyền | Cao |
| NOTI-13 | US11.5 | Thông báo không tồn tại và tham số lọc sai | – | 1. PATCH /api/notifications/999999/read<br>2. GET /api/users/me/notifications?isRead=abc | 404 "Không tìm thấy thông báo"; 400 "isRead phải là true hoặc false" | Chức năng | Thấp |
| NOTI-14 | US11.4 | Xem thông báo khi chưa đăng nhập | – | 1. GET /api/users/me/notifications không token | 401 | Phân quyền | Trung bình |
| NOTI-15 | US11.3 | Giờ hẹn trong thông báo đổi bàn giao là giờ Việt Nam (BUG-02) | Server chạy múi giờ UTC, như máy chủ cloud, Docker, CI (bộ chạy tự giả lập trên macOS, Linux) | 1. A đặt lịch bàn giao 06:30 sáng giờ Việt Nam (giờ UTC là 23:30 hôm trước)<br>2. B xem thông báo | handover_updated ghi "06:30 <ngày theo giờ Việt Nam>", không ghi "23:30 <hôm trước>" | Chức năng | Cao |

## RVW: F12 Đánh giá (Sprint 3)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| RVW-01 | US12.1 | Người nhận đánh giá người cho | Bàn giao A → B đã hoàn thành | 1. B: POST /api/handovers/:id/reviews {rating: 5, comment} | 201, reviewee là A, revieweeRole = giver; A nhận thông báo review_received | Chức năng | Cao |
| RVW-02 | US12.2 | Người cho đánh giá người nhận | – | 1. A: POST /api/handovers/:id/reviews {rating: 4} | 201, reviewee là B, revieweeRole = receiver | Chức năng | Cao |
| RVW-03 | US12.1 | Đánh giá khi bàn giao chưa kết thúc | – | 1. B đánh giá lượt bàn giao đang pending | 409, "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy" | Chức năng | Cao |
| RVW-04 | US12.1 | Đánh giá sau khi bàn giao bị hủy | – | 1. B hủy bàn giao<br>2. A đánh giá B 2 sao | 201 (lượt đã hủy vẫn được đánh giá) | Chức năng | Trung bình |
| RVW-05 | US12.1 | Người ngoài đánh giá lượt trao nhận | – | 1. C: POST /api/handovers/:id/reviews | 403, "Chỉ người cho và người nhận của lượt trao nhận này mới được đánh giá" | Phân quyền | Cao |
| RVW-06 | US12.1 | Đánh giá hai lần cùng một lượt | – | 1. B đánh giá<br>2. B đánh giá lại | 409, "Bạn đã đánh giá lượt trao nhận này" | Chức năng | Cao |
| RVW-07 | US12.1 | Số sao ngoài khoảng 1–5 hoặc sai kiểu | – | 1. rating = 0<br>2. rating = 6<br>3. rating = "5"<br>4. rating = 4.5 | Cả 4 lần 400, errors.rating = "Số sao phải là số nguyên từ 1 đến 5" | Chức năng | Trung bình |
| RVW-08 | US12.1 | Nhận xét dài quá 1000 ký tự | – | 1. comment 1001 ký tự | 400, lỗi ở trường comment | Chức năng | Thấp |
| RVW-09 | US12.5 | Danh sách chờ đánh giá | – | 1. B: GET /api/users/me/reviews/pending<br>2. B đánh giá<br>3. Xem lại danh sách chờ | Lần 1 có lượt vừa xong (partner = A, role = receiver); sau khi đánh giá thì lượt đó biến mất | Chức năng | Cao |
| RVW-10 | US12.4 | Xem lại đánh giá đã gửi | – | 1. B đánh giá A<br>2. B: GET /api/users/me/reviews | 200, có đánh giá vừa gửi với đúng số sao và nhận xét | Chức năng | Cao |
| RVW-11 | US12.3 | Xem hồ sơ công khai và điểm trung bình | A được đánh giá 5 sao (vai người cho) và 4 sao (vai người nhận) | 1. C: GET /api/users/:idA | 200; average = 4.5, count = 2, distribution đúng; givenCount = 1, receivedCount = 1; không có email, SĐT, địa chỉ | Chức năng | Cao |
| RVW-12 | US12.3 | Lọc đánh giá nhận được theo vai trò và số sao | – | 1. GET /api/users/:idA/reviews?role=giver<br>2. ?rating=4 | Mỗi lần chỉ trả đánh giá khớp điều kiện | Chức năng | Cao |
| RVW-13 | US12.3 | Hồ sơ người dùng không tồn tại | – | 1. GET /api/users/999999<br>2. GET /api/users/0 | Cả hai 404 "Không tìm thấy người dùng" | Chức năng | Thấp |
| RVW-14 | US11.9 | Thông báo khi có đánh giá mới | – | 1. B đánh giá A 5 sao<br>2. A xem thông báo | review_received: "<tên B> đã đánh giá bạn 5 sao" | Chức năng | Cao |
| RVW-15 | US12.1 | Database chặn sửa đánh giá đã gửi | – | 1. UPDATE reviews SET rating = 1 trực tiếp trong DB | Trigger trg_reviews_rules báo lỗi "Đánh giá đã gửi không sửa được" | Ràng buộc dữ liệu | Cao |

## ADM: F14 Quản trị (Sprint 3)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| ADM-01 | US14.1 | Người dùng thường gọi API quản trị | – | 1. User thường: GET /api/admin/users<br>2. Không token: GET /api/admin/users | 403 "Bạn không có quyền quản trị"; 401 | Phân quyền | Cao |
| ADM-02 | US14.1 | Admin xem và tìm người dùng | – | 1. Admin: GET /api/admin/users?q=<email><br>2. ?status=locked | 200; tìm đúng người, có status, postCount; lọc locked chỉ trả tài khoản bị khóa | Chức năng | Cao |
| ADM-03 | US14.2 | Khóa tài khoản | – | 1. Admin: PATCH /api/admin/users/:id/lock {reason}<br>2. Người bị khóa đăng nhập<br>3. Người bị khóa dùng token cũ gọi GET /api/users/me | 200 status = locked, lockReason đúng; đăng nhập 403 "Tài khoản đã bị khóa"; token cũ 403 cùng câu | Chức năng | Cao |
| ADM-04 | US14.2 | Bài của tài khoản bị khóa tạm ẩn | – | 1. A có bài đăng<br>2. Admin khóa A<br>3. GET /api/posts<br>4. Admin mở khóa A<br>5. GET /api/posts | Khi khóa: bài không có trong danh sách công khai. Mở khóa: bài hiện lại | Chức năng | Cao |
| ADM-05 | US14.2 | Khóa chính mình hoặc admin khác | – | 1. Admin khóa chính mình<br>2. Admin khóa admin khác | 403 "Bạn không thể khóa tài khoản của chính mình"; 403 "Không thể khóa tài khoản quản trị viên" | Phân quyền | Cao |
| ADM-06 | US14.2 | Khóa thiếu lý do, khóa lần hai, mở khóa tài khoản đang mở | – | 1. lock {reason: ''}<br>2. lock 2 lần<br>3. unlock tài khoản đang active | 400 lỗi reason; 409 "Tài khoản này đang bị khóa"; 409 "Tài khoản này đang không bị khóa" | Chức năng | Trung bình |
| ADM-07 | US14.2 | Mở khóa thì đăng nhập lại được | – | 1. Admin khóa rồi mở khóa A<br>2. A đăng nhập | Mở khóa 200, status = active, lockReason = null; đăng nhập 200 | Chức năng | Cao |
| ADM-08 | US14.2 | Bên nhận vẫn hủy được bàn giao khi chủ bài bị khóa | – | 1. Bàn giao A → B đang chờ<br>2. Admin khóa A<br>3. B hủy bàn giao | 200, bàn giao cancelled | Chức năng | Trung bình |
| ADM-09 | US14.3 | Admin xem mọi bài, kể cả đã xóa | – | 1. A đăng rồi xóa một bài<br>2. Admin: GET /api/admin/posts?visibility=deleted<br>3. GET /api/admin/posts/:id | Bài đã xóa có trong danh sách với visibility = deleted; xem chi tiết 200 | Chức năng | Cao |
| ADM-10 | US14.4 | Ẩn bài đăng vi phạm | Bài của A có yêu cầu đang chờ của B | 1. Admin: PATCH /api/admin/posts/:id/hide {reason}<br>2. GET /api/posts/:id<br>3. A và B xem thông báo | 200; công khai 404; yêu cầu B rejected ("Bài đăng đã bị quản trị viên ẩn"); A nhận post_hidden kèm lý do, B nhận request_rejected | Chức năng | Cao |
| ADM-11 | US14.4 | Ẩn bài đang bàn giao, đã ẩn hoặc đã xóa | – | 1. Ẩn bài reserved<br>2. Ẩn bài đã ẩn | 409 "Bài đăng đang được bàn giao, hãy chờ bàn giao xong hoặc bị hủy rồi mới ẩn"; 409 "Bài đăng này đang bị ẩn" | Chức năng | Cao |
| ADM-12 | US14.4 | Hiện lại bài đã ẩn | – | 1. Admin ẩn rồi hiện lại bài<br>2. GET /api/posts/:id<br>3. A xem thông báo<br>4. Hiện lại lần nữa | 200; công khai xem được; A nhận post_restored; lần hai 409 "Bài đăng này đang không bị ẩn" | Chức năng | Cao |
| ADM-13 | US14.5 | Thêm danh mục | – | 1. POST /api/admin/categories {name: Đồ chơi <mã>}<br>2. Thêm lại tên viết HOA<br>3. Thêm tên rỗng | 201 và có trong GET /api/categories; 409 "Danh mục đã tồn tại"; 400 | Chức năng | Cao |
| ADM-14 | US14.5 | Đổi tên danh mục | – | 1. PATCH /api/admin/categories/:id {name mới}<br>2. Xem bài thuộc danh mục<br>3. Đổi sang tên trùng danh mục khác<br>4. Đổi danh mục không tồn tại | 200 và bài hiện tên mới; 409 khi trùng; 404 khi không tồn tại | Chức năng | Cao |
| ADM-15 | US14.6, US14.7 | Ẩn đánh giá: biến khỏi hồ sơ công khai, điểm tính lại | A có 2 đánh giá: 5 sao và 1 sao | 1. Admin: GET /api/admin/reviews?revieweeId=A<br>2. Ẩn đánh giá 1 sao<br>3. Xem hồ sơ A<br>4. Người viết xem đánh giá đã gửi | Danh sách admin có 2 đánh giá; sau khi ẩn: hồ sơ A average = 5.0, count = 1; người viết vẫn thấy (isHidden = true) | Chức năng | Cao |
| ADM-16 | US14.7 | Hiện lại đánh giá và các lỗi trạng thái | – | 1. Ẩn đánh giá 2 lần<br>2. Hiện lại<br>3. Hiện lại lần nữa<br>4. Ẩn đánh giá không tồn tại | 409 "Đánh giá này đang bị ẩn"; 200; 409 "Đánh giá này đang không bị ẩn"; 404 "Không tìm thấy đánh giá" | Chức năng | Trung bình |
| ADM-17 | US14.1 | Đổi quyền trong database có hiệu lực ngay với token cũ | Quyền chỉ đổi được bằng SQL (không có API đổi quyền) | 1. Admin X gọi GET /api/admin/users<br>2. UPDATE users SET role = 'user' cho X; X dùng token cũ gọi lại<br>3. User Y (token ghi role user) gọi GET /api/admin/users<br>4. UPDATE role = 'admin' cho Y; Y gọi lại bằng token cũ | 200; 403 "Bạn không có quyền quản trị"; 403; 200: backend đọc quyền từ database, không đọc từ token | Phân quyền | Cao |

## DB: Ràng buộc database (Sprint 1–3)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| DB-01 | US01 | Database chặn trùng email và sai định dạng | – | 1. INSERT users trùng email đã có<br>2. INSERT users với email = abc | Cả hai bị từ chối (UNIQUE, chk_users_email_format) | Ràng buộc dữ liệu | Cao |
| DB-02 | US06 | Database chặn bài sai dữ liệu | – | 1. INSERT posts với title 3 ký tự<br>2. INSERT posts với status = sold | Cả hai bị từ chối (chk_posts_title_length, chk_posts_status) | Ràng buộc dữ liệu | Cao |
| DB-03 | US14.5 | Không xóa được danh mục đang có bài | – | 1. DELETE FROM categories WHERE id = <danh mục có bài> | Bị từ chối (ON DELETE RESTRICT), bài không mất danh mục | Ràng buộc dữ liệu | Cao |
| DB-04 | US8.1 | Mỗi người chỉ một yêu cầu còn hiệu lực cho mỗi bài | B đã có yêu cầu pending cho bài | 1. INSERT thêm receive_requests pending của B cho cùng bài | Bị từ chối (uq_requests_active_per_requester) | Ràng buộc dữ liệu | Cao |
| DB-05 | US9.2 | Mỗi bài tối đa một yêu cầu được chấp nhận | Bài đã có yêu cầu accepted | 1. UPDATE yêu cầu pending khác của bài sang accepted | Bị từ chối (uq_requests_one_accepted_per_post) | Ràng buộc dữ liệu | Cao |
| DB-06 | US10.4 | Trạng thái bàn giao và thời điểm hoàn thành phải khớp | – | 1. UPDATE handovers SET status = 'completed' nhưng completed_at vẫn null | Bị từ chối (chk_handovers_completed_at) | Ràng buộc dữ liệu | Cao |
| DB-07 | US12.1 | Database chặn đánh giá sai luật | – | 1. INSERT reviews cho lượt bàn giao còn pending<br>2. INSERT reviews tự đánh giá mình<br>3. INSERT reviews do người ngoài viết | Cả ba bị từ chối (trigger trg_reviews_rules, chk_reviews_not_self) | Ràng buộc dữ liệu | Cao |
| DB-08 | US14.2 | Khóa tài khoản phải có thời điểm khóa | – | 1. UPDATE users SET status = 'locked' nhưng locked_at null | Bị từ chối (chk_users_locked_at) | Ràng buộc dữ liệu | Trung bình |

## E2E: Kịch bản end-to-end (Sprint 1–3)

| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |
|---|---|---|---|---|---|---|---|
| E2E-01 | US01, 02, 06, 8.1, 9.2, 10.1–10.5, 11.1–11.7, 12.1–12.5 | Một vòng trao tặng trọn vẹn | – | 1. A, B đăng ký và đăng nhập<br>2. A đăng bài<br>3. B tìm bài theo từ khóa, gửi yêu cầu kèm lời nhắn<br>4. A nhận thông báo, xem yêu cầu, chấp nhận<br>5. A ghi thời gian, địa điểm; B nhận thông báo và xem liên hệ của A<br>6. A xác nhận đã bàn giao<br>7. B và A đánh giá nhau<br>8. Xem lịch sử và hồ sơ công khai | Mọi bước thành công; bài given; lịch sử 2 bên có lượt này; hồ sơ A 5 sao, B 4 sao; không còn lượt chờ đánh giá | E2E | Cao |
| E2E-02 | US8.1, 9.2, 9.4, 10.4, 11.7, 12.1 | Người nhận bỏ cuộc, đồ được trao cho người khác | – | 1. B và C cùng xin một món của A<br>2. A chấp nhận B<br>3. B hủy bàn giao<br>4. A chấp nhận C và hoàn thành<br>5. A đánh giá B (lượt đã hủy) 2 sao | Bài về available rồi sang given cho C; lịch sử A chỉ có lượt với C; A vẫn đánh giá được B | E2E | Cao |
| E2E-03 | US14.3, 14.4, 11.2, 8.5 | Kiểm duyệt bài vi phạm | – | 1. A đăng bài, B và C xin nhận<br>2. Admin ẩn bài kèm lý do<br>3. B, C xem yêu cầu đã gửi; A xem thông báo<br>4. Admin hiện lại bài<br>5. B thử gửi lại yêu cầu | Bài biến khỏi trang chủ; yêu cầu của B, C bị từ chối kèm lý do; A được báo; hiện lại thì bài về trang chủ nhưng yêu cầu cũ vẫn rejected | E2E | Cao |
| E2E-04 | US14.1, 14.2, 02, 9.4 | Khóa tài khoản đang có giao dịch dở | – | 1. A đang bàn giao cho B<br>2. Admin tìm A và khóa<br>3. A gọi API bằng token cũ, rồi đăng nhập lại<br>4. B hủy bàn giao<br>5. Admin mở khóa, A đăng nhập | A bị chặn ngay (403) cả token cũ lẫn đăng nhập mới; B vẫn hủy được; mở khóa thì A đăng nhập bình thường | E2E | Cao |
