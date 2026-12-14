# Báo cáo lỗi (Bug report)

Lỗi tìm được qua hai vòng kiểm thử. Mức độ lỗi theo [kế hoạch kiểm thử, mục 4.4](../README.md#44-mức-độ-lỗi).

| Vòng | Ngày | Người thực hiện | Mã nguồn | Việc đã làm |
|---|---|---|---|---|
| 1 | 12/12/2026 | Lê Khánh Ngọc | commit `84f65a5` (`main`) | Chạy toàn bộ test hệ thống, pytest, frontend, giao diện; tìm ra BUG-01 |
| 2 | 13–14/12/2026 | Thái Sơn | nhánh `fix/checklist9` (từ `main` `db7f9e9`), đã merge vào `main` qua PR #18 (commit `edff671`) | Rà soát code backend, tìm ra BUG-02; sửa BUG-01, BUG-02; thêm test; kiểm thử lại và kiểm thử hồi quy, trong lúc đó tìm ra và sửa BUG-03 |

## Tổng hợp

| Mã | Tên | Mức độ | Ưu tiên | Trạng thái | Phát hiện bởi |
|---|---|---|---|---|---|
| BUG-01 | Số lượt chờ đánh giá trên menu không cập nhật sau khi hoàn thành bàn giao | Trung bình | Trung bình | Đã đóng | UI-HO-04 |
| BUG-02 | Giờ hẹn trong thông báo đổi bàn giao lệch 7 tiếng khi server không đặt giờ Việt Nam | Trung bình | Cao | Đã đóng | Rà soát code, NOTI-15 |
| BUG-03 | Hết phiên đăng nhập có lúc bị đưa về trang chủ, không báo hết phiên, mất đường quay lại | Trung bình | Cao | Đã đóng | UI-CMN-03 (chạy hồi quy) |

| Mức độ | Mở | Đã có bản sửa | Đã đóng |
|---|---|---|---|
| Nghiêm trọng | 0 | 0 | 0 |
| Cao | 0 | 0 | 0 |
| Trung bình | 0 | 0 | 3 |
| Thấp | 0 | 0 | 0 |

Ba lỗi đã chuyển sang **Đã đóng** ngày 14/12/2026: PR #18 merge vào `main` (commit `edff671`), CI trên `main`
xanh ([lần chạy](https://github.com/DevVoid-echoi/group_8_software_engineering/actions/runs/49234408146)).

BUG-02, BUG-03 có ưu tiên Cao dù mức độ chỉ Trung bình. BUG-02 chỉ hiện ra khi chạy trên máy chủ thật (thường đặt
giờ UTC) nên phải sửa trước khi triển khai. BUG-03 làm ca ưu tiên Cao UI-CMN-03 lúc đạt lúc không, chặn tiêu chí
kết thúc kiểm thử.

---

## BUG-01: Số lượt chờ đánh giá trên menu không cập nhật sau khi hoàn thành bàn giao

| Mục | Nội dung |
|---|---|
| User story | US12.5 Xem lượt chờ đánh giá |
| Test case | UI-HO-04 (kiểm lại thêm UI-HO-02, UI-HO-03, UI-RVW-01) |
| Mức độ | Trung bình: số liệu sai nhưng có cách đi vòng (tải lại trang), không mất dữ liệu |
| Môi trường | Windows 11, Chromium, frontend `localhost:5500`, backend `localhost:3000`, dữ liệu mẫu, commit `84f65a5` |
| Người phát hiện | Lê Khánh Ngọc (vòng 1) |
| Người sửa | Hoàng Huy, commit `ac2de7b` (PR #15). PR #15 bị đóng mà không merge, nên bản sửa được đưa vào nhánh `fix/checklist9` bằng cherry-pick, thành commit `a93b0ed`, vẫn ghi tác giả Hoàng Huy |
| Trạng thái | Đã đóng ngày 14/12/2026 (sửa, kiểm lại đạt ngày 13/12/2026; merge vào `main` qua PR #18) |

**Các bước tái hiện**

1. Đăng nhập B (b@gmail.com). Menu "Lịch sử trao nhận" hiện số **1** (lượt "Bàn học gấp gọn gỗ thông" đang chờ B đánh giá).
2. B chấp nhận yêu cầu của C cho bài "Giáo trình Giải tích 1 và Đại số tuyến tính".
3. Ở trang Bàn giao, bấm "Đã bàn giao thành công" rồi "Xác nhận đã bàn giao".
4. Trang báo "Bàn giao thành công" và hiện khung "Đánh giá người nhận". Nhìn số cạnh menu "Lịch sử trao nhận".

**Kết quả mong đợi:** số tăng lên **2** ngay, vì vừa có thêm một lượt cần đánh giá.

**Kết quả thực tế:** số vẫn là **1**, phải tải lại trang (F5) mới thấy 2. Chiều ngược lại cũng sai: gửi đánh giá
xong, danh sách chờ đã bớt nhưng số trên menu vẫn giữ số cũ. Hủy bàn giao cũng vậy.

**Nguyên nhân:** `frontend/js/components/header.js` chỉ tính số lượt chờ đánh giá một lần khi trang vừa mở. Các
thao tác làm đổi số này (hoàn thành, hủy bàn giao, gửi đánh giá) không báo cho header tính lại.

**Cách sửa (commit `a93b0ed`, gốc là `ac2de7b`):** thêm `refreshPendingReviewCount()` trong `header.js`, gọi sau
khi gửi đánh giá (`review-dialog.js`) và sau khi hoàn thành hoặc hủy bàn giao (`handover.js`). Không đổi API, database.

**Kiểm lại (13/12/2026):** chạy cùng kịch bản trên frontend cũ và frontend đã sửa, để chắc kịch bản thật sự bắt được lỗi:

| Ca | Frontend cũ (`main` `db7f9e9`) | Frontend đã sửa (`a93b0ed`) |
|---|---|---|
| UI-HO-04: hoàn thành bàn giao | ❌ số 1 → 1 | ✅ số 1 → 2 |
| UI-RVW-01: gửi đánh giá 5 sao | ❌ số 2 → 2 | ✅ số 2 → 1 |
| UI-HO-02: hủy bàn giao | ❌ số 1 → 1 | ✅ số 1 → 2 |
| UI-HO-03: hoàn thành bàn giao | ✅ | ✅ |

**Bằng chứng:**

- Trước khi sửa (vòng 1): [UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg](evidence/ui/UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg),
  trang đã báo "Bàn giao thành công" nhưng menu vẫn hiện 1.
- Sau khi sửa: [UI-HO-04-sau-khi-sua-BUG-01.jpg](evidence/ui/UI-HO-04-sau-khi-sua-BUG-01.jpg) (menu hiện 2),
  [UI-RVW-01-gui-danh-gia-so-giam-ngay.jpg](evidence/ui/UI-RVW-01-gui-danh-gia-so-giam-ngay.jpg) (menu còn 1),
  [UI-HO-02-huy-ban-giao-so-tang-ngay.jpg](evidence/ui/UI-HO-02-huy-ban-giao-so-tang-ngay.jpg) (menu hiện 2).
- Nhật ký cả ba lần chạy: [evidence/ui-regression-run.log](evidence/ui-regression-run.log).

---

## BUG-02: Giờ hẹn trong thông báo đổi bàn giao lệch 7 tiếng khi server không đặt giờ Việt Nam

| Mục | Nội dung |
|---|---|
| User story | US11.3 Thông báo thay đổi bàn giao |
| Test case | NOTI-15 (hệ thống), `test_handover_detail_uses_vietnam_time` và `test_handover_updated_notification_uses_vietnam_time` (pytest), UI-NOTI-03 (giao diện) |
| Mức độ | Trung bình: câu thông báo ghi sai giờ, có lúc sai cả ngày; có cách đi vòng (trang Bàn giao vẫn hiện giờ đúng); không mất dữ liệu |
| Môi trường | Lỗi xảy ra khi máy chạy backend **không** đặt múi giờ UTC+7, ví dụ máy chủ cloud, Docker, GitHub Actions (mặc định UTC). Máy của nhóm đặt giờ Việt Nam nên không thấy. Tái hiện trên macOS, backend chạy với `TZ=UTC`, Chromium đặt giờ Việt Nam, commit `a93b0ed` |
| Người phát hiện | Thái Sơn, khi rà soát code backend (vòng 2) |
| Người sửa | Thái Sơn, commit `3b33a17` |
| Trạng thái | Đã đóng ngày 14/12/2026 (sửa, kiểm lại đạt ngày 13/12/2026; merge vào `main` qua PR #18) |

**Các bước tái hiện**

1. Chạy backend trên máy đặt giờ UTC: `TZ=UTC uvicorn app.main:app --port 3000` (hoặc triển khai lên máy chủ cloud).
2. A chấp nhận yêu cầu của B. Ở trang Bàn giao, A nhập thời gian **06:30 ngày 12/01/2027**, địa điểm
   "Cổng trường ĐHBK", bấm "Lưu thông tin".
3. B đăng nhập, bấm chuông thông báo.

**Kết quả mong đợi:** thông báo ghi "nhận trực tiếp - **06:30 12/01/2027** - tại Cổng trường ĐHBK", theo giờ
Việt Nam như mẫu trong `apispec.md`, mục 8.21.

**Kết quả thực tế:** thông báo ghi "nhận trực tiếp - **23:30 11/01/2027** - tại Cổng trường ĐHBK": lùi 7 tiếng,
sang cả ngày hôm trước. Trang Bàn giao của cùng lượt vẫn hiện đúng 06:30 12/1/27, nên hai chỗ ghi khác nhau và B
có thể đến nhầm ngày.

**Nguyên nhân:** database lưu đúng (`TIMESTAMPTZ`), API trả đúng (ISO 8601 có múi giờ), frontend tự đổi sang giờ
của trình duyệt nên trang Bàn giao đúng. Riêng câu thông báo được ghép sẵn ở backend: `_format_handover_detail`
trong `backend/app/handovers/service.py` gọi `m_time.astimezone()` **không tham số**, nên Python đổi sang múi
giờ **của máy đang chạy server**. Không test nào kiểm giờ trong câu thông báo (NOTI-04 chỉ kiểm địa điểm), nên CI
chạy UTC vẫn xanh.

**Cách sửa (commit `3b33a17`):** thêm hằng `VN_TZ = timezone(timedelta(hours=7))` và đổi thành
`m_time.astimezone(VN_TZ)`. Việt Nam không đổi giờ theo mùa nên dùng +7 cố định; không dùng
`ZoneInfo("Asia/Ho_Chi_Minh")` vì Windows phải cài thêm gói `tzdata`. Đã tìm trong `backend/app`: đây là chỗ
duy nhất đổi giờ theo máy chạy server. Không đổi API, database, frontend.

**Test thêm để lỗi không quay lại:**

- pytest `backend/tests/test_notification_time.py` (2 ca): tự đặt múi giờ của tiến trình test thành UTC
  (`TZ=UTC` + `time.tzset()`) rồi kiểm câu thông báo. Windows không có `tzset` nên trên Windows test chỉ kiểm
  được kết quả sau khi sửa; CI (Linux, UTC) kiểm được cả hai chiều.
- Ca hệ thống NOTI-15, cùng cách làm.
- Ca giao diện UI-NOTI-03.

**Bằng chứng:**

| | Trước khi sửa | Sau khi sửa |
|---|---|---|
| pytest | 2 ca **không đạt**, ra "23:30 11/01/2027" thay vì "06:30 12/01/2027" | 2 ca đạt, cả khi chạy với `TZ=UTC` thật |
| Giao diện (chuông) | [UI-NOTI-03-truoc-khi-sua-BUG-02.jpg](evidence/ui/UI-NOTI-03-truoc-khi-sua-BUG-02.jpg) | [UI-NOTI-03-sau-khi-sua-BUG-02.jpg](evidence/ui/UI-NOTI-03-sau-khi-sua-BUG-02.jpg) |
| Trang Bàn giao (đối chiếu) | [UI-NOTI-03-trang-ban-giao-gio-dung.jpg](evidence/ui/UI-NOTI-03-trang-ban-giao-gio-dung.jpg): 06:30 12/1/27, đúng ở cả hai lần | |

Nhật ký: [evidence/BUG-02-pytest-truoc-va-sau-khi-sua.log](evidence/BUG-02-pytest-truoc-va-sau-khi-sua.log),
[evidence/ui-regression-run.log](evidence/ui-regression-run.log).

---

## BUG-03: Hết phiên đăng nhập có lúc bị đưa về trang chủ, không báo hết phiên, mất đường quay lại

| Mục | Nội dung |
|---|---|
| User story | US03 Đăng nhập (giữ và kết thúc phiên đăng nhập) |
| Test case | UI-CMN-03 |
| Mức độ | Trung bình: phiên vẫn bị xóa đúng, không lộ dữ liệu; nhưng về sai trang, không báo lý do, mất `?next` và phần đang nhập dở; có cách đi vòng (tự đăng nhập lại) |
| Môi trường | macOS, Chromium headless, frontend cổng 5501, backend cổng 3001, commit `fefd0e1`. Lỗi có sẵn trên `main` từ khi thêm chức năng thông báo (Sprint 3), không do bản sửa BUG-01, BUG-02 gây ra |
| Người phát hiện | Thái Sơn, khi chạy tự động lại UI-CMN-03 trong kiểm thử hồi quy (vòng 2). Vòng 1 ca này đạt vì lần đó gặp đúng thứ tự trả về |
| Người sửa | Thái Sơn, commit `405671e` |
| Trạng thái | Đã đóng ngày 14/12/2026 (sửa, kiểm lại đạt cùng ngày; merge vào `main` qua PR #18) |

**Các bước tái hiện (cách 1, lần nào cũng xảy ra)**

1. Đăng nhập. Mở Hồ sơ > "Sửa hồ sơ", nhập dở ô Khu vực / địa chỉ, chưa bấm Lưu.
2. Để nguyên trang tới khi token hết hạn (token sống 7 ngày; khi kiểm thử dùng token ký đúng secret, còn hạn 15 giây).
3. Chờ tối đa 30 giây, tới lần chuông thông báo tự hỏi lại server.

**Cách 2 (đúng các bước của UI-CMN-03, lúc có lúc không):** đặt vào localStorage một token sai chữ ký, mở
`pages/my-posts.html`. Lặp 10 lần thì 3 lần bị về trang chủ.

**Kết quả mong đợi:** chuyển sang `login.html?expired=1&next=…`, hiện "Phiên đăng nhập đã hết hạn, vui lòng đăng
nhập lại."; đăng nhập xong quay lại đúng trang đang dùng (theo đặc tả UI-CMN-03).

**Kết quả thực tế:** về trang chủ ở trạng thái khách, không có câu báo nào, mất `?next`. Ở cách 1, phần đang nhập
dở cũng mất mà người dùng không biết vì sao.

**Nguyên nhân:** frontend có hai chỗ gọi API. `api/client.js` (mọi trang) gặp 401 thì xóa phiên, rồi trang gọi
`redirectToLoginExpired()`. Riêng `api/notifications.js` (chuông thông báo) tự viết hàm gọi API riêng và gặp 401
thì gọi `logout()`: hàm dành cho nút "Đăng xuất", đưa về trang chủ. Header gọi API của chuông ngay khi mở trang và
30 giây một lần, nên:

- lúc mở trang, lời gọi nào trả 401 trước thì quyết định trang đích (cách 2);
- token hết hạn khi trang đang mở thì chỉ có chuông gọi API, nên lần nào cũng về trang chủ (cách 1).

Nhờ ghi lại stack trace của lệnh chuyển trang, lần không đạt nào cũng chỉ ra cùng một chỗ:
`logout @ utils/auth-guard.js:41 < request @ api/notifications.js:18`.

**Cách sửa (commit `405671e`):** trong `api/notifications.js`, đổi `logout()` thành `redirectToLoginExpired()`,
giống các phần khác. Không đổi backend, API.

**Kiểm lại:**

| Kịch bản | Trước khi sửa | Sau khi sửa |
|---|---|---|
| UI-CMN-03 lặp 10 lần | ❌ 3 lần về trang chủ, 7 lần đúng | ✅ 10/10 lần về `login.html?expired=1` |
| Token hết hạn khi đang sửa hồ sơ | ❌ về `index.html`, không có câu báo | ✅ về `login.html?expired=1&next=%2Fpages%2Fprofile.html`, có câu báo |

**Bằng chứng:** [UI-CMN-03-truoc-khi-sua-BUG-03.jpg](evidence/ui/UI-CMN-03-truoc-khi-sua-BUG-03.jpg) (bị đưa
về trang chủ), [UI-CMN-03-sau-khi-sua-BUG-03.jpg](evidence/ui/UI-CMN-03-sau-khi-sua-BUG-03.jpg) (trang đăng
nhập báo hết phiên), nhật ký lần 3 và 4 trong [evidence/ui-regression-run.log](evidence/ui-regression-run.log).

**Việc còn lại (không bắt buộc):** phần đang nhập dở vẫn mất khi hết phiên. Muốn giữ lại thì phải lưu nháp vào
trình duyệt trước khi chuyển trang; ngoài phạm vi lần sửa này.

---

## Ghi nhận khác (không phải lỗi)

| Mã | Ghi nhận | Kết luận |
|---|---|---|
| OBS-01 | Bài "Bàn học gấp gọn gỗ thông" hiện ảnh thay thế ↻ | Đúng thiết kế: bài mẫu này cố ý không có ảnh (UI-POST-09 đạt) |
| OBS-02 | Bài xóa khi chưa có yêu cầu nào thì admin không thấy trong "Đã xóa" | Đúng thiết kế US08: bài chưa có yêu cầu bị xóa hẳn, chỉ bài đã có yêu cầu mới xóa mềm |
| OBS-03 | `GET /api/admin/stats` (Feature 13 Dashboard) có trong `apispec.md` nhưng gọi trả 404 | Ngoài phạm vi: Feature 13 không có user story, chưa cài đặt. Nên ghi rõ trong `apispec.md` là chưa làm |
| OBS-04 | Bộ test hệ thống chạy khoảng 14 phút trên Supabase (hơn 1000 lời gọi API) | Do độ trễ mạng tới Supabase, mỗi ca tự dựng dữ liệu riêng. CI chạy PostgreSQL cục bộ nên nhanh hơn nhiều |
| OBS-05 | Đăng xuất chỉ xóa token ở trình duyệt; token cũ (nếu bị lộ) vẫn dùng được tới khi hết hạn (7 ngày) | Đúng thiết kế hiện tại: JWT không lưu trạng thái, `apispec.md` không có API đăng xuất hay đổi mật khẩu. Token bị sửa, ký sai, hết hạn đều bị chặn (AUTH-15…17, 7 ca pytest mới đều đạt). Tài khoản bị khóa thì token cũ bị chặn ngay (`test_lock_and_unlock`). Nếu sau này cần thu hồi token: thêm cột `token_version` vào `users` và ghi vào token |
| OBS-06 | Đổi quyền một tài khoản thẳng trong database: backend áp dụng ngay, nhưng menu "Quản trị" trên giao diện chỉ hiện hoặc ẩn sau khi mở trang Hồ sơ hoặc đăng nhập lại | Không phải lỗi bảo mật: backend đọc quyền từ database ở mỗi lần gọi, không tin quyền ghi trong token (ADM-17, `test_role_is_read_from_database_not_token` đạt). Menu đọc thông tin người dùng lưu trong trình duyệt nên cập nhật trễ. Hiện không có chức năng đổi quyền trên giao diện nên chỉ ghi nhận |
