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
| A2 | Test tích hợp backend | `cd backend; $env:PYTHONUTF8="1"; .venv\Scripts\python -m pytest -q` | `87 passed` (hoặc nhiều hơn nếu có test mới) |
| A3 | Hợp đồng API frontend | `cd frontend; npm run test:posts` | 20 dấu ✓, không có ✗ |
| A4 | Test hệ thống | `$env:PYTHONUTF8="1"; backend\.venv\Scripts\python tests\system\run_system_tests.py` | `155/155 test case đạt` |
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

| Lỗi | Sau khi có bản sửa, chạy lại | Trạng thái |
|---|---|---|
| BUG-01 (commit `a93b0ed`, lấy từ PR #15) | UI-HO-03, **UI-HO-04**, UI-HO-02 (hủy bàn giao), UI-RVW-01 (gửi đánh giá thì số giảm ngay), UI-HO-05 | ✅ Đạt 14/12/2026 trên `405671e` |
| BUG-02 (commit `3b33a17`) | **NOTI-15**, `test_notification_time.py`, **UI-NOTI-03**, chạy với backend đặt `TZ=UTC`; nhóm HO, APR, NOTI, RVW, E2E | ✅ Đạt 13–14/12/2026 |
| BUG-03 (commit `405671e`) | **UI-CMN-03** lặp 10 lần và trường hợp token hết hạn khi đang nhập dở; A3; UI-CMN-01, UI-NOTI-01, 02 | ✅ Đạt 14/12/2026 |

## E. Không được quên

- [ ] Không commit `backend/.env` (chứa mật khẩu database)
- [ ] Không chạy test vào schema `public` của nhóm (bộ chạy tự tạo schema tạm; dòng đầu `evidence/system-test-run.log` ghi tên schema `system_…`)
- [ ] Cập nhật [02-system-test-results.md](02-system-test-results.md) (bộ chạy tự ghi) và [README.md](README.md) của báo cáo nếu số liệu đổi

## F. Nhật ký các lần dùng checklist

### Lần 1: 13–14/12/2026, sau khi sửa BUG-01, BUG-02, BUG-03

| Mục | Giá trị |
|---|---|
| Người chạy | Thái Sơn |
| Nhánh, commit | `fix/checklist9`, từ `main` `db7f9e9`; commit cuối `405671e` |
| Code đã sửa | `frontend/js/components/header.js`, `review-dialog.js`, `pages/handover.js` (BUG-01); `backend/app/handovers/service.py` (BUG-02); `frontend/js/api/notifications.js` (BUG-03); thêm test |
| Môi trường | macOS, Python 3.14.7, Node 26.11.0, Chromium headless; PostgreSQL Supabase, schema tạm cho từng bộ |

**A. Bộ tự động**

- [x] A1 CI trên PR #18: cả 2 job `backend` (`87 passed`, Linux, giờ UTC, PostgreSQL 16) và `frontend` (20/20)
  đều xanh trên commit `6d3fb41` ([lần chạy](https://github.com/DevVoid-echoi/group_8_software_engineering/actions/runs/49147675528))
- [x] A2 pytest: `87 passed` (commit `fefd0e1`) ([nhật ký](evidence/pytest-run.log))
- [x] A3 frontend: 20/20 ✓ (commit `405671e`) ([nhật ký](evidence/frontend-test-run.log))
- [x] A4 test hệ thống: `155/155 test case đạt` (commit `fefd0e1`) ([kết quả](02-system-test-results.md))
- [x] A5 schema dựng lại từ đầu: A2, A4 và bộ chạy giao diện đều dựng schema mới từ `schema.sql`, không lỗi

A2, A4 chạy trên `fefd0e1`. Commit sau đó (`405671e`) chỉ sửa một file frontend nên không cần chạy lại hai bộ này.

**B. Nhóm chạy lại theo phần code đã sửa** (giao diện chạy tự động bằng Playwright, [script](evidence/ui-scripts/),
backend đặt `TZ=UTC`; kết quả ở [03-ui-test-results.md](03-ui-test-results.md) và
[evidence/ui-regression-run.log](evidence/ui-regression-run.log))

- [x] `backend/app/handovers`: nhóm HO, APR, NOTI, RVW, E2E nằm trong A4 (đạt); UI-HO-01…05, UI-APR-01, 02 đạt
- [x] `frontend/js/components/header.js`: UI-CMN-01…05, UI-NOTI-01…03, UI-HO-04, UI-ADM-01 đạt
- [x] `frontend/js/api/notifications.js`: A3, UI-CMN-01, 03 đạt. Không chạy lại UI-POST vì `frontend/posts/` không
  dùng `api/notifications.js` (chỉ `header.js` dùng); phần header của các trang đã được UI-CMN, UI-NOTI kiểm
- [x] `backend/tests`, `tests/system` (thêm test): nằm trong A2, A4

**C. Kiểm nhanh trước demo:** không làm ở lần này (chưa phải buổi demo). Nhiều bước của C đã được kiểm trong mục B:
UI-NOTI-01, UI-APR-01, UI-HO-01, 03, 04, UI-RVW-01, UI-CMN-05.

**D. Lỗi đã sửa:** cả ba đạt (bảng mục D).

**E. Không được quên**

- [x] Không commit `backend/.env`
- [x] Không chạy vào schema `public`: test hệ thống chạy trên `system_1797178209_9080f3`; pytest và bộ giao diện
  chạy trên `pytest_…`; tất cả đã xóa sau khi chạy
- [x] Cập nhật [02-system-test-results.md](02-system-test-results.md) (bộ chạy tự ghi) và [README.md](README.md)

**Kết quả:** PR #18 merge vào `main` ngày 14/12/2026 (commit `edff671`), CI trên `main` xanh
([lần chạy](https://github.com/DevVoid-echoi/group_8_software_engineering/actions/runs/49234408146)). BUG-01, 02, 03 chuyển sang Đã đóng.
