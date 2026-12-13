# Test case tích hợp (Integration)

Tích hợp ở dự án này là chỗ các tầng ghép với nhau: **frontend ↔ API**, **router ↔ service ↔ repository**,
**backend ↔ PostgreSQL** (ràng buộc, chỉ mục duy nhất, trigger, giao dịch đồng thời). Có ba bộ:

| Bộ | Kiểm chỗ ghép nào | Số ca | Ở đâu | Chạy |
|---|---|---|---|---|
| I. Test tích hợp backend | HTTP → FastAPI → service → repository → PostgreSQL thật | 87 | `backend/tests/test_*.py` | `pytest`, CI mỗi lần push |
| II. Ràng buộc database | Database tự chặn dữ liệu sai khi ghi thẳng bằng SQL, bỏ qua backend | 8 | `DB-01`…`DB-08` trong [02-system-test-cases.md](02-system-test-cases.md#db-ràng-buộc-database-sprint-13) | `run_system_tests.py --only DB` |
| III. Hợp đồng API của frontend | Lớp gọi API của frontend gửi đúng request và xử lý đúng mọi loại phản hồi | 20 | `frontend/posts/tests/api-contract.test.mjs` | `npm run test:posts`, CI mỗi lần push |

Kết quả: [report/04-automated-suites.md](../report/04-automated-suites.md).

## I. Test tích hợp backend (pytest, 87 ca)

Mỗi file tạo một schema PostgreSQL tạm từ `database/schema.sql` + `seed.sql`, gọi API qua `TestClient`,
xóa schema khi xong (`backend/tests/conftest.py`). Các test "…at_once" mở nhiều luồng gọi **cùng lúc** để
kiểm khóa dòng và chỉ mục duy nhất, việc mà test hệ thống tuần tự không làm được.

### test_api.py: Sprint 1 (28 ca)

| # | Test | US | Kiểm gì |
|---|---|---|---|
| 1 | `test_health` | Chung | `/api/health` trả 200 và kết nối được database |
| 2 | `test_cors_allows_frontend_on_5500` | Chung | Trình duyệt ở `localhost:5500` gọi được API |
| 3 | `test_cors_rejects_other_origins` | Chung | Trang web lạ không gọi được API |
| 4 | `test_unknown_route_uses_error_format` | Chung | 404 có đúng format `{message, errors}` |
| 5 | `test_unexpected_error_returns_500_json_with_cors` | Chung | Lỗi bất ngờ vẫn trả JSON 500, không lộ stack trace |
| 6 | `test_register_success` | US01 | Đăng ký trả 201, không trả mật khẩu |
| 7 | `test_register_optional_fields_empty_become_null` | US01 | SĐT, địa chỉ rỗng lưu thành `null` |
| 8 | `test_register_duplicate_email_409` | US01 | Trùng email trả 409 |
| 9 | `test_register_validation_400` | US01 | Sai định dạng trả 400 với lỗi từng trường |
| 10 | `test_register_missing_fields_400` | US01 | Thiếu trường trả 400 |
| 11 | `test_invalid_json_400` | Chung | Body không phải JSON trả 400 |
| 12 | `test_login_success_and_me` | US02, US03 | Đăng nhập lấy token, dùng token xem tài khoản |
| 13 | `test_login_wrong_password_and_unknown_email_same_401` | US02 | Sai mật khẩu và email chưa có trả **cùng** câu báo (không lộ email nào đã đăng ký) |
| 14 | `test_login_missing_fields_400` | US02 | Thiếu trường trả 400 |
| 15 | `test_me_requires_valid_token` | US03 | Không token, token sai trả 401 |
| 16 | `test_categories` | US06 | Danh sách danh mục |
| 17 | `test_create_post_success` | US06 | Đăng bài trả 201, trạng thái `available` |
| 18 | `test_create_post_requires_login` | US06 | Chưa đăng nhập trả 401 |
| 19 | `test_create_post_validation_400` | US06 | Dữ liệu sai trả 400 |
| 20 | `test_create_post_unknown_category_400` | US06 | Danh mục không tồn tại trả 400 |
| 21 | `test_list_posts_format_filters_and_order` | US04, US7.1–7.4 | Format phân trang, các bộ lọc, mới nhất trước |
| 22 | `test_list_posts_pagination_rules` | US04 | `page`, `limit` ngoài giới hạn trả 400 |
| 23 | `test_get_post_detail_and_404` | US05 | Chi tiết và 404 |
| 24 | `test_update_post_owner_only` | US07 | Chỉ chủ bài sửa được |
| 25 | `test_update_post_status_is_locked_409` | US09 | Không sửa tay trạng thái bài |
| 26 | `test_update_post_validation` | US07 | Dữ liệu sửa sai trả 400 |
| 27 | `test_delete_post_without_requests_is_hard_delete` | US08 | Bài chưa có yêu cầu bị xóa hẳn |
| 28 | `test_admin_cannot_change_others_post` | US07, US08 | Admin cũng không sửa, xóa bài người khác qua API người dùng |

### test_sprint2.py: Sprint 2 (20 ca)

| # | Test | US | Kiểm gì |
|---|---|---|---|
| 1 | `test_list_queries_reject_invalid_values` | US7.4, US8.3, US10.5 | Tham số lọc sai giá trị trả 400 |
| 2 | `test_update_me_changes_only_sent_fields` | US6.2 | Chỉ đổi trường được gửi |
| 3 | `test_update_me_email_then_login_with_new_email` | US6.2 | Đổi email rồi đăng nhập bằng email mới |
| 4 | `test_update_me_validation_and_conflict` | US6.2 | Sai dữ liệu 400, email đã dùng 409 |
| 5 | `test_my_posts_only_mine_with_filter` | US6.3 | Chỉ bài của mình, lọc theo trạng thái |
| 6 | `test_create_request_success_and_validation` | US8.1, US8.2 | Gửi yêu cầu, lời nhắn, hình thức nhận |
| 7 | `test_create_request_forbidden_and_conflicts` | US8.1 | Xin bài của mình 403; trùng, bài đã giữ 409 |
| 8 | `test_send_request_twice_at_once_creates_only_one` | US8.1 | **Đồng thời**: bấm gửi 2 lần cùng lúc chỉ tạo 1 yêu cầu |
| 9 | `test_my_requests_and_cancel` | US8.3, US8.4, US8.5 | Xem yêu cầu đã gửi, hủy |
| 10 | `test_post_requests_list_owner_only` | US9.1 | Chỉ chủ bài xem yêu cầu của bài |
| 11 | `test_reject_request` | US9.3 | Từ chối kèm lý do |
| 12 | `test_accept_request_reserves_post_and_opens_handover` | US9.2 | Chấp nhận: bài sang `reserved`, mở bàn giao |
| 13 | `test_accept_two_requests_at_once_only_one_wins` | US9.2 | **Đồng thời**: chấp nhận 2 yêu cầu cùng lúc chỉ 1 thành công |
| 14 | `test_view_handover_and_contact` | US10.1, US10.2 | Hai bên xem bàn giao và liên hệ; người ngoài 403 |
| 15 | `test_update_handover` | US10.3 | Cập nhật thời gian, địa điểm |
| 16 | `test_complete_handover` | US10.4 | Hoàn thành: bài `given`, yêu cầu khác bị từ chối |
| 17 | `test_history` | US10.5 | Lịch sử theo vai trò |
| 18 | `test_cancel_handover_reopens_post` | US9.4 | Hủy bàn giao: bài về `available` |
| 19 | `test_delete_rules` | US08 | Bài có yêu cầu: xóa mềm hoặc 409 tùy trạng thái |
| 20 | `test_delete_given_post_409` | US08 | Bài đã trao không xóa được |

### test_reviews.py: F12 Đánh giá (11 ca)

| # | Test | US | Kiểm gì |
|---|---|---|---|
| 1 | `test_both_sides_review_after_completed_handover` | US12.1, US12.2 | Hai bên đánh giá nhau sau khi hoàn thành |
| 2 | `test_review_after_cancelled_handover_is_allowed` | US12.1, US12.2 | Bàn giao đã hủy vẫn đánh giá được |
| 3 | `test_review_rules_and_errors` | US12.1 | Chưa kết thúc 409, người ngoài 403, đánh giá 2 lần 409 |
| 4 | `test_review_body_validation` | US12.1 | Số sao, độ dài nhận xét |
| 5 | `test_review_creates_notification_for_reviewee_only` | US11.9 | Chỉ người được đánh giá nhận thông báo |
| 6 | `test_send_review_twice_at_once_creates_only_one` | US12.1 | **Đồng thời**: gửi 2 lần cùng lúc chỉ tạo 1 đánh giá |
| 7 | `test_database_enforces_review_rules` | US12.1 | Trigger database chặn đánh giá sai luật |
| 8 | `test_pending_reviews` | US12.5 | Danh sách lượt chờ đánh giá |
| 9 | `test_my_reviews_include_hidden_ones` | US12.4 | Đánh giá đã gửi, kể cả bị admin ẩn |
| 10 | `test_public_profile_and_received_reviews` | US12.3 | Hồ sơ công khai, điểm trung bình, bộ lọc |
| 11 | `test_public_profile_errors` | US12.3 | Người dùng không tồn tại, tham số sai |

### test_admin.py: F14 Quản trị (17 ca)

| # | Test | US | Kiểm gì |
|---|---|---|---|
| 1 | `test_admin_only` | US14.1–14.7 | Mọi API quản trị: chưa đăng nhập 401, người thường 403 |
| 2–4 | `test_reason_is_required_and_limited` ×3 | US14.2, US14.4, US14.7 | Lý do bắt buộc, tối đa 500 ký tự; chạy 3 lần cho khóa tài khoản, ẩn bài, ẩn đánh giá |
| 5 | `test_list_users` | US14.1 | Tìm, lọc người dùng |
| 6 | `test_lock_and_unlock` | US14.2 | Khóa chặn cả token cũ; mở khóa đăng nhập lại được |
| 7 | `test_unlock_keeps_admin_hidden_post_hidden` | US14.2, US14.4 | Mở khóa không làm hiện bài admin đã ẩn riêng |
| 8 | `test_cannot_lock_admins` | US14.2 | Không khóa được admin |
| 9 | `test_receiver_can_still_cancel_when_owner_is_locked` | US14.2, US9.4 | Chủ bài bị khóa, người nhận vẫn hủy được bàn giao |
| 10 | `test_list_and_view_posts` | US14.3 | Admin xem mọi bài, kể cả đã xóa |
| 11 | `test_hide_and_unhide_post` | US14.4 | Ẩn bài: yêu cầu chờ bị từ chối, có thông báo; hiện lại |
| 12 | `test_hide_conflicts` | US14.4 | Ẩn bài đang giữ, đã ẩn: 409 |
| 13 | `test_long_reason_fits_notification_and_admin_does_not_notify_self` | US14.4, US11.2 | Lý do dài vẫn vừa thông báo; admin không tự báo mình |
| 14 | `test_hide_while_requester_cancels_or_owner_accepts` | US14.4 | **Đồng thời**: ẩn bài đúng lúc có người hủy hoặc chấp nhận |
| 15 | `test_categories` | US14.5 | Thêm, đổi tên, trùng tên |
| 16 | `test_same_category_twice_at_once` | US14.5 | **Đồng thời**: thêm cùng tên 2 lần chỉ tạo 1 |
| 17 | `test_reviews` | US14.6, US14.7 | Xem, ẩn, hiện lại đánh giá |

### test_auth_token.py: Token đăng nhập (7 ca, thêm ngày 13/12/2026)

Token tự ký trong test bằng đúng secret của server, để thử những token mà giao diện không tạo ra được.

| # | Test | US | Kiểm gì |
|---|---|---|---|
| 1 | `test_expired_token_401` | US03 | Token ký đúng nhưng đã hết hạn 1 giây: 401 (token còn hạn ký cùng cách thì 200, để chắc test ký đúng) |
| 2 | `test_tampered_token_401` | US03, US14.1 | Sửa `sub` sang người khác, `role` thành admin, giữ chữ ký cũ: `/users/me` và `/admin/users` đều 401 |
| 3 | `test_wrong_secret_and_unsigned_token_401` | US03 | Ký bằng secret khác, token `alg: none` không chữ ký: 401 |
| 4 | `test_token_missing_claims_401` | US03 | Thiếu `exp`, thiếu `sub`, `sub` không phải số: 401 |
| 5 | `test_token_of_unknown_user_401` | US03 | Token đúng chữ ký của tài khoản không tồn tại: 401 "Tài khoản không tồn tại" |
| 6 | `test_malformed_authorization_header_401` | US03 | Header thiếu `Bearer`, dùng `Basic`, `Bearer` rỗng: 401 "Bạn cần đăng nhập để tiếp tục" |
| 7 | `test_role_is_read_from_database_not_token` | US14.1 | Hạ admin xuống người thường trong database: token cũ bị 403 ngay; nâng người thường lên admin: token cũ (ghi `role: user`) vào được trang quản trị ngay |

### test_notification_time.py: Giờ trong thông báo (2 ca, BUG-02)

Tự đặt múi giờ của tiến trình test thành UTC (`TZ=UTC` + `time.tzset()`, giống máy chủ cloud và CI) rồi kiểm.

| # | Test | US | Kiểm gì |
|---|---|---|---|
| 1 | `test_handover_detail_uses_vietnam_time` | US11.3 | 23:30 UTC ngày 15/01 được ghi thành "06:30 16/01/2027" |
| 2 | `test_handover_updated_notification_uses_vietnam_time` | US11.3 | Qua API thật: hẹn 06:30 giờ Việt Nam, API trả đúng giờ, thông báo của người nhận ghi "06:30 <ngày giờ Việt Nam>" |

### Còn lại (2 ca)

| Test | Kiểm gì |
|---|---|
| `test_docs.py::test_every_documented_message_exists` | Mọi câu thông báo lỗi trong `apispec.md` đều có trong code (tài liệu và code không lệch nhau) |
| `test_seed.py::test_seed_demo_runs_twice_and_data_is_consistent` | Script dữ liệu demo chạy 2 lần không nhân đôi, dữ liệu khớp luật |

## II. Ràng buộc database (8 ca)

Ghi thẳng vào database bằng SQL, bỏ qua backend, để chứng minh dữ liệu vẫn đúng kể cả khi backend có lỗi.
Đặc tả đầy đủ ở [02-system-test-cases.md](02-system-test-cases.md#db-ràng-buộc-database-sprint-13).

| Mã | Ràng buộc trong `schema.sql` |
|---|---|
| DB-01 | `users.email` duy nhất (không phân biệt hoa thường) và đúng định dạng |
| DB-02 | Độ dài tiêu đề, giá trị trạng thái bài |
| DB-03 | Không xóa được danh mục còn bài (`ON DELETE RESTRICT`) |
| DB-04 | `uq_requests_active_per_requester`: mỗi người một yêu cầu còn hiệu lực cho mỗi bài |
| DB-05 | `uq_requests_one_accepted_per_post`: mỗi bài tối đa một yêu cầu được chấp nhận |
| DB-06 | `chk_handovers_completed_at`: trạng thái bàn giao và thời điểm hoàn thành phải khớp |
| DB-07 | Trigger đánh giá: không tự đánh giá, người ngoài không đánh giá, không sửa đánh giá |
| DB-08 | `chk_users_locked_at`: tài khoản khóa phải có thời điểm khóa |

## III. Hợp đồng API của frontend (20 ca)

Chạy lớp `frontend/posts/api.js` với một `fetch` giả trả đúng các phản hồi trong `apispec.md`, kiểm frontend
gửi đúng request và xử lý đúng từng loại lỗi.

| # | Kiểm tra |
|---|---|
| 1 | Danh mục gọi `GET /categories` công khai |
| 2 | Danh sách dùng đúng tham số phân trang, xử lý danh sách rỗng |
| 3 | Đổi trang gửi tham số `page` |
| 4 | Chi tiết bài giữ nguyên cấu trúc phản hồi |
| 5 | Đăng ký gọi HTTP thật, không giả lập |
| 6 | Đăng nhập đọc token và người dùng từ phản hồi backend |
| 7 | Xem tài khoản gửi header `Bearer` |
| 8 | Đăng bài gửi `categoryId` dạng số, không gửi `owner`, `status`, ảnh rỗng |
| 9 | Đăng bài gửi `POST` JSON kèm xác thực |
| 10 | Sửa bài không bao giờ gửi `status` (spec 8.17) |
| 11 | Sửa bài chỉ gửi trường thay đổi |
| 12 | Xóa xử lý 204 không đọc body |
| 13 | 400 giữ nguyên lỗi từng trường của backend |
| 14 | 403 giữ nguyên quyết định phân quyền của backend |
| 15 | 404 báo lỗi, không thay bằng dữ liệu khác |
| 16 | Lỗi mạng được báo, không gọi lại ngầm |
| 17 | 401 xóa phiên đăng nhập đã hết hạn |
| 18 | Thao tác cần đăng nhập mà không có token thì không gửi request |
| 19 | Token kiểu cũ bị bỏ trước khi gửi lên backend |
| 20 | Kiểm tra form theo giới hạn trường, chặn link ảnh không an toàn |
