# SDD · Thiết kế Dữ liệu — Hệ thống Chia sẻ / Trao tặng Đồ cũ (Nhóm 8)

<a id="schema-overview"></a>

## 1 · Tiến hóa Schema qua 3 Sprint và tác động

Hệ thống sử dụng **PostgreSQL 16** (triển khai trên Supabase, kết nối qua Session Pooler cổng `5432`, `sslmode=require`; kiểm thử tự động CI trên container PostgreSQL 16 riêng). Thiết kế dữ liệu phát triển cộng dồn qua 3 Sprint mà **không làm mất dữ liệu cũ**:

- **Sprint 1 (`schema.sql` phần 1 + `seed.sql`):** Khởi tạo 3 bảng nền tảng `users`, `categories`, `posts`, 4 chỉ mục tối ưu truy vấn danh sách bài đăng (`idx_posts_*`) và hàm trigger `update_updated_at_column()`. File `seed.sql` nạp 5 danh mục gốc (`Sách vở`, `Quần áo`, `Đồ gia dụng`, `Đồ điện tử`, `Đồ dùng học tập`); 4 tài khoản mẫu (`admin@gmail.com`, `a@gmail.com`, `b@gmail.com`, `c@gmail.com`, mật khẩu chung `matkhau123` băm bằng `bcrypt` riêng từng salt) và 5 bài đăng mẫu được tạo bởi `backend/scripts/seed_demo.py`.
- **Sprint 2 (`migrations/sprint2.sql`):** Bổ sung cột `posts.deleted_at` (xóa mềm để giữ lịch sử với bài từng có yêu cầu), thêm 2 bảng giao dịch `receive_requests` và `handovers` kèm khóa ngoại `ON DELETE RESTRICT`, partial unique index chống trùng yêu cầu/bàn giao, và gắn lại trigger `updated_at` cho 2 bảng mới. Đồng thời chuyển các bài `reserved` cũ chưa có lượt bàn giao về `available` để tương thích luật khóa trạng thái mới (`PATCH /api/posts/:id` không còn cho sửa `status` thủ công, trả `409`).
- **Sprint 3 (`migrations/sprint3.sql` + `migrations/sprint3_reviews.sql`):**
  - Bổ sung cột khóa tài khoản (`status`, `locked_at`, `lock_reason`) vào `users` để vô hiệu hóa phiên đăng nhập tức thì (API trả `403 Tài khoản đã bị khóa`) và tự động lọc ẩn bài đăng công khai của tài khoản bị khóa mà không sửa dữ liệu gốc.
  - Bổ sung cột kiểm duyệt ẩn bài (`hidden_at`, `hidden_reason`, `hidden_by`) vào `posts`, tách biệt hoàn toàn với `deleted_at` (chủ bài xóa) để admin có thể ghi lý do và khôi phục lại bài.
  - Thêm 2 bảng `reviews` (đánh giá 2 chiều sau bàn giao `completed` hoặc `cancelled`) và `notifications` (thông báo tự động sinh trong cùng transaction), cùng hàm trigger `check_review_rules()` (`trg_reviews_rules`) bảo vệ luật đánh giá và tính bất biến của nội dung đánh giá ngay ở tầng cơ sở dữ liệu.

---

## 2 · Sơ đồ ERD

> Bản vẽ chi tiết dạng Crow's Foot (đầy đủ kiểu dữ liệu, PK/FK/UK và bảng ràng buộc) lưu ở file nguồn [`07-database-erd.drawio`](./07-database-erd.drawio):
>
> ![Database ERD — Crow's Foot](./07-database-erd.png)

### Tổng quan quan hệ (Mermaid)

```mermaid
erDiagram
    CATEGORIES ||--o{ POSTS : "category_id (RESTRICT)"
    USERS ||--o{ POSTS : "owner_id (CASCADE)"
    USERS |o--o{ POSTS : "hidden_by (SET NULL)"
    POSTS ||--o{ RECEIVE_REQUESTS : "post_id (RESTRICT)"
    USERS ||--o{ RECEIVE_REQUESTS : "requester_id (RESTRICT)"
    RECEIVE_REQUESTS ||--o| HANDOVERS : "request_id, post_id (UNIQUE)"
    POSTS ||--o{ HANDOVERS : "post_id (RESTRICT)"
    HANDOVERS ||--o{ REVIEWS : "handover_id (0..2 reviews)"
    USERS ||--o{ REVIEWS : "reviewer_id / reviewee_id"
    USERS |o--o{ REVIEWS : "hidden_by (SET NULL)"
    USERS ||--o{ NOTIFICATIONS : "user_id (CASCADE)"
    USERS |o--o{ NOTIFICATIONS : "actor_id (SET NULL)"
    POSTS |o--o{ NOTIFICATIONS : "post_id"
    RECEIVE_REQUESTS |o--o{ NOTIFICATIONS : "request_id"
    HANDOVERS |o--o{ NOTIFICATIONS : "handover_id"
    REVIEWS |o--o{ NOTIFICATIONS : "review_id"
```

---

<a id="users-and-categories"></a>

## 3 · Tài khoản người dùng và danh mục (`users`, `categories`)

Mọi trường trong bảng từ điển dưới đây đều `NOT NULL` (bắt buộc), trừ dòng ghi rõ **tùy chọn** (`NULL`).

| Bảng · Trường | Kiểu, khóa và ý nghĩa |
| --- | --- |
| `users.id` | `SERIAL` tự tăng, PK |
| `users.full_name` | `VARCHAR(100)`, `CHECK` độ dài sau `trim` từ 2 đến 100 ký tự |
| `users.email` | `VARCHAR(255)` `UNIQUE`, `CHECK` đúng định dạng email (backend chuẩn hóa chữ thường trước khi lưu) |
| `users.password_hash` | `VARCHAR(255)`, lưu chuỗi băm `bcrypt` (không bao giờ trả ra JSON API) |
| `users.phone` · `address` | `VARCHAR(10)` tùy chọn (`CHECK` đúng 10 chữ số) · `TEXT` tùy chọn |
| `users.role` | `VARCHAR(20)` mặc định `'user'`, `CHECK IN ('user', 'admin')`. Đăng ký mới luôn là `'user'`. |
| `users.status` | `VARCHAR(20)` mặc định `'active'`, `CHECK IN ('active', 'locked')` |
| `users.locked_at` · `lock_reason` | `TIMESTAMPTZ` tùy chọn · `VARCHAR(500)` tùy chọn. `CHECK`: `(status = 'locked') = (locked_at IS NOT NULL)`. |
| `users.created_at` | `TIMESTAMPTZ`, mặc định `CURRENT_TIMESTAMP` |
| `categories.id` | `SERIAL` tự tăng, PK |
| `categories.name` | `VARCHAR(100)` `UNIQUE`, `CHECK` khác rỗng sau `trim`. Admin kiểm tra trùng không phân biệt hoa thường/NFC ở tầng service. |

---

<a id="posts"></a>

## 4 · Bài đăng trao tặng đồ cũ (`posts`)

| Trường `posts` | Kiểu, khóa và ý nghĩa |
| --- | --- |
| `id` | `SERIAL` tự tăng, PK |
| `owner_id` | `INTEGER`, FK → `users(id) ON DELETE CASCADE` (người đăng lấy từ JWT, không nhận từ client) |
| `category_id` | `INTEGER`, FK → `categories(id) ON DELETE RESTRICT` (chặn xóa danh mục đang có bài tham chiếu) |
| `title` · `description` | `VARCHAR(150)` (`trim` 5–150 ký tự) · `VARCHAR(2000)` (`trim` 1–2000 ký tự) |
| `item_condition` | `VARCHAR(20)`, `CHECK IN ('new', 'like_new', 'used')` |
| `location` · `image_url` | `VARCHAR(255)` khác rỗng · `TEXT` tùy chọn (backend chỉ nhận URL `http://` hoặc `https://`) |
| `status` | `VARCHAR(20)` mặc định `'available'`, `CHECK IN ('available', 'reserved', 'given')`. Chỉ đổi qua luồng xét duyệt và bàn giao. |
| `created_at` · `updated_at` | `TIMESTAMPTZ`, mặc định `CURRENT_TIMESTAMP`. `updated_at` tự cập nhật qua trigger `trg_posts_updated_at`. |
| `deleted_at` | `TIMESTAMPTZ` tùy chọn. `NULL` = đang hiển thị; khác `NULL` = chủ bài đã xóa mềm (bài từng có yêu cầu nên ẩn để giữ lịch sử). |
| `hidden_at` · `hidden_reason` | `TIMESTAMPTZ` tùy chọn · `VARCHAR(500)` tùy chọn. Admin ẩn bài vi phạm; `CHECK`: `hidden_reason IS NULL OR hidden_at IS NOT NULL`. |
| `hidden_by` | `INTEGER` tùy chọn, FK → `users(id) ON DELETE SET NULL` (admin thực hiện ẩn bài) |

---

<a id="requests-and-handovers"></a>

## 5 · Yêu cầu nhận đồ và lượt bàn giao (`receive_requests`, `handovers`)

Không lưu trùng `giver_id` hay `receiver_id` trong `handovers`: vai trò được suy ra nhất quán từ quan hệ (`giver = posts.owner_id`, `receiver = receive_requests.requester_id`).

| Bảng · Trường | Kiểu, khóa và ý nghĩa |
| --- | --- |
| `receive_requests.id` | `SERIAL` tự tăng, PK. Cặp `(id, post_id)` có ràng buộc `UNIQUE` (`uq_requests_id_post`) để `handovers` tham chiếu đồng bộ `post_id`. |
| `receive_requests.post_id` | `INTEGER`, FK → `posts(id) ON DELETE RESTRICT` (bài đã có yêu cầu không xóa cứng được) |
| `receive_requests.requester_id` | `INTEGER`, FK → `users(id) ON DELETE RESTRICT` |
| `receive_requests.message` | `VARCHAR(1000)` tùy chọn (lời nhắn gửi chủ bài) |
| `receive_requests.receive_method` | `VARCHAR(20)`, `CHECK IN ('direct', 'shipping')` |
| `receive_requests.status` | `VARCHAR(20)` mặc định `'pending'`, `CHECK IN ('pending', 'accepted', 'rejected', 'cancelled')` |
| `receive_requests.rejection_reason` | `VARCHAR(1000)` tùy chọn. `CHECK`: chỉ có giá trị khi `status = 'rejected'`. |
| `receive_requests.cancelled_by` | `VARCHAR(20)` tùy chọn, `CHECK IN ('requester', 'owner')`. `CHECK`: có giá trị khi và chỉ khi `status = 'cancelled'`. |
| `receive_requests.created_at` · `updated_at` | `TIMESTAMPTZ`. `updated_at` tự cập nhật qua trigger `trg_requests_updated_at`. |
| `handovers.id` | `SERIAL` tự tăng, PK |
| `handovers.request_id` · `post_id` | `INTEGER` `UNIQUE` · `INTEGER` FK → `posts(id) ON DELETE RESTRICT`. Khóa ngoại kép `(request_id, post_id)` → `receive_requests(id, post_id)` đảm bảo lượt bàn giao luôn khớp đúng bài của yêu cầu. |
| `handovers.receive_method` | `VARCHAR(20)`, `CHECK IN ('direct', 'shipping')` (sao chép từ yêu cầu khi chấp nhận, chủ bài có thể cập nhật) |
| `handovers.meeting_time` · `meeting_location` | `TIMESTAMPTZ` tùy chọn · `VARCHAR(255)` tùy chọn (`CHECK` khác rỗng nếu khác `NULL`) |
| `handovers.status` | `VARCHAR(20)` mặc định `'pending'`, `CHECK IN ('pending', 'completed', 'cancelled')` |
| `handovers.completed_at` | `TIMESTAMPTZ` tùy chọn. `CHECK`: `(status = 'completed') = (completed_at IS NOT NULL)`. |
| `handovers.created_at` · `updated_at` | `TIMESTAMPTZ`. `updated_at` tự cập nhật qua trigger `trg_handovers_updated_at`. |

---

<a id="reviews-and-notifications"></a>

## 6 · Đánh giá 2 chiều và thông báo (`reviews`, `notifications`)

Không lưu cột vai trò (`giver`/`receiver`) trong `reviews` mà suy ra khi truy vấn (`reviewee_id = posts.owner_id` → `'giver'`, ngược lại `'receiver'`). Điểm tổng hợp (`RatingSummary`: trung bình, số lượng, phân bố 1–5 sao) được tính động từ các bản ghi `reviews` có `hidden_at IS NULL`.

| Bảng · Trường | Kiểu, khóa và ý nghĩa |
| --- | --- |
| `reviews.id` | `SERIAL` tự tăng, PK |
| `reviews.handover_id` | `INTEGER`, FK → `handovers(id) ON DELETE RESTRICT` |
| `reviews.reviewer_id` · `reviewee_id` | Hai `INTEGER`, FK → `users(id) ON DELETE RESTRICT`. `CHECK (reviewer_id <> reviewee_id)` và `UNIQUE (handover_id, reviewer_id)` (mỗi bên đánh giá tối đa 1 lần/lượt). |
| `reviews.rating` · `comment` | `SMALLINT` (`CHECK BETWEEN 1 AND 5`) · `VARCHAR(1000)` tùy chọn |
| `reviews.hidden_at` · `hidden_reason` · `hidden_by` | `TIMESTAMPTZ` tùy chọn · `VARCHAR(500)` tùy chọn · `INTEGER` tùy chọn FK → `users(id) ON DELETE SET NULL`. `CHECK`: `hidden_reason IS NULL OR hidden_at IS NOT NULL`. |
| `reviews.created_at` | `TIMESTAMPTZ`, mặc định `CURRENT_TIMESTAMP` |
| `notifications.id` | `SERIAL` tự tăng, PK |
| `notifications.user_id` | `INTEGER`, FK → `users(id) ON DELETE CASCADE` (người nhận thông báo) |
| `notifications.type` | `VARCHAR(30)`, `CHECK` 10 loại sự kiện: `request_received`, `request_cancelled`, `request_accepted`, `request_rejected`, `handover_updated`, `handover_completed`, `handover_cancelled`, `review_received`, `post_hidden`, `post_restored` |
| `notifications.message` | `VARCHAR(500)`, nội dung chụp tại thời điểm phát sinh sự kiện |
| `notifications.actor_id` | `INTEGER` tùy chọn, FK → `users(id) ON DELETE SET NULL` (`NULL` khi là thao tác admin để không lộ tài khoản admin) |
| `notifications.post_id` · `request_id` · `handover_id` · `review_id` | Bốn `INTEGER` tùy chọn, FK `ON DELETE SET NULL` tới bảng tương ứng để frontend điều hướng đúng trang khi bấm vào thông báo |
| `notifications.is_read` · `read_at` | `BOOLEAN` mặc định `FALSE` · `TIMESTAMPTZ` tùy chọn. `CHECK`: `is_read = (read_at IS NOT NULL)`. |
| `notifications.created_at` | `TIMESTAMPTZ`, mặc định `CURRENT_TIMESTAMP` |

---

<a id="constraints-and-migrations"></a>

## 7 · Ràng buộc nghiệp vụ, xử lý đồng thời, Trigger và Migration

### 7.1 · Partial Unique Index và Chỉ mục hiệu năng
- **`uq_requests_active_per_requester`:** `UNIQUE (post_id, requester_id) WHERE status IN ('pending', 'accepted', 'rejected')` — mỗi người chỉ có tối đa 1 yêu cầu còn hiệu lực/bị từ chối trên mỗi bài; yêu cầu đã hủy (`cancelled`) không bị tính nên được gửi lại.
- **`uq_requests_one_accepted_per_post`:** `UNIQUE (post_id) WHERE status = 'accepted'` — mỗi bài tại một thời điểm tối đa 1 yêu cầu được chấp nhận.
- **`uq_handovers_active_per_post`:** `UNIQUE (post_id) WHERE status IN ('pending', 'completed')` — mỗi bài tối đa 1 lượt bàn giao đang thực hiện hoặc đã hoàn thành (nếu lượt trước `cancelled`, bài mở lại `available` và có thể tạo lượt mới).
- **`idx_notifications_user_unread`:** Partial index trên `notifications(user_id) WHERE is_read = FALSE` tối ưu API đếm chưa đọc (`/unread-count`) được chuông header gọi mỗi 30 giây.
- **Các chỉ mục truy vấn danh sách:** `idx_posts_owner_id`, `idx_posts_category_id`, `idx_posts_status`, `idx_posts_created_at_desc`, `idx_requests_post_created`, `idx_requests_requester_created`, `idx_reviews_reviewee_created`, `idx_reviews_reviewer_created`, `idx_notifications_user_created`.

### 7.2 · Khóa đồng thời (Concurrency Control) và Transaction
- Các thao tác đổi trạng thái quan trọng (`delete_post`, `create_request`, `cancel_request`, `accept_request`, `reject_request`, `update_handover`, `complete_handover`, `cancel_handover`, `hide_post`, `unhide_post`, `create_review`) đều chạy trong `with conn.transaction():` và tạo thông báo ngay trong cùng transaction (lỗi ở bất kỳ bước nào thì rollback toàn bộ, không sinh thông báo rác).
- **Thứ tự khóa nhất quán chống deadlock:** luôn khóa dòng `posts` (`FOR UPDATE` hoặc `FOR SHARE`) trước, sau đó mới khóa `receive_requests` hoặc `handovers`. Với thao tác thêm/sửa danh mục của admin, dùng `LOCK TABLE categories IN SHARE ROW EXCLUSIVE MODE` để chặn trùng tên không phân biệt hoa thường mà không cản người dùng đọc danh mục/đăng bài.

### 7.3 · Trigger trong PostgreSQL
1. **`update_updated_at_column()`** gắn cho `trg_posts_updated_at`, `trg_requests_updated_at`, `trg_handovers_updated_at` (`BEFORE UPDATE`): tự động gán `NEW.updated_at = CURRENT_TIMESTAMP`.
2. **`check_review_rules()`** gắn cho `trg_reviews_rules` (`BEFORE INSERT OR UPDATE ON reviews`):
   - Khi `INSERT`: kiểm tra lượt bàn giao phải ở trạng thái `'completed'` hoặc `'cancelled'`, và `(reviewer_id, reviewee_id)` phải đúng cặp chéo `(giver, receiver)` của lượt đó.
   - Khi `UPDATE`: cấm thay đổi nội dung đánh giá (`handover_id`, `reviewer_id`, `reviewee_id`, `rating`, `comment`, `created_at`), chỉ cho phép admin cập nhật các cột ẩn/hiện (`hidden_at`, `hidden_reason`, `hidden_by`). Vi phạm ném lỗi PostgreSQL mã `23514` (`check_violation`).

### 7.4 · Quy trình khởi tạo, Migration và Kiểm thử
- **Database trống:** chạy `database/init.sql` (gộp `schema.sql` + `seed.sql`), sau đó chạy `backend/.venv/Scripts/python -m scripts.seed_demo` (chạy lại nhiều lần không trùng dữ liệu).
- **Nâng cấp DB đang có dữ liệu thật:** chạy lần lượt trong transaction (an toàn khi chạy lại): `migrations/sprint2.sql` → `migrations/sprint3.sql` → `migrations/sprint3_reviews.sql`.
- **Kiểm chứng tự động:** bộ 78 test `pytest` (`test_api`, `test_sprint2`, `test_admin`, `test_reviews`, `test_seed`, `test_docs`) tự tạo schema tạm từ chính `database/schema.sql`, chạy song song kiểm tra race condition (gửi yêu cầu trùng, chấp nhận 2 yêu cầu cùng lúc, gửi đánh giá 2 lần cùng lúc, admin ẩn bài đồng thời với duyệt/hủy) và kiểm tra trực tiếp trigger `trg_reviews_rules`.
