# Báo cáo lỗi (Bug report)

Lỗi tìm được trong vòng kiểm thử toàn hệ thống ngày 12/12/2026 trên commit `84f65a5` (`main`).
Mức độ lỗi theo [kế hoạch kiểm thử, mục 4.4](../README.md#44-mức-độ-lỗi).

## Tổng hợp

| Mã | Tên | Mức độ | Ưu tiên | Trạng thái | Phát hiện bởi |
|---|---|---|---|---|---|
| BUG-01 | Số lượt chờ đánh giá trên menu không cập nhật sau khi hoàn thành bàn giao | Trung bình | Trung bình | Đã có bản sửa, chờ merge (PR #15) | UI-HO-04 |

| Mức độ | Mở | Đã có bản sửa | Đã đóng |
|---|---|---|---|
| Nghiêm trọng | 0 | 0 | 0 |
| Cao | 0 | 0 | 0 |
| Trung bình | 0 | 1 | 0 |
| Thấp | 0 | 0 | 0 |

Bộ test tự động (150 ca hệ thống, 78 ca pytest, 20 ca frontend) không tìm thấy lỗi nào: mọi ca đều đạt.

---

## BUG-01: Số lượt chờ đánh giá trên menu không cập nhật sau khi hoàn thành bàn giao

| Mục | Nội dung |
|---|---|
| User story | US12.5 Xem lượt chờ đánh giá |
| Test case | UI-HO-04 |
| Mức độ | Trung bình: số liệu sai nhưng có cách đi vòng (tải lại trang), không mất dữ liệu |
| Môi trường | Windows 11, Chromium, frontend `localhost:5500`, backend `localhost:3000`, dữ liệu mẫu, commit `84f65a5` |
| Người phát hiện | Lê Khánh Ngọc |
| Người sửa | Hoàng Huy, commit `ac2de7b` trong PR #15 |
| Trạng thái | Đã có bản sửa, **chưa merge** vào `main` |

**Các bước tái hiện**

1. Đăng nhập B (b@gmail.com). Menu "Lịch sử trao nhận" hiện số **1** (lượt "Bàn học gấp gọn gỗ thông" đang chờ B đánh giá).
2. B chấp nhận yêu cầu của C cho bài "Giáo trình Giải tích 1 và Đại số tuyến tính".
3. Ở trang Bàn giao, bấm "Xác nhận đã bàn giao" > xác nhận.
4. Trang báo "Bàn giao thành công" và hiện khung "Đánh giá người nhận". Nhìn số cạnh menu "Lịch sử trao nhận".

**Kết quả mong đợi:** số tăng lên **2** ngay, vì vừa có thêm một lượt cần đánh giá.

**Kết quả thực tế:** số vẫn là **1**. Phải tải lại trang (F5) mới thấy 2. Lỗi ngược lại cũng xảy ra: gửi đánh giá
xong, danh sách chờ đã bớt nhưng số trên menu vẫn giữ số cũ.

**Bằng chứng:** [UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg](evidence/ui/UI-HO-03-hoan-thanh-ban-giao-BUG-01.jpg):
trang đã báo "Bàn giao thành công" nhưng menu vẫn hiện 1.

**Nguyên nhân:** `frontend/js/components/header.js` chỉ tính số lượt chờ đánh giá một lần khi trang vừa mở. Các
thao tác làm đổi số này (hoàn thành, hủy bàn giao, gửi đánh giá) không báo cho header tính lại.

**Cách sửa (commit `ac2de7b`):** thêm `refreshPendingReviewCount()` trong `header.js`, gọi sau khi gửi đánh giá
(`review-dialog.js`) và sau khi hoàn thành hoặc hủy bàn giao (`handover.js`). Không đổi API, database.

**Việc còn lại:** merge PR #15, rồi chạy lại UI-HO-03, UI-HO-04, UI-RVW-01 theo
[checklist hồi quy](05-regression-checklist.md).

---

## Ghi nhận khác (không phải lỗi)

| Mã | Ghi nhận | Kết luận |
|---|---|---|
| OBS-01 | Bài "Bàn học gấp gọn gỗ thông" hiện ảnh thay thế ↻ | Đúng thiết kế: bài mẫu này cố ý không có ảnh (UI-POST-09 đạt) |
| OBS-02 | Bài xóa khi chưa có yêu cầu nào thì admin không thấy trong "Đã xóa" | Đúng thiết kế US08: bài chưa có yêu cầu bị xóa hẳn, chỉ bài đã có yêu cầu mới xóa mềm |
| OBS-03 | `GET /api/admin/stats` (Feature 13 Dashboard) có trong `apispec.md` nhưng gọi trả 404 | Ngoài phạm vi: Feature 13 không có user story, chưa cài đặt. Nên ghi rõ trong `apispec.md` là chưa làm |
| OBS-04 | Bộ test hệ thống chạy khoảng 14 phút trên Supabase (1072 lời gọi API) | Do độ trễ mạng tới Supabase, mỗi ca tự dựng dữ liệu riêng. CI chạy PostgreSQL cục bộ nên nhanh hơn nhiều |
