# Kết quả test case giao diện

Đặc tả từng ca: [cases/01-ui-test-cases.md](../cases/01-ui-test-cases.md).

| Mục | Giá trị |
|---|---|
| Ngày chạy | 12/12/2026 |
| Người chạy | Lê Khánh Ngọc |
| Mã nguồn | commit `84f65a5` (`main`) |
| Môi trường | Windows 11, Chromium; frontend `python -m http.server 5500`; backend `uvicorn` cổng 3000; PostgreSQL Supabase, schema riêng chỉ dùng cho lần chạy này, dựng từ `schema.sql` + `seed.sql` + `seed_demo.py` |
| Khung hình | 1024 × 768 (máy tính); 375 × 812 (điện thoại, UI-CMN-05) |
| **Kết quả** | **46/47 đạt**, 1 không đạt (BUG-01) |

| Nhóm | Số ca | Đạt | Không đạt |
|---|---|---|---|
| UI-CMN | 5 | 5 | 0 |
| UI-AUTH | 7 | 7 | 0 |
| UI-POST | 9 | 9 | 0 |
| UI-PRO | 2 | 2 | 0 |
| UI-REQ | 3 | 3 | 0 |
| UI-APR | 2 | 2 | 0 |
| UI-HO | 5 | 4 | 1 |
| UI-NOTI | 2 | 2 | 0 |
| UI-RVW | 3 | 3 | 0 |
| UI-ADM | 9 | 9 | 0 |
| **Tổng** | **47** | **46** | **1** |

## Chi tiết

| Mã | Kết quả | Kết quả thực tế | Bằng chứng |
|---|---|---|---|
| UI-CMN-01 | ✅ Đạt | Tắt backend: trang chủ hiện "Chưa tải được danh sách đồ" và hộp báo lỗi | |
| UI-CMN-02 | ✅ Đạt | `history.html` chuyển sang `login.html?next=…`, có câu "Bạn cần đăng nhập để tiếp tục." | |
| UI-CMN-03 | ✅ Đạt | Token sửa chữ ký: chuyển sang `login.html?expired=1&next=%2Fpages%2Fmy-posts.html`, hiện "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.", localStorage trống | |
| UI-CMN-04 | ✅ Đạt | Đăng xuất xóa token; trang cần đăng nhập chuyển về đăng nhập | |
| UI-CMN-05 | ✅ Đạt | Khung 375 px: `scrollWidth` = 375, không phần tử nào tràn ngang, bộ lọc xếp dọc | [ảnh](evidence/ui/UI-CMN-05-giao-dien-dien-thoai.jpg) |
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
| UI-APR-01 | ✅ Đạt | Chuyển sang trang bàn giao, hiện SĐT, email của C | [ảnh](evidence/ui/UI-APR-01-chap-nhan-mo-trang-ban-giao.jpg) |
| UI-APR-02 | ✅ Đạt | "Đã từ chối yêu cầu."; thẻ "Bị từ chối" kèm lý do | |
| UI-HO-01 | ✅ Đạt | "Đã lưu thông tin bàn giao…" | |
| UI-HO-02 | ✅ Đạt | "Đã hủy bàn giao. Món đồ đã mở lại để nhận yêu cầu.", có nút "Xét các yêu cầu còn chờ" | |
| UI-HO-03 | ✅ Đạt | "Bàn giao thành công", hiện khung "Đánh giá người nhận" | [ảnh](evidence/ui/UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg) |
| UI-HO-04 | ❌ Không đạt | Số cạnh "Lịch sử trao nhận" vẫn là 1 (đúng phải là 2); tải lại trang mới đúng. Xem **BUG-01** | [ảnh](evidence/ui/UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg) |
| UI-HO-05 | ✅ Đạt | Có mục chờ đánh giá; lọc "Đã nhận" hiện trạng thái trống | [ảnh](evidence/ui/UI-HO-05-lich-su-va-cho-danh-gia.jpg) |
| UI-NOTI-01 | ✅ Đạt | Chuông 1; "Lê Hoàng C muốn nhận…"; bấm mở `post-requests.html?postId=2`, chuông hết số | [ảnh](evidence/ui/UI-NOTI-01-chuong-thong-bao.jpg) |
| UI-NOTI-02 | ✅ Đạt | 5 thông báo đúng câu chữ: bài bị ẩn, được đánh giá 5 sao, bàn giao hoàn thành, thông tin bàn giao thay đổi, yêu cầu được chấp nhận; đánh dấu tất cả thì chuông hết số | [ảnh](evidence/ui/UI-NOTI-02-danh-sach-thong-bao.jpg) |
| UI-RVW-01 | ✅ Đạt | "Vui lòng chọn số sao"; bộ đếm "30 / 1000"; gửi xong "Bạn đã đánh giá…" | [ảnh](evidence/ui/UI-RVW-01-hop-thoai-danh-gia.jpg) |
| UI-RVW-02 | ✅ Đạt | 5.0 sao, phân bố, bộ lọc, nhận xét; không có SĐT, email | [ảnh](evidence/ui/UI-RVW-02-ho-so-cong-khai.jpg) |
| UI-RVW-03 | ✅ Đạt | "Không tìm thấy người dùng" | |
| UI-ADM-01 | ✅ Đạt | "Bạn không có quyền quản trị" | |
| UI-ADM-02 | ✅ Đạt | "Đã khóa tài khoản a@gmail.com."; hiện thời điểm, lý do, nút Mở khóa; bài của A biến khỏi trang chủ | [ảnh](evidence/ui/UI-ADM-02-quan-ly-nguoi-dung.jpg) |
| UI-ADM-03 | ✅ Đạt | Nút "Ẩn bài" của bài đang giữ bị tắt, có giải thích | [ảnh](evidence/ui/UI-ADM-03-khong-an-bai-dang-ban-giao.jpg) |
| UI-ADM-04 | ✅ Đạt | "Vui lòng nhập lý do"; có lý do: "Đã ẩn bài …" | |
| UI-ADM-05 | ✅ Đạt | Hộp xác nhận nói rõ hậu quả; "Đã mở khóa tài khoản a@gmail.com." | |
| UI-ADM-06 | ✅ Đạt | "Đã thêm danh mục “Đồ chơi”."; "đỒ CHƠI" báo "Danh mục đã tồn tại" | |
| UI-ADM-07 | ✅ Đạt | "Đã ẩn đánh giá."; thẻ "Bị ẩn" kèm thời điểm, lý do; hồ sơ C còn 0 đánh giá | |
| UI-ADM-08 | ✅ Đạt | Đổi thành "sách vở" báo "Danh mục đã tồn tại"; đổi thành "Đồ chơi trẻ em" thành công, bộ lọc trang quản lý bài hiện tên mới | |
| UI-ADM-09 | ✅ Đạt | "Đã hiển thị lại bài “Chuột máy tính có dây Logitech”.", bài về trang chủ; "Đã hiển thị lại đánh giá.", hồ sơ C về 5.0 sao, 1 đánh giá | |
