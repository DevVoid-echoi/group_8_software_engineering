# API Sprint 3: đánh giá người cho, người nhận (Feature 12)

Bảng này mô tả **đúng những gì backend đang trả về** cho Feature 12, chi tiết hơn [apispec.md](../apispec.md) mục 8.22
ở chỗ có câu thông báo cụ thể cho từng lỗi. Mọi câu `message` trong ngoặc kép ở các bảng dưới đây được test
`backend/tests/test_docs.py` kiểm tra là có thật trong code hoặc test, nên nếu sửa câu thông báo trong code thì phải sửa ở đây.

- Base URL: `http://localhost:3000/api`. Thử trực tiếp: http://localhost:3000/docs (nhóm **reviews**).
- 🔒 = cần header `Authorization: Bearer <token>`. Cả 5 API đều cần đăng nhập.
- Quy ước lỗi chung, thứ tự kiểm tra (400 JSON → 401 → 400 dữ liệu → 404 → 403 → 409) và phân trang
  giữ như [api-sprint2.md](api-sprint2.md) mục 1.
- Code: `backend/app/reviews/` (schemas → repository → service → router). Test: `backend/tests/test_reviews.py`.

## 1. Luật đánh giá

- Đơn vị được đánh giá là **một lượt bàn giao**. Chỉ hai người trong lượt đó được đánh giá nhau:
  người nhận đánh giá người cho (US12.1), người cho đánh giá người nhận (US12.2).
  Người được đánh giá do backend tự suy ra, FE không gửi.
- Chỉ đánh giá được khi lượt đã **hoàn thành** (`completed`) hoặc **đã hủy** (`cancelled`).
- Mỗi người **một lần** cho mỗi lượt; không sửa, không xóa. Đánh giá bị admin ẩn cũng tính là đã đánh giá.
- Số sao: số nguyên 1–5, **bắt buộc**. Gửi `"5"` (chuỗi), `4.5` hay `true` đều bị từ chối.
  Nhận xét: tùy chọn, tối đa 1000 ký tự; rỗng hoặc toàn khoảng trắng lưu thành `null`.
- Gửi thành công thì người được đánh giá nhận thông báo `review_received`, dạng `Lê Hoàng C đã đánh giá bạn 4 sao`,
  tạo trong **cùng transaction** với đánh giá.
- Đánh giá bị admin ẩn: không hiện ở hồ sơ công khai, không tính vào điểm; người viết vẫn thấy (`isHidden: true`).

## 2. Bảng tổng hợp

| # | Method | Endpoint | 🔒 | Thành công | Mã lỗi | US |
|---|---|---|---|---|---|---|
| 1 | POST | `/handovers/:id/reviews` | 🔒 | 201 `{ review }` | 400, 401, 403, 404, 409 | 12.1, 12.2 |
| 2 | GET | `/users/me/reviews/pending` | 🔒 | 200 `{ data, pagination }` | 400, 401 | 12.5 |
| 3 | GET | `/users/me/reviews` | 🔒 | 200 `{ data, pagination }` | 400, 401 | 12.4 |
| 4 | GET | `/users/:id` | 🔒 | 200 `{ user }` | 401, 404 | 12.3 |
| 5 | GET | `/users/:id/reviews` | 🔒 | 200 `{ data, pagination }` | 400, 401, 404 | 12.3 |

Object `Review`, `RatingSummary`, `PublicUser` và dòng chờ đánh giá: xem apispec.md mục 8.20 và 8.22.

## 3. Chi tiết lỗi theo từng API

**1. `POST /handovers/:id/reviews`**: body `{ "rating": 1–5, "comment": "..." }`.

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | Thiếu `rating` | `errors.rating`: "Vui lòng chọn số sao" |
| 400 | `rating` ngoài 1–5, là chuỗi, số thập phân, `true` hoặc `null` | `errors.rating`: "Số sao phải là số nguyên từ 1 đến 5" |
| 400 | `comment` dài hơn 1000 ký tự | `errors.comment`: "Nhận xét tối đa 1000 ký tự" |
| 404 | Không có lượt bàn giao đó | "Không tìm thấy lượt bàn giao" |
| 403 | Người gọi không phải người cho hay người nhận của lượt | "Chỉ người cho và người nhận của lượt trao nhận này mới được đánh giá" |
| 409 | Lượt còn đang chờ bàn giao (`pending`) | "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy" |
| 409 | Đã đánh giá lượt này (kể cả bấm gửi hai lần cùng lúc, hoặc đánh giá đã bị admin ẩn) | "Bạn đã đánh giá lượt trao nhận này" |

**2. `GET /users/me/reviews/pending`**: query `page`, `limit`. Lượt `completed` hoặc `cancelled` mình có tham gia
mà chưa đánh giá, lượt kết thúc gần nhất đứng trước (`endedAt` = `completedAt`, hoặc thời điểm hủy).
Chỉ có lỗi 400 phân trang và 401.

**3. `GET /users/me/reviews`**: query `page`, `limit`. Chỉ đánh giá do mình viết, mới nhất trước, gồm cả đánh giá bị ẩn.
Chỉ có lỗi 400 phân trang và 401.

**4. `GET /users/:id`**: hồ sơ công khai, không có email, số điện thoại, địa chỉ. Xem được cả trang của chính mình
và của tài khoản bị khóa. `rating.average` làm tròn 1 chữ số thập phân, `null` khi chưa có đánh giá.

| Mã | Khi nào | `message` |
|---|---|---|
| 404 | Không có người dùng đó | "Không tìm thấy người dùng" |
| 404 | `:id` không phải số (vd. `/users/abc`) | "Không tìm thấy dữ liệu" |

**5. `GET /users/:id/reviews`**: query `role` (`giver` = khi người đó là người cho, `receiver` = khi là người nhận),
`rating` (1–5), `page`, `limit`. Chỉ đánh giá chưa bị ẩn, mới nhất trước.

| Mã | Khi nào | `message` / `errors` |
|---|---|---|
| 400 | `rating` ngoài 1–5 hoặc không phải số | `errors.rating`: "Số sao phải là số nguyên từ 1 đến 5" |
| 400 | `role` ngoài `giver`, `receiver` | `errors.role` |
| 404 | Không có người dùng đó | "Không tìm thấy người dùng" |

## 4. Giao diện dùng các API này

| Màn hình | File | API |
|---|---|---|
| Bàn giao → khung **Đánh giá** hiện ngay khi lượt hoàn thành hoặc bị hủy | `frontend/js/components/handover-review.js` | 1, 2, 3 |
| Lịch sử trao nhận → mục **Chờ đánh giá** + hộp thoại chấm sao | `frontend/js/components/pending-reviews.js`, `review-dialog.js` | 1, 2 |
| Menu → số lượt chờ đánh giá cạnh “Lịch sử trao nhận” | `frontend/js/components/header.js` | 2 |
| Tài khoản → mục **Đánh giá đã gửi** | `frontend/js/components/sent-reviews.js` | 3 |
| Hồ sơ công khai `pages/user.html?id=…` | `frontend/js/pages/user.js` | 4, 5 |

Thông báo `handover_completed`, `handover_cancelled` mở thẳng mục Chờ đánh giá (`history.html#cho-danh-gia`);
thông báo `review_received` mở hồ sơ công khai của chính mình (`user.html?id=<mình>`), nơi đánh giá vừa nhận đứng đầu.
