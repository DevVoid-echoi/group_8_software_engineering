# Ma trận truy vết (Traceability matrix)

Mỗi dòng đi từ một user story (file *User Story – 3 Sprint*, 52 US) tới API trong [apispec.md](../../apispec.md),
hàm backend xử lý, trang frontend và test tự động kiểm tra nó.

- **API**: bỏ tiền tố `/api`. 🔒 = cần đăng nhập, 👑 = chỉ admin.
- **Backend**: `<thư mục>/<hàm>` trong `backend/app/`. Hàm nằm ở `service.py`, trừ khi ghi file khác.
- **Frontend**: trang trong `frontend/pages/` (hoặc `index.html`), kèm file JS chính.
- **Test**: tên hàm test trong `backend/tests/<file>.py`. Toàn bộ 79 test đạt (xem [source-and-build.md](source-and-build.md)).
  Riêng Feature 12 (US12.1–12.5, US11.9, US14.7) còn có 15 ca kiểm thử giao diện TC-01 → TC-15 chạy trên trình duyệt,
  kèm ảnh bằng chứng: [feature-12-danh-gia](../feature-12-danh-gia/README.md).
- **Trạng thái**: ✅ đã làm và có test tự động; 🟡 đã làm, chưa có test tự động riêng (mới kiểm thử tay hoặc test gián tiếp).

## Tổng hợp

| Sprint | Feature | Số US | ✅ | 🟡 |
|---|---|---|---|---|
| 1 | Tài khoản và bài đăng | 9 | 9 | 0 |
| 2 | F6 Hồ sơ, F7 Tìm kiếm, F8 Yêu cầu, F9 Xét duyệt, F10 Bàn giao | 22 | 22 | 0 |
| 3 | F11 Thông báo | 9 | 1 | 8 |
| 3 | F12 Đánh giá | 5 | 5 | 0 |
| 3 | F14 Quản trị | 7 | 7 | 0 |
| | **Tổng** | **52** | **44** | **8** |

Cả 52 US đều đã có chức năng chạy được. 8 US thông báo (US11.1–11.8) chưa có file test riêng: backend tạo thông báo
trong các service xét duyệt, bàn giao, admin, nhưng mới có `test_admin.py` và `test_reviews.py` kiểm tra nội dung
thông báo của admin và của đánh giá.

## Sprint 1: Nền tảng và quản lý bài đăng

| US | Tên | API | Backend | Frontend | Test | |
|---|---|---|---|---|---|---|
| US01 | Đăng ký | `POST /auth/register` | `auth/register` | `register.html` (`register.js`) | `test_api`: `test_register_success`, `test_register_duplicate_email_409`, `test_register_validation_400`, `test_register_missing_fields_400` | ✅ |
| US02 | Đăng nhập | `POST /auth/login` | `auth/login`, `auth/dependencies.py: get_current_user` | `login.html` (`login.js`) | `test_api`: `test_login_success_and_me`, `test_login_wrong_password_and_unknown_email_same_401`, `test_login_missing_fields_400` | ✅ |
| US03 | Xem tài khoản | `GET /users/me` 🔒 | `users/router.py: get_me` | `profile.html` (`profile.js`) | `test_api`: `test_login_success_and_me`, `test_me_requires_valid_token` | ✅ |
| US04 | Xem bài đăng | `GET /posts` | `posts/list_posts` | `index.html` (`posts/posts.js`) | `test_api`: `test_list_posts_format_filters_and_order`, `test_list_posts_pagination_rules` | ✅ |
| US05 | Xem chi tiết | `GET /posts/:id` | `posts/get_post` | `index.html#post=<id>` | `test_api`: `test_get_post_detail_and_404` | ✅ |
| US06 | Đăng bài | `POST /posts` 🔒 | `posts/create_post` | `index.html?compose=1` | `test_api`: `test_create_post_success`, `test_create_post_requires_login`, `test_create_post_validation_400`, `test_create_post_unknown_category_400` | ✅ |
| US07 | Sửa bài | `PATCH /posts/:id` 🔒 | `posts/update_post` | `index.html` (hộp thoại sửa) | `test_api`: `test_update_post_owner_only`, `test_update_post_validation`, `test_admin_cannot_change_others_post` | ✅ |
| US08 | Xóa bài | `DELETE /posts/:id` 🔒 | `posts/delete_post` | `index.html` (hộp thoại xác nhận xóa) | `test_api`: `test_delete_post_without_requests_is_hard_delete`; `test_sprint2`: `test_delete_rules`, `test_delete_given_post_409` | ✅ |
| US09 | Cập nhật trạng thái | Đổi luật ở Sprint 2 (apispec 8.17): trạng thái bài chỉ đổi qua chấp nhận yêu cầu (→ `reserved`), xác nhận bàn giao (→ `given`), hủy bàn giao (→ `available`). `PATCH /posts/:id` gửi `status` trả 409 | `receive_requests/accept_request`, `handovers/complete_handover`, `handovers/cancel_handover` | `post-requests.html`, `handover.html` | `test_api`: `test_update_post_status_is_locked_409`; `test_sprint2`: `test_accept_request_reserves_post_and_opens_handover`, `test_complete_handover`, `test_cancel_handover_reopens_post` | ✅ |

## Sprint 2: Hồ sơ, tìm kiếm, yêu cầu và bàn giao

| US | Tên | API | Backend | Frontend | Test | |
|---|---|---|---|---|---|---|
| US6.1 | Xem hồ sơ cá nhân | `GET /users/me` 🔒 | `users/router.py: get_me` | `profile.html` (`profile.js`) | `test_api`: `test_login_success_and_me` | ✅ |
| US6.2 | Cập nhật thông tin cá nhân | `PATCH /users/me` 🔒 | `users/update_me` | `profile.html` (`profile-editor.js`, `profile-form.js`) | `test_sprint2`: `test_update_me_changes_only_sent_fields`, `test_update_me_email_then_login_with_new_email`, `test_update_me_validation_and_conflict` | ✅ |
| US6.3 | Xem các bài đăng của mình | `GET /users/me/posts` 🔒 | `posts/list_my_posts` | `my-posts.html`, `profile.html` (`my-posts-list.js`) | `test_sprint2`: `test_my_posts_only_mine_with_filter` | ✅ |
| US7.1 | Tìm theo từ khóa | `GET /posts?q=` | `posts/list_posts` | `index.html` (`posts/filters.js`) | `test_api`: `test_list_posts_format_filters_and_order` | ✅ |
| US7.2 | Lọc theo danh mục | `GET /posts?categoryId=` | `posts/list_posts` | `index.html` | `test_api`: `test_list_posts_format_filters_and_order`; `test_sprint2`: `test_list_queries_reject_invalid_values` | ✅ |
| US7.3 | Lọc theo khu vực | `GET /posts?location=` | `posts/list_posts` | `index.html` | `test_api`: `test_list_posts_format_filters_and_order` | ✅ |
| US7.4 | Lọc theo trạng thái | `GET /posts?status=` | `posts/list_posts` | `index.html` | `test_api`: `test_list_posts_format_filters_and_order`; `test_sprint2`: `test_list_queries_reject_invalid_values` | ✅ |
| US7.5 | Xem chi tiết bài đăng | `GET /posts/:id` | `posts/get_post` | `index.html#post=<id>` (`posts/request-panel.js`) | `test_api`: `test_get_post_detail_and_404` | ✅ |
| US8.1 | Gửi yêu cầu nhận món đồ | `POST /posts/:id/requests` 🔒 | `receive_requests/create_request` | `index.html#post=<id>` (`request-panel.js`) | `test_sprint2`: `test_create_request_success_and_validation`, `test_create_request_forbidden_and_conflicts`, `test_send_request_twice_at_once_creates_only_one` | ✅ |
| US8.2 | Viết lời nhắn | `POST /posts/:id/requests` (trường `message`) 🔒 | `receive_requests/create_request` | `request-panel.js`; chủ bài xem ở `post-requests.html` | `test_sprint2`: `test_create_request_success_and_validation`, `test_post_requests_list_owner_only` | ✅ |
| US8.3 | Xem yêu cầu đã gửi | `GET /users/me/requests` 🔒 | `receive_requests/list_my_requests` | `my-requests.html` | `test_sprint2`: `test_my_requests_and_cancel` | ✅ |
| US8.4 | Hủy yêu cầu đang chờ | `PATCH /requests/:id/cancel` 🔒 | `receive_requests/cancel_request` | `my-requests.html` | `test_sprint2`: `test_my_requests_and_cancel` | ✅ |
| US8.5 | Xem kết quả xét duyệt | `GET /users/me/requests` (`status`, `rejectionReason`) 🔒 | `receive_requests/list_my_requests` | `my-requests.html` | `test_sprint2`: `test_my_requests_and_cancel`, `test_reject_request` | ✅ |
| US9.1 | Xem danh sách yêu cầu | `GET /posts/:id/requests` 🔒 | `receive_requests/list_post_requests` | `post-requests.html?postId=` | `test_sprint2`: `test_post_requests_list_owner_only` | ✅ |
| US9.2 | Chấp nhận một yêu cầu | `PATCH /requests/:id/accept` 🔒 | `receive_requests/accept_request` | `post-requests.html` | `test_sprint2`: `test_accept_request_reserves_post_and_opens_handover`, `test_accept_two_requests_at_once_only_one_wins` | ✅ |
| US9.3 | Từ chối yêu cầu | `PATCH /requests/:id/reject` 🔒 | `receive_requests/reject_request` | `post-requests.html` | `test_sprint2`: `test_reject_request` | ✅ |
| US9.4 | Hủy việc giữ đồ | `PATCH /handovers/:id/cancel` 🔒 | `handovers/cancel_handover` | `handover.html?postId=` | `test_sprint2`: `test_cancel_handover_reopens_post` | ✅ |
| US10.1 | Xem liên hệ người nhận | `GET /handovers/:id/contact` 🔒 | `handovers/get_contact` | `handover.html` | `test_sprint2`: `test_view_handover_and_contact` | ✅ |
| US10.2 | Xem liên hệ người cho | `GET /handovers/:id/contact` 🔒 | `handovers/get_contact` | `handover.html` | `test_sprint2`: `test_view_handover_and_contact` | ✅ |
| US10.3 | Cập nhật thông tin bàn giao | `GET /posts/:id/handover`, `PATCH /handovers/:id` 🔒 | `handovers/get_post_handover`, `handovers/update_handover` | `handover.html` (`handover-form.js`) | `test_sprint2`: `test_view_handover_and_contact`, `test_update_handover` | ✅ |
| US10.4 | Xác nhận đã bàn giao | `PATCH /handovers/:id/complete` 🔒 | `handovers/complete_handover` | `handover.html` | `test_sprint2`: `test_complete_handover` | ✅ |
| US10.5 | Xem lịch sử trao nhận | `GET /users/me/handovers` 🔒 | `handovers/list_history` | `history.html` | `test_sprint2`: `test_history` | ✅ |

## Sprint 3: Thông báo, đánh giá và quản trị

Thông báo do backend tự tạo bằng `notifications/notify` ngay trong transaction của thao tác gây ra nó (apispec 8.21).
Frontend hiện ở chuông trên header của mọi trang (`js/components/header.js`, `js/api/notifications.js`).

| US | Tên | API / sự kiện | Backend | Frontend | Test | |
|---|---|---|---|---|---|---|
| US11.1 | Thông báo khi có yêu cầu mới | `request_received`, tạo ở `POST /posts/:id/requests` | `receive_requests/create_request` | Chuông → `post-requests.html` | Chưa có test riêng | 🟡 |
| US11.2 | Thông báo kết quả xét duyệt | `request_accepted`, `request_rejected` (từ chối, hoàn tất bàn giao, admin ẩn bài) | `receive_requests/accept_request`, `reject_request`; `handovers/complete_handover`; `admin/hide_post` | Chuông → `handover.html` / `my-requests.html` | Chỉ trường hợp admin ẩn bài: `test_admin`: `test_hide_and_unhide_post` | 🟡 |
| US11.3 | Thông báo thay đổi bàn giao | `handover_updated`, tạo ở `PATCH /handovers/:id` | `handovers/update_handover` | Chuông → `handover.html` | Chưa có test riêng | 🟡 |
| US11.4 | Xem danh sách và số chưa đọc | `GET /users/me/notifications`, `GET /users/me/notifications/unread-count` 🔒 | `notifications/list_my_notifications`, `get_unread_count` | Chuông và danh sách thả xuống | Gián tiếp: `test_admin`, `test_reviews` đọc danh sách | 🟡 |
| US11.5 | Đánh dấu đã đọc | `PATCH /notifications/:id/read`, `PATCH /notifications/read-all` 🔒 | `notifications/read_notification`, `read_all_notifications` | Nút "Đánh dấu tất cả đã đọc" | Chưa có test riêng | 🟡 |
| US11.6 | Mở nội dung từ thông báo | `PATCH /notifications/:id/read` rồi chuyển trang | `notifications/read_notification` | `header.js: getTargetUrl` | Chưa có test riêng | 🟡 |
| US11.7 | Thông báo khi bàn giao kết thúc | `handover_completed`, `handover_cancelled` | `handovers/complete_handover`, `cancel_handover` | Chuông → `history.html` (chờ đánh giá) | Chưa có test riêng | 🟡 |
| US11.8 | Thông báo khi yêu cầu bị hủy | `request_cancelled`, tạo ở `PATCH /requests/:id/cancel` | `receive_requests/cancel_request` | Chuông → `post-requests.html` | Chưa có test riêng | 🟡 |
| US11.9 | Thông báo khi có đánh giá mới | `review_received`, tạo ở `POST /handovers/:id/reviews` | `reviews/create_review` | Chuông → `user.html` (hồ sơ của mình) | `test_reviews`: `test_review_creates_notification_for_reviewee_only` | ✅ |
| US12.1 | Người nhận đánh giá người cho | `POST /handovers/:id/reviews` 🔒 | `reviews/create_review` | `handover.html` (`handover-review.js`), `history.html` (`review-dialog.js`) | `test_reviews`: `test_both_sides_review_after_completed_handover`, `test_review_after_cancelled_handover_is_allowed`, `test_review_rules_and_errors`, `test_review_body_validation`, `test_send_review_twice_at_once_creates_only_one`, `test_database_enforces_review_rules` | ✅ |
| US12.2 | Người cho đánh giá người nhận | `POST /handovers/:id/reviews` 🔒 | `reviews/create_review` | như US12.1 | như US12.1 | ✅ |
| US12.3 | Xem hồ sơ công khai và đánh giá | `GET /users/:id`, `GET /users/:id/reviews` 🔒 | `reviews/get_public_profile`, `list_user_reviews` | `user.html?id=` (`user.js`) | `test_reviews`: `test_public_profile_and_received_reviews`, `test_public_profile_errors` | ✅ |
| US12.4 | Xem lại đánh giá đã gửi | `GET /users/me/reviews` 🔒 | `reviews/list_my_reviews` | `profile.html` (`sent-reviews.js`) | `test_reviews`: `test_my_reviews_include_hidden_ones` | ✅ |
| US12.5 | Xem lượt chờ đánh giá | `GET /users/me/reviews/pending` 🔒 | `reviews/list_pending` | `history.html` (`pending-reviews.js`) | `test_reviews`: `test_pending_reviews` | ✅ |
| US14.1 | Xem danh sách người dùng | `GET /admin/users` 👑 | `admin/list_users` | `admin-users.html` | `test_admin`: `test_admin_only`, `test_list_users` | ✅ |
| US14.2 | Khóa, mở khóa tài khoản | `PATCH /admin/users/:id/lock`, `/unlock` 👑 | `admin/lock_user`, `unlock_user`; chặn ở `auth/login`, `auth/dependencies.py: get_current_user` | `admin-users.html`; `login.html?locked=1` | `test_admin`: `test_lock_and_unlock`, `test_cannot_lock_admins`, `test_unlock_keeps_admin_hidden_post_hidden`, `test_receiver_can_still_cancel_when_owner_is_locked`, `test_reason_is_required_and_limited` | ✅ |
| US14.3 | Xem danh sách, chi tiết bài | `GET /admin/posts`, `GET /admin/posts/:id` 👑 | `admin/list_posts`, `get_post` | `admin-posts.html` | `test_admin`: `test_list_and_view_posts` | ✅ |
| US14.4 | Ẩn, hiện lại bài | `PATCH /admin/posts/:id/hide`, `/unhide` 👑 | `admin/hide_post`, `unhide_post` | `admin-posts.html` | `test_admin`: `test_hide_and_unhide_post`, `test_hide_conflicts`, `test_long_reason_fits_notification_and_admin_does_not_notify_self`, `test_hide_while_requester_cancels_or_owner_accepts` | ✅ |
| US14.5 | Thêm, đổi tên danh mục | `POST /admin/categories`, `PATCH /admin/categories/:id` 👑 | `admin/create_category`, `rename_category` | `admin-categories.html` | `test_admin`: `test_categories`, `test_same_category_twice_at_once` | ✅ |
| US14.6 | Xem đánh giá để kiểm duyệt | `GET /admin/reviews` 👑 | `admin/list_reviews` | `admin-reviews.html` | `test_admin`: `test_reviews` | ✅ |
| US14.7 | Ẩn, hiện lại đánh giá | `PATCH /admin/reviews/:id/hide`, `/unhide` 👑 | `admin/hide_review`, `unhide_review`; điểm công khai lọc ở `reviews/repository.py` | `admin-reviews.html` | `test_admin`: `test_reviews` (ẩn, hiện lại); `test_reviews`: `test_my_reviews_include_hidden_ones` (người viết vẫn thấy), `test_admin_hide_and_unhide_recomputes_public_rating` (ẩn qua API admin thì bỏ khỏi hồ sơ công khai và điểm trung bình, hiện lại thì tính lại) | ✅ |

## Ngoài user story

- **Feature 13 – Dashboard** (`GET /api/admin/stats`, apispec 8.23) có trong API spec nhưng không có user story trong
  file *User Story – 3 Sprint* (Sprint 3 gồm 21 US của Feature 11, 12, 14) và **chưa được cài đặt**.
- `GET /api/categories` (danh mục, dùng cho US06, US7.2) và `GET /api/health` (kiểm tra server) không gắn với US riêng.
