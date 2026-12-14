# Design pattern – Cho & Nhận, Nhóm 8

Các mẫu thiết kế **có thật trong code** của nhóm: backend Python/FastAPI (`backend/app/`), frontend HTML/CSS/JS
thuần (`frontend/`) và database PostgreSQL (`database/schema.sql`). Mỗi mẫu ghi: là gì, dùng ở đâu, làm gì trong
dự án, vì sao dùng và chỗ còn hạn chế.

Bảng điền mục 10 của checklist (đúng cột của file mẫu): [design_pattern_nhom8.xlsx](design_pattern_nhom8.xlsx).
Cột "Link sản phẩm" của mọi dòng trong bảng đều trỏ về tài liệu này.

## Tóm tắt

| # | Mẫu | Loại | Số chỗ dùng | Hiểu đơn giản |
|---|---|---|---|---|
| 1 | [Layered Architecture](#1-layered-architecture) | Kiến trúc | 9 | Mỗi chức năng chia lớp: nhận request, xử lý nghiệp vụ, đọc/ghi database |
| 2 | [Repository](#2-repository) | Truy cập dữ liệu | 8 | Gom câu SQL vào một chỗ, chỗ khác chỉ gọi hàm |
| 3 | [DTO](#3-dto-data-transfer-object) | Truy cập dữ liệu | 10 | Khuôn cho dữ liệu vào/ra API, sai khuôn thì chặn |
| 4 | [Dependency Injection](#4-dependency-injection) | Kiến trúc | 3 | API khai báo cần gì, framework tự đưa vào |
| 5 | [Singleton](#5-singleton) | Khởi tạo | 3 | Chỉ tạo 1 đối tượng, cả app dùng chung |
| 6 | [Facade](#6-facade) | Cấu trúc | 9 | Một hàm gọn che đi các bước rườm rà khi gọi API |
| 7 | [Template Method](#7-template-method) | Hành vi | 4 | Khung xử lý viết một lần, chỗ dùng chỉ điền phần khác nhau |
| 8 | [Observer](#8-observer) | Hành vi | 5 | Có sự kiện thì bên đang theo dõi được báo |
| 9 | [State Machine](#9-state-machine) | Hành vi | 3 | Trạng thái chỉ đổi theo đúng các bước cho phép |

**Cách đếm:** mỗi chỗ dùng mẫu tính 1. Cột "Người viết" ghi người viết đoạn code đó lần đầu theo git. Một người có
thể có nhiều tên git: "Nguyễn Vi Thái Sơn" là Thái Sơn, "DevVoid-echo" là Nguyễn Việt Dũng, "kngoc2012" là
Le Khanh Ngoc, "Binh Ngo" là Bình Ngô.

---

## 1. Layered Architecture

**Là gì:** chia code thành các lớp xếp chồng, mỗi lớp một việc, lớp trên chỉ gọi lớp ngay dưới. Mẫu này thay cho
"MVC" trong file mẫu: backend chỉ trả JSON, không có View, nên nhóm chia theo lớp.

**Trong dự án:** 9 module backend đều chia giống nhau:

```
router.py      Nhận request HTTP, lấy tham số, trả response. Không chứa luật nghiệp vụ.
service.py     Luật nghiệp vụ: kiểm tra quyền, trạng thái, mở transaction, gửi thông báo.
repository.py  Câu SQL đọc/ghi database (mẫu Repository, mục 2).
schemas.py     Khuôn dữ liệu vào/ra (mẫu DTO, mục 3).
```

| # | Module | Chức năng | Người viết |
|---|---|---|---|
| 1 | `auth` | Đăng ký, đăng nhập (không có repository riêng, dùng của `users`) | Thái Sơn |
| 2 | `users` | Hồ sơ, bài đăng của tôi | Thái Sơn |
| 3 | `categories` | Danh mục (chỉ có API đọc nên không cần service) | Thái Sơn |
| 4 | `posts` | Bài đăng, tìm kiếm, lọc | Thái Sơn |
| 5 | `receive_requests` | Gửi, hủy, duyệt yêu cầu nhận | Thái Sơn |
| 6 | `handovers` | Bàn giao, lịch sử trao nhận | Thái Sơn |
| 7 | `notifications` | Thông báo | Bình Ngô |
| 8 | `reviews` | Đánh giá | Le Khanh Ngoc |
| 9 | `admin` | Quản trị | Nguyễn Việt Dũng |

Ví dụ một request đi qua các lớp, xác nhận đã bàn giao `PATCH /api/handovers/{id}/complete`:

1. `handovers/router.py` `complete_handover`: nhận id và người đang đăng nhập, gọi service, không làm gì thêm.
2. `handovers/service.py` `complete_handover`: mở transaction, khóa dòng, kiểm tra người gọi là chủ bài và lượt bàn
   giao còn chờ, đổi trạng thái bàn giao/bài/yêu cầu, gửi thông báo.
3. `handovers/repository.py`, `posts/repository.py`: chạy các câu `UPDATE`.

Frontend chia tương tự: `pages/*.html` (giao diện), `js/pages/*.js` (bắt sự kiện, gọi API, vẽ lại trang),
`js/api/*.js` (gọi backend, mẫu Facade ở mục 6). Phần này không tính vào số đếm.

**Tại sao dùng:**

- Mỗi chỗ sửa nằm gọn trong một lớp. Ví dụ BUG-02 (giờ hẹn lệch 7 tiếng) chỉ sửa trong `handovers/service.py`,
  không đụng tới router hay SQL.
- Luật nghiệp vụ nằm một chỗ nên dễ kiểm: muốn biết "ai được hủy bàn giao" chỉ cần đọc service.
- 6 người cùng làm, mỗi người một module, cùng một khung nên đọc code của nhau dễ.

**Hạn chế:** service của module này có lúc gọi thẳng repository của module khác (vd. `handovers/service.py` gọi
`posts_repo`, `requests_repo`), vì các thao tác đó phải nằm chung một transaction.

---

## 2. Repository

**Là gì:** một lớp chuyên đọc/ghi database. Phần còn lại của code chỉ gọi hàm như `repository.get(conn, id)`, không
tự viết SQL.

**Trong dự án:** 8 file `backend/app/*/repository.py`. Nhóm viết SQL thuần qua thư viện psycopg (không dùng ORM).

| # | File | Ví dụ hàm | Người viết |
|---|---|---|---|
| 1 | `users/repository.py` | `get_by_id`, `get_login_row`, `update` | Thái Sơn |
| 2 | `categories/repository.py` | `list_all` | Thái Sơn |
| 3 | `posts/repository.py` | `list_summaries`, `get_detail`, `lock`, `set_status` | Thái Sơn |
| 4 | `receive_requests/repository.py` | `create`, `set_accepted`, `cancel_if_pending`, `reject_all_pending` | Thái Sơn |
| 5 | `handovers/repository.py` | `get`, `lock`, `update`, `list_history` | Thái Sơn |
| 6 | `notifications/repository.py` | `create`, `list_for_user`, `count_unread` | Bình Ngô |
| 7 | `reviews/repository.py` | `create`, `list_pending`, `rating_summary` | Le Khanh Ngoc |
| 8 | `admin/repository.py` | `set_user_locked`, `hide_post`, `create_category`, `hide_review_if_visible` | Nguyễn Việt Dũng |

**Tại sao dùng:**

- Câu SQL dài (JOIN lấy tên người dùng, tên danh mục) chỉ viết một lần rồi dùng lại, ví dụ `_SELECT` trong
  `handovers/repository.py`.
- Mọi giá trị đều truyền qua tham số `%s` của psycopg, không ghép chuỗi, nên chặn SQL injection ở một chỗ dễ kiểm.
- Khóa dòng (`SELECT ... FOR UPDATE`) gói trong hàm `lock()`, service chỉ cần gọi, không phải nhớ cú pháp.
- Giữ bí mật ngay từ lớp dưới: `users/repository.py` chỉ trả `password_hash` ở đúng một hàm (`get_login_row`) dùng để kiểm tra đăng nhập.

**Hạn chế:** còn một câu `SELECT` viết thẳng trong `handovers/service.py` (`complete_handover`, lấy các yêu cầu đang
chờ để báo bị từ chối), chưa chuyển vào repository.

---

## 3. DTO (Data Transfer Object)

**Là gì:** đối tượng chỉ dùng để chở dữ liệu giữa client và server, có khuôn rõ ràng: trường nào, kiểu gì, giới hạn ra sao.

**Trong dự án:** các model Pydantic trong 10 file `schemas.py`. Model request (vd. `RegisterRequest`,
`HandoverUpdateRequest`) kiểm tra dữ liệu gửi lên. Model response được gắn vào router bằng `response_model=...` để
lọc dữ liệu trả về.

| # | File | Nội dung | Người viết |
|---|---|---|---|
| 1 | `core/schemas.py` | Khuôn dùng chung: `CamelModel`, `ListQuery` (page, limit), `Pagination`, `UserBrief`, hàm `paged()` | Thái Sơn |
| 2–7 | `auth`, `users`, `categories`, `posts`, `receive_requests`, `handovers` | Khuôn của từng nhóm API | Thái Sơn |
| 8 | `notifications/schemas.py` | Khuôn API thông báo | Bình Ngô |
| 9 | `reviews/schemas.py` | Khuôn API đánh giá | Le Khanh Ngoc |
| 10 | `admin/schemas.py` | Khuôn API quản trị | Nguyễn Việt Dũng |

**Tại sao dùng:**

- Dữ liệu sai bị chặn trước khi vào service. Lỗi trả về đúng format của API spec mục 8.3 (`400` kèm lỗi theo từng ô,
  câu tiếng Việt do `core/errors.py` dịch), frontend hiện ngay dưới ô nhập.
- Không lộ dữ liệu: API chỉ trả các trường có trong model response, không trả cả dòng trong database.
- Python đặt tên kiểu `category_id`, JSON theo spec dùng `categoryId`: `CamelModel` tự đổi qua lại.
- Quy ước chung chỉ viết một lần: phân trang mặc định 12, tối đa 50 (`ListQuery`); kết quả danh sách luôn có dạng
  `{ data, pagination }` (`paged()`).

---

## 4. Dependency Injection

**Là gì:** hàm không tự tạo những thứ nó cần mà khai báo ra. Bên ngoài (ở đây là FastAPI, qua `Depends`) tạo sẵn và
đưa vào khi gọi.

**Trong dự án:** 3 dependency, nối thành chuỗi `require_admin` → `get_current_user` → `get_conn`:

| # | Dependency | Làm gì | Người viết |
|---|---|---|---|
| 1 | `get_conn` (`core/db.py`) | Mượn một kết nối database từ pool cho request, xong thì trả lại, kể cả khi có lỗi | Thái Sơn |
| 2 | `get_current_user` (`auth/dependencies.py`) | Đọc token Bearer, giải mã JWT, đọc người dùng từ database, tài khoản bị khóa thì trả 403 | Thái Sơn |
| 3 | `require_admin` (`auth/dependencies.py`) | Dựa trên `get_current_user`, người không phải admin thì trả 403. Gắn một lần cho cả nhóm `/api/admin` | Nguyễn Việt Dũng |

Cả 44 API trong 9 router (và `/api/health`) đều nhận kết nối database qua `get_conn`, trực tiếp hoặc qua
`get_current_user`. API nào cần đăng nhập chỉ khai báo thêm tham số `user: CurrentUser`.

**Tại sao dùng:**

- Kiểm tra đăng nhập viết một lần, không lặp ở từng API. API cần biết ai đang gọi thì bắt buộc phải khai báo
  `CurrentUser`, nên khó quên kiểm tra.
- Kết nối luôn được trả về pool, không bị rò kết nối khi API lỗi giữa chừng.
- Quyền và trạng thái khóa được đọc từ database ở mỗi request chứ không tin nội dung token. Admin khóa tài khoản
  hoặc đổi quyền thì có hiệu lực ngay với token cũ (test hệ thống ADM-17 kiểm việc này).

---

## 5. Singleton

**Là gì:** một đối tượng chỉ được tạo một lần, cả chương trình dùng chung đúng đối tượng đó.

**Trong dự án:**

| # | Ở đâu | Làm gì | Người viết |
|---|---|---|---|
| 1 | `core/config.py` `get_settings()` có `@lru_cache` | Đọc file `.env` đúng một lần; các lần gọi sau trả lại đúng object đó | Thái Sơn |
| 2 | `core/db.py` biến `_pool`, hàm `open_pool()` | Cả backend dùng chung một pool kết nối (tối đa 5 kết nối). Pool có rồi thì `open_pool()` không tạo pool mới | Thái Sơn |
| 3 | `frontend/js/components/header.js` biến `pollTimer` | Luôn chỉ có một bộ hẹn giờ hỏi số thông báo chưa đọc mỗi 30 giây; vẽ lại header thì xóa bộ cũ trước | Bình Ngô |

**Tại sao dùng:**

- Database Supabase gói miễn phí giới hạn số kết nối, và mỗi lần mở kết nối mới phải bắt tay SSL nên chậm. Một pool
  dùng chung giữ sẵn vài kết nối để mượn rồi trả (pool này đồng thời là mẫu Object Pool).
- Cấu hình không đổi khi đang chạy, nên không cần đọc lại file `.env` ở mỗi request.
- Trang chủ vẽ lại header sau khi tải xong dữ liệu. Nếu mỗi lần vẽ lại tạo thêm một bộ hẹn giờ thì số lần gọi API
  thông báo sẽ nhân lên theo số lần vẽ.

**Hạn chế:** `_pool` là biến toàn cục của module, nên phải mở và đóng đúng lúc (lúc app khởi động và tắt, trong
`lifespan` của `main.py`).

---

## 6. Facade

**Là gì:** một giao diện đơn giản đứng trước một phần phức tạp. Bên dùng chỉ gọi giao diện đó, không cần biết bên trong.

**Trong dự án:** `frontend/js/api/client.js` có hàm `request(path, { method, body, auth })`, gộp toàn bộ các bước khi
gọi backend:

1. ghép địa chỉ backend (`API_BASE` trong `config.js`), gắn header JSON;
2. gắn token `Authorization: Bearer …` nếu API cần đăng nhập;
3. gọi `fetch`, mất mạng thì báo "Không kết nối được máy chủ";
4. đọc JSON, đổi lỗi thành `ApiError(status, message, errors)` theo format spec 8.3;
5. gặp 401 thì xóa phiên đăng nhập, tài khoản bị khóa thì đưa về trang đăng nhập.

Các module API bọc tiếp thành hàm mang tên nghiệp vụ. Ví dụ trang bàn giao chỉ cần gọi `await completeHandover(id)`.

| # | File | Người viết |
|---|---|---|
| 1 | `js/api/client.js` (mặt tiền chung) | Nguyễn Việt Dũng |
| 2 | `js/api/auth.api.js` | Nguyễn Việt Dũng |
| 3 | `js/api/admin.api.js` | Nguyễn Việt Dũng |
| 4 | `js/api/me.api.js` | Littlecloud7 |
| 5 | `js/api/requests.api.js` | Littlecloud7 |
| 6 | `js/api/handovers.api.js` | Littlecloud7 |
| 7 | `frontend/posts/posts.api.js` | Littlecloud7 |
| 8 | `js/api/reviews.api.js` | Le Khanh Ngoc |
| 9 | `js/api/notifications.js` | Bình Ngô |

**Tại sao dùng:**

- Trang chỉ lo giao diện. Mọi quy ước của API spec (token, format lỗi, mã 401/403) xử lý ở một chỗ.
- Sửa một lần là mọi trang đều được, ví dụ đổi địa chỉ backend khi deploy chỉ cần sửa `config.js`.
- Lỗi luôn cùng một dạng `ApiError`, nên mọi form đều hiện lỗi theo từng ô giống nhau.

**Hạn chế:** `notifications.js` tự viết một hàm gọi `fetch` riêng, không đi qua `client.js`. Vì vậy nó từng xử lý hết
phiên khác các trang còn lại (BUG-03, đã sửa). Nên chuyển file này sang dùng `client.js`.

---

## 7. Template Method

**Là gì:** khung các bước xử lý được viết một lần ở một chỗ, phần thay đổi để trống cho chỗ dùng điền vào. Ở đây phần
thay đổi được truyền vào dưới dạng hàm (`load`, `render`, `action`), cách truyền này giống mẫu Strategy.

**Trong dự án:**

| # | Khung | Dùng ở | Người viết |
|---|---|---|---|
| 1 | `pagedList` (`js/utils/paged-list.js`): danh sách có tab lọc trạng thái và phân trang, ghi `?status=&page=` lên URL | Yêu cầu đã gửi, yêu cầu của bài, bài đăng của tôi, lịch sử | Littlecloud7 |
| 2 | `localPagedList` (`js/utils/local-paged-list.js`): phân trang không ghi lên URL, để một trang đặt được nhiều danh sách | Chờ đánh giá, đánh giá đã gửi, hồ sơ công khai | Le Khanh Ngoc |
| 3 | `filteredList` (`js/utils/filtered-list.js`): nhiều ô lọc, dùng cho trang quản trị | Quản trị người dùng, bài đăng, đánh giá | Nguyễn Việt Dũng |
| 4 | `moderate` (`js/components/admin-page.js`): khung một thao tác quản trị | Khóa, mở khóa, ẩn, hiện ở 3 trang quản trị | Nguyễn Việt Dũng |

Các bước cố định của 3 khung danh sách: hiện "Đang tải…" → gọi `load` → bỏ qua kết quả cũ nếu người dùng đã bấm sang
trang khác (biến `ticket`) → danh sách rỗng thì hiện thông báo trống → vẽ từng mục bằng `render` → vẽ nút trang
trước/sau → lỗi thì hiện nút "Thử lại". Trang đang xem hết dữ liệu (vd. vừa hủy mục cuối) thì tự lùi về trang trước.

Các bước cố định của `moderate`: hộp xác nhận → (nếu cần) bắt nhập lý do → gọi `action` → báo kết quả → tải lại danh
sách. Gặp 409 (người khác vừa đổi trạng thái) thì báo ở đầu trang rồi tải lại.

**Tại sao dùng:**

- 10 trang và thành phần có danh sách. Viết khung một lần thì mọi danh sách chạy giống nhau, sửa lỗi ở một chỗ là
  mọi trang đều được, ví dụ lỗi hiện nhầm dữ liệu cũ khi bấm chuyển trang liên tục.
- Mỗi trang chỉ còn phần riêng của nó: lấy dữ liệu từ API nào, vẽ một mục ra sao.

---

## 8. Observer

**Là gì:** một bên phát ra sự kiện, những bên đang theo dõi được báo để tự xử lý. Bên phát không cần biết bên nghe làm gì.

**Trong dự án:**

| # | Ở đâu | Sự kiện và bên được báo | Người viết |
|---|---|---|---|
| 1 | `notify()` (`backend/app/notifications/service.py`) và chuông trên header | 10 loại sự kiện: có yêu cầu mới; yêu cầu được chấp nhận, bị từ chối, bị hủy; bàn giao đổi thông tin, hoàn thành, bị hủy; nhận đánh giá; bài bị ẩn, được hiện lại. Mỗi sự kiện gọi `notify()` để báo cho người liên quan (không báo cho chính người làm). Chuông tự hỏi số chưa đọc mỗi 30 giây | Bình Ngô |
| 2 | Trigger `update_updated_at_column` (`database/schema.sql`) | Mỗi lần `UPDATE` bảng `posts`, `receive_requests`, `handovers`, database tự ghi giờ sửa vào `updated_at` | Johnluyf |
| 3 | `onDone` (`js/components/review-dialog.js`) | Hộp thoại đánh giá gửi xong thì báo cho trang đã mở nó để cập nhật danh sách | Le Khanh Ngoc |
| 4 | `onLoaded` (`js/utils/local-paged-list.js`) | Danh sách tải xong thì báo tổng số để trang cập nhật số đếm cạnh tiêu đề | Le Khanh Ngoc |
| 5 | `onSaved` (`js/components/profile-editor.js`) | Form sửa hồ sơ lưu xong thì báo cho trang cá nhân để vẽ lại thông tin | Littlecloud7 |

**Tại sao dùng:**

- Bên phát không phụ thuộc bên nghe. Hộp thoại đánh giá được mở từ trang Lịch sử và trang Bàn giao, mỗi trang tự
  quyết định làm gì sau khi gửi xong.
- Thông báo được ghi trong cùng transaction với thao tác gây ra nó: thao tác lỗi thì thông báo cũng không được ghi,
  không có thông báo "ma".
- Giờ sửa do database tự ghi, code backend không phải nhớ cập nhật `updated_at` ở từng câu `UPDATE`.

**Hạn chế:** đây là cách làm đơn giản. `notify()` được gọi thẳng trong service, chưa qua một hệ thống sự kiện
(event bus) riêng. Frontend biết có thông báo mới bằng cách hỏi lại mỗi 30 giây (polling) chứ chưa dùng WebSocket,
nên thông báo có thể đến chậm tối đa 30 giây.

---

## 9. State Machine

**Là gì:** mỗi đối tượng có một tập trạng thái cố định, và chỉ được chuyển giữa các trạng thái theo những bước cho phép.

**Trong dự án:** 3 máy trạng thái. Chỗ chuyển trạng thái viết trong `receive_requests/service.py` và
`handovers/service.py` (người viết: Thái Sơn).

```
Bài đăng   available ──chấp nhận 1 yêu cầu──▶ reserved ──hoàn thành bàn giao──▶ given
                ▲                                │
                └─────────── hủy bàn giao ───────┘

Yêu cầu    pending ──chủ bài chấp nhận──▶ accepted ──hủy bàn giao──▶ cancelled
              ├── chủ bài từ chối, hoặc món đồ đã trao cho người khác ──▶ rejected
              └── người xin tự hủy ──▶ cancelled

Bàn giao   pending ──chủ bài xác nhận──▶ completed
              └──── một trong hai bên hủy ──▶ cancelled
```

Cách giữ đúng trạng thái, theo ba lớp:

1. **Không cho sửa thẳng:** gửi `status` khi sửa bài thì nhận 409 "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn
   giao". Trạng thái chỉ đổi qua đúng các thao tác nghiệp vụ.
2. **Mỗi bước chuyển là một hàm service:** chạy trong `with conn.transaction():`, khóa dòng (`FOR UPDATE`) rồi mới
   kiểm tra trạng thái hiện tại. Ví dụ `_can_finish` chỉ cho hoàn thành hoặc hủy khi bàn giao `pending`, bài
   `reserved`, yêu cầu `accepted`; sai thì trả 409.
3. **Database chặn lần cuối:** `CHECK` chỉ nhận các giá trị trạng thái hợp lệ; index duy nhất có điều kiện bảo đảm mỗi
   bài chỉ có một yêu cầu `accepted` (`uq_requests_one_accepted_per_post`) và một lượt bàn giao đang chạy hoặc đã xong
   (`uq_handovers_active_per_post`); trigger `trg_reviews_rules` chỉ cho đánh giá khi bàn giao đã `completed` hoặc
   `cancelled`.

**Tại sao dùng:**

- Hai người bấm cùng lúc không làm hỏng dữ liệu. Ví dụ chủ bài mở hai tab và chấp nhận hai yêu cầu cùng lúc: lần thứ
  hai nhận 409, không có chuyện một món đồ được hứa cho hai người.
- Luật nghiệp vụ của API spec (mục 8.14, 8.15) chuyển thẳng thành điều kiện trong code, dễ đối chiếu và dễ viết test
  (các nhóm test hệ thống REQ, APR, HO).
- Frontend chỉ hiện nút hợp lệ với trạng thái hiện tại; backend vẫn kiểm lại, nên gọi API thẳng cũng không vượt được.

---

## Lưu ý

- Năm mẫu trong file checklist mẫu (Singleton, MVC Architecture, Repository, Strategy, Observer) chỉ là ví dụ. Bảng
  trên là các mẫu nhóm thật sự dùng: MVC được thay bằng Layered Architecture (mục 1), Strategy không có chỗ dùng riêng
  (cách truyền hàm `load`, `render` được tính trong Template Method, mục 7).
- Đường dẫn trong tài liệu tính từ thư mục gốc của repo, trừ khi đã ghi rõ `frontend/`.
