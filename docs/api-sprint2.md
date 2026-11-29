# API Sprint 2: danh sách API và mã lỗi

Bảng này mô tả **đúng những gì backend đang trả về**, chi tiết hơn doc mục 8 ở chỗ có câu thông báo cụ thể
cho từng lỗi để frontend xử lý. Mọi câu `message` trong file này được test `backend/tests/test_docs.py`
kiểm tra là có thật trong code, nên nếu sửa câu thông báo trong code thì phải sửa ở đây.

- Base URL: `http://localhost:3000/api`. Thử trực tiếp: http://localhost:3000/docs
- 🔒 = cần header `Authorization: Bearer <token>`.
- Trạng thái: **Mới** (Sprint 2), **Đổi** (có từ Sprint 1 nhưng đổi luật), **Giữ** (như Sprint 1).

## 1. Quy ước lỗi chung

Mọi lỗi có cùng dạng (doc 8.3). `errors` chỉ có ở lỗi 400 do dữ liệu nhập, key là tên trường camelCase:

```json
{ "message": "Dữ liệu không hợp lệ", "errors": { "email": "Email không đúng định dạng" } }
```

**Thứ tự kiểm tra** (gặp lỗi đầu tiên là trả luôn):

1. Body không phải JSON hợp lệ → **400**
2. Thiếu hoặc sai token (API 🔒) → **401**
3. Dữ liệu sai (body, query) → **400** kèm `errors` (báo hết các trường sai cùng lúc)
4. Không tìm thấy → **404** → không có quyền → **403** → trạng thái không cho phép → **409**

| Mã | Khi nào | `message` |
|---|---|---|
| 400 | Body không phải JSON | "Dữ liệu gửi lên không phải JSON hợp lệ" |
| 400 | Dữ liệu sai (có `errors`) | "Dữ liệu không hợp lệ" |
| 401 | Không gửi token | "Bạn cần đăng nhập để tiếp tục" |
| 401 | Token sai hoặc hết hạn (7 ngày) | "Phiên đăng nhập không hợp lệ hoặc đã hết hạn" |
| 401 | Token đúng nhưng tài khoản đã bị xóa | "Tài khoản không tồn tại" |
| 404 | Sai đường dẫn, hoặc id không phải số (`/api/posts/abc`) | "Không tìm thấy dữ liệu" |
| 405 | Sai method (vd. `PUT`) | "Phương thức không được hỗ trợ" |
| 500 | Lỗi server không lường trước | "Máy chủ đang gặp lỗi, vui lòng thử lại sau" |
| 500 | Mất kết nối database | "Không kết nối được cơ sở dữ liệu, vui lòng thử lại sau" |

**Danh sách có phân trang** (`GET /posts`, `/users/me/posts`, `/users/me/requests`, `/posts/:id/requests`,
`/users/me/handovers`): `page` mặc định 1, `limit` mặc định 12, tối đa 50, mới nhất trước.
Không có kết quả thì `data: []`, `total: 0`, `totalPages: 0`. Tham số để trống (`?status=`) coi như không gửi.
Từ Sprint 2, tham số sai trả **400**, không tự điều chỉnh nữa:

| Trường lỗi | `errors[...]` |
|---|---|
| `page` < 1 hoặc không phải số | "Số trang phải là số nguyên từ 1 trở lên" |
| `limit` < 1, > 50 hoặc không phải số | "Số mục mỗi trang phải là số nguyên từ 1 đến 50" |
| `status` / `role` ngoài danh sách | "Trạng thái không hợp lệ (chỉ nhận ...)" / "Vai trò không hợp lệ (chỉ nhận ...)" |

## 2. Bảng tổng hợp

| # | Method | Endpoint | 🔒 | Thành công | Mã lỗi | Trạng thái |
|---|---|---|---|---|---|---|
| 1 | POST | `/auth/register` | | 201 `{ user }` | 400, 409 | Giữ |
| 2 | POST | `/auth/login` | | 200 `{ token, user }` | 400, 401 | Giữ |
| 3 | GET | `/users/me` | 🔒 | 200 `{ user }` | 401 | Giữ |
| 4 | PATCH | `/users/me` | 🔒 | 200 `{ user }` | 400, 401, 409 | **Mới** |
| 5 | GET | `/users/me/posts` | 🔒 | 200 `{ data, pagination }` | 400, 401 | **Mới** |
| 6 | GET | `/categories` | | 200 `{ data }` | | Giữ |
| 7 | GET | `/posts` | | 200 `{ data, pagination }` | 400 | **Đổi** |
| 8 | GET | `/posts/:id` | | 200 `{ post }` | 404 | **Đổi** |
| 9 | POST | `/posts` | 🔒 | 201 `{ post }` | 400, 401 | Giữ |
| 10 | PATCH | `/posts/:id` | 🔒 | 200 `{ post }` | 400, 401, 403, 404, 409 | **Đổi** |
| 11 | DELETE | `/posts/:id` | 🔒 | 204 (không body) | 401, 403, 404, 409 | **Đổi** |
| 12 | POST | `/posts/:id/requests` | 🔒 | 201 `{ request }` | 400, 401, 403, 404, 409 | **Mới** |
| 13 | GET | `/users/me/requests` | 🔒 | 200 `{ data, pagination }` | 400, 401 | **Mới** |
| 14 | PATCH | `/requests/:id/cancel` | 🔒 | 200 `{ request }` | 401, 403, 404, 409 | **Mới** |
| 15 | GET | `/posts/:id/requests` | 🔒 | 200 `{ data, pagination }` | 400, 401, 403, 404 | **Mới** |
| 16 | PATCH | `/requests/:id/accept` | 🔒 | 200 `{ request, post, handover }` | 401, 403, 404, 409 | **Mới** |
| 17 | PATCH | `/requests/:id/reject` | 🔒 | 200 `{ request }` | 400, 401, 403, 404, 409 | **Mới** |
| 18 | GET | `/posts/:id/handover` | 🔒 | 200 `{ handover }` | 401, 403, 404 | **Mới** |
| 19 | GET | `/handovers/:id/contact` | 🔒 | 200 `{ contact }` | 401, 403, 404, 409 | **Mới** |
| 20 | PATCH | `/handovers/:id` | 🔒 | 200 `{ handover }` | 400, 401, 403, 404, 409 | **Mới** |
| 21 | PATCH | `/handovers/:id/complete` | 🔒 | 200 `{ handover, post }` | 401, 403, 404, 409 | **Mới** |
| 22 | PATCH | `/handovers/:id/cancel` | 🔒 | 200 `{ handover, request, post }` | 401, 403, 404, 409 | **Mới** |
| 23 | GET | `/users/me/handovers` | 🔒 | 200 `{ data, pagination }` | 400, 401 | **Mới** |

Ngoài ra `GET /health` (không thuộc spec) trả `{ "status": "ok", "database": "ok" }` để kiểm tra server.

## 3. Chi tiết lỗi theo từng API

Lỗi 401 và lỗi 400 phân trang ở mục 1 áp dụng cho mọi API liên quan, không nhắc lại dưới đây.

### Tài khoản (Feature 6)

**1. `POST /auth/register`**

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | Sai định dạng: `fullName` 2–100 ký tự, `email`, `password` ≥ 8, `phone` 10 số | `errors` theo từng trường |
| 409 | Email đã có người dùng (không phân biệt hoa thường) | "Email đã được sử dụng" |

**2. `POST /auth/login`**

| Mã | Khi nào | `message` |
|---|---|---|
| 400 | Thiếu `email` hoặc `password` | `errors` theo trường |
| 401 | Sai email **hoặc** sai mật khẩu (cùng một câu để không lộ email nào đã đăng ký) | "Email hoặc mật khẩu không đúng" |

**4. `PATCH /users/me`**: chỉ gửi trường muốn đổi. `phone`, `address` gửi `null` hoặc `""` là xóa.
Gửi `id`, `role`, `password` thì bị bỏ qua (không sửa được). Đổi email xong token cũ vẫn dùng được.

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | `fullName` hoặc `email` gửi `null` | `errors.fullName`: "Vui lòng nhập họ và tên", `errors.email`: "Vui lòng nhập email" |
| 400 | Sai định dạng | "Email không đúng định dạng", "Số điện thoại phải gồm đúng 10 chữ số", ... |
| 409 | Email trùng tài khoản khác (email của chính mình thì vẫn được) | "Email đã được sử dụng" |

**5. `GET /users/me/posts`**: query `status`, `page`, `limit`. Không có bài đã ẩn. Chỉ có lỗi 400 phân trang và 401.

### Bài đăng

**7. `GET /posts`** (**Đổi**): query `q`, `categoryId`, `location`, `status`, `page`, `limit`, kết hợp bằng AND.
Khác Sprint 1: `limit` > 50 trả 400 (trước tự hạ về 50); bài đã ẩn không hiện.

**8. `GET /posts/:id`** (**Đổi**): bài đã ẩn trả 404 như bài không tồn tại.

| Mã | Khi nào | `message` |
|---|---|---|
| 404 | Không có bài, hoặc bài đã ẩn | "Không tìm thấy bài đăng" |

**9. `POST /posts`**

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | Sai dữ liệu (`title` 5–150, `description` ≤ 2000, `itemCondition`, `location`, `imageUrl` http/https) | `errors` theo trường |
| 400 | `categoryId` không tồn tại | `errors.categoryId`: "Danh mục không tồn tại" |

**10. `PATCH /posts/:id`** (**Đổi**): không còn sửa `status` được.

| Mã | Khi nào | `message` |
|---|---|---|
| 400 | Sai dữ liệu, hoặc trường bắt buộc gửi `null` | `errors` theo trường |
| 403 | Không phải chủ bài (admin cũng không được) | "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình" |
| 404 | Không có bài / bài đã ẩn | "Không tìm thấy bài đăng" |
| 409 | Body có trường `status` (giá trị gì cũng vậy, kể cả `null`) | "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn giao" |

**11. `DELETE /posts/:id`** (**Đổi**): bài chưa từng có yêu cầu thì xóa hẳn; bài từng có yêu cầu
(đều đã bị từ chối hoặc hủy) thì **ẩn** (ghi `deleted_at`) để giữ lịch sử. Cả hai đều trả 204.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải chủ bài | "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình" |
| 404 | Không có bài / đã xóa | "Không tìm thấy bài đăng" |
| 409 | Bài đã trao (`given`) | "Không thể xóa bài đăng đã trao để giữ lịch sử" |
| 409 | Bài đang giữ (`reserved`) | "Món đồ đang được giữ cho người nhận, hãy hủy bàn giao trước khi xóa" |
| 409 | Bài còn yêu cầu `pending` | "Bài đăng đang có yêu cầu chờ duyệt, hãy xử lý các yêu cầu trước khi xóa" |

### Yêu cầu nhận đồ (Feature 8)

**12. `POST /posts/:id/requests`**: body `{ "receiveMethod": "direct" | "shipping", "message"?: "..." }`.

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | Thiếu hoặc sai `receiveMethod`; `message` > 1000 ký tự | `errors.receiveMethod`, `errors.message` |
| 403 | Xin bài của chính mình | "Bạn không thể xin nhận món đồ của chính mình" |
| 404 | Không có bài / bài đã ẩn | "Không tìm thấy bài đăng" |
| 409 | Đã có yêu cầu đang chờ cho bài này | "Bạn đã gửi yêu cầu nhận món đồ này" |
| 409 | Yêu cầu trước đã được chấp nhận | "Yêu cầu nhận món đồ này của bạn đã được chấp nhận" |
| 409 | Yêu cầu trước đã bị từ chối (không gửi lại được; đã **hủy** thì gửi lại được) | "Yêu cầu nhận món đồ này của bạn đã bị từ chối nên không gửi lại được" |
| 409 | Bài đang `reserved` hoặc `given` | "Món đồ không còn ở trạng thái có thể nhận" |

**13. `GET /users/me/requests`**: query `status` (`pending`, `accepted`, `rejected`, `cancelled`), `page`, `limit`.
Mỗi dòng có `post: { id, title, imageUrl, status }`. Yêu cầu cho bài đã ẩn vẫn hiện (giữ lịch sử).

**14. `PATCH /requests/:id/cancel`**: không cần body.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải người gửi (kể cả chủ bài) | "Bạn chỉ có thể hủy yêu cầu do mình gửi" |
| 404 | Không có yêu cầu | "Không tìm thấy yêu cầu nhận đồ" |
| 409 | Yêu cầu không còn `pending` | "Chỉ hủy được yêu cầu đang chờ duyệt" |

### Xét duyệt (Feature 9)

**15. `GET /posts/:id/requests`**: query `status`, `page`, `limit`.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải chủ bài | "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này" |
| 404 | Không có bài / bài đã ẩn | "Không tìm thấy bài đăng" |

**16. `PATCH /requests/:id/accept`**: không cần body. Yêu cầu → `accepted`, bài → `reserved`,
tạo bàn giao `pending` (sao chép `receiveMethod`). Các yêu cầu khác vẫn `pending`.
Hai lệnh chấp nhận gửi cùng lúc cho cùng một bài: chỉ một lệnh thành công, lệnh kia nhận 409.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải chủ bài | "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này" |
| 404 | Không có yêu cầu | "Không tìm thấy yêu cầu nhận đồ" |
| 409 | Yêu cầu không còn `pending` | "Yêu cầu này không còn ở trạng thái chờ duyệt" |
| 409 | Bài không còn `available` (đã chọn người khác) | "Món đồ không còn ở trạng thái có thể nhận" |

**17. `PATCH /requests/:id/reject`**: body tùy chọn `{ "reason": "..." }` (có thể không gửi body).

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | `reason` > 1000 ký tự | `errors.reason` |
| 403 | Không phải chủ bài | "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này" |
| 404 | Không có yêu cầu | "Không tìm thấy yêu cầu nhận đồ" |
| 409 | Yêu cầu không còn `pending` | "Yêu cầu này không còn ở trạng thái chờ duyệt" |

### Bàn giao (Feature 10)

Hai bên của một lượt bàn giao: **chủ bài** (`giverId`) và **người nhận được chọn** (`receiverId`).

**18. `GET /posts/:id/handover`**: trả lượt `pending` hoặc `completed`; lượt đã hủy không trả về.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải một trong hai bên | "Chỉ chủ bài và người nhận được chọn mới xem được lượt bàn giao này" |
| 404 | Không có bài / bài đã ẩn | "Không tìm thấy bài đăng" |
| 404 | Bài chưa có lượt bàn giao (hoặc lượt cũ đã hủy) | "Bài đăng này chưa có lượt bàn giao" |

**19. `GET /handovers/:id/contact`**: trả `{ id, fullName, email, phone, address }` của **bên kia**.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải một trong hai bên | "Chỉ chủ bài và người nhận được chọn mới xem được lượt bàn giao này" |
| 404 | Không có lượt bàn giao | "Không tìm thấy lượt bàn giao" |
| 409 | Lượt bàn giao không còn `pending` | "Lượt bàn giao không còn ở trạng thái chờ bàn giao" |

**20. `PATCH /handovers/:id`**: chỉ gửi trường muốn đổi: `receiveMethod`, `meetingTime` (ISO 8601 **có múi giờ**,
vd. `"2026-11-25T08:00:00Z"`), `meetingLocation` (≤ 255 ký tự). Đã ghi thì không xóa về `null` được.

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | `meetingTime` thiếu múi giờ hoặc sai dạng | `errors.meetingTime`: "Thời gian phải theo dạng ISO 8601 có múi giờ, ví dụ 2026-11-25T08:00:00Z" |
| 400 | `meetingTime` đổi sang thời điểm trong quá khứ | `errors.meetingTime`: "Thời gian không được ở trong quá khứ" |
| 400 | `meetingLocation` trống hoặc `null` | `errors.meetingLocation`: "Vui lòng nhập địa điểm" |
| 400 | `receiveMethod` sai hoặc `null` | `errors.receiveMethod` |
| 403 | Không phải chủ bài (người nhận chỉ xem) | "Chỉ chủ bài được cập nhật thông tin bàn giao" |
| 404 | Không có lượt bàn giao | "Không tìm thấy lượt bàn giao" |
| 409 | Lượt bàn giao không còn `pending` | "Lượt bàn giao không còn ở trạng thái chờ bàn giao" |

**21. `PATCH /handovers/:id/complete`**: không cần body. Bàn giao → `completed` (ghi `completedAt` theo giờ server),
bài → `given`, các yêu cầu còn `pending` → `rejected` với lý do "Món đồ đã được trao".

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải chủ bài | "Chỉ chủ bài được xác nhận đã bàn giao" |
| 404 | Không có lượt bàn giao | "Không tìm thấy lượt bàn giao" |
| 409 | Lượt không còn `pending` (đã xong hoặc đã hủy) | "Lượt bàn giao không còn ở trạng thái chờ bàn giao" |

**22. `PATCH /handovers/:id/cancel`**: không cần body. Bàn giao → `cancelled`, yêu cầu được chọn → `cancelled`
(`cancelledBy` là `"owner"` hoặc `"requester"` tùy ai hủy), bài → `available`. Các yêu cầu chờ khác giữ nguyên.

| Mã | Khi nào | `message` |
|---|---|---|
| 403 | Không phải một trong hai bên | "Chỉ chủ bài và người nhận được chọn mới hủy được lượt bàn giao này" |
| 404 | Không có lượt bàn giao | "Không tìm thấy lượt bàn giao" |
| 409 | Lượt không còn `pending` | "Lượt bàn giao không còn ở trạng thái chờ bàn giao" |

**23. `GET /users/me/handovers`**: query `role` (`giver` = mình cho, `receiver` = mình nhận, bỏ trống = cả hai),
`page`, `limit`. Chỉ có lượt `completed`, mới hoàn thành xếp trước.

## 4. Trạng thái thay đổi thế nào

| Thao tác | API | Bài | Yêu cầu được xử lý | Yêu cầu chờ khác | Bàn giao |
|---|---|---|---|---|---|
| Gửi yêu cầu | 12 | giữ `available` | `pending` | không đổi | |
| Người gửi hủy | 14 | không đổi | `cancelled` (requester) | không đổi | |
| Từ chối | 17 | không đổi | `rejected` | không đổi | |
| Chấp nhận | 16 | `reserved` | `accepted` | vẫn `pending` | tạo `pending` |
| Đổi lịch | 20 | `reserved` | `accepted` | vẫn `pending` | `pending` |
| Hủy bàn giao | 22 | `available` | `cancelled` (owner/requester) | vẫn `pending` | `cancelled` |
| Hoàn thành | 21 | `given` | `accepted` | → `rejected` | `completed` |
