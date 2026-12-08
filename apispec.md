# API spec: Hệ thống chia sẻ / trao tặng đồ cũ (Nhóm 8)

* Mỗi mục có nhãn sprint: `[Chung]` áp dụng cho mọi sprint, `[Sprint 1]`, `[Sprint 2]`, `[Sprint 3]`.
* Nội dung Sprint 1 và Sprint 2 giữ nguyên như đã chốt, chỉ đổi cách trình bày (gom ví dụ vào khung code). Khi Sprint sau đổi luật của API cũ thì ghi ở mục riêng của sprint đó: Sprint 2 ở mục 8.17, Sprint 3 ở mục 8.25.
* Bảng tổng hợp API: Sprint 2 ở mục 8.16, Sprint 3 ở mục 8.26.
* Mã lỗi và câu thông báo cụ thể backend đang trả (Sprint 2): docs/api-sprint2.md.

**Mục lục**

| Mục | Nội dung | Sprint |
| :---- | :---- | :---- |
| 8.1–8.4 | Quy ước chung, giá trị cố định, format lỗi, đối tượng User/Post | Chung |
| 8.5–8.7 | Auth, danh mục, bài đăng | Sprint 1 |
| 8.8 | Phần để sprint sau | Sprint 1 |
| 8.9 | Quy ước và trạng thái bổ sung | Sprint 2 |
| 8.10–8.11 | Feature 6 Hồ sơ cá nhân, Feature 7 Tìm kiếm | Sprint 2 |
| 8.12 | Đối tượng ReceiveRequest, Handover | Sprint 2 |
| 8.13–8.15 | Feature 8 Yêu cầu nhận đồ, Feature 9 Xét duyệt, Feature 10 Bàn giao | Sprint 2 |
| 8.16 | Tổng hợp API Sprint 2 | Sprint 2 |
| 8.17 | Luồng nghiệp vụ, chuyển trạng thái, luật mới cho API bài đăng | Sprint 2 |
| 8.18 | Database bổ sung | Sprint 2 |
| 8.19–8.20 | Quy ước và đối tượng mới (Notification, Review, ...) | Sprint 3 |
| 8.21 | Feature 11 Thông báo | Sprint 3 |
| 8.22 | Feature 12 Đánh giá người cho, người nhận | Sprint 3 |
| 8.23 | Feature 13 Dashboard | Sprint 3 |
| 8.24 | Feature 14 Chức năng của admin | Sprint 3 |
| 8.25 | Ảnh hưởng tới API Sprint 1, 2 | Sprint 3 |
| 8.26 | Tổng hợp API Sprint 3 | Sprint 3 |
| 8.27 | Database bổ sung | Sprint 3 |
| 8.28 | Điểm cần nhóm chốt | Sprint 3 |

## **8\. API spec chi tiết**

Mục này cụ thể hóa bảng API ở mục 6 để FE dựng giao diện bằng dữ liệu mock và BE làm song song. Mọi thứ đánh dấu (đề xuất) là phần doc chưa quy định, cần cả nhóm chốt.

---

## PHẦN CHUNG `[Chung]`

### 8.1. Quy ước chung `[Chung]`

* Base URL: /api. Request và response đều là JSON (Content-Type: application/json).  
* Xác thực: sau khi đăng nhập, backend trả về token (JWT). Các API cần đăng nhập gửi header Authorization: Bearer \<token\>. Thời hạn token 7 ngày (đề xuất).  
* Thời gian trả về dạng ISO 8601, ví dụ "2026-11-06T00:10:00Z".  
* Không bao giờ trả password\_hash. Người đăng (owner\_id) do backend lấy từ token, frontend không gửi.  
* Ánh xạ tên: DB snake\_case → JSON camelCase (full\_name → fullName, category\_id → categoryId, item\_condition → itemCondition, image\_url → imageUrl, created\_at → createdAt, updated\_at → updatedAt).

### 8.2. Giá trị cố định (đề xuất) `[Chung]`

* users.role: "user" \| "admin". Đăng ký luôn tạo "user".  
* posts.status: "available" (còn đồ) \| "reserved" (đã có người hẹn nhận) \| "given" (đã trao). Bài mới mặc định "available".  
* posts.itemCondition: "new" (mới) \| "like\_new" (như mới) \| "used" (đã qua sử dụng).

### 8.3. Format lỗi và mã trạng thái `[Chung]`

Mọi lỗi trả về cùng một dạng. Trường errors chỉ có khi lỗi dữ liệu nhập (400), để FE hiện lỗi cạnh từng ô của form:

```jsonc
{
  "message": "Dữ liệu không hợp lệ",
  "errors": { "email": "Email không đúng định dạng" }
}
```

* 200 OK, 201 Created (tạo mới), 204 No Content (xóa thành công, không có body).  
* 400 dữ liệu sai; 401 chưa đăng nhập hoặc token hết hạn; 403 không có quyền; 404 không tìm thấy; 409 trùng dữ liệu (email đã tồn tại); 500 lỗi server.

### 8.4. Đối tượng dùng chung `[Chung]`

User (trả về ở mọi API có thông tin tài khoản):

```jsonc
{
  "id": 3,
  "fullName": "Nguyễn Văn A",
  "email": "a@gmail.com",
  "phone": "0912345678",
  "address": "Hai Bà Trưng, Hà Nội",
  "role": "user",
  "createdAt": "2026-11-01T08:00:00Z"
}
```

Post (đầy đủ, dùng cho chi tiết, tạo và sửa bài):

```jsonc
{
  "id": 15,
  "title": "Áo khoác mùa đông",
  "description": "Size M, còn mới 80%",
  "itemCondition": "used",
  "location": "Cầu Giấy, Hà Nội",
  "imageUrl": "https://...",
  "status": "available",
  "category": { "id": 2, "name": "Quần áo" },
  "owner": { "id": 3, "fullName": "Nguyễn Văn A" },
  "createdAt": "2026-11-06T00:10:00Z",
  "updatedAt": "2026-11-06T00:10:00Z"
}
```

---

## SPRINT 1: Tài khoản, danh mục, bài đăng `[Sprint 1]`

### 8.5. Auth `[Sprint 1]`

**POST /api/auth/register**: Đăng ký (không cần đăng nhập)

```
Request:
{
  "fullName": "Nguyễn Văn A",     // bắt buộc, 2–100 ký tự
  "email": "a@gmail.com",         // bắt buộc, đúng định dạng, chưa tồn tại
  "password": "matkhau123",       // bắt buộc, tối thiểu 8 ký tự
  "phone": "0912345678",          // tùy chọn, 10 chữ số
  "address": "Hai Bà Trưng, Hà Nội" // tùy chọn
}
Response 201: { "user": User }
Lỗi: 400 (sai định dạng), 409 (email đã được dùng)
```

**POST /api/auth/login**: Đăng nhập

```
Request:  { "email": "a@gmail.com", "password": "matkhau123" }
Response 200: { "token": "eyJhbGciOi...", "user": User }
Lỗi: 400 (thiếu trường), 401 "Email hoặc mật khẩu không đúng"
```

Ghi chú: sai email hay sai mật khẩu đều trả cùng một thông báo, để không lộ email nào đã đăng ký.

> Sprint 3: tài khoản bị khóa thì đăng nhập trả 403, xem mục 8.25.

**GET /api/users/me**: Lấy tài khoản hiện tại (cần đăng nhập)

```
Response 200: { "user": User }
Lỗi: 401
```

### 8.6. Danh mục `[Sprint 1]`

**GET /api/categories**: Lấy danh mục đồ (không cần đăng nhập)

```
Response 200:
{
  "data": [
    { "id": 1, "name": "Sách vở" },
    { "id": 2, "name": "Quần áo" },
    { "id": 3, "name": "Đồ gia dụng" }
  ]
}
```

### 8.7. Bài đăng `[Sprint 1]`

**GET /api/posts**: Danh sách bài (không cần đăng nhập). Mới nhất xếp trước.

```
Query (đều tùy chọn):
  categoryId=2      lọc theo danh mục
  location=Cầu Giấy  lọc theo khu vực (chứa chuỗi)
  status=available  lọc theo trạng thái
  q=áo              tìm theo tiêu đề
  page=1&limit=12   phân trang (mặc định 1 và 12, limit tối đa 50)
Response 200:
{
  "data": [
    {
      "id": 15,
      "title": "Áo khoác mùa đông",
      "imageUrl": "https://...",
      "location": "Cầu Giấy, Hà Nội",
      "status": "available",
      "category": { "id": 2, "name": "Quần áo" },
      "createdAt": "2026-11-06T00:10:00Z"
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 37, "totalPages": 4 }
}
```

**GET /api/posts/:id**: Chi tiết bài (không cần đăng nhập)

```
Response 200: { "post": Post }
Lỗi: 404
```

FE tự so post.owner.id với user.id (từ /api/users/me) để hiện nút sửa/xóa. Backend vẫn kiểm tra quyền khi sửa/xóa.

**POST /api/posts**: Tạo bài (cần đăng nhập)

```
Request:
{
  "title": "Áo khoác mùa đông",   // bắt buộc, 5–150 ký tự
  "categoryId": 2,               // bắt buộc, phải tồn tại
  "description": "Size M...",    // bắt buộc, tối đa 2000 ký tự
  "itemCondition": "used",       // bắt buộc, theo 8.2
  "location": "Cầu Giấy, Hà Nội", // bắt buộc
  "imageUrl": "https://..."      // tùy chọn (Sprint 1 dùng link ảnh, upload file để sprint sau)
}
Response 201: { "post": Post }   // status mặc định "available"
Lỗi: 400, 401
```

**PATCH /api/posts/:id**: Sửa bài của mình (cần đăng nhập)

```
Request: chỉ gửi các trường muốn đổi, cùng quy tắc như tạo bài, thêm được "status".
{ "description": "Đã giặt sạch", "status": "reserved" }
Response 200: { "post": Post }
Lỗi: 400, 401, 403 (không phải chủ bài), 404
```

**DELETE /api/posts/:id**: Xóa bài của mình (cần đăng nhập)

```
Response 204 (không có body)
Lỗi: 401, 403 (không phải chủ bài), 404
```

Cần chốt: mục 6 ghi "xóa theo điều kiện đã thống nhất" nhưng chưa nêu điều kiện. Đề xuất: chủ bài hoặc admin được xóa; không cho xóa bài đã "given" để giữ lịch sử.

### 8.8. Chưa có trong Sprint 1 (để sprint sau) `[Sprint 1]`

* Luồng nhận đồ: gửi yêu cầu nhận, chủ bài duyệt/từ chối, đánh dấu đã trao. Đây là nghiệp vụ chính của web nên cần thiết kế bảng và API sớm.  
* Upload ảnh từ máy, cập nhật thông tin tài khoản, các chức năng của admin.

> Luồng nhận đồ và cập nhật tài khoản: Sprint 2 (8.9–8.18). Chức năng admin: Sprint 3 (8.24).

---

## SPRINT 2: Hồ sơ, tìm kiếm, yêu cầu nhận đồ, xét duyệt, bàn giao `[Sprint 2]`

### 8.9. Sprint 2 – Quy ước chung và trạng thái bổ sung `[Sprint 2]`

Phạm vi: Feature 6–10 (22 User Story). Tiếp tục sử dụng Base URL /api, JSON camelCase, JWT Bearer, thời gian ISO 8601, cấu trúc lỗi tại mục 8.1–8.4 và cấu trúc phân trang tại mục 8.7. Các API cần đăng nhập lấy danh tính từ token; mọi kiểm tra quyền và trạng thái đều do backend thực hiện.

Danh sách phân trang: page mặc định 1, limit mặc định 12 và tối đa 50; sắp xếp mới nhất trước. Nếu không có kết quả, data \= \[\], total \= 0, totalPages \= 0\. Query không hợp lệ (page hoặc limit nhỏ hơn 1, limit lớn hơn 50, giá trị status ngoài danh sách cho phép): 400, không tự điều chỉnh; áp dụng cả cho GET /api/posts. Mọi lỗi dùng cấu trúc { "message": ... } và errors khi lỗi dữ liệu (400). 409 dùng khi trạng thái hiện tại không cho phép thao tác hoặc dữ liệu trùng (mở rộng nghĩa 409 ở mục 8.3, vốn chỉ nêu trường hợp email đã tồn tại).

posts.status giữ nguyên: available (còn đồ), reserved (đã giữ), given (đã trao).

receive\_requests.status: pending (chờ duyệt), accepted (được chấp nhận), rejected (bị từ chối), cancelled (đã hủy; trường cancelledBy cho biết bên hủy, xem mục 8.12).

handovers.status: pending (chờ bàn giao), completed (đã bàn giao), cancelled (đã hủy).

receiveMethod (đề xuất): direct (nhận trực tiếp) hoặc shipping (nhận qua vận chuyển).

### 8.10. Feature 6 – Tạo hồ sơ cá nhân cho user `[Sprint 2]`

**GET /api/users/me**: Xem hồ sơ cá nhân (cần đăng nhập; US6.1)

Tái sử dụng API mục 8.5. Response 200: { "user": User }. Lỗi: 401\.

**PATCH /api/users/me**: Cập nhật hồ sơ cá nhân (cần đăng nhập; US6.2)

```
Request (chỉ gửi trường muốn đổi):
{
  "fullName": "Nguyễn Văn A",
  "email": "newemail@gmail.com",
  "phone": "0987654321",
  "address": "Cầu Giấy, Hà Nội"
}
Response 200: { "user": User }
```

fullName: 2–100 ký tự; email đúng định dạng và không trùng tài khoản khác; phone 10 chữ số hoặc null; address là chuỗi hoặc null. Không được sửa id, role, passwordHash. Lỗi: 400, 401, 409\.

**GET /api/users/me/posts**: Xem bài đăng của mình (cần đăng nhập; US6.3)

Query tùy chọn: status, page, limit. Backend chỉ lấy bài thuộc người dùng hiện tại, sắp xếp mới nhất trước.

```
Response 200:
{
  "data": [
    {
      "id": 15,
      "title": "Áo khoác mùa đông",
      "imageUrl": "https://...",
      "location": "Cầu Giấy, Hà Nội",
      "status": "available",
      "category": { "id": 2, "name": "Quần áo" },
      "createdAt": "2026-11-06T00:10:00Z"
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }
}
```

Lỗi: 400, 401\. FE hiển thị trạng thái từng bài và thông báo nếu chưa có bài.

### 8.11. Feature 7 – Tìm kiếm, tra cứu `[Sprint 2]`

**GET /api/posts**: Tìm kiếm và lọc bài (không cần đăng nhập; US7.1–7.4)

Giữ nguyên API mục 8.7. Query tùy chọn: q (tìm theo tiêu đề), categoryId (danh mục), location (chuỗi khu vực), status (available/reserved/given), page, limit. Kết hợp mọi điều kiện đã chọn bằng AND; khi bỏ bộ lọc, FE không gửi tham số đó và khi thay đổi bộ lọc đưa page về 1\.

```
Ví dụ: GET /api/posts?q=áo&categoryId=2&location=Cầu Giấy&status=available
Response 200: cấu trúc data và pagination tại mục 8.7.
```

Không có kết quả: trả data rỗng và FE thông báo không tìm thấy bài phù hợp. Lỗi: 400 nếu tham số không hợp lệ.

**GET /api/categories**: Lấy danh mục (không cần đăng nhập; US7.2)

Giữ nguyên API mục 8.6.

**GET /api/posts/:id**: Xem chi tiết bài (không cần đăng nhập; US7.5)

Giữ nguyên API mục 8.7. Khách chỉ xem bài; nếu muốn xin nhận thì đăng nhập rồi quay lại bài. Người đã đăng nhập chỉ có thể xin nhận bài available thuộc người khác và chưa có yêu cầu pending, accepted hoặc rejected tương ứng. FE ẩn nút xin nhận nếu bài reserved/given hoặc là bài của mình; backend vẫn kiểm tra khi gửi.

### 8.12. Đối tượng dùng chung trong Sprint 2 `[Sprint 2]`

Thông tin người dùng lồng trong đối tượng (owner, requester, partner) luôn ở dạng rút gọn { id, fullName }. Đối tượng User đầy đủ ở mục 8.4 chỉ trả ở /api/auth/\* và /api/users/me; thông tin liên hệ chỉ trả qua GET /api/handovers/:id/contact.

ReceiveRequest – yêu cầu nhận đồ:

```jsonc
{
  "id": 101,
  "postId": 15,
  "requester": { "id": 8, "fullName": "Nguyễn Văn B" },
  "message": "Em đang cần áo khoác mùa đông.",
  "receiveMethod": "direct",
  "status": "pending",
  "rejectionReason": null,
  "cancelledBy": null,
  "createdAt": "2026-11-20T08:00:00Z",
  "updatedAt": "2026-11-20T08:00:00Z"
}
```

rejectionReason là null nếu chưa từ chối hoặc không có lý do; cancelledBy chỉ có giá trị khi status \= cancelled: "requester" (người gửi hủy yêu cầu hoặc người nhận hủy bàn giao) hoặc "owner" (chủ bài hủy bàn giao), các trường hợp khác là null; không trả thông tin liên hệ của người gửi trong danh sách xét duyệt.

Handover – lượt bàn giao:

```jsonc
{
  "id": 201,
  "postId": 15,
  "requestId": 101,
  "giverId": 3,
  "receiverId": 8,
  "receiveMethod": "direct",
  "meetingTime": null,
  "meetingLocation": null,
  "status": "pending",
  "createdAt": "2026-11-20T09:00:00Z",
  "updatedAt": "2026-11-20T09:00:00Z",
  "completedAt": null
}
```

meetingTime và meetingLocation có thể null khi chưa thống nhất. receiveMethod ban đầu sao chép từ yêu cầu được chọn; có thể cập nhật trên bàn giao nếu hai bên thống nhất thay đổi.

### 8.13. Feature 8 – Quản lý yêu cầu nhận đồ `[Sprint 2]`

**POST /api/posts/:id/requests**: Gửi yêu cầu nhận đồ (cần đăng nhập; US8.1–8.2)

```
Request:
{
  "message": "Em đang cần áo khoác để sử dụng trong mùa đông.",
  "receiveMethod": "direct"
}
Response 201: { "request": ReceiveRequest }
```

message tùy chọn, tối đa 1000 ký tự; receiveMethod bắt buộc, direct hoặc shipping. Backend kiểm tra bài tồn tại, vẫn available, không thuộc người gửi và người gửi chưa có yêu cầu pending, accepted hoặc rejected đối với bài này (đã bị từ chối thì không gửi lại cho bài đó; yêu cầu cancelled thì được gửi lại). Tạo yêu cầu pending, không đổi trạng thái bài. FE báo gửi thành công và cho theo dõi tại Yêu cầu đã gửi.

Lỗi: 400 (form sai, cho sửa lại), 401, 403 (bài của mình), 404, 409 (đã gửi, đã bị từ chối với bài này hoặc món đồ không còn available). Với 409 do đổi trạng thái, FE tải lại bài và ẩn nút xin nhận nếu không còn phù hợp.

```
Ví dụ lỗi 409:
{ "message": "Món đồ không còn ở trạng thái có thể nhận" }
```

**GET /api/users/me/requests**: Xem yêu cầu đã gửi và kết quả xét duyệt (cần đăng nhập; US8.3, US8.5)

Query tùy chọn: status, page, limit. Chỉ lấy yêu cầu của người dùng hiện tại.

```
Response 200:
{
  "data": [
    {
      "id": 101,
      "post": {
        "id": 15,
        "title": "Áo khoác mùa đông",
        "imageUrl": "https://...",
        "status": "available"
      },
      "message": "Em đang cần áo khoác.",
      "receiveMethod": "direct",
      "status": "pending",
      "rejectionReason": null,
      "cancelledBy": null,
      "createdAt": "2026-11-20T08:00:00Z",
      "updatedAt": "2026-11-20T08:00:00Z"
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }
}
```

Lỗi: 400, 401\. FE cập nhật kết quả khi tải lại danh sách, không cần thông báo tự động ở Sprint 2\.

**PATCH /api/requests/:id/cancel**: Hủy yêu cầu đang chờ (cần đăng nhập; US8.4)

```
Request: không cần body.
Response 200: { "request": ReceiveRequest }
```

Chỉ người gửi được hủy yêu cầu pending. Chuyển yêu cầu thành cancelled, cancelledBy \= "requester"; không xóa bản ghi và không đổi trạng thái bài. Lỗi: 401, 403, 404, 409\.

### 8.14. Feature 9 – Quản lý xét duyệt nhận đồ `[Sprint 2]`

**GET /api/posts/:id/requests**: Xem danh sách yêu cầu của bài mình (cần đăng nhập; US9.1)

Luồng FE: Hồ sơ → Bài đăng của tôi → Chọn bài → Yêu cầu nhận đồ. Chỉ chủ bài được xem. Query tùy chọn: status, page, limit. Hiện người gửi, lời nhắn, hình thức nhận, trạng thái và lý do từ chối (nếu có).

```
Response 200:
{
  "data": [
    {
      "id": 101,
      "postId": 15,
      "requester": { "id": 8, "fullName": "Nguyễn Văn B" },
      "message": "Em đang cần áo khoác.",
      "receiveMethod": "direct",
      "status": "pending",
      "rejectionReason": null,
      "cancelledBy": null,
      "createdAt": "2026-11-20T08:00:00Z",
      "updatedAt": "2026-11-20T08:00:00Z"
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }
}
```

Lỗi: 400, 401, 403, 404\. Quyết định Để sau không cần API cập nhật: giữ pending.

**PATCH /api/requests/:id/accept**: Chấp nhận yêu cầu (cần đăng nhập; US9.2)

```
Request: không cần body.
Response 200: { "request": ReceiveRequest, "post": Post, "handover": Handover }
```

Chỉ chủ bài được chấp nhận yêu cầu pending khi bài vẫn available và chưa có người được chọn. Trong cùng transaction: yêu cầu → accepted; bài → reserved; tạo handover pending với người nhận được chọn, sao chép receiveMethod; các yêu cầu khác tiếp tục pending. Nếu bài đã đổi trạng thái, trả 409 để FE báo trạng thái mới và tải lại danh sách.

Lỗi: 401, 403, 404, 409\.

**PATCH /api/requests/:id/reject**: Từ chối yêu cầu (cần đăng nhập; US9.3)

```
Request (tùy chọn):
{ "reason": "Không phù hợp với điều kiện trao nhận" }
Response 200: { "request": ReceiveRequest }
```

Chỉ chủ bài được từ chối yêu cầu pending; reason tối đa 1000 ký tự nếu gửi. Đổi status thành rejected, lưu rejectionReason; không thay đổi bài đăng. Người gửi thấy kết quả trong Yêu cầu đã gửi. Lỗi: 400, 401, 403, 404, 409\.

US9.4 – Hủy giữ đồ: dùng PATCH /api/handovers/:id/cancel tại mục 8.15; không tạo API unreserve riêng.

### 8.15. Feature 10 – Quản lý bàn giao nhận đồ `[Sprint 2]`

**GET /api/posts/:id/handover**: Xem thông tin bàn giao (cần đăng nhập; US10.1–10.3)

```
Response 200: { "handover": Handover }
```

Trả lượt bàn giao đang pending hoặc completed của bài; không trả lượt đã cancelled thay cho lượt đang thực hiện. Chỉ chủ bài và người nhận được chọn trong lượt đó được xem. Nếu chưa có lượt phù hợp trả 404\. Lỗi: 401, 403, 404\.

**GET /api/handovers/:id/contact**: Xem thông tin liên hệ của đối phương (cần đăng nhập; US10.1–10.2)

```
Response 200:
{
  "contact": {
    "id": 8,
    "fullName": "Nguyễn Văn B",
    "email": "b@gmail.com",
    "phone": "0987654321",
    "address": "Cầu Giấy, Hà Nội"
  }
}
```

Chỉ chủ bài và người nhận được chọn xem liên hệ của nhau khi handover pending; address là địa chỉ trong hồ sơ (null nếu chưa cập nhật), chủ bài dùng làm địa chỉ giao hàng khi receiveMethod \= shipping; không cung cấp cho người khác. Lỗi: 401, 403, 404; 409 nếu bàn giao không còn pending.

**PATCH /api/handovers/:id**: Ghi/cập nhật thông tin bàn giao (cần đăng nhập; US10.3)

```
Request (chỉ gửi trường muốn đổi):
{
  "receiveMethod": "direct",
  "meetingTime": "2026-11-25T08:00:00Z",
  "meetingLocation": "Cổng trường Đại học Bách khoa Hà Nội"
}
Response 200: { "handover": Handover }
```

Chỉ chủ bài được cập nhật khi handover pending. receiveMethod thuộc direct/shipping; meetingTime ISO 8601, nếu thay đổi thì không nằm trong quá khứ; meetingLocation nếu gửi thì không trống, tối đa 255 ký tự (đã ghi thì không đặt lại về null). Với direct là thời gian/địa điểm gặp; với shipping là thời gian dự kiến và địa chỉ giao hàng. Hai bên xem được thông tin; còn chờ hoặc đổi lịch thì cập nhật lại mà không đổi trạng thái. Lỗi: 400, 401, 403, 404, 409\.

**PATCH /api/handovers/:id/complete**: Xác nhận bàn giao thành công (cần đăng nhập; US10.4)

```
Request: không cần body.
Response 200: { "handover": Handover, "post": Post }
```

Chỉ chủ bài xác nhận sau khi trao trực tiếp hoặc người nhận đã nhận hàng. Điều kiện: handover pending, bài reserved, yêu cầu tương ứng accepted. Trong cùng transaction: bàn giao → completed, ghi completedAt từ server; bài → given; yêu cầu được chọn giữ accepted; tất cả yêu cầu còn pending → rejected, rejectionReason \= "Món đồ đã được trao". Lỗi: 401, 403, 404, 409\.

**PATCH /api/handovers/:id/cancel**: Hủy bàn giao / hủy giữ đồ (cần đăng nhập; US9.4)

```
Request: không cần body.
Response 200: { "handover": Handover, "request": ReceiveRequest, "post": Post }
```

Chủ bài hoặc người nhận được chọn được hủy khi handover pending, bài reserved và yêu cầu được chọn accepted. Trong cùng transaction: bàn giao → cancelled; yêu cầu được chọn → cancelled, cancelledBy là bên thực hiện hủy ("owner" hoặc "requester"); bài → available; các yêu cầu đang chờ khác giữ pending. Chủ bài có thể xét các yêu cầu đó và bài mở lại nhận yêu cầu mới. Lỗi: 401, 403, 404, 409\.

**GET /api/users/me/handovers**: Xem lịch sử trao nhận (cần đăng nhập; US10.5)

Query tùy chọn: role \= giver/receiver (không truyền thì cả hai), page, limit. Chỉ trả lượt completed liên quan người dùng hiện tại.

```
Response 200:
{
  "data": [
    {
      "id": 201,
      "post": {
        "id": 15,
        "title": "Áo khoác mùa đông",
        "imageUrl": "https://..."
      },
      "role": "giver",
      "partner": { "id": 8, "fullName": "Nguyễn Văn B" },
      "completedAt": "2026-11-25T08:30:00Z"
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }
}
```

Lỗi: 400, 401\.

### 8.16. Tổng hợp API Sprint 2 `[Sprint 2]`

18 API gồm 14 API mới và 4 API tái sử dụng từ Sprint 1\. Chi tiết theo bảng dưới đây.

| Feature | Method | Endpoint | Chức năng |
| :---- | :---- | :---- | :---- |
| 6 | GET | /api/users/me | Xem hồ sơ (cũ) |
| 6 | PATCH | /api/users/me | Sửa hồ sơ |
| 6 | GET | /api/users/me/posts | Xem bài của mình |
| 7 | GET | /api/posts | Tìm kiếm, lọc (cũ) |
| 7 | GET | /api/categories | Danh mục (cũ) |
| 7 | GET | /api/posts/:id | Chi tiết (cũ) |
| 8 | POST | /api/posts/:id/requests | Gửi yêu cầu |
| 8 | GET | /api/users/me/requests | Yêu cầu đã gửi |
| 8 | PATCH | /api/requests/:id/cancel | Hủy yêu cầu |
| 9 | GET | /api/posts/:id/requests | Yêu cầu đến |
| 9 | PATCH | /api/requests/:id/accept | Chấp nhận |
| 9 | PATCH | /api/requests/:id/reject | Từ chối |
| 10 | GET | /api/posts/:id/handover | Xem bàn giao |
| 10 | GET | /api/handovers/:id/contact | Xem liên hệ |
| 10 | PATCH | /api/handovers/:id | Cập nhật bàn giao |
| 10 | PATCH | /api/handovers/:id/complete | Hoàn thành |
| 9, 10 | PATCH | /api/handovers/:id/cancel | Hủy bàn giao |
| 10 | GET | /api/users/me/handovers | Lịch sử |

### 8.17. Luồng nghiệp vụ và chuyển đổi trạng thái `[Sprint 2]`

Tìm kiếm: mở danh sách → chọn loại đồ, khu vực, trạng thái → lọc đồng thời → hiển thị bài phù hợp. Xin nhận: mở chi tiết → đăng nhập nếu cần → kiểm tra còn đồ và thuộc người khác → điền form, chọn hình thức nhận → kiểm tra khi gửi → theo dõi yêu cầu đã gửi; người gửi có thể hủy khi còn chờ.

Xét duyệt: chủ bài xem yêu cầu từ Bài đăng của tôi → chọn yêu cầu pending → để sau, từ chối hoặc chấp nhận. Khi chấp nhận phải kiểm tra bài còn đồ; nếu không, tải lại danh sách. Khi chấp nhận thành công, mở bàn giao với người được chọn, các yêu cầu khác vẫn chờ.

Bàn giao: hai bên xem liên hệ, thống nhất cách trao nhận; chủ bài cập nhật thời gian và địa điểm, có thể đổi lịch. Sau khi trao thành công, chủ bài xác nhận; nếu không thể tiếp tục, chủ bài hoặc người nhận hủy bàn giao để mở lại bài.

| Thao tác | Bài | Yêu cầu xử lý | Yêu cầu chờ khác | Bàn giao |
| :---- | :---- | :---- | :---- | :---- |
| Gửi | available | pending | Không đổi | — |
| Để sau | Không đổi | pending | Không đổi | — |
| Người gửi hủy | Không đổi | cancelled | Không đổi | — |
| Từ chối | Không đổi | rejected | Không đổi | — |
| Chấp nhận | reserved | accepted | pending | pending |
| Đổi lịch | reserved | accepted | pending | pending |
| Hủy bàn giao | available | cancelled | pending | cancelled |
| Hoàn thành | given | accepted | rejected | completed |

Backend sử dụng transaction và khóa/điều kiện cập nhật nguyên tử trên bài đăng, bảo đảm tối đa một yêu cầu accepted và một bàn giao pending cho mỗi bài. Không chấp nhận yêu cầu mới khi bài reserved/given. Các thao tác accept, complete, cancel phải kiểm tra trạng thái ngay trong transaction.

Quy tắc áp dụng cho API bài đăng từ Sprint 2: nội dung 8.1–8.8 giữ nguyên làm mốc Sprint 1; khi khác với mục 8.7, các quy tắc dưới đây được ưu tiên.

PATCH /api/posts/:id: không còn nhận trường status. Request có status trả 409 với message "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn giao". Trạng thái bài chỉ đổi qua 3 API: chấp nhận yêu cầu (available → reserved), xác nhận bàn giao (reserved → given) và hủy bàn giao (reserved → available). Các trường khác vẫn sửa theo quy tắc ở mục 8.7. Lỗi: 400, 401, 403, 404, 409\.

DELETE /api/posts/:id: chỉ chủ bài được xóa (chức năng admin để Sprint 3). Bài có yêu cầu pending, đang reserved hoặc đã given trả 409\. Bài chưa từng có yêu cầu nào thì xóa cứng. Bài từng có yêu cầu (đều đã rejected/cancelled) thì ẩn bằng cách ghi posts.deleted\_at, không xóa bản ghi, để bảo toàn lịch sử yêu cầu và bàn giao. Cả hai trường hợp đều trả 204\. Bài đã ẩn không xuất hiện ở GET /api/posts và GET /api/users/me/posts; GET /api/posts/:id trả 404\. Lỗi: 401, 403, 404, 409\.

### 8.18. Database cần bổ sung `[Sprint 2]`

Giữ nguyên users, categories của Sprint 1\. Bảng posts thêm cột deleted\_at (timestamp, null \= đang hiển thị) để ẩn bài theo mục 8.17. Bổ sung hai bảng:

receive\_requests: id (PK), post\_id (FK posts.id), requester\_id (FK users.id), message, receive\_method, status, rejection\_reason, cancelled\_by, created\_at, updated\_at.

handovers: id (PK), request\_id (FK receive\_requests.id, UNIQUE), post\_id (FK posts.id), receive\_method, meeting\_time, meeting\_location, status, created\_at, updated\_at, completed\_at.

Một user gửi nhiều yêu cầu; một bài có nhiều yêu cầu và có thể có nhiều lượt bàn giao qua các lần hủy, nhưng chỉ tối đa một lượt đang thực hiện. Mỗi yêu cầu tạo tối đa một lượt bàn giao. post\_id của handovers phải khớp post\_id của yêu cầu. giverId lấy từ posts.owner\_id, receiverId lấy từ receive\_requests.requester\_id; không cần lưu trùng. receive\_method trên handovers là cách trao nhận đã thống nhất; trên receive\_requests là cách nhận lúc gửi yêu cầu.

Sprint 3 sẽ bổ sung thông báo, đánh giá, dashboard và quản trị; không nằm trong phạm vi các API trên.

> Xem phần Sprint 3 ngay bên dưới (8.19–8.28).

---

## SPRINT 3: Thông báo, đánh giá và quản trị `[Sprint 3]`

Phạm vi: Feature 11–14 trong User_Story_3_Sprint.tex (US11.1–US14.5). Phần này chỉ **bổ sung**: các API Sprint 1, 2 giữ nguyên request và response. Các thay đổi về hành vi (ví dụ tài khoản bị khóa không đăng nhập được) được gom ở mục 8.25.

### 8.19. Quy ước chung Sprint 3 `[Sprint 3]`

* Giữ toàn bộ quy ước ở mục 8.1–8.4 và 8.9: Base URL /api, JSON camelCase, JWT Bearer, ISO 8601, format lỗi, phân trang (page mặc định 1, limit mặc định 12 và tối đa 50, mới nhất trước, query sai thì trả 400).
* API dành cho admin đều có tiền tố **/api/admin/**. Backend kiểm tra role = "admin" từ token. Người dùng thường gọi vào thì trả 403 "Bạn không có quyền quản trị". Admin vẫn dùng được mọi API của người dùng thường.
* Thứ tự kiểm tra lỗi giữ như Sprint 2: 400 (JSON) → 401 → 400 (dữ liệu) → 404 → 403 → 409.
* Thông tin người dùng lồng trong đối tượng vẫn ở dạng rút gọn { id, fullName } như mục 8.12.

Giá trị cố định mới:

* users.status: "active" (đang hoạt động) \| "locked" (bị admin khóa). Tài khoản mới mặc định "active".
* notifications.type: xem bảng ở mục 8.21.
* reviews.rating: số nguyên 1–5 (sao).
* Vai trò trong một lượt trao nhận: "giver" (người cho, tức chủ bài) \| "receiver" (người nhận được chọn). Dùng lại cách gọi của GET /api/users/me/handovers.
* Trạng thái hiển thị của bài với admin (visibility): "visible" (đang hiển thị) \| "hidden" (admin ẩn) \| "deleted" (chủ bài đã xóa, theo mục 8.17).

### 8.20. Đối tượng dùng chung Sprint 3 `[Sprint 3]`

**Notification**: một thông báo

```jsonc
{
  "id": 501,
  "type": "request_received",
  "message": "Nguyễn Văn B muốn nhận \"Áo khoác mùa đông\"",
  "actor": { "id": 8, "fullName": "Nguyễn Văn B" },  // người gây ra sự kiện; null nếu là admin/hệ thống
  "postId": 15,          // có thể null
  "requestId": 101,      // có thể null
  "handoverId": null,    // có thể null
  "reviewId": null,      // có thể null
  "isRead": false,
  "readAt": null,
  "createdAt": "2026-12-10T08:00:00Z"
}
```

message do backend tạo **tại thời điểm xảy ra sự kiện** và lưu lại, nên sau này bài có đổi tiêu đề thì thông báo cũ vẫn giữ nguyên chữ. FE dùng type và các id để biết bấm vào thì chuyển tới trang nào (bảng ở mục 8.21).

**Review**: một đánh giá

```jsonc
{
  "id": 301,
  "handoverId": 201,
  "handoverStatus": "completed",       // "completed" | "cancelled": lượt trao nhận thành công hay đã hủy
  "post": { "id": 15, "title": "Áo khoác mùa đông", "imageUrl": "https://..." },
  "reviewer": { "id": 8, "fullName": "Nguyễn Văn B" },   // người viết đánh giá
  "reviewee": { "id": 3, "fullName": "Nguyễn Văn A" },   // người được đánh giá
  "revieweeRole": "giver",             // vai trò của người được đánh giá trong lượt đó
  "rating": 5,
  "comment": "Người cho nhiệt tình, đồ đúng mô tả.",     // null nếu không viết
  "isHidden": false,                   // admin đã ẩn hay chưa (chỉ có thể true ở API của chính người viết và API admin)
  "createdAt": "2026-11-26T10:00:00Z"
}
```

**RatingSummary**: điểm tổng hợp của một người (chỉ tính đánh giá chưa bị ẩn)

```jsonc
{
  "average": 4.6,       // làm tròn 1 chữ số thập phân; null nếu chưa có đánh giá nào
  "count": 12,
  "distribution": { "1": 0, "2": 0, "3": 1, "4": 3, "5": 8 }
}
```

**PublicUser**: hồ sơ công khai của một người (không có email, phone, address)

```jsonc
{
  "id": 3,
  "fullName": "Nguyễn Văn A",
  "createdAt": "2026-11-01T08:00:00Z",
  "rating": RatingSummary,
  "givenCount": 5,      // số lượt đã cho thành công (handover completed, vai trò giver)
  "receivedCount": 2    // số lượt đã nhận thành công
}
```

**AdminUser**: tài khoản trong trang quản trị = User (mục 8.4) thêm các trường:

```jsonc
{
  "id": 3, "fullName": "Nguyễn Văn A", "email": "a@gmail.com", "phone": "0912345678",
  "address": "Hai Bà Trưng, Hà Nội", "role": "user", "createdAt": "2026-11-01T08:00:00Z",
  "status": "active",     // "active" | "locked"
  "lockedAt": null,
  "lockReason": null,
  "postCount": 7          // tổng số bài đã đăng, kể cả bài đã xóa/ẩn
}
```

**AdminPost**: bài đăng trong trang quản trị = Post (mục 8.4) thêm các trường:

```jsonc
{
  // ...toàn bộ trường của Post...
  "owner": { "id": 3, "fullName": "Nguyễn Văn A", "email": "a@gmail.com", "status": "active" },
  "visibility": "hidden",    // "visible" | "hidden" | "deleted"
  "hiddenAt": "2026-12-10T09:00:00Z",
  "hiddenReason": "Nội dung không phù hợp",
  "deletedAt": null,
  "requestCount": 4          // tổng số yêu cầu nhận đồ của bài (mọi trạng thái)
}
```

Danh sách bài của admin dùng bản rút gọn: id, title, imageUrl, location, status, category, owner, visibility, hiddenAt, deletedAt, requestCount, createdAt.

### 8.21. Feature 11: Thông báo `[Sprint 3]`

Thông báo **được tạo tự động** bởi backend, ngay trong transaction của thao tác gây ra nó. Thao tác thất bại thì không có thông báo. Không có API để người dùng tự tạo thông báo. Không bao giờ gửi thông báo cho chính người thực hiện thao tác.

Sprint 3 chưa dùng WebSocket. FE hỏi lại số thông báo chưa đọc mỗi 30 giây (đề xuất) bằng GET /api/users/me/notifications/unread-count, và mỗi lần đổi trang, để hiện số trên chuông ở header.

**Các loại thông báo**

Hai loại chính theo yêu cầu là **request_received** (có người xin nhận) và **request_rejected** (bị từ chối cho đồ). Các loại còn lại phủ US11.2, US11.3 và các tính năng mới của Sprint 3.

| type | Gửi cho | Tạo khi (API) | message mẫu | FE bấm vào thì mở | US |
| :---- | :---- | :---- | :---- | :---- | :---- |
| request\_received | Chủ bài | POST /api/posts/:id/requests | Nguyễn Văn B muốn nhận "Áo khoác mùa đông" | Yêu cầu của bài (postId) | 11.1 |
| request\_cancelled | Chủ bài | PATCH /api/requests/:id/cancel | Nguyễn Văn B đã hủy yêu cầu nhận "Áo khoác mùa đông" | Yêu cầu của bài (postId) | (thêm) |
| request\_accepted | Người gửi yêu cầu | PATCH /api/requests/:id/accept | Yêu cầu nhận "Áo khoác mùa đông" của bạn đã được chấp nhận | Bàn giao (postId) | 11.2 |
| request\_rejected | Người gửi yêu cầu | PATCH /api/requests/:id/reject; PATCH /api/handovers/:id/complete (các yêu cầu còn chờ bị từ chối tự động); PATCH /api/admin/posts/:id/hide | Yêu cầu nhận "Áo khoác mùa đông" đã bị từ chối. Lý do: … (bỏ phần lý do nếu không có) | Yêu cầu đã gửi | 11.2 |
| handover\_updated | Người nhận được chọn | PATCH /api/handovers/:id (chỉ khi receiveMethod, meetingTime hoặc meetingLocation thật sự đổi giá trị) | Thông tin bàn giao "Áo khoác mùa đông" đã thay đổi: 08:00 25/11/2026 tại Cổng trường ĐHBK | Bàn giao (postId) | 11.3 |
| handover\_completed | Người nhận được chọn | PATCH /api/handovers/:id/complete | Bàn giao "Áo khoác mùa đông" đã hoàn thành. Hãy đánh giá người cho! | Đánh giá chờ viết | (thêm) |
| handover\_cancelled | Bên còn lại (không phải bên hủy) | PATCH /api/handovers/:id/cancel | Nguyễn Văn A đã hủy bàn giao "Áo khoác mùa đông" | Đánh giá chờ viết | (thêm) |
| review\_received | Người được đánh giá | POST /api/handovers/:id/reviews | Nguyễn Văn B đã đánh giá bạn 5 sao | Trang cá nhân của mình | (thêm) |
| post\_hidden | Chủ bài | PATCH /api/admin/posts/:id/hide | Bài "Áo khoác mùa đông" đã bị quản trị viên ẩn. Lý do: … | Không chuyển trang | (thêm) |
| post\_restored | Chủ bài | PATCH /api/admin/posts/:id/unhide | Bài "Áo khoác mùa đông" đã được hiển thị lại | Chi tiết bài (postId) | (thêm) |

Với thông báo do admin gây ra (post\_hidden, post\_restored, request\_rejected khi ẩn bài), actor = null để không lộ tài khoản admin.

**GET /api/users/me/notifications**: Xem danh sách thông báo (cần đăng nhập; US11.4)

Query tùy chọn: isRead (true/false, không truyền thì lấy tất cả), page, limit. Chỉ trả thông báo của người dùng hiện tại, mới nhất trước.

```jsonc
Response 200:
{
  "data": [ Notification ],
  "pagination": { "page": 1, "limit": 12, "total": 25, "totalPages": 3 },
  "unreadCount": 3     // tổng số chưa đọc của người dùng, không phụ thuộc bộ lọc
}
```

Lỗi: 400 (isRead không phải true/false, page/limit sai), 401.

**GET /api/users/me/notifications/unread-count**: Đếm thông báo chưa đọc (cần đăng nhập; US11.4)

API nhẹ cho FE hỏi định kỳ để hiện số trên chuông.

```jsonc
Response 200: { "unreadCount": 3 }
```

Lỗi: 401.

**PATCH /api/notifications/:id/read**: Đánh dấu một thông báo đã đọc (cần đăng nhập; US11.5)

```
Request: không cần body.
Response 200: { "notification": Notification }
```

Chỉ chủ của thông báo được đánh dấu. Gọi lại với thông báo đã đọc vẫn trả 200 và giữ nguyên readAt cũ. FE gọi khi người dùng bấm vào thông báo, trước khi chuyển trang. Lỗi: 401, 403, 404.

**PATCH /api/notifications/read-all**: Đánh dấu tất cả đã đọc (cần đăng nhập; US11.5)

```jsonc
Request: không cần body.
Response 200: { "updated": 3 }    // số thông báo vừa được chuyển sang đã đọc
```

Lỗi: 401.

Sprint 3 chưa có API xóa thông báo; thông báo được giữ lại.

### 8.22. Feature 12: Đánh giá người cho, người nhận `[Sprint 3]`

**Luật đánh giá**

* Đơn vị được đánh giá là **một lượt bàn giao (handover)**, tức giao dịch giữa người cho và người nhận được chọn.
* Chỉ đánh giá được khi lượt bàn giao ở trạng thái **completed** (thành công) **hoặc cancelled** (đã hủy). Lượt đang pending thì chưa được đánh giá. Yêu cầu bị từ chối hoặc bị hủy khi còn pending thì chưa thành giao dịch nên không có đánh giá.
* Chỉ hai người trong lượt đó được đánh giá: người cho đánh giá người nhận (US12.2), người nhận đánh giá người cho (US12.1). Người được đánh giá do backend tự suy ra, FE không gửi.
* Mỗi người chỉ đánh giá **một lần** cho mỗi lượt bàn giao. Sprint 3 không cho sửa hoặc xóa đánh giá đã gửi (đề xuất).
* Đánh giá gồm số sao (bắt buộc, số nguyên 1–5) và nhận xét (comment, tối đa 1000 ký tự).
* Đánh giá hiển thị trên trang cá nhân của người được đánh giá. Đánh giá bị admin ẩn (mục 8.24) không hiển thị và không tính vào điểm trung bình.

**POST /api/handovers/:id/reviews**: Gửi đánh giá cho lượt trao nhận (cần đăng nhập; US12.1, US12.2)

```jsonc
Request:
{
  "rating": 5,                                   // bắt buộc, số nguyên 1–5
  "comment": "Người cho nhiệt tình, đồ đúng mô tả." // tùy chọn, tối đa 1000 ký tự; chuỗi rỗng/toàn khoảng trắng coi như null
}

Response 201: { "review": Review }
```

Backend kiểm tra: lượt bàn giao tồn tại; người gọi là chủ bài hoặc người nhận của lượt đó; lượt đã completed hoặc cancelled; người gọi chưa đánh giá lượt này. Tạo đánh giá và thông báo review\_received cho người được đánh giá trong cùng transaction.

Lỗi: 400 (rating thiếu, không phải số nguyên hoặc ngoài 1–5; comment quá dài), 401, 403 (không thuộc lượt bàn giao), 404, 409.

```jsonc
Ví dụ lỗi 409:
{ "message": "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy" }
{ "message": "Bạn đã đánh giá lượt trao nhận này" }
```

**GET /api/users/me/reviews/pending**: Các lượt trao nhận đang chờ mình đánh giá (cần đăng nhập)

FE dùng để hiện mục "Chờ đánh giá" ở trang cá nhân hoặc lịch sử, mỗi dòng có nút Đánh giá. Trả các lượt bàn giao completed hoặc cancelled có người dùng hiện tại tham gia mà người đó chưa đánh giá. Xếp theo thời điểm kết thúc lượt (completedAt hoặc updatedAt của lượt đã hủy) mới nhất trước. Query: page, limit.

```jsonc
Response 200:
{
  "data": [
    {
      "handoverId": 201,
      "handoverStatus": "completed",
      "endedAt": "2026-11-25T08:30:00Z",
      "post": { "id": 15, "title": "Áo khoác mùa đông", "imageUrl": "https://..." },
      "role": "receiver",                               // vai trò của mình
      "partner": { "id": 3, "fullName": "Nguyễn Văn A" } // người mình sẽ đánh giá
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }
}
```

Lỗi: 400, 401.

**GET /api/users/me/reviews**: Xem lại đánh giá mình đã gửi (cần đăng nhập; US12.4)

Query: page, limit. Trả cả đánh giá đã bị admin ẩn (isHidden = true) để người viết biết. Mới nhất trước.

```jsonc
Response 200:
{
  "data": [ Review ],
  "pagination": { "page": 1, "limit": 12, "total": 4, "totalPages": 1 }
}
```

Lỗi: 400, 401.

**GET /api/users/:id**: Xem trang cá nhân công khai của một người (cần đăng nhập; US12.3)

```jsonc
Response 200: { "user": PublicUser }
```

Không trả email, phone, address; thông tin liên hệ vẫn chỉ lấy qua GET /api/handovers/:id/contact. Xem được cả trang của chính mình. Tài khoản bị khóa vẫn xem được (đánh giá là lịch sử). :id phải là số nguyên dương. Backend khai báo route /api/users/me trước /api/users/:id để "me" không bị hiểu là id. Lỗi: 400 (id không hợp lệ), 401, 404.

Gợi ý FE: tên người ở chi tiết bài (post.owner), danh sách yêu cầu (requester) và lịch sử (partner) bấm vào được để mở trang cá nhân này.

**GET /api/users/:id/reviews**: Xem đánh giá người đó nhận được (cần đăng nhập; US12.3)

Query tùy chọn: role (giver/receiver: chỉ lấy đánh giá khi người đó là người cho hoặc người nhận), rating (1–5), page, limit. Chỉ trả đánh giá chưa bị ẩn, mới nhất trước.

```jsonc
Response 200:
{
  "data": [ Review ],
  "pagination": { "page": 1, "limit": 12, "total": 12, "totalPages": 1 }
}
```

Lỗi: 400, 401, 404 (người dùng không tồn tại).

### 8.23. Feature 13: Dashboard `[Sprint 3]`

**GET /api/admin/stats**: Số liệu tổng quan (chỉ admin; US13.1–US13.4)

```jsonc
Response 200:
{
  "users": { "total": 120, "active": 118, "locked": 2, "admins": 2 },
  "posts": {
    "total": 340,        // mọi bài, kể cả đã xóa (ẩn bằng deleted_at) và bị admin ẩn
    "available": 150,    // 3 số này chỉ đếm bài đang hiển thị
    "reserved": 20,
    "given": 160,
    "hidden": 6,         // admin ẩn
    "deleted": 4         // chủ bài xóa (ẩn bằng deleted_at)
  },
  "requests": { "total": 900, "pending": 80, "accepted": 180, "rejected": 560, "cancelled": 80 },
  "handovers": { "total": 200, "pending": 20, "completed": 160, "cancelled": 20 },
  "reviews": { "total": 250, "averageRating": 4.5, "hidden": 3 },
  "generatedAt": "2026-12-10T09:00:00Z"
}
```

Mọi số đếm trực tiếp từ DB tại thời điểm gọi, nên khớp với dữ liệu hệ thống. Lỗi: 401, 403.

### 8.24. Feature 14: Chức năng của admin `[Sprint 3]`

Mọi API dưới đây chỉ dành cho admin (401 nếu chưa đăng nhập, 403 nếu không phải admin). Các thao tác khóa tài khoản, ẩn bài, ẩn đánh giá cần FE hiện hộp thoại xác nhận trước khi gọi API (US14.2).

#### Quản lý người dùng

**GET /api/admin/users**: Danh sách người dùng (US14.1)

Query tùy chọn: q (tìm theo tên hoặc email, chứa chuỗi, không phân biệt hoa thường), role (user/admin), status (active/locked), page, limit. Mới tạo trước.

```jsonc
Response 200:
{
  "data": [ AdminUser ],
  "pagination": { "page": 1, "limit": 12, "total": 120, "totalPages": 10 }
}
```

Lỗi: 400, 401, 403.

**PATCH /api/admin/users/:id/lock**: Khóa tài khoản (US14.2)

```jsonc
Request:
{ "reason": "Đăng bài lừa đảo nhiều lần" }   // bắt buộc, 1–500 ký tự

Response 200: { "user": AdminUser }
```

Không khóa được chính mình hoặc tài khoản admin khác (403). Tài khoản đã khóa thì trả 409. Sau khi khóa:

* Đăng nhập trả 403 "Tài khoản đã bị khóa" (xem 8.25).
* Token cũ của người đó gọi API cần đăng nhập nào cũng trả 403, nên bị đăng xuất ngay mà không phải chờ token hết hạn.
* Bài của người đó tạm không hiển thị công khai. Đây chỉ là lọc khi truy vấn, không sửa dữ liệu, nên mở khóa là bài hiện lại.
* Yêu cầu và lượt bàn giao đang dở giữ nguyên. Bên còn lại vẫn có thể hủy bàn giao như bình thường.

Lỗi: 400, 401, 403, 404, 409.

**PATCH /api/admin/users/:id/unlock**: Mở khóa tài khoản (US14.2)

```
Request: không cần body.
Response 200: { "user": AdminUser }   // status = "active", lockedAt và lockReason về null
```

Lỗi: 401, 403, 404, 409 (tài khoản đang không bị khóa).

#### Quản lý bài đăng

**GET /api/admin/posts**: Xem tất cả bài đăng, kể cả bài đã xóa và bị ẩn (US14.3)

Query tùy chọn: q (tiêu đề), categoryId, status (available/reserved/given), ownerId, visibility (visible/hidden/deleted, không truyền thì lấy tất cả), page, limit. Mới nhất trước.

```jsonc
Response 200:
{
  "data": [
    {
      "id": 15,
      "title": "Áo khoác mùa đông",
      "imageUrl": "https://...",
      "location": "Cầu Giấy, Hà Nội",
      "status": "available",
      "category": { "id": 2, "name": "Quần áo" },
      "owner": { "id": 3, "fullName": "Nguyễn Văn A", "email": "a@gmail.com", "status": "active" },
      "visibility": "visible",
      "hiddenAt": null,
      "deletedAt": null,
      "requestCount": 4,
      "createdAt": "2026-11-06T00:10:00Z"
    }
  ],
  "pagination": { "page": 1, "limit": 12, "total": 340, "totalPages": 29 }
}
```

Lỗi: 400, 401, 403.

**GET /api/admin/posts/:id**: Xem chi tiết một bài bất kỳ, kể cả đã xóa hoặc bị ẩn (US14.3)

```jsonc
Response 200: { "post": AdminPost }
```

Ở Sprint 3 admin chỉ thấy số yêu cầu của bài (requestCount), chưa xem được nội dung từng yêu cầu. Lỗi: 401, 403, 404 (chỉ khi bài bị xóa cứng, không còn bản ghi).

**PATCH /api/admin/posts/:id/hide**: Ẩn bài đăng không phù hợp (US14.4)

```jsonc
Request:
{ "reason": "Nội dung không phù hợp" }   // bắt buộc, 1–500 ký tự

Response 200: { "post": AdminPost }
```

* Điều kiện: bài đang hiển thị (chưa xóa, chưa ẩn) và **không ở trạng thái reserved**. Bài đang bàn giao thì trả 409; admin chờ bàn giao xong hoặc bị hủy rồi mới ẩn.
* Trong cùng transaction: ghi hiddenAt, hiddenReason, hiddenBy; mọi yêu cầu pending của bài → rejected với rejectionReason = "Bài đăng đã bị quản trị viên ẩn"; tạo thông báo request\_rejected cho từng người gửi và post\_hidden cho chủ bài.
* Bài given vẫn ẩn được. Lịch sử bàn giao và đánh giá của bài vẫn giữ.
* Bài bị ẩn không xuất hiện công khai (xem 8.25).

Lỗi: 400, 401, 403, 404, 409 (bài đã xóa, đã ẩn hoặc đang reserved).

**PATCH /api/admin/posts/:id/unhide**: Hiển thị lại bài đã ẩn (US14.4)

```
Request: không cần body.
Response 200: { "post": AdminPost }   // hiddenAt, hiddenReason về null
```

Tạo thông báo post\_restored cho chủ bài. Các yêu cầu đã bị từ chối lúc ẩn bài vẫn ở trạng thái rejected. Lỗi: 401, 403, 404, 409 (bài đang không bị ẩn).

#### Quản lý danh mục

**POST /api/admin/categories**: Thêm danh mục (US14.5)

```jsonc
Request:  { "name": "Đồ điện tử" }     // bắt buộc, 1–100 ký tự sau khi bỏ khoảng trắng đầu cuối
Response 201: { "category": { "id": 4, "name": "Đồ điện tử" } }
```

Lỗi: 400 (trống, quá dài), 401, 403, 409 "Danh mục đã tồn tại" (so sánh không phân biệt hoa thường).

**PATCH /api/admin/categories/:id**: Sửa tên danh mục (US14.5)

```jsonc
Request:  { "name": "Đồ điện tử & phụ kiện" }
Response 200: { "category": { "id": 4, "name": "Đồ điện tử & phụ kiện" } }
```

Bài đang thuộc danh mục tự hiện tên mới. Lỗi: 400, 401, 403, 404, 409 (trùng tên danh mục khác).

Sprint 3 không có API xóa danh mục, vì bài đăng tham chiếu danh mục (ON DELETE RESTRICT).

#### Kiểm duyệt đánh giá

**GET /api/admin/reviews**: Danh sách đánh giá (thêm)

Query tùy chọn: revieweeId, reviewerId, rating (1–5), isHidden (true/false), page, limit. Mới nhất trước.

```jsonc
Response 200:
{
  "data": [ Review ],     // thêm "hiddenAt" và "hiddenReason" (null nếu chưa ẩn)
  "pagination": { "page": 1, "limit": 12, "total": 250, "totalPages": 21 }
}
```

Lỗi: 400, 401, 403.

**PATCH /api/admin/reviews/:id/hide**: Ẩn đánh giá vi phạm (thêm)

```jsonc
Request:  { "reason": "Ngôn từ xúc phạm" }   // bắt buộc, 1–500 ký tự
Response 200: { "review": Review }            // isHidden = true, kèm hiddenAt, hiddenReason
```

Đánh giá bị ẩn không còn trong GET /api/users/:id/reviews và không tính vào RatingSummary. Người viết không gửi lại được đánh giá cho lượt đó. Lỗi: 400, 401, 403, 404, 409 (đã ẩn).

**PATCH /api/admin/reviews/:id/unhide**: Hiện lại đánh giá (thêm)

```
Request: không cần body.
Response 200: { "review": Review }
```

Lỗi: 401, 403, 404, 409 (đang không bị ẩn).

### 8.25. Ảnh hưởng tới API Sprint 1, 2 `[Sprint 3]`

Request và response của mọi API cũ **giữ nguyên**. Sprint 3 chỉ thêm các điều kiện và việc tự động dưới đây:

| API cũ | Bổ sung từ Sprint 3 |
| :---- | :---- |
| POST /api/auth/login | Đúng email và mật khẩu nhưng tài khoản bị khóa thì trả 403 "Tài khoản đã bị khóa". Kiểm tra mật khẩu trước, để không lộ email nào bị khóa. |
| Mọi API cần đăng nhập | Token của tài khoản bị khóa trả 403 "Tài khoản đã bị khóa". FE gặp lỗi này thì xóa token và chuyển về trang đăng nhập. |
| GET /api/posts, GET /api/posts/:id | Không trả bài bị admin ẩn hoặc bài của tài khoản bị khóa. Chi tiết của bài đó trả 404, giống bài đã xóa ở mục 8.17. |
| GET /api/users/me/posts | Không trả bài bị admin ẩn (giống bài đã xóa). Chủ bài biết qua thông báo post\_hidden. |
| PATCH /api/posts/:id, DELETE /api/posts/:id | Bài bị admin ẩn trả 404 với chủ bài. |
| POST /api/posts/:id/requests | Bài bị ẩn hoặc chủ bài bị khóa trả 404. Gửi thành công thì tạo thông báo request\_received. |
| PATCH /api/requests/:id/cancel | Tạo thông báo request\_cancelled cho chủ bài. |
| PATCH /api/requests/:id/accept | Tạo thông báo request\_accepted. |
| PATCH /api/requests/:id/reject | Tạo thông báo request\_rejected. |
| PATCH /api/handovers/:id | Có trường thật sự đổi giá trị thì tạo thông báo handover\_updated cho người nhận. |
| PATCH /api/handovers/:id/complete | Tạo thông báo handover\_completed cho người nhận, và request\_rejected cho từng yêu cầu bị từ chối tự động. Lượt này mở cho hai bên đánh giá. |
| PATCH /api/handovers/:id/cancel | Tạo thông báo handover\_cancelled cho bên còn lại. Lượt này mở cho hai bên đánh giá. |
| DELETE /api/posts/:id | Vẫn chỉ chủ bài được xóa như mục 8.17. Admin không xóa bài mà dùng chức năng ẩn (8.24), có ghi lý do và hiện lại được. |

### 8.26. Tổng hợp API Sprint 3 `[Sprint 3]`

Có 22 API mới; không sửa request hay response của API cũ nào.

| Feature | Method | Endpoint | Chức năng | Quyền |
| :---- | :---- | :---- | :---- | :---- |
| 11 | GET | /api/users/me/notifications | Danh sách thông báo | Đăng nhập |
| 11 | GET | /api/users/me/notifications/unread-count | Đếm chưa đọc | Đăng nhập |
| 11 | PATCH | /api/notifications/:id/read | Đánh dấu đã đọc | Đăng nhập |
| 11 | PATCH | /api/notifications/read-all | Đọc tất cả | Đăng nhập |
| 12 | POST | /api/handovers/:id/reviews | Gửi đánh giá | Đăng nhập |
| 12 | GET | /api/users/me/reviews/pending | Lượt chờ đánh giá | Đăng nhập |
| 12 | GET | /api/users/me/reviews | Đánh giá đã gửi | Đăng nhập |
| 12 | GET | /api/users/:id | Trang cá nhân công khai | Đăng nhập |
| 12 | GET | /api/users/:id/reviews | Đánh giá đã nhận | Đăng nhập |
| 13 | GET | /api/admin/stats | Dashboard | Admin |
| 14 | GET | /api/admin/users | Danh sách người dùng | Admin |
| 14 | PATCH | /api/admin/users/:id/lock | Khóa tài khoản | Admin |
| 14 | PATCH | /api/admin/users/:id/unlock | Mở khóa | Admin |
| 14 | GET | /api/admin/posts | Tất cả bài (kể cả xóa/ẩn) | Admin |
| 14 | GET | /api/admin/posts/:id | Chi tiết bài bất kỳ | Admin |
| 14 | PATCH | /api/admin/posts/:id/hide | Ẩn bài | Admin |
| 14 | PATCH | /api/admin/posts/:id/unhide | Hiện lại bài | Admin |
| 14 | POST | /api/admin/categories | Thêm danh mục | Admin |
| 14 | PATCH | /api/admin/categories/:id | Sửa danh mục | Admin |
| 14 | GET | /api/admin/reviews | Danh sách đánh giá | Admin |
| 14 | PATCH | /api/admin/reviews/:id/hide | Ẩn đánh giá | Admin |
| 14 | PATCH | /api/admin/reviews/:id/unhide | Hiện lại đánh giá | Admin |

### 8.27. Database cần bổ sung (Sprint 3) `[Sprint 3]`

Chỉ thêm, không xóa hoặc đổi cột cũ. Tạo file database/migrations/sprint3.sql (chạy lại nhiều lần vẫn an toàn, giống sprint2.sql) và bổ sung vào schema.sql.

**users** thêm cột:

* status VARCHAR(20) NOT NULL DEFAULT 'active', CHECK IN ('active', 'locked')
* locked\_at TIMESTAMPTZ, lock\_reason VARCHAR(500)
* CHECK: (status = 'locked') = (locked\_at IS NOT NULL)

**posts** thêm cột (tách riêng với deleted\_at vì đây là admin ẩn, có lý do và hiện lại được):

* hidden\_at TIMESTAMPTZ (NULL = không bị ẩn), hidden\_reason VARCHAR(500), hidden\_by INTEGER REFERENCES users(id) ON DELETE SET NULL
* CHECK: hidden\_reason IS NULL OR hidden\_at IS NOT NULL

**notifications** (bảng mới):

* id SERIAL PK
* user\_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE: người nhận thông báo
* type VARCHAR(30) NOT NULL, CHECK IN (các type ở mục 8.21)
* message VARCHAR(500) NOT NULL
* actor\_id INTEGER REFERENCES users(id) ON DELETE SET NULL
* post\_id, request\_id, handover\_id, review\_id: INTEGER, FK tới bảng tương ứng, ON DELETE SET NULL
* is\_read BOOLEAN NOT NULL DEFAULT FALSE, read\_at TIMESTAMPTZ, CHECK is\_read = (read\_at IS NOT NULL)
* created\_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT\_TIMESTAMP
* INDEX (user\_id, created\_at DESC); INDEX (user\_id) WHERE is\_read = FALSE (đếm chưa đọc)

**reviews** (bảng mới):

* id SERIAL PK
* handover\_id INTEGER NOT NULL REFERENCES handovers(id) ON DELETE RESTRICT
* reviewer\_id, reviewee\_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT
* rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5)
* comment VARCHAR(1000)
* hidden\_at TIMESTAMPTZ, hidden\_reason VARCHAR(500), hidden\_by INTEGER REFERENCES users(id) ON DELETE SET NULL
* created\_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT\_TIMESTAMP
* UNIQUE (handover\_id, reviewer\_id): mỗi người đánh giá một lượt một lần
* CHECK (reviewer\_id <> reviewee\_id)
* INDEX (reviewee\_id, created\_at DESC); INDEX (reviewer\_id, created\_at DESC)

Không lưu vai trò (giver/receiver) trong reviews mà suy ra khi truy vấn: reviewee là chủ bài (posts.owner\_id) thì vai trò là giver, ngược lại là receiver. Việc kiểm tra "lượt đã completed/cancelled" và "người viết thuộc lượt đó" do backend làm trong transaction, có khóa dòng handover (SELECT … FOR UPDATE).

### 8.28. Điểm cần nhóm chốt (Sprint 3) `[Sprint 3]`

* **Đánh giá cả lượt bàn giao đã hủy**: làm theo yêu cầu của nhóm, khác tiêu chí US12.1/US12.2 trong User_Story_3_Sprint.tex (ở đó ghi "chỉ sau khi bàn giao hoàn thành"). Cần sửa lại hai user story cho khớp.
* Nhận xét (comment) tùy chọn hay bắt buộc. Spec đang để tùy chọn.
* Có giới hạn thời gian đánh giá không (ví dụ 30 ngày sau khi kết thúc lượt). Spec đang không giới hạn.
* Có cho sửa đánh giá không. Spec đang không cho.
* Chu kỳ FE hỏi số chưa đọc (đề xuất 30 giây) hay dùng WebSocket ở sprint sau.
* Khi admin hiện lại bài, các yêu cầu đã bị từ chối lúc ẩn vẫn giữ rejected. Theo luật Sprint 2, những người đó sẽ không gửi lại yêu cầu được cho bài này.
