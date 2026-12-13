# Báo cáo kiểm thử – Cho & Nhận, Nhóm 8

Báo cáo kết quả thực hiện [kế hoạch kiểm thử](../README.md) trên toàn bộ hệ thống (Sprint 1–3, 52 user story).

| Mục | Giá trị |
|---|---|
| Ngày kiểm thử | 12/12/2026 |
| Người thực hiện | Lê Khánh Ngọc |
| Mã nguồn | commit `84f65a5` trên `main` |
| Môi trường | Windows 11, Python 3.12, Node 24, Chromium; PostgreSQL Supabase (schema tạm riêng cho từng lần chạy) |

## 1. Tóm tắt

| Bộ kiểm thử | Loại | Số ca | Đạt | Không đạt | Tỉ lệ đạt | Chi tiết |
|---|---|---|---|---|---|---|
| Test hệ thống | Chức năng, phân quyền, bảo mật, ràng buộc DB, E2E (tự động) | 150 | 150 | 0 | 100% | [02-system-test-results.md](02-system-test-results.md) |
| Test tích hợp backend | API + DB thật (pytest) | 78 | 78 | 0 | 100% | [04-automated-suites.md](04-automated-suites.md) |
| Hợp đồng API frontend | Tích hợp frontend ↔ API (Node) | 20 | 20 | 0 | 100% | [04-automated-suites.md](04-automated-suites.md) |
| Test giao diện | Thao tác tay trên trình duyệt | 47 | 46 | 1 | 97,9% | [03-ui-test-results.md](03-ui-test-results.md) |
| **Tổng** | | **295** | **294** | **1** | **99,7%** | |

**Kết luận:** hệ thống **đạt tiêu chí kết thúc kiểm thử** (mục 6.3 của kế hoạch), còn một lỗi mức Trung bình đã có
bản sửa chờ merge. Không có lỗi Nghiêm trọng hoặc Cao.

## 2. Đối chiếu tiêu chí kết thúc

| Tiêu chí | Ngưỡng | Thực tế | Đạt? |
|---|---|---|---|
| Test case ưu tiên Cao đạt | 100% | 100%: ca duy nhất không đạt (UI-HO-04) có ưu tiên Trung bình | ✅ |
| Toàn bộ test case đạt | ≥ 95% | 99,7% (294/295) | ✅ |
| User story có ít nhất một test case đạt | 52/52 | 52/52 (bảng mục 4) | ✅ |
| Lỗi Nghiêm trọng, Cao còn mở | 0 | 0 | ✅ |
| Lỗi Trung bình, Thấp còn mở có ghi hướng xử lý | Có | BUG-01: đã có bản sửa ở PR #15 | ✅ |
| Bộ tự động đạt hết trên `main` | Có | 150 + 78 + 20 đều đạt | ✅ |

## 3. Lỗi

| Mã | Tên | Mức độ | Trạng thái |
|---|---|---|---|
| BUG-01 | Số lượt chờ đánh giá trên menu không cập nhật sau khi hoàn thành bàn giao | Trung bình | Đã có bản sửa (PR #15), chờ merge |

Chi tiết, bước tái hiện, nguyên nhân: [01-bug-report.md](01-bug-report.md). Ngoài ra có 4 ghi nhận không phải lỗi,
trong đó đáng chú ý: `GET /api/admin/stats` (Feature 13) có trong API spec nhưng chưa cài đặt, trả 404.

## 4. Độ phủ user story

Mỗi dòng ghi số ca **tự động** (hệ thống + pytest) và **giao diện** phủ user story đó. Một ca có thể phủ nhiều US.

| Feature | User story | Tự động | Giao diện | Kết quả |
|---|---|---|---|---|
| Tài khoản | US01–US03 | AUTH-01…14, `test_register_*`, `test_login_*`, `test_me_*` | UI-AUTH-01…07, UI-CMN-02…04 | ✅ |
| Bài đăng | US04–US09 | POST-01…26, CAT-01, `test_*post*` | UI-POST-01…09 | ✅ |
| F6 Hồ sơ | US6.1–6.3 | PRO-01…07, `test_update_me_*`, `test_my_posts_*` | UI-PRO-01, 02 | ✅ |
| F7 Tìm kiếm | US7.1–7.5 | POST-09, POST-11…15, `test_list_posts_*` | UI-POST-02…04 | ✅ |
| F8 Yêu cầu | US8.1–8.5 | REQ-01…13, `test_create_request_*`, `test_my_requests_and_cancel` | UI-REQ-01…03, UI-APR-02 | ✅ |
| F9 Xét duyệt | US9.1–9.4 | APR-01…10, `test_accept_*`, `test_reject_request` | UI-APR-01, 02, UI-HO-02 | ✅ |
| F10 Bàn giao | US10.1–10.5 | HO-01…16, `test_*handover*`, `test_history` | UI-HO-01…05 | ✅ (UI-HO-04 ❌, xem BUG-01) |
| F11 Thông báo | US11.1–11.9 | NOTI-01…14, `test_review_creates_notification_*`, E2E-01 | UI-NOTI-01, 02 | ✅ |
| F12 Đánh giá | US12.1–12.5 | RVW-01…15, `test_reviews.py` (11 ca) | UI-RVW-01…03, UI-HO-05 | ✅ |
| F14 Quản trị | US14.1–14.7 | ADM-01…16, `test_admin.py` (17 ca), E2E-03, 04 | UI-ADM-01…09 | ✅ |
| Database | Ràng buộc trong `schema.sql` | DB-01…08, `test_database_enforces_review_rules` | – | ✅ |

**So với trước vòng kiểm thử này:** [ma trận truy vết](../../docs/increment/traceability-matrix.md) ghi US11.1–11.8
chưa có test tự động. Nay đã có NOTI-01…14 kiểm đúng câu chữ, người nhận và trạng thái đọc của từng loại thông báo.

## 5. Điểm mạnh và rủi ro còn lại

**Điểm mạnh** (thấy qua kiểm thử):

- Phân quyền chặt: mọi ca người ngoài, người thường gọi API của chủ bài hoặc admin đều bị chặn đúng mã 401/403.
- Không lộ thông tin riêng: khách và người ngoài không thấy SĐT, email; hồ sơ công khai không trả trường riêng tư.
- Không bị chèn HTML, SQL: tiêu đề chứa thẻ HTML hiện nguyên văn; từ khóa `' OR 1=1 --` được xử lý như chữ thường.
- Database tự giữ luật: kể cả ghi thẳng bằng SQL vẫn bị chặn (DB-01…08); thao tác đồng thời chỉ một bên thắng.
- Thông báo lỗi tiếng Việt khớp đúng `apispec.md` (có test `test_docs.py` canh).

**Rủi ro còn lại:**

| Rủi ro | Đề xuất |
|---|---|
| BUG-01 chưa merge | Merge PR #15 rồi chạy [checklist hồi quy](05-regression-checklist.md), mục D |
| Test giao diện còn chạy tay | PR #15 có thêm test giao diện tự động cho Feature 12 (`frontend/tests/reviews.ui.mjs`); có thể mở rộng cho các feature khác |
| Chưa kiểm tải, nhiều người dùng cùng lúc ngoài các ca đồng thời có sẵn | Ngoài phạm vi môn học; ghi nhận |
| Chỉ kiểm trên Chromium | Kiểm nhanh Firefox, Safari trước khi công khai |

## 6. Bằng chứng

| Bằng chứng | Ở đâu |
|---|---|
| Nhật ký 1072 lời gọi API của lần chạy test hệ thống (mỗi ca: phương thức, đường dẫn, mã trả về) | [evidence/system-test-run.log](evidence/system-test-run.log) |
| 19 ảnh chụp màn hình test giao diện, đặt tên theo mã ca | [evidence/ui/](evidence/ui/) |
| Kết quả pytest, test frontend | [04-automated-suites.md](04-automated-suites.md) |

## 7. Các file của báo cáo

| File | Nội dung |
|---|---|
| [01-bug-report.md](01-bug-report.md) | Báo cáo lỗi |
| [02-system-test-results.md](02-system-test-results.md) | Kết quả 150 ca hệ thống (bộ chạy tự ghi) |
| [03-ui-test-results.md](03-ui-test-results.md) | Kết quả 47 ca giao diện |
| [04-automated-suites.md](04-automated-suites.md) | Kết quả pytest và test frontend |
| [05-regression-checklist.md](05-regression-checklist.md) | Checklist kiểm thử hồi quy |
| [evidence/](evidence/) | Bằng chứng |
