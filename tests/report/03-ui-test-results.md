# Kết quả test case giao diện

Đặc tả từng ca: [cases/01-ui-test-cases.md](../cases/01-ui-test-cases.md).

| Mục | Vòng 1 | Vòng 2: kiểm lại lỗi đã sửa và kiểm thử hồi quy |
|---|---|---|
| Ngày chạy | 12/12/2026 | 13–14/12/2026 |
| Người chạy | Lê Khánh Ngọc | Thái Sơn |
| Mã nguồn | commit `84f65a5` (`main`) | nhánh `fix/checklist9`, lần cuối trên commit `405671e` |
| Cách chạy | Chạy tay | Tự động bằng Playwright, đi đúng các bước của từng ca ([script](evidence/ui-scripts/)) |
| Môi trường | Windows 11, Chromium; frontend `python -m http.server 5500`; backend `uvicorn` cổng 3000; PostgreSQL Supabase, schema riêng dựng từ `schema.sql` + `seed.sql` + `seed_demo.py` | macOS, Chromium headless đặt giờ Việt Nam; frontend cổng 5501; backend cổng 3001 chạy với `TZ=UTC` như máy chủ cloud; PostgreSQL Supabase, schema tạm dựng từ `schema.sql` + `seed.sql`, mỗi ca tự tạo dữ liệu qua API |
| Khung hình | 1024 × 768; 375 × 812 (UI-CMN-05) | 1280 × 820; 375 × 812 (UI-CMN-05) |
| Ca đã chạy | 47 | 17 ca theo [checklist hồi quy, mục B](05-regression-checklist.md#b-chọn-nhóm-cần-chạy-lại-theo-phần-code-đã-sửa) (code sửa ở `header.js`, `handovers`, `api/notifications.js`), gồm ca mới UI-NOTI-03 |
| **Kết quả** | **46/47 đạt**, 1 không đạt (BUG-01) | Trước khi sửa: UI-HO-02, 04, UI-RVW-01 (BUG-01), UI-NOTI-03 (BUG-02), UI-CMN-03 (BUG-03) không đạt. **Sau khi sửa: 17/17 đạt** |

Kết quả tổng hợp dưới đây lấy **lần chạy gần nhất** của từng ca: 17 ca chạy ở vòng 2, 31 ca còn lại giữ kết quả
vòng 1 vì phần code chúng dùng không đổi (theo mục B của checklist hồi quy).

| Nhóm | Số ca | Đạt | Không đạt |
|---|---|---|---|
| UI-CMN | 5 | 5 | 0 |
| UI-AUTH | 7 | 7 | 0 |
| UI-POST | 9 | 9 | 0 |
| UI-PRO | 2 | 2 | 0 |
| UI-REQ | 3 | 3 | 0 |
| UI-APR | 2 | 2 | 0 |
| UI-HO | 5 | 5 | 0 |
| UI-NOTI | 3 | 3 | 0 |
| UI-RVW | 3 | 3 | 0 |
| UI-ADM | 9 | 9 | 0 |
| **Tổng** | **48** | **48** | **0** |

## Chi tiết

| Mã | Kết quả | Kết quả thực tế | Bằng chứng |
|---|---|---|---|
| UI-CMN-01 | ✅ Đạt (vòng 2) | Backend không trả lời: trang chủ hiện "Chưa tải được danh sách đồ" và hộp báo lỗi, không trắng trang, không lỗi JS | |
| UI-CMN-02 | ✅ Đạt (vòng 2) | `history.html` chuyển sang `login.html?next=%2Fpages%2Fhistory.html`, có câu "Bạn cần đăng nhập để tiếp tục." | |
| UI-CMN-03 | ✅ Đạt (vòng 2, sau khi sửa BUG-03) | Vòng 1 đạt. Vòng 2, trước khi sửa: chạy lặp 10 lần thì 3 lần bị đưa về trang chủ, không báo hết phiên; token hết hạn khi đang sửa hồ sơ thì luôn về trang chủ. Xem **BUG-03**. Sau khi sửa: 10/10 lần về `login.html?expired=1&next=%2Fpages%2Fmy-posts.html`, có câu "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.", localStorage trống | [trước](evidence/ui/UI-CMN-03-truoc-khi-sua-BUG-03.jpg), [sau](evidence/ui/UI-CMN-03-sau-khi-sua-BUG-03.jpg) |
| UI-CMN-04 | ✅ Đạt (vòng 2) | Đăng xuất xóa token; mở `my-requests.html` bị chuyển sang đăng nhập | |
| UI-CMN-05 | ✅ Đạt (vòng 2) | Khung 375 × 812: `scrollWidth` = 375 | [vòng 1](evidence/ui/UI-CMN-05-giao-dien-dien-thoai.jpg), [vòng 2](evidence/ui/UI-CMN-05-dien-thoai-sau-khi-sua.jpg) |
| UI-AUTH-01 | ✅ Đạt | "Mật khẩu nhập lại không khớp" dưới ô nhập lại | |
| UI-AUTH-02 | ✅ Đạt | "Email đã được sử dụng" dưới ô Email | |
| UI-AUTH-03 | ✅ Đạt | "Email hoặc mật khẩu không đúng" | [ảnh](evidence/ui/UI-AUTH-03-sai-mat-khau.jpg) |
| UI-AUTH-04 | ✅ Đạt | Đăng nhập C quay về `/#post=1`, thấy trạng thái yêu cầu và link "Xem hồ sơ và đánh giá" | [ảnh](evidence/ui/UI-AUTH-04-dang-nhap-quay-lai-trang-truoc.jpg) |
| UI-AUTH-05 | ✅ Đạt | Chuyển sang `login.html?registered=1&email=…`, "Đăng ký thành công! Mời bạn đăng nhập.", email điền sẵn | |
| UI-AUTH-06 | ✅ Đạt | Đăng nhập A khi bị khóa: "Tài khoản đã bị khóa" | [ảnh](evidence/ui/UI-AUTH-06-tai-khoan-bi-khoa.jpg) |
| UI-AUTH-07 | ✅ Đạt | "Vui lòng nhập email", "Vui lòng nhập mật khẩu" | |
| UI-POST-01 | ✅ Đạt | 5 bài mẫu, mới nhất trước, đủ nhãn trạng thái | [ảnh](evidence/ui/UI-POST-01-trang-chu.jpg) |
| UI-POST-02 | ✅ Đạt | Chỉ còn "Áo khoác mùa đông"; URL `?q=áo&categoryId=2` | [ảnh](evidence/ui/UI-POST-02-tim-va-loc.jpg) |
| UI-POST-03 | ✅ Đạt | "Không tìm thấy bài phù hợp"; "Xóa bộ lọc" về đủ 5 bài | |
| UI-POST-04 | ✅ Đạt | Không hiện SĐT, email chủ bài; có "Đăng nhập để xin nhận" kèm `?next` | [ảnh](evidence/ui/UI-POST-04-chi-tiet-khi-la-khach.jpg) |
| UI-POST-05 | ✅ Đạt | Hai câu báo lỗi đúng như đặc tả, không gửi request | |
| UI-POST-06 | ✅ Đạt | Form điền sẵn "Áo khoác mùa đông", "Cầu Giấy, Hà Nội"; lưu xong thẻ bài hiện "Đống Đa, Hà Nội" | |
| UI-POST-07 | ✅ Đạt | Tiêu đề hiện nguyên văn; không có hộp alert, không sinh thẻ `<img>` | [ảnh](evidence/ui/UI-POST-07-the-html-hien-dang-chu.jpg) |
| UI-POST-08 | ✅ Đạt | Có hộp xác nhận; bài biến khỏi danh sách | |
| UI-POST-09 | ✅ Đạt | Bài không ảnh hiện ảnh thay thế, khung không vỡ | |
| UI-PRO-01 | ✅ Đạt | Đủ thông tin, bài của tôi, đánh giá đã gửi | |
| UI-PRO-02 | ✅ Đạt | "Số điện thoại phải gồm đúng 10 chữ số"; số hợp lệ: "Đã cập nhật hồ sơ." | |
| UI-REQ-01 | ✅ Đạt | "Đã gửi yêu cầu. Yêu cầu đang chờ chủ bài duyệt." | [ảnh](evidence/ui/UI-REQ-01-gui-yeu-cau.jpg) |
| UI-REQ-02 | ✅ Đạt | "Vui lòng chọn cách nhận đồ."; chọn vận chuyển rồi gửi thì thành công | |
| UI-REQ-03 | ✅ Đạt | "Đã hủy", "Bên hủy: Người xin nhận", toast "Đã hủy yêu cầu." | [ảnh](evidence/ui/UI-REQ-03-yeu-cau-da-gui.jpg) |
| UI-APR-01 | ✅ Đạt (vòng 2) | Chấp nhận > xác nhận: chuyển sang `handover.html?postId=…&accepted=1`, hiện SĐT, email của người nhận | [vòng 1](evidence/ui/UI-APR-01-chap-nhan-mo-trang-ban-giao.jpg), [vòng 2](evidence/ui/UI-APR-01-chap-nhan-sau-khi-sua.jpg) |
| UI-APR-02 | ✅ Đạt (vòng 2) | "Đã từ chối yêu cầu."; thẻ "Bị từ chối" kèm lý do | [ảnh](evidence/ui/UI-APR-02-tu-choi-kem-ly-do.jpg) |
| UI-HO-01 | ✅ Đạt (vòng 2) | Nhập 09:00 một ngày tới và "Cổng thư viện Tạ Quang Bửu" > Lưu: "Đã lưu thông tin bàn giao…"; API trả đúng 02:00 UTC (09:00 giờ Việt Nam) | [ảnh](evidence/ui/UI-HO-01-luu-thong-tin-ban-giao.jpg) |
| UI-HO-02 | ✅ Đạt (vòng 2) | "Đã hủy bàn giao. Món đồ đã mở lại để nhận yêu cầu.", có nút "Xét các yêu cầu còn chờ". Kiểm thêm BUG-01: số chờ đánh giá trên menu tăng 1 → 2 ngay (frontend cũ: vẫn 1) | [ảnh](evidence/ui/UI-HO-02-huy-ban-giao-so-tang-ngay.jpg) |
| UI-HO-03 | ✅ Đạt (vòng 2) | "Bàn giao thành công. Cảm ơn bạn đã sẻ chia!", hiện khung đánh giá người nhận | [vòng 1](evidence/ui/UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg), [vòng 2](evidence/ui/UI-HO-04-sau-khi-sua-BUG-01.jpg) |
| UI-HO-04 | ✅ Đạt (vòng 2, sau khi sửa BUG-01) | Vòng 1: số vẫn là 1, phải tải lại trang (**BUG-01**). Vòng 2: số cạnh "Lịch sử trao nhận" tăng 1 → 2 ngay, không tải lại trang | [trước](evidence/ui/UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg), [sau](evidence/ui/UI-HO-04-sau-khi-sua-BUG-01.jpg) |
| UI-HO-05 | ✅ Đạt (vòng 2) | Có mục chờ đánh giá; danh sách có lượt "Bạn cho"; lọc "Đã nhận" hiện "Chưa có lượt trao nhận nào" | [vòng 1](evidence/ui/UI-HO-05-lich-su-va-cho-danh-gia.jpg), [vòng 2](evidence/ui/UI-HO-05-lich-su-sau-khi-sua.jpg) |
| UI-NOTI-01 | ✅ Đạt (vòng 2) | Chuông 1; "Lê Hoàng Cường muốn nhận…"; bấm mở `post-requests.html?postId=…`, chuông hết số | [vòng 1](evidence/ui/UI-NOTI-01-chuong-thong-bao.jpg), [vòng 2](evidence/ui/UI-NOTI-01-chuong-sau-khi-sua.jpg) |
| UI-NOTI-02 | ✅ Đạt (vòng 2) | Chuông 5; đủ 5 loại, mới nhất trước: bài bị ẩn, được đánh giá 5 sao, bàn giao hoàn thành, thông tin bàn giao thay đổi, yêu cầu được chấp nhận; có thời gian tương đối; đánh dấu tất cả thì chuông hết số | [vòng 1](evidence/ui/UI-NOTI-02-danh-sach-thong-bao.jpg), [vòng 2](evidence/ui/UI-NOTI-02-du-loai-thong-bao-sau-khi-sua.jpg) |
| UI-NOTI-03 | ✅ Đạt (vòng 2, sau khi sửa BUG-02) | Ca mới. Backend chạy UTC, hẹn 06:30 giờ Việt Nam. Trước khi sửa: chuông ghi "23:30 11/01/2027" trong khi trang Bàn giao ghi 06:30 12/1/27 (**BUG-02**). Sau khi sửa: chuông ghi "06:30 <đúng ngày>", khớp trang Bàn giao | [trước](evidence/ui/UI-NOTI-03-truoc-khi-sua-BUG-02.jpg), [sau](evidence/ui/UI-NOTI-03-sau-khi-sua-BUG-02.jpg), [trang Bàn giao](evidence/ui/UI-NOTI-03-trang-ban-giao-gio-dung.jpg) |
| UI-RVW-01 | ✅ Đạt (vòng 1, kiểm lại phần số đếm ở vòng 2) | Vòng 1: "Vui lòng chọn số sao"; bộ đếm "30 / 1000"; gửi xong "Bạn đã đánh giá…". Vòng 2 (BUG-01): gửi đánh giá 5 sao, số chờ đánh giá trên menu giảm 2 → 1 ngay (frontend cũ: vẫn 2) | [vòng 1](evidence/ui/UI-RVW-01-hop-thoai-danh-gia.jpg), [vòng 2](evidence/ui/UI-RVW-01-gui-danh-gia-so-giam-ngay.jpg) |
| UI-RVW-02 | ✅ Đạt | 5.0 sao, phân bố, bộ lọc, nhận xét; không có SĐT, email | [ảnh](evidence/ui/UI-RVW-02-ho-so-cong-khai.jpg) |
| UI-RVW-03 | ✅ Đạt | "Không tìm thấy người dùng" | |
| UI-ADM-01 | ✅ Đạt (vòng 2) | "Bạn không có quyền quản trị", không hiện dữ liệu | |
| UI-ADM-02 | ✅ Đạt | "Đã khóa tài khoản a@gmail.com."; hiện thời điểm, lý do, nút Mở khóa; bài của A biến khỏi trang chủ | [ảnh](evidence/ui/UI-ADM-02-quan-ly-nguoi-dung.jpg) |
| UI-ADM-03 | ✅ Đạt | Nút "Ẩn bài" của bài đang giữ bị tắt, có giải thích | [ảnh](evidence/ui/UI-ADM-03-khong-an-bai-dang-ban-giao.jpg) |
| UI-ADM-04 | ✅ Đạt | "Vui lòng nhập lý do"; có lý do: "Đã ẩn bài …" | |
| UI-ADM-05 | ✅ Đạt | Hộp xác nhận nói rõ hậu quả; "Đã mở khóa tài khoản a@gmail.com." | |
| UI-ADM-06 | ✅ Đạt | "Đã thêm danh mục “Đồ chơi”."; "đỒ CHƠI" báo "Danh mục đã tồn tại" | |
| UI-ADM-07 | ✅ Đạt | "Đã ẩn đánh giá."; thẻ "Bị ẩn" kèm thời điểm, lý do; hồ sơ C còn 0 đánh giá | |
| UI-ADM-08 | ✅ Đạt | Đổi thành "sách vở" báo "Danh mục đã tồn tại"; đổi thành "Đồ chơi trẻ em" thành công, bộ lọc trang quản lý bài hiện tên mới | |
| UI-ADM-09 | ✅ Đạt | "Đã hiển thị lại bài “Chuột máy tính có dây Logitech”.", bài về trang chủ; "Đã hiển thị lại đánh giá.", hồ sơ C về 5.0 sao, 1 đánh giá | |

Nhật ký các lần chạy vòng 2: [evidence/ui-regression-run.log](evidence/ui-regression-run.log).
