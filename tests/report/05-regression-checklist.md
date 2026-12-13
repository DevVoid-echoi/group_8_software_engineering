# Checklist kiểm thử hồi quy (Regression checklist)

Kiểm thử hồi quy: sau mỗi lần sửa code, chạy lại để chắc phần **cũ** vẫn chạy đúng. Dùng checklist này:

- trước khi merge một PR vào `main`;
- sau khi sửa một lỗi trong [báo cáo lỗi](01-bug-report.md);
- trước mỗi buổi demo.

Đánh dấu `[x]` khi đạt. Ghi commit đã kiểm ở đầu mỗi lần dùng.

## A. Bộ tự động (bắt buộc, mọi lần)

| # | Việc | Lệnh | Đạt khi |
|---|---|---|---|
| A1 | CI trên PR xanh | Xem tab Checks của PR | Cả 2 job `backend` và `frontend` xanh |
| A2 | Test tích hợp backend | `cd backend; $env:PYTHONUTF8="1"; .venv\Scripts\python -m pytest -q` | `78 passed` (hoặc nhiều hơn nếu có test mới) |
| A3 | Hợp đồng API frontend | `cd frontend; npm run test:posts` | 20 dấu ✓, không có ✗ |
| A4 | Test hệ thống | `$env:PYTHONUTF8="1"; backend\.venv\Scripts\python tests\system\run_system_tests.py` | `150/150 test case đạt` |
| A5 | Schema dựng lại được từ đầu | A2, A4 tự dựng schema mới từ `schema.sql` | Không lỗi khi dựng schema |

Chỉ sửa một phần thì có thể chạy nhanh nhóm liên quan trước, ví dụ sửa bàn giao:
`run_system_tests.py --only HO,APR,E2E`. **Trước khi merge vẫn chạy đủ A4.**

## B. Chọn nhóm cần chạy lại theo phần code đã sửa

| Sửa ở đâu | Chạy lại nhóm tự động | Chạy lại ca giao diện |
|---|---|---|
| `backend/app/auth`, `users` | AUTH, PRO, ADM | UI-AUTH, UI-CMN-02/03/04, UI-PRO |
| `backend/app/posts`, `categories` | POST, CAT, ADM, DB | UI-POST, UI-ADM-06/08 |
| `backend/app/receive_requests` | REQ, APR, NOTI, E2E | UI-REQ, UI-APR |
| `backend/app/handovers` | HO, APR, NOTI, RVW, E2E | UI-HO, UI-APR |
| `backend/app/notifications` | NOTI, E2E | UI-NOTI |
| `backend/app/reviews` | RVW, ADM, DB | UI-RVW, UI-HO-04/05 |
| `backend/app/admin` | ADM, E2E | UI-ADM, UI-AUTH-06 |
| `database/schema.sql`, migration | **Tất cả** | UI-POST-01, UI-HO-03 |
| `frontend/js/components/header.js` | – | UI-CMN, UI-NOTI, UI-HO-04, UI-ADM-01 |
| `frontend/js/api/`, `frontend/posts/` | A3 | UI-CMN-01/03, UI-POST |
| `frontend/css` | – | UI-CMN-05 và xem nhanh mọi trang |

## C. Kiểm nhanh giao diện trước demo (khoảng 10 phút)

Đi đúng luồng demo trong [demo.md](../../docs/increment/demo.md) trên dữ liệu mẫu:

- [ ] Trang chủ tải đủ bài, tìm "áo" + danh mục Quần áo ra đúng bài (UI-POST-01, 02)
- [ ] Khách mở chi tiết không thấy SĐT, email (UI-POST-04)
- [ ] Đăng nhập C, gửi yêu cầu (UI-AUTH-04, UI-REQ-01)
- [ ] Đăng nhập B, chuông có thông báo, bấm mở đúng trang (UI-NOTI-01)
- [ ] B chấp nhận, ghi thời gian, địa điểm, hoàn thành (UI-APR-01, UI-HO-01, UI-HO-03)
- [ ] **Số cạnh "Lịch sử trao nhận" tăng ngay** (UI-HO-04, kiểm BUG-01)
- [ ] B đánh giá C, hồ sơ công khai C có điểm (UI-RVW-01, 02)
- [ ] Admin khóa A, A không đăng nhập được, mở khóa lại (UI-ADM-02, UI-AUTH-06, UI-ADM-05)
- [ ] Admin ẩn rồi hiện lại một bài (UI-ADM-04, 09)
- [ ] Khung điện thoại 375 px không tràn ngang (UI-CMN-05)
- [ ] Console trình duyệt không có lỗi đỏ trong suốt luồng trên

## D. Kiểm riêng cho lỗi đã sửa

| Lỗi | Sau khi merge bản sửa, chạy lại | Trạng thái |
|---|---|---|
| BUG-01 (PR #15) | UI-HO-03, **UI-HO-04**, UI-HO-02 (hủy bàn giao), UI-RVW-01 (gửi đánh giá thì số giảm ngay), UI-HO-05 | Chờ merge PR #15 |

## E. Không được quên

- [ ] Không commit `backend/.env` (chứa mật khẩu database)
- [ ] Không chạy test vào schema `public` của nhóm (bộ chạy tự tạo schema tạm; dòng đầu `evidence/system-test-run.log` ghi tên schema `system_…`)
- [ ] Cập nhật [02-system-test-results.md](02-system-test-results.md) (bộ chạy tự ghi) và [README.md](README.md) của báo cáo nếu số liệu đổi
