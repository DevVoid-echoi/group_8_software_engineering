# Test case giao diện (UI)

Chạy tay trên trình duyệt, đóng vai người dùng thật. Mỗi ca kiểm cả **giao diện** (nút, hộp thoại, thông báo,
trạng thái trống, điều hướng) lẫn việc giao diện gọi đúng API. Phần nghiệp vụ phía sau đã được
[test case hệ thống](02-system-test-cases.md) kiểm kỹ, nên ở đây tập trung vào những gì người dùng nhìn thấy.

Kết quả chạy: [report/03-ui-test-results.md](../report/03-ui-test-results.md).

**Chuẩn bị:** backend cổng 3000, frontend cổng 5500, database riêng có dữ liệu mẫu
(`seed.sql` + `backend/scripts/seed_demo.py`, xem [data/README.md](../data/README.md)). Mật khẩu các tài khoản
mẫu: `matkhau123`. Ký hiệu: **A** = a@gmail.com, **B** = b@gmail.com, **C** = c@gmail.com, **Admin** = admin@gmail.com.

| Nhóm | Mã | Số ca |
|---|---|---|
| Chung: lỗi mạng, phiên đăng nhập, điện thoại | `UI-CMN` | 5 |
| Tài khoản | `UI-AUTH` | 7 |
| Bài đăng, tìm kiếm | `UI-POST` | 9 |
| Hồ sơ cá nhân | `UI-PRO` | 2 |
| Yêu cầu nhận đồ | `UI-REQ` | 3 |
| Xét duyệt yêu cầu | `UI-APR` | 2 |
| Bàn giao, lịch sử | `UI-HO` | 5 |
| Thông báo | `UI-NOTI` | 3 |
| Đánh giá | `UI-RVW` | 3 |
| Quản trị | `UI-ADM` | 9 |
| **Tổng** | | **48** |

## UI-CMN: Chung

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-CMN-01 | US04 | Backend không chạy | Tắt backend | Mở trang chủ | Hiện "Chưa tải được danh sách đồ" và hộp báo lỗi, không trắng trang, không lỗi JS chưa bắt | Cao |
| UI-CMN-02 | US03 | Vào trang cần đăng nhập khi chưa đăng nhập | Chưa đăng nhập | Mở `pages/history.html` | Chuyển sang `login.html?next=…`, có câu "Bạn cần đăng nhập để tiếp tục." | Cao |
| UI-CMN-03 | US03 | Token hết hạn hoặc bị sửa | Đặt vào localStorage một token sai chữ ký | Mở `pages/my-posts.html` | Chuyển sang `login.html?expired=1&next=…`, hiện "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.", phiên cũ bị xóa | Cao |
| UI-CMN-04 | US02 | Đăng xuất | Đang đăng nhập | Bấm "Đăng xuất", rồi mở trang cần đăng nhập | localStorage không còn token; trang bị chuyển sang đăng nhập | Cao |
| UI-CMN-05 | – | Giao diện điện thoại | Khung 375 × 812 | Mở trang chủ, cuộn | Không tràn ngang (`scrollWidth` = 375), bộ lọc xếp dọc, thẻ bài 2 cột | Trung bình |

## UI-AUTH: Tài khoản

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-AUTH-01 | US01 | Nhập lại mật khẩu không khớp | – | Trang đăng ký, nhập đủ, ô nhập lại khác mật khẩu, bấm Đăng ký | Lỗi ngay dưới ô: "Mật khẩu nhập lại không khớp", không gọi API | Trung bình |
| UI-AUTH-02 | US01 | Đăng ký email đã dùng | – | Đăng ký với b@gmail.com | Lỗi dưới ô Email: "Email đã được sử dụng" | Cao |
| UI-AUTH-03 | US02 | Đăng nhập sai mật khẩu | – | Đăng nhập b@gmail.com với mật khẩu sai | "Email hoặc mật khẩu không đúng", ở lại trang | Cao |
| UI-AUTH-04 | US02 | Đăng nhập rồi quay lại trang đang xem | Khách đang xem bài #1 | Bấm "Đăng nhập để xin nhận", đăng nhập C | Quay về `/#post=1`, thấy trạng thái yêu cầu của C và link hồ sơ chủ bài | Cao |
| UI-AUTH-05 | US01 | Đăng ký thành công | – | Đăng ký email mới | Chuyển sang đăng nhập, có "Đăng ký thành công! Mời bạn đăng nhập.", ô Email điền sẵn | Cao |
| UI-AUTH-06 | US14.1 | Tài khoản bị khóa không đăng nhập được | Admin đã khóa A | Đăng nhập A | "Tài khoản đã bị khóa" | Cao |
| UI-AUTH-07 | US02 | Đăng nhập để trống | – | Bấm Đăng nhập khi chưa nhập gì | "Vui lòng nhập email" và "Vui lòng nhập mật khẩu" | Thấp |

## UI-POST: Bài đăng, tìm kiếm

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-POST-01 | US04, US09 | Trang chủ cho khách | Dữ liệu mẫu | Mở trang chủ khi chưa đăng nhập | Thấy 5 bài mẫu, mới nhất trước, mỗi thẻ có nhãn trạng thái (Còn đồ, Đã giữ, Đã trao) | Cao |
| UI-POST-02 | US7.1, US7.2 | Tìm theo từ khóa và danh mục | – | Nhập "áo", chọn "Quần áo", bấm Tìm kiếm | Chỉ còn "Áo khoác mùa đông"; URL có `?q=áo&categoryId=2` (tải lại vẫn giữ lọc) | Cao |
| UI-POST-03 | US7.3 | Không có kết quả | – | Khu vực "Đà Nẵng" | "Không tìm thấy bài phù hợp" và nút "Xóa bộ lọc" đưa về danh sách đầy đủ | Trung bình |
| UI-POST-04 | US05, US7.5 | Chi tiết bài khi là khách | Chưa đăng nhập | Mở bài #1 | Thấy mô tả, tình trạng, khu vực, người đăng; **không** thấy SĐT, email; có link "Đăng nhập để xin nhận" | Cao |
| UI-POST-05 | US06 | Kiểm tra dữ liệu khi đăng bài | Đăng nhập B | Mở form đăng đồ, bấm Đăng khi trống; rồi nhập link ảnh `javascript:alert(1)` | "Tên món đồ cần từ 5 đến 150 ký tự."; "Link ảnh phải bắt đầu bằng http:// hoặc https://." | Cao |
| UI-POST-06 | US07 | Chủ bài sửa bài | Đăng nhập A | Mở bài "Áo khoác mùa đông" > Sửa bài đăng > đổi khu vực thành "Đống Đa, Hà Nội" > Lưu | Form điền sẵn dữ liệu cũ; lưu xong thẻ bài ngoài trang chủ hiện khu vực mới | Cao |
| UI-POST-07 | US06 | Tiêu đề chứa thẻ HTML | Đăng nhập B | Đăng bài tiêu đề `<b>Quạt bàn</b><img src=x onerror=alert(1)>` | Tiêu đề hiện nguyên văn dạng chữ; không có hộp alert, không sinh thẻ `<img>` | Cao |
| UI-POST-08 | US08 | Xóa bài của mình | Bài vừa đăng ở UI-POST-07 | Xóa bài > xác nhận | Có hộp xác nhận; bài biến khỏi danh sách | Cao |
| UI-POST-09 | US04 | Bài không có ảnh | Bài "Bàn học gấp gọn gỗ thông" không có ảnh | Xem trang chủ | Thẻ bài hiện ảnh thay thế, không vỡ khung | Thấp |

## UI-PRO: Hồ sơ cá nhân

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-PRO-01 | US03, US6.1, US6.3, US12.4 | Xem hồ sơ | Đăng nhập B | Mở Hồ sơ | Thấy thông tin cá nhân, bài của tôi (lọc theo trạng thái), đánh giá đã gửi | Cao |
| UI-PRO-02 | US6.2 | Sửa hồ sơ | Đăng nhập B | Đổi SĐT thành "12ab" > Lưu; rồi số hợp lệ > Lưu | "Số điện thoại phải gồm đúng 10 chữ số"; số hợp lệ thì "Đã cập nhật hồ sơ." | Cao |

## UI-REQ: Yêu cầu nhận đồ

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-REQ-01 | US8.1, US8.2 | Gửi yêu cầu | Đăng nhập C, bài của B đang Còn đồ | Mở bài > Xin xét duyệt nhận đồ > chọn Nhận trực tiếp, nhập lời nhắn > Gửi | "Đã gửi yêu cầu. Yêu cầu đang chờ chủ bài duyệt." và link theo dõi | Cao |
| UI-REQ-02 | US8.1 | Gửi khi chưa chọn cách nhận | Đăng nhập C | Mở hộp gửi yêu cầu, bấm Gửi ngay | "Vui lòng chọn cách nhận đồ."; chọn "Nhận qua vận chuyển" rồi gửi thì thành công | Trung bình |
| UI-REQ-03 | US8.3, US8.4, US8.5 | Xem và hủy yêu cầu đã gửi | C có yêu cầu đang chờ | Mở Yêu cầu đã gửi > Hủy yêu cầu > xác nhận | Danh sách có nhãn trạng thái; sau khi hủy: "Đã hủy", "Bên hủy: Người xin nhận", toast "Đã hủy yêu cầu." | Cao |

## UI-APR: Xét duyệt

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-APR-01 | US9.1, US9.2, US10.1 | Chấp nhận yêu cầu | B có yêu cầu từ C | Mở yêu cầu của bài > Chấp nhận > xác nhận | Chuyển sang trang bàn giao; thấy SĐT, email của C | Cao |
| UI-APR-02 | US9.3, US8.5 | Từ chối kèm lý do | A có yêu cầu đang chờ từ C | Từ chối > nhập lý do > xác nhận | "Đã từ chối yêu cầu."; thẻ yêu cầu chuyển "Bị từ chối" và hiện lý do | Cao |

## UI-HO: Bàn giao, lịch sử

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-HO-01 | US10.3 | Ghi thời gian, địa điểm | Đang bàn giao (B → C) | Nhập 20/12/2026 09:00, "Cổng thư viện Tạ Quang Bửu" > Lưu | "Đã lưu thông tin bàn giao…" | Cao |
| UI-HO-02 | US9.4 | Hủy bàn giao | Đang bàn giao (A → B) | Hủy bàn giao > xác nhận | Hộp xác nhận nói rõ hậu quả; "Đã hủy bàn giao. Món đồ đã mở lại để nhận yêu cầu."; có nút "Xét các yêu cầu còn chờ" | Cao |
| UI-HO-03 | US10.4, US12.2 | Xác nhận đã bàn giao | Đang bàn giao (B → C) | Xác nhận bàn giao > xác nhận | "Bàn giao thành công"; hiện khung đánh giá người nhận | Cao |
| UI-HO-04 | US12.5 | Số lượt chờ đánh giá trên menu cập nhật ngay | Vừa làm xong UI-HO-03 | Nhìn số cạnh menu "Lịch sử trao nhận" (không tải lại trang) | Số tăng thêm 1 ngay | Trung bình |
| UI-HO-05 | US10.5, US12.5 | Lịch sử trao nhận | B có lượt đã cho | Mở Lịch sử trao nhận > lọc "Đã nhận" | Có mục chờ đánh giá; danh sách lượt; lọc không có dữ liệu thì hiện trạng thái trống | Cao |

## UI-NOTI: Thông báo

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-NOTI-01 | US11.1, US11.4, US11.6 | Chuông thông báo và mở thông báo | C vừa gửi yêu cầu cho bài của B | Đăng nhập B > bấm chuông > bấm thông báo | Chuông có số 1; nội dung "Lê Hoàng C muốn nhận…"; bấm thì mở trang yêu cầu của bài, số trên chuông mất | Cao |
| UI-NOTI-02 | US11.2, US11.3, US11.4, US11.5, US11.7, US11.9 | Đủ loại thông báo, đánh dấu tất cả đã đọc | C đã qua chấp nhận, cập nhật bàn giao, hoàn thành, được đánh giá, bài bị ẩn | Đăng nhập C > bấm chuông > "Đánh dấu tất cả đã đọc" | Danh sách mới nhất trước, đúng câu chữ từng loại, có thời gian tương đối; sau khi đánh dấu thì số trên chuông biến mất | Cao |
| UI-NOTI-03 | US11.3 | Giờ hẹn trong thông báo đúng giờ Việt Nam (BUG-02) | Backend chạy trên máy đặt giờ UTC (`TZ=UTC`); A đang bàn giao cho C | A lưu thời gian 06:30 một ngày tới, địa điểm "Cổng trường ĐHBK" > đăng nhập C > bấm chuông > mở trang Bàn giao | Thông báo ghi "06:30 <ngày đó>", khớp "Thời gian gặp" trên trang Bàn giao; không ghi "23:30 <hôm trước>" | Cao |

## UI-RVW: Đánh giá

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-RVW-01 | US12.1, US12.2 | Viết đánh giá | Vừa hoàn thành bàn giao | Mở hộp đánh giá > Gửi khi chưa chọn sao; rồi chọn 5 sao, nhập nhận xét > Gửi | "Vui lòng chọn số sao"; bộ đếm ký tự "n / 1000"; gửi xong "Bạn đã đánh giá…" | Cao |
| UI-RVW-02 | US12.2, US12.3 | Hồ sơ công khai | C đã được đánh giá | Mở `user.html?id=4` | Điểm trung bình, phân bố sao, bộ lọc vai trò và số sao, danh sách đánh giá; không lộ SĐT, email | Cao |
| UI-RVW-03 | US12.3 | Hồ sơ không tồn tại | – | Mở `user.html?id=9999` | "Không tìm thấy người dùng" | Thấp |

## UI-ADM: Quản trị

| Mã | US | Tên | Điều kiện trước | Các bước | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| UI-ADM-01 | US14.1 | Người thường vào trang quản trị | Đăng nhập B | Mở `admin-users.html` | "Bạn không có quyền quản trị", không hiện dữ liệu | Cao |
| UI-ADM-02 | US14.1, US14.2 | Khóa tài khoản | Đăng nhập Admin | Quản lý người dùng > Khóa A > nhập lý do > xác nhận; mở trang chủ | "Đã khóa tài khoản a@gmail.com."; thẻ A hiện thời điểm, lý do khóa và nút Mở khóa; bài của A biến khỏi trang chủ | Cao |
| UI-ADM-03 | US14.3, US14.4 | Không cho ẩn bài đang bàn giao | Bài đang Đã giữ | Quản lý bài đăng | Nút "Ẩn bài" của bài đó bị tắt, có giải thích | Trung bình |
| UI-ADM-04 | US14.4 | Ẩn bài vi phạm | Bài Còn đồ có yêu cầu đang chờ | Ẩn bài > bấm xác nhận khi trống lý do; rồi nhập lý do | "Vui lòng nhập lý do"; có lý do thì "Đã ẩn bài …" | Cao |
| UI-ADM-05 | US14.2 | Mở khóa tài khoản | A đang bị khóa | Lọc Bị khóa > Mở khóa > xác nhận | Hộp xác nhận nói rõ hậu quả; "Đã mở khóa tài khoản a@gmail.com." | Cao |
| UI-ADM-06 | US14.5 | Thêm danh mục, chặn trùng | Đăng nhập Admin | Thêm "Đồ chơi"; thêm tiếp "đỒ CHƠI" | "Đã thêm danh mục “Đồ chơi”."; lần hai báo "Danh mục đã tồn tại" | Cao |
| UI-ADM-07 | US14.6, US14.7 | Ẩn đánh giá | Có đánh giá B viết cho C | Kiểm duyệt đánh giá > Ẩn đánh giá > nhập lý do > xác nhận; mở `user.html?id=4` | "Đã ẩn đánh giá."; thẻ chuyển "Bị ẩn", hiện thời điểm và lý do, có nút Hiện lại; hồ sơ C không còn đánh giá đó, điểm tính lại | Cao |
| UI-ADM-08 | US14.5 | Đổi tên danh mục | Đăng nhập Admin | Đổi tên "Đồ chơi" thành "Đồ chơi trẻ em" | Tên mới hiện trong danh sách và bộ lọc trang chủ | Trung bình |
| UI-ADM-09 | US14.4, US14.7 | Hiện lại bài và đánh giá đã ẩn | Bài và đánh giá đang bị ẩn | Bấm Hiện lại ở từng trang | Bài về trang chủ; đánh giá về hồ sơ công khai | Trung bình |
