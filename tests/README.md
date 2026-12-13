# Kế hoạch kiểm thử (Test Plan) – Cho & Nhận, Nhóm 8

Kế hoạch kiểm thử cho **toàn bộ hệ thống**: 3 sprint, 52 user story (file *User Story – 3 Sprint*), API trong
[apispec.md](../apispec.md), backend FastAPI, frontend HTML/JS và database PostgreSQL.

Kết quả thực hiện kế hoạch này nằm ở [Báo cáo kiểm thử](report/README.md).

## Mục lục thư mục `tests/`

| Mục trong checklist | File | Nội dung |
|---|---|---|
| Test plan | `tests/README.md` (file này) | Phạm vi, cách kiểm thử, môi trường, tiêu chí, rủi ro, lịch |
| Functional test case | [cases/02-system-test-cases.md](cases/02-system-test-cases.md) | 150 ca chức năng, phân quyền, bảo mật, ràng buộc DB, E2E, chạy tự động |
| UI test case | [cases/01-ui-test-cases.md](cases/01-ui-test-cases.md) | 47 ca giao diện, chạy tay trên trình duyệt |
| Integration test case | [cases/03-integration-test-cases.md](cases/03-integration-test-cases.md) | 78 test pytest (API + DB thật), 8 ca ràng buộc DB, 20 kiểm tra hợp đồng API của frontend |
| Test scenario | [cases/02-system-test-cases.md#e2e-kịch-bản-end-to-end-sprint-13](cases/02-system-test-cases.md#e2e-kịch-bản-end-to-end-sprint-13) | 4 kịch bản end-to-end đi qua nhiều chức năng |
| Test data | [data/README.md](data/README.md) | Tài khoản, bài đăng mẫu, dữ liệu biên, cách dựng và dọn |
| Báo cáo kiểm thử | [report/README.md](report/README.md) | Tổng hợp kết quả, đánh giá tiêu chí kết thúc, kết luận |
| Test execution report | [report/02-system-test-results.md](report/02-system-test-results.md), [report/03-ui-test-results.md](report/03-ui-test-results.md), [report/04-automated-suites.md](report/04-automated-suites.md) | Kết quả từng ca |
| Bug report | [report/01-bug-report.md](report/01-bug-report.md) | Lỗi tìm được, mức độ, trạng thái |
| Evidence | [report/evidence/](report/evidence/) | Nhật ký gọi API của lần chạy, ảnh chụp màn hình |
| Regression checklist | [report/05-regression-checklist.md](report/05-regression-checklist.md) | Danh sách kiểm tra lại trước mỗi lần merge hoặc demo |

## 1. Mục tiêu

1. Xác nhận cả 52 user story chạy đúng tiêu chí chấp nhận và đúng API spec (mã HTTP, câu thông báo, dữ liệu trả về).
2. Xác nhận các luật nghiệp vụ xuyên chức năng: trạng thái bài (`available` → `reserved` → `given`), yêu cầu, bàn giao, đánh giá, khóa tài khoản, ẩn bài.
3. Xác nhận phân quyền: khách, người dùng, chủ bài, người nhận, người ngoài, quản trị viên.
4. Tìm lỗi bảo mật cơ bản: lộ thông tin liên hệ, lộ mật khẩu, chèn SQL, chèn HTML, token giả.
5. Xác nhận database tự giữ dữ liệu đúng (ràng buộc, chỉ mục duy nhất, trigger) kể cả khi backend có lỗi.
6. Có bộ kiểm tra hồi quy chạy lại được bằng một lệnh trước mỗi lần merge và demo.

## 2. Phạm vi

### 2.1. Trong phạm vi

| Sprint | Chức năng | User story |
|---|---|---|
| 1 | Tài khoản: đăng ký, đăng nhập, xem tài khoản | US01–US03 |
| 1 | Bài đăng: xem, xem chi tiết, đăng, sửa, xóa, trạng thái | US04–US09 |
| 2 | F6 Hồ sơ cá nhân | US6.1–US6.3 |
| 2 | F7 Tìm kiếm, lọc | US7.1–US7.5 |
| 2 | F8 Yêu cầu nhận đồ | US8.1–US8.5 |
| 2 | F9 Xét duyệt yêu cầu | US9.1–US9.4 |
| 2 | F10 Bàn giao | US10.1–US10.5 |
| 3 | F11 Thông báo | US11.1–US11.9 |
| 3 | F12 Đánh giá | US12.1–US12.5 |
| 3 | F14 Quản trị | US14.1–US14.7 |
| Chung | Quy ước lỗi, phân trang, CORS, `/api/health`, database `schema.sql` + `seed.sql` | – |

### 2.2. Ngoài phạm vi

| Mục | Lý do |
|---|---|
| Feature 13 – Dashboard (`GET /api/admin/stats`) | Có trong API spec nhưng không có user story và chưa cài đặt (xem [traceability-matrix.md](../docs/increment/traceability-matrix.md)) |
| Kiểm thử tải, hiệu năng dưới nhiều người dùng | Hệ thống chạy trên máy và Supabase gói miễn phí, chưa triển khai công khai. Chỉ đo thời gian phản hồi trong lúc chạy test |
| Trình duyệt khác Chromium, thiết bị thật | Thiếu thiết bị; giao diện điện thoại kiểm bằng giả lập 375 × 812 |
| Bảo mật chuyên sâu (pentest, quét lỗ hổng tự động) | Ngoài khả năng của môn học; chỉ kiểm các lỗi cơ bản ở mục 1.4 |

## 3. Tài liệu căn cứ

- *User Story – 3 Sprint* (52 US, tiêu chí chấp nhận) và [ma trận truy vết](../docs/increment/traceability-matrix.md).
- [apispec.md](../apispec.md): mã lỗi, câu thông báo, luồng trạng thái (mục 8.17, 8.25).
- [docs/api-sprint2.md](../docs/api-sprint2.md), [docs/api-sprint3-reviews.md](../docs/api-sprint3-reviews.md).
- [database/README.md](../database/README.md): ràng buộc và trigger.

## 4. Cách tiếp cận

### 4.1. Các mức kiểm thử

| Mức | Làm gì | Công cụ | Ai chạy, khi nào |
|---|---|---|---|
| Tích hợp (API + DB) | Mỗi API gọi qua HTTP vào backend thật, ghi vào PostgreSQL thật | `pytest` (backend/tests) | Người làm feature, mỗi lần sửa code; CI tự chạy mỗi lần push |
| Hợp đồng frontend | Lớp gọi API của frontend xử lý đúng 400/401/403/404, lỗi mạng, token cũ | Node (`npm run test:posts`) | CI mỗi lần push |
| Hệ thống | 150 test case theo user story: chức năng, phân quyền, bảo mật, ràng buộc DB, E2E | `tests/system/run_system_tests.py` | Người phụ trách kiểm thử, trước mỗi lần merge lớn và trước demo |
| Giao diện | 47 test case thao tác trên trình duyệt như người dùng thật | Trình duyệt Chromium, chạy tay | Người phụ trách kiểm thử, trước demo |
| Chấp nhận | Kịch bản demo 12 bước ([demo.md](../docs/increment/demo.md)) | Trình duyệt | Cả nhóm, buổi demo |

### 4.2. Kỹ thuật thiết kế test case

| Kỹ thuật | Áp dụng ở đâu | Ví dụ |
|---|---|---|
| Phân vùng tương đương | Mọi trường nhập | Email đúng / sai định dạng / đã dùng |
| Giá trị biên | Độ dài, số trang, số sao | Mật khẩu 7 và 8 ký tự; 72 và 73 byte; `limit` 50 và 51; sao 0, 1, 5, 6 |
| Chuyển trạng thái | Bài, yêu cầu, bàn giao, tài khoản | Hủy yêu cầu đã chấp nhận phải bị chặn (REQ-12); thao tác trên bàn giao đã kết thúc (HO-12) |
| Bảng quyết định | Phân quyền | Chủ bài / người nhận / người ngoài / admin với từng thao tác |
| Đoán lỗi | Bảo mật, dữ liệu lạ | Từ khóa `' OR 1=1 --`, tiêu đề chứa `<script>`, token sửa tay |
| Kịch bản | Luồng nhiều người | E2E-01 đến E2E-04 |

### 4.3. Mức ưu tiên test case

- **Cao**: luồng chính của user story và mọi kiểm tra phân quyền, bảo mật. Phải đạt 100% mới demo.
- **Trung bình**: dữ liệu sai thường gặp, trường hợp biên quan trọng.
- **Thấp**: thông báo lỗi phụ, giá trị hiếm gặp.

### 4.4. Mức độ lỗi

| Mức | Nghĩa | Ví dụ |
|---|---|---|
| Nghiêm trọng | Mất dữ liệu, lộ thông tin riêng, vượt quyền, sập chức năng chính | Người ngoài xem được SĐT người nhận |
| Cao | Một user story không dùng được, không có cách đi vòng | Không chấp nhận được yêu cầu |
| Trung bình | Chức năng chạy nhưng sai một phần, có cách đi vòng | Số đếm không cập nhật đến khi tải lại trang |
| Thấp | Giao diện, câu chữ, không ảnh hưởng nghiệp vụ | Thông báo cũ không tự ẩn |

## 5. Môi trường

| Thành phần | Phiên bản / cấu hình |
|---|---|
| Hệ điều hành | Windows 11 (máy kiểm thử), Ubuntu (CI GitHub Actions) |
| Backend | Python 3.12–3.13, FastAPI, chạy `uvicorn` cổng 3000 hoặc trong tiến trình (TestClient) |
| Database | PostgreSQL trên Supabase (máy kiểm thử); PostgreSQL 16 tạm (CI) |
| Frontend | `python -m http.server 5500`, Chromium |
| Node.js | 20 (CI), 24 (máy kiểm thử) |

**Cô lập dữ liệu:** mọi lần chạy test đều tạo một schema PostgreSQL riêng (`pytest_…`, `system_…`, `demo_…`) dựng từ
`database/schema.sql` + `seed.sql`, chạy xong thì xóa. Không ghi dữ liệu test vào schema `public` của nhóm.
Nhờ vậy mỗi lần chạy cũng kiểm luôn file `schema.sql` trong repo.

## 6. Tiêu chí

### 6.1. Bắt đầu kiểm thử

- Code của sprint đã merge vào `main`, CI xanh.
- `database/schema.sql`, `seed.sql` và các file migration đã cập nhật.
- Có `backend/.env` trỏ tới database (chỉ cần quyền tạo schema).

### 6.2. Tạm dừng và tiếp tục

- Tạm dừng khi `GET /api/health` lỗi hoặc không dựng được schema test (lỗi môi trường, không phải lỗi phần mềm).
- Tiếp tục khi môi trường ổn, chạy lại **toàn bộ** nhóm test đang dở.

### 6.3. Kết thúc kiểm thử

| Tiêu chí | Ngưỡng |
|---|---|
| Test case ưu tiên Cao | 100% đạt |
| Toàn bộ test case đã chạy | ≥ 95% đạt |
| User story có ít nhất một test case đạt | 52/52 |
| Lỗi Nghiêm trọng, Cao còn mở | 0 |
| Lỗi Trung bình, Thấp còn mở | Được phép, nhưng phải ghi trong báo cáo lỗi kèm hướng xử lý |
| Bộ tự động (pytest, frontend, hệ thống) | Đạt hết trên `main` |

## 7. Vai trò

| Vai trò | Việc |
|---|---|
| Phụ trách kiểm thử (Lê Khánh Ngọc) | Viết kế hoạch, test case, bộ chạy hệ thống, chạy kiểm thử giao diện, viết báo cáo kiểm thử và báo cáo lỗi |
| Người làm từng feature | Viết test pytest cho feature của mình, sửa lỗi được giao trong báo cáo lỗi |
| Trưởng nhóm | Duyệt kế hoạch, duyệt và merge bản sửa lỗi, quyết định lỗi nào sửa trước demo |

## 8. Lịch

| Việc | Thời gian |
|---|---|
| Đọc tài liệu, phân tích 52 US, viết kế hoạch | 12/12/2026 |
| Viết test case hệ thống và giao diện | 12/12/2026 |
| Chạy kiểm thử vòng 1, ghi lỗi | 12/12/2026 |
| Sửa lỗi, chạy hồi quy theo [checklist](report/05-regression-checklist.md) | Trước buổi demo Sprint 3 |

## 9. Rủi ro

| Rủi ro | Ảnh hưởng | Cách giảm |
|---|---|---|
| Supabase gói miễn phí chậm hoặc mất kết nối | Test chạy lâu (khoảng 15 phút cho bộ hệ thống), có thể dừng giữa chừng | Mỗi ca tự tạo dữ liệu riêng nên chạy lại từng nhóm được (`--only`); CI dùng PostgreSQL cục bộ |
| Test ghi nhầm vào dữ liệu thật của nhóm | Hỏng dữ liệu demo | Bộ chạy kiểm `search_path` đúng schema tạm trước khi dựng bảng; xóa schema khi xong |
| Trình duyệt giữ file JS cũ | Kiểm thử giao diện thấy lỗi đã sửa | Tải lại cứng (Ctrl+F5) trước mỗi vòng |
| Code thay đổi sau khi chạy test | Báo cáo không còn đúng | Báo cáo ghi commit đã chạy; chạy lại theo checklist hồi quy |

## 10. Cách chạy

```powershell
# 1. Test tích hợp backend (78 test, cần backend/.env)
cd backend
$env:PYTHONUTF8 = "1"; .venv\Scripts\python -m pytest -q

# 2. Test hợp đồng API của frontend
cd ..\frontend
npm run test:posts

# 3. Test hệ thống (150 ca); ghi kết quả vào tests/report/
cd ..
$env:PYTHONUTF8 = "1"; backend\.venv\Scripts\python tests\system\run_system_tests.py
#    chỉ chạy vài nhóm:      ... run_system_tests.py --only AUTH,POST
#    chỉ xuất đặc tả ca:     ... run_system_tests.py --spec
```

Kiểm thử giao diện: chạy backend và frontend theo [deployment-guide.md](../docs/increment/deployment-guide.md)
trên một database riêng có dữ liệu mẫu ([data/README.md](data/README.md)), rồi làm theo
[cases/01-ui-test-cases.md](cases/01-ui-test-cases.md).
