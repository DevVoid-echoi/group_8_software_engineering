# Báo cáo kiểm thử – Cho & Nhận, Nhóm 8

Báo cáo kết quả thực hiện [kế hoạch kiểm thử](../README.md) trên toàn bộ hệ thống (Sprint 1–3, 52 user story).

| Mục | Vòng 1: kiểm thử toàn hệ thống | Vòng 2: sửa lỗi, kiểm lại, kiểm thử hồi quy |
|---|---|---|
| Ngày | 12/12/2026 | 13–14/12/2026 |
| Người thực hiện | Lê Khánh Ngọc | Thái Sơn |
| Mã nguồn | commit `84f65a5` trên `main` | nhánh `fix/checklist9` (từ `main` `db7f9e9`), commit code cuối `405671e`; đã merge vào `main` qua PR #18 (commit `edff671`) |
| Môi trường | Windows 11, Python 3.12, Node 24, Chromium; PostgreSQL Supabase (schema tạm riêng cho từng lần chạy) | macOS, Python 3.14, Node 26, Chromium headless (Playwright); backend chạy với `TZ=UTC` khi kiểm giao diện; PostgreSQL Supabase (schema tạm riêng cho từng lần chạy) |
| Kết quả chính | 294/295 ca đạt, tìm ra BUG-01 | Thêm 15 ca; tìm ra BUG-02 (rà soát code), BUG-03 (chạy hồi quy); sửa cả ba lỗi; 310/310 ca đạt |

## 1. Tóm tắt

Kết quả lần chạy gần nhất của từng bộ:

| Bộ kiểm thử | Loại | Số ca | Đạt | Không đạt | Tỉ lệ đạt | Chi tiết |
|---|---|---|---|---|---|---|
| Test hệ thống | Chức năng, phân quyền, bảo mật, ràng buộc DB, E2E (tự động) | 155 | 155 | 0 | 100% | [02-system-test-results.md](02-system-test-results.md) |
| Test tích hợp backend | API + DB thật (pytest) | 87 | 87 | 0 | 100% | [04-automated-suites.md](04-automated-suites.md) |
| Hợp đồng API frontend | Tích hợp frontend ↔ API (Node) | 20 | 20 | 0 | 100% | [04-automated-suites.md](04-automated-suites.md) |
| Test giao diện | Thao tác trên trình duyệt (vòng 1 chạy tay; vòng 2 chạy lại 17 ca bằng Playwright) | 48 | 48 | 0 | 100% | [03-ui-test-results.md](03-ui-test-results.md) |
| **Tổng** | | **310** | **310** | **0** | **100%** | |

Vòng 2 thêm 15 ca:

| Bộ | Ca mới | Kiểm gì |
|---|---|---|
| Test hệ thống | AUTH-15, 16, 17, ADM-17 | Token hết hạn, bị sửa để mạo danh hoặc lên admin, ký sai secret, không chữ ký; đổi quyền trong database có hiệu lực ngay với token cũ |
| Test hệ thống | NOTI-15 | Giờ hẹn trong thông báo là giờ Việt Nam khi server chạy UTC (BUG-02) |
| pytest | `test_auth_token.py` (7 ca) | Như AUTH-15…17, ADM-17, thêm token thiếu trường, tài khoản không tồn tại, header sai dạng |
| pytest | `test_notification_time.py` (2 ca) | BUG-02 |
| Giao diện | UI-NOTI-03 | BUG-02 nhìn từ phía người dùng |

**Kết luận:** hệ thống **đạt tiêu chí kết thúc kiểm thử** (mục 6.3 của kế hoạch) trên `main` (commit `edff671`, sau khi
merge PR #18 ngày 14/12/2026). Cả ba lỗi tìm được (mức Trung bình) đã sửa, kiểm lại đạt và đã đóng; không có lỗi
Nghiêm trọng hoặc Cao.

## 2. Đối chiếu tiêu chí kết thúc

| Tiêu chí | Ngưỡng | Thực tế | Đạt? |
|---|---|---|---|
| Test case ưu tiên Cao đạt | 100% | 100%. UI-CMN-03 (ưu tiên Cao) từng lúc đạt lúc không vì BUG-03; sau khi sửa đạt 10/10 lần | ✅ |
| Toàn bộ test case đạt | ≥ 95% | 100% (310/310) | ✅ |
| User story có ít nhất một test case đạt | 52/52 | 52/52 (bảng mục 4) | ✅ |
| Lỗi Nghiêm trọng, Cao còn mở | 0 | 0 | ✅ |
| Lỗi Trung bình, Thấp còn mở có ghi hướng xử lý | Có | Không còn lỗi mở: BUG-01, 02, 03 đã đóng | ✅ |
| Bộ tự động đạt hết trên `main` | Có | 155 + 87 + 20 đều đạt trên nhánh `fix/checklist9`; PR #18 đã merge, mã nguồn `main` (commit `edff671`) giống hệt nhánh này; CI trên `main` xanh ([lần chạy](https://github.com/DevVoid-echoi/group_8_software_engineering/actions/runs/49234408146)) | ✅ |

## 3. Lỗi

| Mã | Tên | Mức độ | Phát hiện | Trạng thái |
|---|---|---|---|---|
| BUG-01 | Số lượt chờ đánh giá trên menu không cập nhật sau khi hoàn thành bàn giao | Trung bình | Vòng 1, UI-HO-04 | Đã đóng (Hoàng Huy sửa, đưa vào từ PR #15) |
| BUG-02 | Giờ hẹn trong thông báo đổi bàn giao lệch 7 tiếng khi server không đặt giờ Việt Nam | Trung bình | Vòng 2, rà soát code | Đã đóng |
| BUG-03 | Hết phiên đăng nhập có lúc bị đưa về trang chủ, không báo hết phiên, mất đường quay lại | Trung bình | Vòng 2, chạy hồi quy UI-CMN-03 | Đã đóng |

Chi tiết, bước tái hiện, nguyên nhân, bằng chứng trước và sau khi sửa: [01-bug-report.md](01-bug-report.md).
Ngoài ra có 6 ghi nhận không phải lỗi, đáng chú ý:

- `GET /api/admin/stats` (Feature 13) có trong API spec nhưng chưa cài đặt, trả 404 (OBS-03).
- Đăng xuất không thu hồi được token đã cấp; token sống tới khi hết hạn 7 ngày (OBS-05).

**Bài học từ vòng 2:** BUG-02 không lộ ra trên máy của nhóm vì máy đặt giờ Việt Nam; BUG-03 chỉ lộ ra khi chạy
lặp lại cùng một ca nhiều lần. Kiểm thử nên chạy cả trong môi trường giống máy chủ thật (giờ UTC) và chạy lặp
những ca phụ thuộc thứ tự trả về của nhiều lời gọi API.

## 4. Độ phủ user story

Mỗi dòng ghi số ca **tự động** (hệ thống + pytest) và **giao diện** phủ user story đó. Một ca có thể phủ nhiều US.

| Feature | User story | Tự động | Giao diện | Kết quả |
|---|---|---|---|---|
| Tài khoản | US01–US03 | AUTH-01…17, `test_register_*`, `test_login_*`, `test_me_*`, `test_auth_token.py` (7 ca) | UI-AUTH-01…07, UI-CMN-02…04 | ✅ (UI-CMN-03 đạt sau khi sửa BUG-03) |
| Bài đăng | US04–US09 | POST-01…26, CAT-01, `test_*post*` | UI-POST-01…09 | ✅ |
| F6 Hồ sơ | US6.1–6.3 | PRO-01…07, `test_update_me_*`, `test_my_posts_*` | UI-PRO-01, 02 | ✅ |
| F7 Tìm kiếm | US7.1–7.5 | POST-09, POST-11…15, `test_list_posts_*` | UI-POST-02…04 | ✅ |
| F8 Yêu cầu | US8.1–8.5 | REQ-01…13, `test_create_request_*`, `test_my_requests_and_cancel` | UI-REQ-01…03, UI-APR-02 | ✅ |
| F9 Xét duyệt | US9.1–9.4 | APR-01…10, `test_accept_*`, `test_reject_request` | UI-APR-01, 02, UI-HO-02 | ✅ |
| F10 Bàn giao | US10.1–10.5 | HO-01…16, `test_*handover*`, `test_history` | UI-HO-01…05 | ✅ (UI-HO-04 đạt sau khi sửa BUG-01) |
| F11 Thông báo | US11.1–11.9 | NOTI-01…15, `test_review_creates_notification_*`, `test_notification_time.py` (2 ca), E2E-01 | UI-NOTI-01…03 | ✅ (NOTI-15, UI-NOTI-03 đạt sau khi sửa BUG-02) |
| F12 Đánh giá | US12.1–12.5 | RVW-01…15, `test_reviews.py` (11 ca) | UI-RVW-01…03, UI-HO-05 | ✅ |
| F14 Quản trị | US14.1–14.7 | ADM-01…17, `test_admin.py` (17 ca), `test_role_is_read_from_database_not_token`, E2E-03, 04 | UI-ADM-01…09 | ✅ |
| Database | Ràng buộc trong `schema.sql` | DB-01…08, `test_database_enforces_review_rules` | – | ✅ |

**So với trước vòng kiểm thử này:** [ma trận truy vết](../../docs/increment/traceability-matrix.md) ghi US11.1–11.8
chưa có test tự động. Nay đã có NOTI-01…15 kiểm đúng câu chữ, người nhận, trạng thái đọc của từng loại thông báo,
và giờ hẹn ghi trong thông báo (NOTI-15).

## 5. Điểm mạnh và rủi ro còn lại

**Điểm mạnh** (thấy qua kiểm thử):

- Phân quyền chặt: mọi ca người ngoài, người thường gọi API của chủ bài hoặc admin đều bị chặn đúng mã 401/403.
- Token khó giả: sửa nội dung, ký sai secret, bỏ chữ ký, hết hạn đều bị từ chối; quyền và trạng thái khóa luôn đọc
  từ database ở mỗi lần gọi, không tin thông tin ghi trong token (AUTH-15…17, ADM-17, 7 ca pytest).
- Không lộ thông tin riêng: khách và người ngoài không thấy SĐT, email; hồ sơ công khai không trả trường riêng tư.
- Không bị chèn HTML, SQL: tiêu đề chứa thẻ HTML hiện nguyên văn; từ khóa `' OR 1=1 --` được xử lý như chữ thường.
- Database tự giữ luật: kể cả ghi thẳng bằng SQL vẫn bị chặn (DB-01…08); thao tác đồng thời chỉ một bên thắng.
- Thông báo lỗi tiếng Việt khớp đúng `apispec.md` (có test `test_docs.py` canh).

**Rủi ro còn lại:**

| Rủi ro | Đề xuất |
|---|---|
| Ba bản sửa đang ở PR #18, chưa vào `main` | CI đã xanh (chạy Linux, giờ UTC, nên kiểm được cả BUG-02); review rồi merge |
| Phần lớn ca giao diện vẫn chạy tay | Vòng 2 đã tự động 17 ca bằng Playwright ([evidence/ui-scripts/](evidence/ui-scripts/)); có thể mở rộng cho các ca còn lại và đưa vào CI |
| Đăng xuất không thu hồi token (OBS-05) | Chấp nhận ở phạm vi môn học; nếu cần, thêm `token_version` vào bảng `users` |
| Chưa kiểm tải, nhiều người dùng cùng lúc ngoài các ca đồng thời có sẵn | Ngoài phạm vi môn học; ghi nhận |
| Chỉ kiểm trên Chromium | Kiểm nhanh Firefox, Safari trước khi công khai |

## 6. Bằng chứng

| Bằng chứng | Ở đâu |
|---|---|
| Nhật ký 1103 lời gọi API của lần chạy test hệ thống gần nhất (mỗi ca: phương thức, đường dẫn, mã trả về) | [evidence/system-test-run.log](evidence/system-test-run.log) |
| Nhật ký pytest, test frontend vòng 2 | [evidence/pytest-run.log](evidence/pytest-run.log), [evidence/frontend-test-run.log](evidence/frontend-test-run.log) |
| pytest BUG-02 trước và sau khi sửa | [evidence/BUG-02-pytest-truoc-va-sau-khi-sua.log](evidence/BUG-02-pytest-truoc-va-sau-khi-sua.log) |
| Nhật ký 5 lần chạy giao diện vòng 2 (trước và sau từng bản sửa, lần cuối trên commit `405671e`) | [evidence/ui-regression-run.log](evidence/ui-regression-run.log) |
| 34 ảnh chụp màn hình (19 ảnh vòng 1, 15 ảnh vòng 2), đặt tên theo mã ca | [evidence/ui/](evidence/ui/) |
| Script chạy lại ca giao diện | [evidence/ui-scripts/](evidence/ui-scripts/) |

## 7. Các file của báo cáo

| File | Nội dung |
|---|---|
| [01-bug-report.md](01-bug-report.md) | Báo cáo lỗi |
| [02-system-test-results.md](02-system-test-results.md) | Kết quả 155 ca hệ thống (bộ chạy tự ghi) |
| [03-ui-test-results.md](03-ui-test-results.md) | Kết quả 48 ca giao diện |
| [04-automated-suites.md](04-automated-suites.md) | Kết quả pytest và test frontend |
| [05-regression-checklist.md](05-regression-checklist.md) | Checklist kiểm thử hồi quy và nhật ký lần chạy |
| [evidence/](evidence/) | Bằng chứng |
| [checklist9_nhom8.xlsx](checklist9_nhom8.xlsx) | Bảng điền mục 9 "Báo cáo kiểm thử" của checklist môn học (đúng cột của file mẫu) |
