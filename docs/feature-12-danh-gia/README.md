# Feature 12: Đánh giá người cho, người nhận (phần việc của Hoàng Huy)

Hồ sơ phần **đánh giá người dùng** của Sprint 3: phạm vi, kiểm thử, lỗi đã sửa, bằng chứng và cách chạy lại.

## 1. Phân công

Ngày 08/12/2026, nhóm trưởng phân công trên nhóm Zalo "SE nhóm 8":

> Sprint 3 này mình có 4 feature là Chức năng thông báo, dashboard, đánh giá người dùng và các quyền của admin. [...]
> @Hoàng Huy làm phần đánh giá người dùng nhé

## 2. Ai làm phần nào

| Phần | Người làm | Ở đâu |
|---|---|---|
| Mã chức năng: 5 API đánh giá, luật gửi đánh giá, giao diện chấm sao, hồ sơ công khai | Lê Khánh Ngọc | PR #13 (`feat/reviews`), merge vào `main` ngày 11/12/2026 |
| Test tích hợp cho admin ẩn/hiện đánh giá (US14.7) | Hoàng Huy | `backend/tests/test_reviews.py` |
| Kịch bản kiểm thử giao diện TC-01 → TC-15 và bộ test tự động chạy trên trình duyệt | Hoàng Huy | `frontend/tests/reviews.ui.mjs` |
| Sửa lỗi số lượt chờ đánh giá trên menu không cập nhật (mục 5) | Hoàng Huy | `frontend/js/components/header.js`, `review-dialog.js`, `pages/handover.js` |
| Báo cáo kiểm thử, ảnh bằng chứng | Hoàng Huy | thư mục này |

## 3. Phạm vi

| US | Nội dung | API | Giao diện |
|---|---|---|---|
| US12.1 | Người nhận đánh giá người cho | `POST /handovers/:id/reviews` | `history.html`, `handover.html` |
| US12.2 | Người cho đánh giá người nhận | `POST /handovers/:id/reviews` | `handover.html`, `history.html` |
| US12.3 | Xem hồ sơ công khai và đánh giá nhận được | `GET /users/:id`, `GET /users/:id/reviews` | `user.html?id=` |
| US12.4 | Xem lại đánh giá mình đã gửi | `GET /users/me/reviews` | `profile.html#sent-reviews` |
| US12.5 | Xem lượt đang chờ mình đánh giá | `GET /users/me/reviews/pending` | `history.html#cho-danh-gia`, số trên menu |
| US11.9 | Thông báo khi có đánh giá mới (liên quan) | thông báo `review_received` | chuông thông báo |
| US14.7 | Admin ẩn, hiện lại đánh giá (liên quan) | `PATCH /admin/reviews/:id/hide`, `/unhide` | `admin-reviews.html` |

Luật chính:
- Chỉ hai bên của lượt trao nhận đã kết thúc (hoàn thành hoặc đã hủy) được đánh giá.
- Mỗi người đánh giá một lần cho mỗi lượt, 1 đến 5 sao, nhận xét không bắt buộc.
- Đánh giá đã gửi không sửa được.
- Hồ sơ công khai không lộ email, số điện thoại, địa chỉ.
- Đánh giá bị admin ẩn không tính vào điểm trung bình; người viết vẫn thấy với nhãn "Bị ẩn".

Đặc tả đầy đủ: [`docs/api-sprint3-reviews.md`](../api-sprint3-reviews.md) và mục 8.22 của [`apispec.md`](../../apispec.md).
Mã nguồn chính: [`backend/app/reviews/`](../../backend/app/reviews/), [`frontend/js/components/`](../../frontend/js/components/)
(`review-dialog.js`, `handover-review.js`, `pending-reviews.js`, `sent-reviews.js`, `review-card.js`),
[`frontend/js/pages/user.js`](../../frontend/js/pages/user.js).

## 4. Kết quả kiểm thử (11/12/2026)

### 4.1. Test tự động backend (pytest)

| Bộ test | Số ca | Kết quả |
|---|---|---|
| [`backend/tests/test_reviews.py`](../../backend/tests/test_reviews.py) | 12 | 12/12 đạt |
| Toàn bộ `backend/tests/` | 79 | 79/79 đạt |

Môi trường: Python 3.13, PostgreSQL 16.

Ca mới thêm: `test_admin_hide_and_unhide_recomputes_public_rating`. Hai người nhận đánh giá cùng một người cho, 5 sao và 1 sao.
Sau đó admin ẩn đánh giá 1 sao qua API. Test kiểm tra:
- Hồ sơ công khai đổi từ 3.0 (2 đánh giá) sang 5.0 (1 đánh giá), với cả người xem khác lẫn chính người được đánh giá.
- Người viết vẫn thấy đánh giá của mình với `isHidden = true`.
- Lượt đó không quay lại mục chờ đánh giá.
- Hiện lại thì mọi thứ trở về như cũ.

Để chắc test bắt được lỗi, tôi tạm bỏ điều kiện `hidden_at IS NULL` khi tính điểm (`backend/app/reviews/repository.py`).
Test mới báo lỗi như mong đợi, sau đó tôi đã trả lại mã cũ.

### 4.2. Kiểm thử giao diện (Playwright, Chromium)

Test chạy trên trình duyệt thật, với dữ liệu mẫu của `seed_demo.py`, và tự chụp ảnh từng bước.
Tài khoản dùng trong test, mật khẩu chung `matkhau123`:

| Tài khoản | Người dùng |
|---|---|
| `a@gmail.com` | Nguyễn Văn A |
| `b@gmail.com` | Trần Thị B |
| `c@gmail.com` | Lê Hoàng C |
| `admin@gmail.com` | Admin |

**Kết quả: 15/15 đạt.** Môi trường: Node.js 22, Playwright 1.63.

| Mã | Người dùng | Các bước | Kết quả mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|---|
| TC-01 | C | Đăng nhập, mở Lịch sử trao nhận | Menu "Lịch sử trao nhận" có số 1; mục Chờ đánh giá có "Bàn học gấp gọn gỗ thông" của Trần Thị B | Đạt | [TC-01](evidence/TC-01.jpg) |
| TC-02 | C | Bấm Đánh giá, không chọn sao, bấm Gửi | Hộp thoại vẫn mở và báo "Vui lòng chọn số sao" | Đạt | [TC-02](evidence/TC-02.jpg) |
| TC-03 | C | Chọn 4 sao, viết nhận xét, Gửi | Báo "Đã gửi đánh giá 4 sao cho Trần Thị B."; mục chờ trống; số trên menu mất ngay, không cần tải lại | Đạt | [TC-03](evidence/TC-03.jpg) |
| TC-04 | C | Mở Tài khoản → Đánh giá đã gửi | Có đánh giá 4 sao cho Trần Thị B (người cho) kèm nhận xét | Đạt | [TC-04](evidence/TC-04.jpg) |
| TC-05 | C | Bấm tên "Trần Thị B" | Mở hồ sơ công khai của B | Đạt | [TC-05](evidence/TC-05.jpg) |
| TC-06 | C | Xem hồ sơ công khai của B | Điểm 4.0, 1 đánh giá, phân bố sao đúng; không có email, số điện thoại, địa chỉ của B | Đạt | [TC-06](evidence/TC-06.jpg) |
| TC-07 | C | Lọc theo 5 sao, rồi 4 sao | 5 sao: "Không có đánh giá phù hợp"; 4 sao: 1 đánh giá | Đạt | [TC-07](evidence/TC-07.jpg) |
| TC-08 | B | Bấm chuông thông báo, bấm thông báo đánh giá | Có "Lê Hoàng C đã đánh giá bạn 4 sao"; bấm vào mở hồ sơ công khai của chính B | Đạt | [TC-08a](evidence/TC-08a-thong-bao.jpg), [TC-08](evidence/TC-08.jpg) |
| TC-09 | B | Mở trang Bàn giao của bàn học, đánh giá C 5 sao | Khung đổi thành "Đánh giá của bạn" 5 sao; số trên menu mất ngay | Đạt | [TC-09](evidence/TC-09.jpg) |
| TC-10 | C | Mở lại trang Bàn giao của bàn học | Hiện "Bạn đã đánh giá Trần Thị B", không còn nút đánh giá lại | Đạt | [TC-10](evidence/TC-10.jpg) |
| TC-11 | A | Xác nhận đã bàn giao nồi cơm điện cho B | Khung "Đánh giá người nhận" hiện ngay; menu có số 1 ngay, không cần tải lại | Đạt | [TC-11](evidence/TC-11.jpg) |
| TC-12 | Admin | Ẩn đánh giá của C về B, lý do "Kiểm thử kiểm duyệt đánh giá" | Báo "Đã ẩn đánh giá."; đánh giá có nhãn "Bị ẩn" và lý do | Đạt | [TC-12](evidence/TC-12.jpg) |
| TC-13 | B | Mở hồ sơ công khai của mình | "chưa có đánh giá", 0 đánh giá, danh sách trống | Đạt | [TC-13](evidence/TC-13.jpg) |
| TC-14 | C | Mở Đánh giá đã gửi | Vẫn thấy đánh giá, có nhãn "Bị ẩn" và dòng "Quản trị viên đã ẩn đánh giá này" | Đạt | [TC-14](evidence/TC-14.jpg) |
| TC-15 | Admin, B | Admin hiển thị lại; B tải lại hồ sơ | Điểm của B trở về 4.0, 1 đánh giá | Đạt | [TC-15](evidence/TC-15.jpg) |

Trong ảnh, ô ảnh của bài đăng trống. Nguyên nhân là môi trường chạy test chặn trang ảnh mẫu (images.unsplash.com).
Đây không phải lỗi của trang.

## 5. Lỗi tìm thấy và đã sửa

**Lỗi.** Số lượt chờ đánh giá cạnh menu "Lịch sử trao nhận" (US12.5) chỉ được tính một lần, khi trang vừa mở. Vì vậy số này bị sai trong ba trường hợp:
- Gửi đánh giá xong, danh sách chờ đã trống nhưng menu vẫn hiện số cũ.
- Đánh giá từ trang Bàn giao cũng vậy.
- Người cho xác nhận đã bàn giao xong, có lượt mới cần đánh giá nhưng menu chưa hiện số.

Người dùng phải tải lại trang mới thấy số đúng.

Ảnh trước khi sửa: [loi-truoc-khi-sua-TC-03.jpg](evidence/loi-truoc-khi-sua-TC-03.jpg). Trang báo "Không có lượt nào chờ đánh giá" nhưng menu vẫn hiện 1.

**Sửa.**
- `header.js` có thêm hàm `refreshPendingReviewCount()`. Hàm này tính lại số trên menu.
- Hàm được gọi sau khi gửi đánh giá (`review-dialog.js`) và sau khi hoàn thành hoặc hủy bàn giao (`handover.js`). Lượt đã hủy cũng được đánh giá.
- Không đổi API, không đổi database.

**Kiểm chứng.** Cùng bộ test giao diện đã chạy trên cả hai bản mã:

| Bản mã | Kết quả | Ghi chú |
|---|---|---|
| Trước khi sửa | 12/15 đạt | TC-03, TC-09, TC-11 hỏng đúng ở bước kiểm tra số trên menu |
| Sau khi sửa | 15/15 đạt | |

## 6. Chạy lại kiểm thử

Test backend:

```bash
cd backend
.venv/bin/python -m pytest -q tests/test_reviews.py
```

Test giao diện. Cần Node.js 18 trở lên.

1. Dựng database mới: chạy `database/init.sql`, sau đó `.venv/bin/python -m scripts.seed_demo` trong thư mục `backend`.
   Xem [deployment-guide.md](../increment/deployment-guide.md). Test sửa dữ liệu, nên mỗi lần chạy lại phải dựng lại database.
2. Chạy backend ở cổng 3000, trong thư mục `backend`: `.venv/bin/uvicorn app.main:app --port 3000`.
3. Chạy frontend ở cổng 5500 (cổng mà backend cho phép), trong thư mục `frontend`: `python3 -m http.server 5500 --bind 127.0.0.1`.
4. Cài Playwright một lần, trong thư mục `frontend`. Lệnh này không sửa `package.json`:

   ```bash
   npm install --no-save playwright && npx playwright install chromium
   ```

5. Chạy test, trong thư mục `frontend`. Ảnh mới ghi đè vào `docs/feature-12-danh-gia/evidence/`:

   ```bash
   npm run test:reviews-ui
   ```

   Thêm `HEADED=1` để xem trình duyệt chạy, `FE_URL=...` nếu frontend ở địa chỉ khác.
