## **8\. API spec chi tiết**

Mục này cụ thể hóa bảng API ở mục 6 để FE dựng giao diện bằng dữ liệu mock và BE làm song song. Mọi thứ đánh dấu (đề xuất) là phần doc chưa quy định, cần cả nhóm chốt.

### 8.1. Quy ước chung

* Base URL: /api. Request và response đều là JSON (Content-Type: application/json).  
* Xác thực: sau khi đăng nhập, backend trả về token (JWT). Các API cần đăng nhập gửi header Authorization: Bearer \<token\>. Thời hạn token 7 ngày (đề xuất).  
* Thời gian trả về dạng ISO 8601, ví dụ "2026-11-06T00:10:00Z".  
* Không bao giờ trả password\_hash. Người đăng (owner\_id) do backend lấy từ token, frontend không gửi.  
* Ánh xạ tên: DB snake\_case → JSON camelCase (full\_name → fullName, category\_id → categoryId, item\_condition → itemCondition, image\_url → imageUrl, created\_at → createdAt, updated\_at → updatedAt).

### 8.2. Giá trị cố định (đề xuất)

* users.role: "user" \| "admin". Đăng ký luôn tạo "user".  
* posts.status: "available" (còn đồ) \| "reserved" (đã có người hẹn nhận) \| "given" (đã trao). Bài mới mặc định "available".  
* posts.itemCondition: "new" (mới) \| "like\_new" (như mới) \| "used" (đã qua sử dụng).

### 8.3. Format lỗi và mã trạng thái

Mọi lỗi trả về cùng một dạng. Trường errors chỉ có khi lỗi dữ liệu nhập (400), để FE hiện lỗi cạnh từng ô của form:

`{`

  `"message": "Dữ liệu không hợp lệ",`

  `"errors": { "email": "Email không đúng định dạng" }`

`}`

* 200 OK, 201 Created (tạo mới), 204 No Content (xóa thành công, không có body).  
* 400 dữ liệu sai; 401 chưa đăng nhập hoặc token hết hạn; 403 không có quyền; 404 không tìm thấy; 409 trùng dữ liệu (email đã tồn tại); 500 lỗi server.

### 8.4. Đối tượng dùng chung

User (trả về ở mọi API có thông tin tài khoản):

`{`

  `"id": 3,`

  `"fullName": "Nguyễn Văn A",`

  `"email": "a@gmail.com",`

  `"phone": "0912345678",`

  `"address": "Hai Bà Trưng, Hà Nội",`

  `"role": "user",`

  `"createdAt": "2026-11-01T08:00:00Z"`

`}`

Post (đầy đủ, dùng cho chi tiết, tạo và sửa bài):

`{`

  `"id": 15,`

  `"title": "Áo khoác mùa đông",`

  `"description": "Size M, còn mới 80%",`

  `"itemCondition": "used",`

  `"location": "Cầu Giấy, Hà Nội",`

  `"imageUrl": "https://...",`

  `"status": "available",`

  `"category": { "id": 2, "name": "Quần áo" },`

  `"owner": { "id": 3, "fullName": "Nguyễn Văn A" },`

  `"createdAt": "2026-11-06T00:10:00Z",`

  `"updatedAt": "2026-11-06T00:10:00Z"`

`}`

### 8.5. Auth

**POST /api/auth/register**: Đăng ký (không cần đăng nhập)

`Request:`

`{`

  `"fullName": "Nguyễn Văn A",     // bắt buộc, 2–100 ký tự`

  `"email": "a@gmail.com",         // bắt buộc, đúng định dạng, chưa tồn tại`

  `"password": "matkhau123",       // bắt buộc, tối thiểu 8 ký tự`

  `"phone": "0912345678",          // tùy chọn, 10 chữ số`

  `"address": "Hai Bà Trưng, Hà Nội" // tùy chọn`

`}`

`Response 201: { "user": User }`

`Lỗi: 400 (sai định dạng), 409 (email đã được dùng)`

**POST /api/auth/login**: Đăng nhập

`Request:  { "email": "a@gmail.com", "password": "matkhau123" }`

`Response 200: { "token": "eyJhbGciOi...", "user": User }`

`Lỗi: 400 (thiếu trường), 401 "Email hoặc mật khẩu không đúng"`

Ghi chú: sai email hay sai mật khẩu đều trả cùng một thông báo, để không lộ email nào đã đăng ký.

**GET /api/users/me**: Lấy tài khoản hiện tại (cần đăng nhập)

`Response 200: { "user": User }`

`Lỗi: 401`

### 8.6. Danh mục

**GET /api/categories**: Lấy danh mục đồ (không cần đăng nhập)

`Response 200:`

`{`

  `"data": [`

    `{ "id": 1, "name": "Sách vở" },`

    `{ "id": 2, "name": "Quần áo" },`

    `{ "id": 3, "name": "Đồ gia dụng" }`

  `]`

`}`

### 8.7. Bài đăng

**GET /api/posts**: Danh sách bài (không cần đăng nhập). Mới nhất xếp trước.

`Query (đều tùy chọn):`

  `categoryId=2      lọc theo danh mục`

  `location=Cầu Giấy  lọc theo khu vực (chứa chuỗi)`

  `status=available  lọc theo trạng thái`

  `q=áo              tìm theo tiêu đề`

  `page=1&limit=12   phân trang (mặc định 1 và 12, limit tối đa 50)`

`Response 200:`

`{`

  `"data": [`

    `{`

      `"id": 15,`

      `"title": "Áo khoác mùa đông",`

      `"imageUrl": "https://...",`

      `"location": "Cầu Giấy, Hà Nội",`

      `"status": "available",`

      `"category": { "id": 2, "name": "Quần áo" },`

      `"createdAt": "2026-11-06T00:10:00Z"`

    `}`

  `],`

  `"pagination": { "page": 1, "limit": 12, "total": 37, "totalPages": 4 }`

`}`

**GET /api/posts/:id**: Chi tiết bài (không cần đăng nhập)

`Response 200: { "post": Post }`

`Lỗi: 404`

FE tự so post.owner.id với user.id (từ /api/users/me) để hiện nút sửa/xóa. Backend vẫn kiểm tra quyền khi sửa/xóa.

**POST /api/posts**: Tạo bài (cần đăng nhập)

`Request:`

`{`

  `"title": "Áo khoác mùa đông",   // bắt buộc, 5–150 ký tự`

  `"categoryId": 2,               // bắt buộc, phải tồn tại`

  `"description": "Size M...",    // bắt buộc, tối đa 2000 ký tự`

  `"itemCondition": "used",       // bắt buộc, theo 8.2`

  `"location": "Cầu Giấy, Hà Nội", // bắt buộc`

  `"imageUrl": "https://..."      // tùy chọn (Sprint 1 dùng link ảnh, upload file để sprint sau)`

`}`

`Response 201: { "post": Post }   // status mặc định "available"`

`Lỗi: 400, 401`

**PATCH /api/posts/:id**: Sửa bài của mình (cần đăng nhập)

`Request: chỉ gửi các trường muốn đổi, cùng quy tắc như tạo bài, thêm được "status".`

`{ "description": "Đã giặt sạch", "status": "reserved" }`

`Response 200: { "post": Post }`

`Lỗi: 400, 401, 403 (không phải chủ bài), 404`

**DELETE /api/posts/:id**: Xóa bài của mình (cần đăng nhập)

`Response 204 (không có body)`

`Lỗi: 401, 403 (không phải chủ bài), 404`

Cần chốt: mục 6 ghi "xóa theo điều kiện đã thống nhất" nhưng chưa nêu điều kiện. Đề xuất: chủ bài hoặc admin được xóa; không cho xóa bài đã "given" để giữ lịch sử.

### 8.8. Chưa có trong Sprint 1 (để sprint sau)

* Luồng nhận đồ: gửi yêu cầu nhận, chủ bài duyệt/từ chối, đánh dấu đã trao. Đây là nghiệp vụ chính của web nên cần thiết kế bảng và API sớm.  
* Upload ảnh từ máy, cập nhật thông tin tài khoản, các chức năng của admin.

### 8.9. Sprint 2 – Quy ước chung và trạng thái bổ sung

Phạm vi: Feature 6–10 (22 User Story). Tiếp tục sử dụng Base URL /api, JSON camelCase, JWT Bearer, thời gian ISO 8601, cấu trúc lỗi tại mục 8.1–8.4 và cấu trúc phân trang tại mục 8.7. Các API cần đăng nhập lấy danh tính từ token; mọi kiểm tra quyền và trạng thái đều do backend thực hiện.

Danh sách phân trang: page mặc định 1, limit mặc định 12 và tối đa 50; sắp xếp mới nhất trước. Nếu không có kết quả, data \= \[\], total \= 0, totalPages \= 0\. Query không hợp lệ (page hoặc limit nhỏ hơn 1, limit lớn hơn 50, giá trị status ngoài danh sách cho phép): 400, không tự điều chỉnh; áp dụng cả cho GET /api/posts. Mọi lỗi dùng cấu trúc { "message": ... } và errors khi lỗi dữ liệu (400). 409 dùng khi trạng thái hiện tại không cho phép thao tác hoặc dữ liệu trùng (mở rộng nghĩa 409 ở mục 8.3, vốn chỉ nêu trường hợp email đã tồn tại).

posts.status giữ nguyên: available (còn đồ), reserved (đã giữ), given (đã trao).

receive\_requests.status: pending (chờ duyệt), accepted (được chấp nhận), rejected (bị từ chối), cancelled (đã hủy; trường cancelledBy cho biết bên hủy, xem mục 8.12).

handovers.status: pending (chờ bàn giao), completed (đã bàn giao), cancelled (đã hủy).

receiveMethod (đề xuất): direct (nhận trực tiếp) hoặc shipping (nhận qua vận chuyển).

### 8.10. Feature 6 – Tạo hồ sơ cá nhân cho user

**GET /api/users/me**: Xem hồ sơ cá nhân (cần đăng nhập; US6.1)

Tái sử dụng API mục 8.5. Response 200: { "user": User }. Lỗi: 401\.

**PATCH /api/users/me**: Cập nhật hồ sơ cá nhân (cần đăng nhập; US6.2)

`Request (chỉ gửi trường muốn đổi):`

`{`

  `"fullName": "Nguyễn Văn A",`

  `"email": "newemail@gmail.com",`

  `"phone": "0987654321",`

  `"address": "Cầu Giấy, Hà Nội"`

`}`

`Response 200: { "user": User }`

fullName: 2–100 ký tự; email đúng định dạng và không trùng tài khoản khác; phone 10 chữ số hoặc null; address là chuỗi hoặc null. Không được sửa id, role, passwordHash. Lỗi: 400, 401, 409\.

**GET /api/users/me/posts**: Xem bài đăng của mình (cần đăng nhập; US6.3)

Query tùy chọn: status, page, limit. Backend chỉ lấy bài thuộc người dùng hiện tại, sắp xếp mới nhất trước.

`Response 200:`

`{`

  `"data": [`

    `{`

      `"id": 15,`

      `"title": "Áo khoác mùa đông",`

      `"imageUrl": "https://...",`

      `"location": "Cầu Giấy, Hà Nội",`

      `"status": "available",`

      `"category": { "id": 2, "name": "Quần áo" },`

      `"createdAt": "2026-11-06T00:10:00Z"`

    `}`

  `],`

  `"pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }`

`}`

Lỗi: 400, 401\. FE hiển thị trạng thái từng bài và thông báo nếu chưa có bài.

### 8.11. Feature 7 – Tìm kiếm, tra cứu

**GET /api/posts**: Tìm kiếm và lọc bài (không cần đăng nhập; US7.1–7.4)

Giữ nguyên API mục 8.7. Query tùy chọn: q (tìm theo tiêu đề), categoryId (danh mục), location (chuỗi khu vực), status (available/reserved/given), page, limit. Kết hợp mọi điều kiện đã chọn bằng AND; khi bỏ bộ lọc, FE không gửi tham số đó và khi thay đổi bộ lọc đưa page về 1\.

`Ví dụ: GET /api/posts?q=áo&categoryId=2&location=Cầu Giấy&status=available`

`Response 200: cấu trúc data và pagination tại mục 8.7.`

Không có kết quả: trả data rỗng và FE thông báo không tìm thấy bài phù hợp. Lỗi: 400 nếu tham số không hợp lệ.

**GET /api/categories**: Lấy danh mục (không cần đăng nhập; US7.2)

Giữ nguyên API mục 8.6.

**GET /api/posts/:id**: Xem chi tiết bài (không cần đăng nhập; US7.5)

Giữ nguyên API mục 8.7. Khách chỉ xem bài; nếu muốn xin nhận thì đăng nhập rồi quay lại bài. Người đã đăng nhập chỉ có thể xin nhận bài available thuộc người khác và chưa có yêu cầu pending, accepted hoặc rejected tương ứng. FE ẩn nút xin nhận nếu bài reserved/given hoặc là bài của mình; backend vẫn kiểm tra khi gửi.

### 8.12. Đối tượng dùng chung trong Sprint 2

Thông tin người dùng lồng trong đối tượng (owner, requester, partner) luôn ở dạng rút gọn { id, fullName }. Đối tượng User đầy đủ ở mục 8.4 chỉ trả ở /api/auth/\* và /api/users/me; thông tin liên hệ chỉ trả qua GET /api/handovers/:id/contact.

ReceiveRequest – yêu cầu nhận đồ:

`{`

  `"id": 101,`

  `"postId": 15,`

  `"requester": { "id": 8, "fullName": "Nguyễn Văn B" },`

  `"message": "Em đang cần áo khoác mùa đông.",`

  `"receiveMethod": "direct",`

  `"status": "pending",`

  `"rejectionReason": null,`

  `"cancelledBy": null,`

  `"createdAt": "2026-11-20T08:00:00Z",`

  `"updatedAt": "2026-11-20T08:00:00Z"`

`}`

rejectionReason là null nếu chưa từ chối hoặc không có lý do; cancelledBy chỉ có giá trị khi status \= cancelled: "requester" (người gửi hủy yêu cầu hoặc người nhận hủy bàn giao) hoặc "owner" (chủ bài hủy bàn giao), các trường hợp khác là null; không trả thông tin liên hệ của người gửi trong danh sách xét duyệt.

Handover – lượt bàn giao:

`{`

  `"id": 201,`

  `"postId": 15,`

  `"requestId": 101,`

  `"giverId": 3,`

  `"receiverId": 8,`

  `"receiveMethod": "direct",`

  `"meetingTime": null,`

  `"meetingLocation": null,`

  `"status": "pending",`

  `"createdAt": "2026-11-20T09:00:00Z",`

  `"updatedAt": "2026-11-20T09:00:00Z",`

  `"completedAt": null`

`}`

meetingTime và meetingLocation có thể null khi chưa thống nhất. receiveMethod ban đầu sao chép từ yêu cầu được chọn; có thể cập nhật trên bàn giao nếu hai bên thống nhất thay đổi.

### 8.13. Feature 8 – Quản lý yêu cầu nhận đồ

**POST /api/posts/:id/requests**: Gửi yêu cầu nhận đồ (cần đăng nhập; US8.1–8.2)

`Request:`

`{`

  `"message": "Em đang cần áo khoác để sử dụng trong mùa đông.",`

  `"receiveMethod": "direct"`

`}`

`Response 201: { "request": ReceiveRequest }`

message tùy chọn, tối đa 1000 ký tự; receiveMethod bắt buộc, direct hoặc shipping. Backend kiểm tra bài tồn tại, vẫn available, không thuộc người gửi và người gửi chưa có yêu cầu pending, accepted hoặc rejected đối với bài này (đã bị từ chối thì không gửi lại cho bài đó; yêu cầu cancelled thì được gửi lại). Tạo yêu cầu pending, không đổi trạng thái bài. FE báo gửi thành công và cho theo dõi tại Yêu cầu đã gửi.

Lỗi: 400 (form sai, cho sửa lại), 401, 403 (bài của mình), 404, 409 (đã gửi, đã bị từ chối với bài này hoặc món đồ không còn available). Với 409 do đổi trạng thái, FE tải lại bài và ẩn nút xin nhận nếu không còn phù hợp.

`Ví dụ lỗi 409:`

`{ "message": "Món đồ không còn ở trạng thái có thể nhận" }`

**GET /api/users/me/requests**: Xem yêu cầu đã gửi và kết quả xét duyệt (cần đăng nhập; US8.3, US8.5)

Query tùy chọn: status, page, limit. Chỉ lấy yêu cầu của người dùng hiện tại.

`Response 200:`

`{`

  `"data": [`

    `{`

      `"id": 101,`

      `"post": {`

        `"id": 15,`

        `"title": "Áo khoác mùa đông",`

        `"imageUrl": "https://...",`

        `"status": "available"`

      `},`

      `"message": "Em đang cần áo khoác.",`

      `"receiveMethod": "direct",`

      `"status": "pending",`

      `"rejectionReason": null,`

      `"cancelledBy": null,`

      `"createdAt": "2026-11-20T08:00:00Z",`

      `"updatedAt": "2026-11-20T08:00:00Z"`

    `}`

  `],`

  `"pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }`

`}`

Lỗi: 400, 401\. FE cập nhật kết quả khi tải lại danh sách, không cần thông báo tự động ở Sprint 2\.

**PATCH /api/requests/:id/cancel**: Hủy yêu cầu đang chờ (cần đăng nhập; US8.4)

`Request: không cần body.`

`Response 200: { "request": ReceiveRequest }`

Chỉ người gửi được hủy yêu cầu pending. Chuyển yêu cầu thành cancelled, cancelledBy \= "requester"; không xóa bản ghi và không đổi trạng thái bài. Lỗi: 401, 403, 404, 409\.

### 8.14. Feature 9 – Quản lý xét duyệt nhận đồ

**GET /api/posts/:id/requests**: Xem danh sách yêu cầu của bài mình (cần đăng nhập; US9.1)

Luồng FE: Hồ sơ → Bài đăng của tôi → Chọn bài → Yêu cầu nhận đồ. Chỉ chủ bài được xem. Query tùy chọn: status, page, limit. Hiện người gửi, lời nhắn, hình thức nhận, trạng thái và lý do từ chối (nếu có).

`Response 200:`

`{`

  `"data": [`

    `{`

      `"id": 101,`

      `"postId": 15,`

      `"requester": { "id": 8, "fullName": "Nguyễn Văn B" },`

      `"message": "Em đang cần áo khoác.",`

      `"receiveMethod": "direct",`

      `"status": "pending",`

      `"rejectionReason": null,`

      `"cancelledBy": null,`

      `"createdAt": "2026-11-20T08:00:00Z",`

      `"updatedAt": "2026-11-20T08:00:00Z"`

    `}`

  `],`

  `"pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }`

`}`

Lỗi: 400, 401, 403, 404\. Quyết định Để sau không cần API cập nhật: giữ pending.

**PATCH /api/requests/:id/accept**: Chấp nhận yêu cầu (cần đăng nhập; US9.2)

`Request: không cần body.`

`Response 200: { "request": ReceiveRequest, "post": Post, "handover": Handover }`

Chỉ chủ bài được chấp nhận yêu cầu pending khi bài vẫn available và chưa có người được chọn. Trong cùng transaction: yêu cầu → accepted; bài → reserved; tạo handover pending với người nhận được chọn, sao chép receiveMethod; các yêu cầu khác tiếp tục pending. Nếu bài đã đổi trạng thái, trả 409 để FE báo trạng thái mới và tải lại danh sách.

Lỗi: 401, 403, 404, 409\.

**PATCH /api/requests/:id/reject**: Từ chối yêu cầu (cần đăng nhập; US9.3)

`Request (tùy chọn):`

`{ "reason": "Không phù hợp với điều kiện trao nhận" }`

`Response 200: { "request": ReceiveRequest }`

Chỉ chủ bài được từ chối yêu cầu pending; reason tối đa 1000 ký tự nếu gửi. Đổi status thành rejected, lưu rejectionReason; không thay đổi bài đăng. Người gửi thấy kết quả trong Yêu cầu đã gửi. Lỗi: 400, 401, 403, 404, 409\.

US9.4 – Hủy giữ đồ: dùng PATCH /api/handovers/:id/cancel tại mục 8.15; không tạo API unreserve riêng.

### 8.15. Feature 10 – Quản lý bàn giao nhận đồ

**GET /api/posts/:id/handover**: Xem thông tin bàn giao (cần đăng nhập; US10.1–10.3)

`Response 200: { "handover": Handover }`

Trả lượt bàn giao đang pending hoặc completed của bài; không trả lượt đã cancelled thay cho lượt đang thực hiện. Chỉ chủ bài và người nhận được chọn trong lượt đó được xem. Nếu chưa có lượt phù hợp trả 404\. Lỗi: 401, 403, 404\.

**GET /api/handovers/:id/contact**: Xem thông tin liên hệ của đối phương (cần đăng nhập; US10.1–10.2)

`Response 200:`

`{`

  `"contact": {`

    `"id": 8,`

    `"fullName": "Nguyễn Văn B",`

    `"email": "b@gmail.com",`

    `"phone": "0987654321",`

    `"address": "Cầu Giấy, Hà Nội"`

  `}`

`}`

Chỉ chủ bài và người nhận được chọn xem liên hệ của nhau khi handover pending; address là địa chỉ trong hồ sơ (null nếu chưa cập nhật), chủ bài dùng làm địa chỉ giao hàng khi receiveMethod \= shipping; không cung cấp cho người khác. Lỗi: 401, 403, 404; 409 nếu bàn giao không còn pending.

**PATCH /api/handovers/:id**: Ghi/cập nhật thông tin bàn giao (cần đăng nhập; US10.3)

`Request (chỉ gửi trường muốn đổi):`

`{`

  `"receiveMethod": "direct",`

  `"meetingTime": "2026-11-25T08:00:00Z",`

  `"meetingLocation": "Cổng trường Đại học Bách khoa Hà Nội"`

`}`

`Response 200: { "handover": Handover }`

Chỉ chủ bài được cập nhật khi handover pending. receiveMethod thuộc direct/shipping; meetingTime ISO 8601, nếu thay đổi thì không nằm trong quá khứ; meetingLocation nếu gửi thì không trống, tối đa 255 ký tự (đã ghi thì không đặt lại về null). Với direct là thời gian/địa điểm gặp; với shipping là thời gian dự kiến và địa chỉ giao hàng. Hai bên xem được thông tin; còn chờ hoặc đổi lịch thì cập nhật lại mà không đổi trạng thái. Lỗi: 400, 401, 403, 404, 409\.

**PATCH /api/handovers/:id/complete**: Xác nhận bàn giao thành công (cần đăng nhập; US10.4)

`Request: không cần body.`

`Response 200: { "handover": Handover, "post": Post }`

Chỉ chủ bài xác nhận sau khi trao trực tiếp hoặc người nhận đã nhận hàng. Điều kiện: handover pending, bài reserved, yêu cầu tương ứng accepted. Trong cùng transaction: bàn giao → completed, ghi completedAt từ server; bài → given; yêu cầu được chọn giữ accepted; tất cả yêu cầu còn pending → rejected, rejectionReason \= "Món đồ đã được trao". Lỗi: 401, 403, 404, 409\.

**PATCH /api/handovers/:id/cancel**: Hủy bàn giao / hủy giữ đồ (cần đăng nhập; US9.4)

`Request: không cần body.`

`Response 200: { "handover": Handover, "request": ReceiveRequest, "post": Post }`

Chủ bài hoặc người nhận được chọn được hủy khi handover pending, bài reserved và yêu cầu được chọn accepted. Trong cùng transaction: bàn giao → cancelled; yêu cầu được chọn → cancelled, cancelledBy là bên thực hiện hủy ("owner" hoặc "requester"); bài → available; các yêu cầu đang chờ khác giữ pending. Chủ bài có thể xét các yêu cầu đó và bài mở lại nhận yêu cầu mới. Lỗi: 401, 403, 404, 409\.

**GET /api/users/me/handovers**: Xem lịch sử trao nhận (cần đăng nhập; US10.5)

Query tùy chọn: role \= giver/receiver (không truyền thì cả hai), page, limit. Chỉ trả lượt completed liên quan người dùng hiện tại.

`Response 200:`

`{`

  `"data": [`

    `{`

      `"id": 201,`

      `"post": {`

        `"id": 15,`

        `"title": "Áo khoác mùa đông",`

        `"imageUrl": "https://..."`

      `},`

      `"role": "giver",`

      `"partner": { "id": 8, "fullName": "Nguyễn Văn B" },`

      `"completedAt": "2026-11-25T08:30:00Z"`

    `}`

  `],`

  `"pagination": { "page": 1, "limit": 12, "total": 1, "totalPages": 1 }`

`}`

Lỗi: 400, 401\.

### 8.16. Tổng hợp API Sprint 2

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

### 8.17. Luồng nghiệp vụ và chuyển đổi trạng thái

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

### 8.18. Database cần bổ sung

Giữ nguyên users, categories của Sprint 1\. Bảng posts thêm cột deleted\_at (timestamp, null \= đang hiển thị) để ẩn bài theo mục 8.17. Bổ sung hai bảng:

receive\_requests: id (PK), post\_id (FK posts.id), requester\_id (FK users.id), message, receive\_method, status, rejection\_reason, cancelled\_by, created\_at, updated\_at.

handovers: id (PK), request\_id (FK receive\_requests.id, UNIQUE), post\_id (FK posts.id), receive\_method, meeting\_time, meeting\_location, status, created\_at, updated\_at, completed\_at.

Một user gửi nhiều yêu cầu; một bài có nhiều yêu cầu và có thể có nhiều lượt bàn giao qua các lần hủy, nhưng chỉ tối đa một lượt đang thực hiện. Mỗi yêu cầu tạo tối đa một lượt bàn giao. post\_id của handovers phải khớp post\_id của yêu cầu. giverId lấy từ posts.owner\_id, receiverId lấy từ receive\_requests.requester\_id; không cần lưu trùng. receive\_method trên handovers là cách trao nhận đã thống nhất; trên receive\_requests là cách nhận lúc gửi yêu cầu.

Sprint 3 sẽ bổ sung thông báo, đánh giá, dashboard và quản trị; không nằm trong phạm vi các API trên.

