# Kết quả chạy test case hệ thống

File này do `tests/system/run_system_tests.py` ghi ra sau mỗi lần chạy. Đặc tả từng ca:
[02-system-test-cases.md](../cases/02-system-test-cases.md). Nhật ký từng lời gọi API:
[evidence/system-test-run.log](evidence/system-test-run.log).

| Mục | Giá trị |
|---|---|
| Thời điểm chạy | 13/12/2026 23:10 → 23:22 (12 phút 49 giây) |
| Mã nguồn | commit `fefd0e1` |
| Môi trường | Backend FastAPI chạy trong tiến trình (TestClient), PostgreSQL Supabase, schema tạm xóa sau khi chạy |
| Phạm vi | Toàn bộ |
| Số lời gọi API | 1103 |
| **Kết quả** | **155/155 đạt** (100%) |

## Theo nhóm chức năng

| Nhóm | Số ca | Đạt | Không đạt | Lỗi khi chạy |
|---|---|---|---|---|
| CMN: Quy ước chung của API | 6 | 6 | 0 | 0 |
| AUTH: Tài khoản: đăng ký, đăng nhập, xem tài khoản | 17 | 17 | 0 | 0 |
| CAT: Danh mục | 1 | 1 | 0 | 0 |
| POST: Bài đăng và tìm kiếm | 26 | 26 | 0 | 0 |
| PRO: F6 Hồ sơ cá nhân | 7 | 7 | 0 | 0 |
| REQ: F8 Yêu cầu nhận đồ | 13 | 13 | 0 | 0 |
| APR: F9 Xét duyệt yêu cầu | 10 | 10 | 0 | 0 |
| HO: F10 Bàn giao | 16 | 16 | 0 | 0 |
| NOTI: F11 Thông báo | 15 | 15 | 0 | 0 |
| RVW: F12 Đánh giá | 15 | 15 | 0 | 0 |
| ADM: F14 Quản trị | 17 | 17 | 0 | 0 |
| DB: Ràng buộc database | 8 | 8 | 0 | 0 |
| E2E: Kịch bản end-to-end | 4 | 4 | 0 | 0 |

## Chi tiết

| Mã | US | Tên test case | Kết quả | Thời gian | Ghi chú |
|---|---|---|---|---|---|
| CMN-01 | Chung | Kiểm tra server và kết nối database | ✅ Đạt | 273 ms |  |
| CMN-02 | Chung | Gọi đường dẫn không tồn tại | ✅ Đạt | 3 ms |  |
| CMN-03 | Chung | Gọi sai phương thức HTTP | ✅ Đạt | 2 ms |  |
| CMN-04 | Chung | Gửi body không phải JSON hợp lệ | ✅ Đạt | 5 ms |  |
| CMN-05 | Chung | Lỗi dữ liệu có đúng format { message, errors } | ✅ Đạt | 117 ms |  |
| CMN-06 | Chung | Mã không phải số trong đường dẫn | ✅ Đạt | 120 ms |  |
| AUTH-01 | US01 | Đăng ký thành công | ✅ Đạt | 604 ms |  |
| AUTH-02 | US01 | Đăng ký trùng email (khác hoa thường) | ✅ Đạt | 1320 ms |  |
| AUTH-03 | US01 | Đăng ký thiếu trường bắt buộc | ✅ Đạt | 117 ms |  |
| AUTH-04 | US01 | Mật khẩu ngắn hơn 8 ký tự | ✅ Đạt | 121 ms |  |
| AUTH-05 | US01 | Mật khẩu dài quá 72 byte (giới hạn bcrypt) | ✅ Đạt | 118 ms |  |
| AUTH-06 | US01 | Email sai định dạng và số điện thoại sai | ✅ Đạt | 118 ms |  |
| AUTH-07 | US01 | Họ tên chỉ có 1 ký tự | ✅ Đạt | 117 ms |  |
| AUTH-08 | US02 | Đăng nhập thành công | ✅ Đạt | 1803 ms |  |
| AUTH-09 | US02 | Đăng nhập sai mật khẩu | ✅ Đạt | 1570 ms |  |
| AUTH-10 | US02 | Đăng nhập email chưa đăng ký | ✅ Đạt | 477 ms |  |
| AUTH-11 | US02 | Đăng nhập thiếu trường | ✅ Đạt | 112 ms |  |
| AUTH-12 | US03 | Xem tài khoản khi chưa đăng nhập | ✅ Đạt | 115 ms |  |
| AUTH-13 | US03 | Token sai hoặc bị sửa | ✅ Đạt | 116 ms |  |
| AUTH-14 | US01 | Mật khẩu lưu dạng băm bcrypt | ✅ Đạt | 1184 ms |  |
| AUTH-15 | US03 | Token thật nhưng đã hết hạn | ✅ Đạt | 1428 ms |  |
| AUTH-16 | US03, US14.1 | Sửa nội dung token để mạo danh người khác hoặc lên admin | ✅ Đạt | 2394 ms |  |
| AUTH-17 | US03 | Token ký bằng secret khác hoặc không có chữ ký | ✅ Đạt | 1312 ms |  |
| CAT-01 | US06, US7.2 | Lấy danh sách danh mục | ✅ Đạt | 235 ms |  |
| POST-01 | US06 | Đăng bài thành công | ✅ Đạt | 1644 ms |  |
| POST-02 | US06 | Đăng bài khi chưa đăng nhập | ✅ Đạt | 118 ms |  |
| POST-03 | US06 | Tên món đồ ngắn hơn 5 ký tự | ✅ Đạt | 1310 ms |  |
| POST-04 | US06 | Danh mục không tồn tại | ✅ Đạt | 1429 ms |  |
| POST-05 | US06 | Link ảnh không phải http/https | ✅ Đạt | 1314 ms |  |
| POST-06 | US06 | Tình trạng món đồ ngoài danh sách | ✅ Đạt | 1313 ms |  |
| POST-07 | US04 | Xem danh sách bài có phân trang | ✅ Đạt | 3158 ms |  |
| POST-08 | US04 | Tham số phân trang sai | ✅ Đạt | 236 ms |  |
| POST-09 | US05, US7.5 | Xem chi tiết bài đăng | ✅ Đạt | 1883 ms |  |
| POST-10 | US05 | Xem chi tiết bài không tồn tại | ✅ Đạt | 234 ms |  |
| POST-11 | US7.1 | Tìm theo từ khóa, không phân biệt hoa thường | ✅ Đạt | 2001 ms |  |
| POST-12 | US7.2 | Lọc theo danh mục | ✅ Đạt | 2003 ms |  |
| POST-13 | US7.3 | Lọc theo khu vực | ✅ Đạt | 1997 ms |  |
| POST-14 | US7.4 | Lọc theo trạng thái và giá trị trạng thái sai | ✅ Đạt | 5952 ms |  |
| POST-15 | US7.1 | Từ khóa chứa ký tự SQL đặc biệt | ✅ Đạt | 689 ms |  |
| POST-16 | US07 | Chủ bài sửa bài | ✅ Đạt | 2225 ms |  |
| POST-17 | US07 | Người khác sửa bài | ✅ Đạt | 3065 ms |  |
| POST-18 | US07 | Sửa bài với giá trị null hoặc rỗng | ✅ Đạt | 2102 ms |  |
| POST-19 | US09 | Không cho đổi trạng thái bài bằng tay | ✅ Đạt | 2005 ms |  |
| POST-20 | US08 | Xóa bài chưa có yêu cầu | ✅ Đạt | 2817 ms |  |
| POST-21 | US08 | Xóa bài đang có yêu cầu chờ duyệt | ✅ Đạt | 4533 ms |  |
| POST-22 | US08 | Xóa bài đang giữ cho người nhận | ✅ Đạt | 6010 ms |  |
| POST-23 | US08 | Xóa bài đã trao | ✅ Đạt | 7735 ms |  |
| POST-24 | US08 | Người khác xóa bài | ✅ Đạt | 3291 ms |  |
| POST-25 | US08 | Xóa bài có yêu cầu đã xử lý xong là xóa mềm | ✅ Đạt | 6012 ms |  |
| POST-26 | US06 | Nội dung có thẻ HTML được lưu nguyên dạng chữ | ✅ Đạt | 1898 ms |  |
| PRO-01 | US6.1 | Xem hồ sơ cá nhân | ✅ Đạt | 1615 ms |  |
| PRO-02 | US6.2 | Cập nhật một phần thông tin | ✅ Đạt | 1421 ms |  |
| PRO-03 | US6.2 | Xóa số điện thoại bằng chuỗi rỗng | ✅ Đạt | 1428 ms |  |
| PRO-04 | US6.2 | Cập nhật dữ liệu sai | ✅ Đạt | 1545 ms |  |
| PRO-05 | US6.2 | Đổi sang email người khác đang dùng | ✅ Đạt | 2494 ms |  |
| PRO-06 | US6.2 | Đổi email rồi đăng nhập bằng email mới | ✅ Đạt | 2516 ms |  |
| PRO-07 | US6.3 | Xem bài đăng của mình, có lọc trạng thái | ✅ Đạt | 8643 ms |  |
| REQ-01 | US8.1, US8.2 | Gửi yêu cầu nhận đồ kèm lời nhắn | ✅ Đạt | 3883 ms |  |
| REQ-02 | US8.1 | Gửi yêu cầu thiếu hình thức nhận | ✅ Đạt | 2949 ms |  |
| REQ-03 | US8.2 | Lời nhắn dài quá 1000 ký tự | ✅ Đạt | 2963 ms |  |
| REQ-04 | US8.1 | Xin nhận đồ của chính mình | ✅ Đạt | 2247 ms |  |
| REQ-05 | US8.1 | Gửi yêu cầu lần hai khi yêu cầu cũ còn chờ | ✅ Đạt | 4653 ms |  |
| REQ-06 | US8.1 | Gửi yêu cầu cho bài đang được giữ | ✅ Đạt | 7339 ms |  |
| REQ-07 | US8.1 | Gửi yêu cầu cho bài không tồn tại | ✅ Đạt | 1649 ms |  |
| REQ-08 | US8.1 | Gửi lại sau khi bị từ chối | ✅ Đạt | 5860 ms |  |
| REQ-09 | US8.3, US8.5 | Xem yêu cầu đã gửi và kết quả xét duyệt | ✅ Đạt | 7640 ms |  |
| REQ-10 | US8.4 | Hủy yêu cầu đang chờ | ✅ Đạt | 4884 ms |  |
| REQ-11 | US8.4 | Hủy yêu cầu của người khác | ✅ Đạt | 5306 ms |  |
| REQ-12 | US8.4 | Hủy yêu cầu đã được chấp nhận | ✅ Đạt | 6289 ms |  |
| REQ-13 | US8.1, US8.4 | Gửi lại sau khi tự hủy | ✅ Đạt | 6035 ms |  |
| APR-01 | US9.1 | Chủ bài xem danh sách yêu cầu của bài | ✅ Đạt | 6652 ms |  |
| APR-02 | US9.1 | Người khác xem yêu cầu của bài | ✅ Đạt | 3074 ms |  |
| APR-03 | US9.2 | Chấp nhận một yêu cầu | ✅ Đạt | 7815 ms |  |
| APR-04 | US9.2 | Chấp nhận yêu cầu thứ hai khi bài đã giữ | ✅ Đạt | 8496 ms |  |
| APR-05 | US9.2 | Người không phải chủ bài chấp nhận yêu cầu | ✅ Đạt | 5675 ms |  |
| APR-06 | US9.3 | Từ chối yêu cầu kèm lý do | ✅ Đạt | 5004 ms |  |
| APR-07 | US9.3 | Từ chối yêu cầu đã xử lý | ✅ Đạt | 5943 ms |  |
| APR-08 | US9.2 | Xét duyệt yêu cầu không tồn tại | ✅ Đạt | 1659 ms |  |
| APR-09 | US9.4 | Người cho hủy việc giữ đồ | ✅ Đạt | 7134 ms |  |
| APR-10 | US9.4 | Hủy bàn giao xong, chấp nhận người khác | ✅ Đạt | 11103 ms |  |
| HO-01 | US10.3 | Hai bên xem lượt bàn giao của bài | ✅ Đạt | 6214 ms |  |
| HO-02 | US10.3 | Người ngoài xem lượt bàn giao | ✅ Đạt | 6895 ms |  |
| HO-03 | US10.3 | Xem bàn giao của bài chưa chấp nhận ai | ✅ Đạt | 2091 ms |  |
| HO-04 | US10.1, US10.2 | Hai bên xem liên hệ của nhau | ✅ Đạt | 6306 ms |  |
| HO-05 | US10.1 | Người ngoài xem liên hệ | ✅ Đạt | 6824 ms |  |
| HO-06 | US10.3 | Người cho cập nhật thời gian, địa điểm | ✅ Đạt | 6441 ms |  |
| HO-07 | US10.3 | Người nhận cập nhật thông tin bàn giao | ✅ Đạt | 5966 ms |  |
| HO-08 | US10.3 | Thời gian hẹn ở quá khứ hoặc thiếu múi giờ | ✅ Đạt | 6159 ms |  |
| HO-09 | US10.3 | Xóa địa điểm đã ghi bằng null | ✅ Đạt | 5628 ms |  |
| HO-10 | US10.4 | Xác nhận đã bàn giao | ✅ Đạt | 9514 ms |  |
| HO-11 | US10.4 | Người nhận tự xác nhận đã bàn giao | ✅ Đạt | 6273 ms |  |
| HO-12 | US10.4, US9.4 | Thao tác trên bàn giao đã kết thúc | ✅ Đạt | 8839 ms |  |
| HO-13 | US9.4 | Người ngoài hủy bàn giao | ✅ Đạt | 7358 ms |  |
| HO-14 | US9.4 | Người nhận hủy bàn giao | ✅ Đạt | 7070 ms |  |
| HO-15 | US10.5 | Xem lịch sử trao nhận theo vai trò | ✅ Đạt | 18755 ms |  |
| HO-16 | US10.3 | Lượt bàn giao không tồn tại | ✅ Đạt | 1726 ms |  |
| NOTI-01 | US11.1 | Chủ bài nhận thông báo khi có yêu cầu mới | ✅ Đạt | 4409 ms |  |
| NOTI-02 | US11.2 | Người gửi nhận thông báo được chấp nhận | ✅ Đạt | 5946 ms |  |
| NOTI-03 | US11.2 | Người gửi nhận thông báo bị từ chối kèm lý do | ✅ Đạt | 5514 ms |  |
| NOTI-04 | US11.3 | Người nhận được báo khi thông tin bàn giao đổi | ✅ Đạt | 7539 ms |  |
| NOTI-05 | US11.7 | Thông báo khi bàn giao hoàn thành | ✅ Đạt | 7634 ms |  |
| NOTI-06 | US11.7 | Thông báo khi bàn giao bị hủy | ✅ Đạt | 7747 ms |  |
| NOTI-07 | US11.8 | Chủ bài được báo khi yêu cầu bị hủy | ✅ Đạt | 5373 ms |  |
| NOTI-08 | US11.2 | Yêu cầu còn chờ bị từ chối tự động khi đồ đã trao | ✅ Đạt | 9922 ms |  |
| NOTI-09 | US11.4 | Xem danh sách, số chưa đọc và lọc theo đã đọc | ✅ Đạt | 7859 ms |  |
| NOTI-10 | US11.5, US11.6 | Đánh dấu một thông báo đã đọc | ✅ Đạt | 6868 ms |  |
| NOTI-11 | US11.5 | Đánh dấu tất cả đã đọc | ✅ Đạt | 7075 ms |  |
| NOTI-12 | US11.5 | Đánh dấu thông báo của người khác | ✅ Đạt | 7377 ms |  |
| NOTI-13 | US11.5 | Thông báo không tồn tại và tham số lọc sai | ✅ Đạt | 1617 ms |  |
| NOTI-14 | US11.4 | Xem thông báo khi chưa đăng nhập | ✅ Đạt | 114 ms |  |
| NOTI-15 | US11.3 | Giờ hẹn trong thông báo đổi bàn giao là giờ Việt Nam (BUG-02) | ✅ Đạt | 7279 ms |  |
| RVW-01 | US12.1 | Người nhận đánh giá người cho | ✅ Đạt | 8650 ms |  |
| RVW-02 | US12.2 | Người cho đánh giá người nhận | ✅ Đạt | 8064 ms |  |
| RVW-03 | US12.1 | Đánh giá khi bàn giao chưa kết thúc | ✅ Đạt | 5932 ms |  |
| RVW-04 | US12.1 | Đánh giá sau khi bàn giao bị hủy | ✅ Đạt | 8104 ms |  |
| RVW-05 | US12.1 | Người ngoài đánh giá lượt trao nhận | ✅ Đạt | 8691 ms |  |
| RVW-06 | US12.1 | Đánh giá hai lần cùng một lượt | ✅ Đạt | 8754 ms |  |
| RVW-07 | US12.1 | Số sao ngoài khoảng 1–5 hoặc sai kiểu | ✅ Đạt | 7974 ms |  |
| RVW-08 | US12.1 | Nhận xét dài quá 1000 ký tự | ✅ Đạt | 7338 ms |  |
| RVW-09 | US12.5 | Danh sách chờ đánh giá | ✅ Đạt | 8993 ms |  |
| RVW-10 | US12.4 | Xem lại đánh giá đã gửi | ✅ Đạt | 8538 ms |  |
| RVW-11 | US12.3 | Xem hồ sơ công khai và điểm trung bình | ✅ Đạt | 16703 ms |  |
| RVW-12 | US12.3 | Lọc đánh giá nhận được theo vai trò và số sao | ✅ Đạt | 17606 ms |  |
| RVW-13 | US12.3 | Hồ sơ người dùng không tồn tại | ✅ Đạt | 1636 ms |  |
| RVW-14 | US11.9 | Thông báo khi có đánh giá mới | ✅ Đạt | 8624 ms |  |
| RVW-15 | US12.1 | Database chặn sửa đánh giá đã gửi | ✅ Đạt | 8500 ms |  |
| ADM-01 | US14.1 | Người dùng thường gọi API quản trị | ✅ Đạt | 1433 ms |  |
| ADM-02 | US14.1 | Admin xem và tìm người dùng | ✅ Đạt | 3767 ms |  |
| ADM-03 | US14.2 | Khóa tài khoản | ✅ Đạt | 3785 ms |  |
| ADM-04 | US14.2 | Bài của tài khoản bị khóa tạm ẩn | ✅ Đạt | 5116 ms |  |
| ADM-05 | US14.2 | Khóa chính mình hoặc admin khác | ✅ Đạt | 3548 ms |  |
| ADM-06 | US14.2 | Khóa thiếu lý do, khóa lần hai, mở khóa tài khoản đang mở | ✅ Đạt | 5461 ms |  |
| ADM-07 | US14.2 | Mở khóa thì đăng nhập lại được | ✅ Đạt | 4337 ms |  |
| ADM-08 | US14.2 | Bên nhận vẫn hủy được bàn giao khi chủ bài bị khóa | ✅ Đạt | 9391 ms |  |
| ADM-09 | US14.3 | Admin xem mọi bài, kể cả đã xóa | ✅ Đạt | 7833 ms |  |
| ADM-10 | US14.4 | Ẩn bài đăng vi phạm | ✅ Đạt | 7621 ms |  |
| ADM-11 | US14.4 | Ẩn bài đang bàn giao, đã ẩn hoặc đã xóa | ✅ Đạt | 10354 ms |  |
| ADM-12 | US14.4 | Hiện lại bài đã ẩn | ✅ Đạt | 6092 ms |  |
| ADM-13 | US14.5 | Thêm danh mục | ✅ Đạt | 3106 ms |  |
| ADM-14 | US14.5 | Đổi tên danh mục | ✅ Đạt | 5992 ms |  |
| ADM-15 | US14.6, US14.7 | Ẩn đánh giá: biến khỏi hồ sơ công khai, điểm tính lại | ✅ Đạt | 18637 ms |  |
| ADM-16 | US14.7 | Hiện lại đánh giá và các lỗi trạng thái | ✅ Đạt | 11642 ms |  |
| ADM-17 | US14.1 | Đổi quyền trong database có hiệu lực ngay với token cũ | ✅ Đạt | 3879 ms |  |
| DB-01 | US01 | Database chặn trùng email và sai định dạng | ✅ Đạt | 1329 ms |  |
| DB-02 | US06 | Database chặn bài sai dữ liệu | ✅ Đạt | 1315 ms |  |
| DB-03 | US14.5 | Không xóa được danh mục đang có bài | ✅ Đạt | 1751 ms |  |
| DB-04 | US8.1 | Mỗi người chỉ một yêu cầu còn hiệu lực cho mỗi bài | ✅ Đạt | 3957 ms |  |
| DB-05 | US9.2 | Mỗi bài tối đa một yêu cầu được chấp nhận | ✅ Đạt | 7679 ms |  |
| DB-06 | US10.4 | Trạng thái bàn giao và thời điểm hoàn thành phải khớp | ✅ Đạt | 5512 ms |  |
| DB-07 | US12.1 | Database chặn đánh giá sai luật | ✅ Đạt | 13838 ms |  |
| DB-08 | US14.2 | Khóa tài khoản phải có thời điểm khóa | ✅ Đạt | 1194 ms |  |
| E2E-01 | US01, 02, 06, 8.1, 9.2, 10.1–10.5, 11.1–11.7, 12.1–12.5 | Một vòng trao tặng trọn vẹn | ✅ Đạt | 15971 ms |  |
| E2E-02 | US8.1, 9.2, 9.4, 10.4, 11.7, 12.1 | Người nhận bỏ cuộc, đồ được trao cho người khác | ✅ Đạt | 13943 ms |  |
| E2E-03 | US14.3, 14.4, 11.2, 8.5 | Kiểm duyệt bài vi phạm | ✅ Đạt | 12579 ms |  |
| E2E-04 | US14.1, 14.2, 02, 9.4 | Khóa tài khoản đang có giao dịch dở | ✅ Đạt | 11462 ms |  |
