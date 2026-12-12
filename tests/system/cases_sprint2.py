"""Test case Sprint 2: hồ sơ (F6), yêu cầu nhận đồ (F8), xét duyệt (F9), bàn giao (F10)."""
from datetime import datetime, timedelta, timezone

from framework import PASSWORD, Ctx, case

FUTURE = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

# ================= F6 HỒ SƠ =================


@case("PRO-01", "US6.1", "Xem hồ sơ cá nhân",
      steps=["GET /api/users/me"], expected="200, có họ tên, email, SĐT, địa chỉ, vai trò; không có passwordHash")
def _(t: Ctx):
    u = t.user(phone="0987654321", address="Hà Đông")
    me = t.expect(t.get("/api/users/me", u), 200)["user"]
    t.check(me["phone"] == "0987654321" and me["address"] == "Hà Đông", str(me))
    t.check("passwordHash" not in me, "Lộ passwordHash")


@case("PRO-02", "US6.2", "Cập nhật một phần thông tin",
      steps=["PATCH /api/users/me {phone: 0911222333}"], expected="200, phone đổi, họ tên và email giữ nguyên")
def _(t: Ctx):
    u = t.user()
    me = t.expect(t.patch("/api/users/me", u, json={"phone": "0911222333"}), 200)["user"]
    t.check(me["phone"] == "0911222333" and me["fullName"] == u.full_name and me["email"] == u.email, str(me))


@case("PRO-03", "US6.2", "Xóa số điện thoại bằng chuỗi rỗng",
      pre="Tài khoản đang có SĐT",
      steps=["PATCH /api/users/me {phone: ''}"], expected="200, phone = null", priority="Thấp")
def _(t: Ctx):
    u = t.user(phone="0911222333")
    me = t.expect(t.patch("/api/users/me", u, json={"phone": ""}), 200)["user"]
    t.check(me["phone"] is None, str(me))


@case("PRO-04", "US6.2", "Cập nhật dữ liệu sai",
      steps=["PATCH /api/users/me {phone: 12ab}", "PATCH /api/users/me {fullName: null}"],
      expected="Cả hai 400, lỗi đúng trường", priority="Trung bình")
def _(t: Ctx):
    u = t.user()
    t.expect(t.patch("/api/users/me", u, json={"phone": "12ab"}), 400, error_field="phone")
    t.expect(t.patch("/api/users/me", u, json={"fullName": None}), 400, error_field="fullName")


@case("PRO-05", "US6.2", "Đổi sang email người khác đang dùng",
      steps=["PATCH /api/users/me {email: email của B}"], expected='409, "Email đã được sử dụng"')
def _(t: Ctx):
    a, b = t.user(), t.user()
    t.expect(t.patch("/api/users/me", a, json={"email": b.email}), 409, "Email đã được sử dụng")


@case("PRO-06", "US6.2", "Đổi email rồi đăng nhập bằng email mới",
      steps=["PATCH /api/users/me {email mới}", "POST /api/auth/login bằng email cũ", "POST /api/auth/login bằng email mới"],
      expected="Email cũ 401; email mới 200")
def _(t: Ctx):
    u = t.user()
    t.expect(t.patch("/api/users/me", u, json={"email": "doi-email-moi@example.com"}), 200)
    t.expect(t.post("/api/auth/login", json={"email": u.email, "password": PASSWORD}), 401)
    t.expect(t.post("/api/auth/login", json={"email": "doi-email-moi@example.com", "password": PASSWORD}), 200)


@case("PRO-07", "US6.3", "Xem bài đăng của mình, có lọc trạng thái",
      pre="Người A có 1 bài available và 1 bài reserved; người khác có bài riêng",
      steps=["GET /api/users/me/posts", "GET /api/users/me/posts?status=reserved"],
      expected="Lần 1: đúng 2 bài của A. Lần 2: chỉ bài reserved")
def _(t: Ctx):
    a = t.user()
    t.new_post(a)
    t.accepted(giver=a)
    t.new_post(t.user())
    data = t.expect(t.get("/api/users/me/posts", a), 200)["data"]
    t.check(len(data) == 2, f"Có {len(data)} bài")
    reserved = t.expect(t.get("/api/users/me/posts", a, params={"status": "reserved"}), 200)["data"]
    t.check(len(reserved) == 1 and reserved[0]["status"] == "reserved", str(reserved))


# ================= F8 YÊU CẦU NHẬN ĐỒ =================


@case("REQ-01", "US8.1, US8.2", "Gửi yêu cầu nhận đồ kèm lời nhắn",
      pre="Bài của A đang available; B đã đăng nhập",
      steps=["B: POST /api/posts/:id/requests {receiveMethod: direct, message}"],
      expected="201, status = pending, lưu đúng lời nhắn và hình thức nhận")
def _(t: Ctx):
    post = t.new_post(t.user())
    req = t.send_request(t.user(), post["id"], "shipping", "Mình cần cho em gái, cảm ơn bạn")
    t.check(req["status"] == "pending" and req["receiveMethod"] == "shipping"
            and req["message"] == "Mình cần cho em gái, cảm ơn bạn", str(req))


@case("REQ-02", "US8.1", "Gửi yêu cầu thiếu hình thức nhận",
      steps=["POST /api/posts/:id/requests {}"], expected='400, errors.receiveMethod = "Vui lòng chọn hình thức nhận"',
      priority="Trung bình")
def _(t: Ctx):
    post = t.new_post(t.user())
    body = t.expect(t.post(f"/api/posts/{post['id']}/requests", t.user(), json={}), 400, error_field="receiveMethod")
    t.check(body["errors"]["receiveMethod"] == "Vui lòng chọn hình thức nhận", str(body))


@case("REQ-03", "US8.2", "Lời nhắn dài quá 1000 ký tự",
      steps=["POST /api/posts/:id/requests với message 1001 ký tự"], expected="400, lỗi ở trường message",
      priority="Thấp")
def _(t: Ctx):
    post = t.new_post(t.user())
    t.expect(t.post(f"/api/posts/{post['id']}/requests", t.user(),
                    json={"receiveMethod": "direct", "message": "a" * 1001}), 400, error_field="message")


@case("REQ-04", "US8.1", "Xin nhận đồ của chính mình",
      steps=["Chủ bài gửi yêu cầu cho bài của mình"], expected='403, "Bạn không thể xin nhận món đồ của chính mình"',
      kind="Phân quyền")
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    t.expect(t.post(f"/api/posts/{post['id']}/requests", a, json={"receiveMethod": "direct"}), 403,
             "Bạn không thể xin nhận món đồ của chính mình")


@case("REQ-05", "US8.1", "Gửi yêu cầu lần hai khi yêu cầu cũ còn chờ",
      steps=["B gửi yêu cầu", "B gửi lại yêu cầu cho cùng bài"], expected='409, "Bạn đã gửi yêu cầu nhận món đồ này"')
def _(t: Ctx):
    post = t.new_post(t.user())
    b = t.user()
    t.send_request(b, post["id"])
    t.expect(t.post(f"/api/posts/{post['id']}/requests", b, json={"receiveMethod": "direct"}), 409,
             "Bạn đã gửi yêu cầu nhận món đồ này")


@case("REQ-06", "US8.1", "Gửi yêu cầu cho bài đang được giữ",
      steps=["Bài đã reserved cho B", "C gửi yêu cầu"], expected='409, "Món đồ không còn ở trạng thái có thể nhận"')
def _(t: Ctx):
    _, _, post, _, _ = t.accepted()
    t.expect(t.post(f"/api/posts/{post['id']}/requests", t.user(), json={"receiveMethod": "direct"}), 409,
             "Món đồ không còn ở trạng thái có thể nhận")


@case("REQ-07", "US8.1", "Gửi yêu cầu cho bài không tồn tại",
      steps=["POST /api/posts/999999/requests"], expected='404, "Không tìm thấy bài đăng"', priority="Thấp")
def _(t: Ctx):
    t.expect(t.post("/api/posts/999999/requests", t.user(), json={"receiveMethod": "direct"}), 404,
             "Không tìm thấy bài đăng")


@case("REQ-08", "US8.1", "Gửi lại sau khi bị từ chối",
      steps=["A từ chối yêu cầu của B", "B gửi lại yêu cầu"],
      expected='409, "Yêu cầu nhận món đồ này của bạn đã bị từ chối nên không gửi lại được"')
def _(t: Ctx):
    a, b = t.user(), t.user()
    post = t.new_post(a)
    req = t.send_request(b, post["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={}), 200)
    t.expect(t.post(f"/api/posts/{post['id']}/requests", b, json={"receiveMethod": "direct"}), 409,
             "Yêu cầu nhận món đồ này của bạn đã bị từ chối nên không gửi lại được")


@case("REQ-09", "US8.3, US8.5", "Xem yêu cầu đã gửi và kết quả xét duyệt",
      pre="B có 1 yêu cầu chờ và 1 yêu cầu bị từ chối kèm lý do",
      steps=["GET /api/users/me/requests", "GET /api/users/me/requests?status=rejected"],
      expected="Lần 1: 2 yêu cầu. Lần 2: 1 yêu cầu có rejectionReason đúng lý do")
def _(t: Ctx):
    a, b = t.user(), t.user()
    t.send_request(b, t.new_post(a)["id"])
    req = t.send_request(b, t.new_post(a)["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={"reason": "Đã hẹn bạn khác"}), 200)
    t.check(len(t.expect(t.get("/api/users/me/requests", b), 200)["data"]) == 2, "Sai số yêu cầu")
    rejected = t.expect(t.get("/api/users/me/requests", b, params={"status": "rejected"}), 200)["data"]
    t.check(len(rejected) == 1 and rejected[0]["rejectionReason"] == "Đã hẹn bạn khác", str(rejected))


@case("REQ-10", "US8.4", "Hủy yêu cầu đang chờ",
      steps=["B: PATCH /api/requests/:id/cancel"], expected="200, status = cancelled, cancelledBy = requester")
def _(t: Ctx):
    b = t.user()
    req = t.send_request(b, t.new_post(t.user())["id"])
    body = t.expect(t.patch(f"/api/requests/{req['id']}/cancel", b), 200)["request"]
    t.check(body["status"] == "cancelled" and body["cancelledBy"] == "requester", str(body))


@case("REQ-11", "US8.4", "Hủy yêu cầu của người khác",
      steps=["C hủy yêu cầu của B"], expected='403, "Bạn chỉ có thể hủy yêu cầu do mình gửi"', kind="Phân quyền")
def _(t: Ctx):
    req = t.send_request(t.user(), t.new_post(t.user())["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/cancel", t.user()), 403, "Bạn chỉ có thể hủy yêu cầu do mình gửi")


@case("REQ-12", "US8.4", "Hủy yêu cầu đã được chấp nhận",
      steps=["Yêu cầu của B đã accepted", "B: PATCH /api/requests/:id/cancel"],
      expected='409, "Chỉ hủy được yêu cầu đang chờ duyệt" (muốn thôi thì hủy bàn giao)')
def _(t: Ctx):
    _, b, _, req, _ = t.accepted()
    t.expect(t.patch(f"/api/requests/{req['id']}/cancel", b), 409, "Chỉ hủy được yêu cầu đang chờ duyệt")


@case("REQ-13", "US8.1, US8.4", "Gửi lại sau khi tự hủy",
      steps=["B hủy yêu cầu", "B gửi yêu cầu mới cho cùng bài"], expected="201, yêu cầu mới ở trạng thái pending",
      priority="Trung bình")
def _(t: Ctx):
    b = t.user()
    post = t.new_post(t.user())
    req = t.send_request(b, post["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/cancel", b), 200)
    t.check(t.send_request(b, post["id"])["status"] == "pending", "Không gửi lại được")


# ================= F9 XÉT DUYỆT =================


@case("APR-01", "US9.1", "Chủ bài xem danh sách yêu cầu của bài",
      pre="Bài của A có 2 yêu cầu của B và C",
      steps=["A: GET /api/posts/:id/requests"], expected="200, đủ 2 yêu cầu kèm lời nhắn, không có SĐT/email người gửi")
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    t.send_request(t.user(), post["id"], message="Lời nhắn B")
    t.send_request(t.user(), post["id"])
    data = t.expect(t.get(f"/api/posts/{post['id']}/requests", a), 200)["data"]
    t.check(len(data) == 2 and "Lời nhắn B" in [r["message"] for r in data], str(data))
    t.check(all("phone" not in r["requester"] and "email" not in r["requester"] for r in data), "Lộ liên hệ")


@case("APR-02", "US9.1", "Người khác xem yêu cầu của bài",
      steps=["B: GET /api/posts/:id/requests (bài của A)"],
      expected='403, "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này"', kind="Phân quyền")
def _(t: Ctx):
    post = t.new_post(t.user())
    t.expect(t.get(f"/api/posts/{post['id']}/requests", t.user()), 403,
             "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này")


@case("APR-03", "US9.2", "Chấp nhận một yêu cầu",
      pre="Bài có yêu cầu của B và C",
      steps=["A: PATCH /api/requests/:id/accept (yêu cầu của B)"],
      expected="200; yêu cầu B accepted; bài reserved; tạo bàn giao pending; yêu cầu C vẫn pending")
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    rb = t.send_request(t.user(), post["id"])
    rc = t.send_request(t.user(), post["id"])
    body = t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)
    t.check(body["request"]["status"] == "accepted" and body["post"]["status"] == "reserved"
            and body["handover"]["status"] == "pending", str(body))
    st = t.db.execute("SELECT status FROM receive_requests WHERE id = %s", (rc["id"],)).fetchone()["status"]
    t.check(st == "pending", f"Yêu cầu C: {st}")


@case("APR-04", "US9.2", "Chấp nhận yêu cầu thứ hai khi bài đã giữ",
      steps=["A chấp nhận yêu cầu B", "A chấp nhận tiếp yêu cầu C"],
      expected='409, "Món đồ không còn ở trạng thái có thể nhận"')
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    rb = t.send_request(t.user(), post["id"])
    rc = t.send_request(t.user(), post["id"])
    t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)
    t.expect(t.patch(f"/api/requests/{rc['id']}/accept", a), 409, "Món đồ không còn ở trạng thái có thể nhận")


@case("APR-05", "US9.2", "Người không phải chủ bài chấp nhận yêu cầu",
      steps=["C: PATCH /api/requests/:id/accept (bài của A)"], expected="403", kind="Phân quyền")
def _(t: Ctx):
    req = t.send_request(t.user(), t.new_post(t.user())["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/accept", t.user()), 403,
             "Chỉ chủ bài được xem và xét duyệt yêu cầu của bài này")


@case("APR-06", "US9.3", "Từ chối yêu cầu kèm lý do",
      steps=["A: PATCH /api/requests/:id/reject {reason}"], expected="200, status = rejected, rejectionReason đúng")
def _(t: Ctx):
    a = t.user()
    req = t.send_request(t.user(), t.new_post(a)["id"])
    body = t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={"reason": "Đồ đã hẹn người quen"}), 200)
    t.check(body["request"]["status"] == "rejected"
            and body["request"]["rejectionReason"] == "Đồ đã hẹn người quen", str(body))


@case("APR-07", "US9.3", "Từ chối yêu cầu đã xử lý",
      steps=["A từ chối yêu cầu", "A từ chối lại lần nữa"], expected='409, "Yêu cầu này không còn ở trạng thái chờ duyệt"',
      priority="Trung bình")
def _(t: Ctx):
    a = t.user()
    req = t.send_request(t.user(), t.new_post(a)["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={}), 200)
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={}), 409, "Yêu cầu này không còn ở trạng thái chờ duyệt")


@case("APR-08", "US9.2", "Xét duyệt yêu cầu không tồn tại",
      steps=["PATCH /api/requests/999999/accept"], expected='404, "Không tìm thấy yêu cầu nhận đồ"', priority="Thấp")
def _(t: Ctx):
    t.expect(t.patch("/api/requests/999999/accept", t.user()), 404, "Không tìm thấy yêu cầu nhận đồ")


@case("APR-09", "US9.4", "Người cho hủy việc giữ đồ",
      steps=["A: PATCH /api/handovers/:id/cancel"],
      expected="200; bàn giao cancelled; yêu cầu B cancelled (cancelledBy = owner); bài về available")
def _(t: Ctx):
    a, _, _, _, ho = t.accepted()
    body = t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", a), 200)
    t.check(body["handover"]["status"] == "cancelled" and body["request"]["status"] == "cancelled"
            and body["request"]["cancelledBy"] == "owner" and body["post"]["status"] == "available", str(body))


@case("APR-10", "US9.4", "Hủy bàn giao xong, chấp nhận người khác",
      pre="Bài có yêu cầu của B (đã chấp nhận) và C (đang chờ)",
      steps=["A hủy bàn giao với B", "A chấp nhận yêu cầu C"], expected="200, bàn giao mới cho C ở trạng thái pending")
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    rb = t.send_request(t.user(), post["id"])
    rc = t.send_request(t.user(), post["id"])
    ho = t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)["handover"]
    t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", a), 200)
    t.check(t.expect(t.patch(f"/api/requests/{rc['id']}/accept", a), 200)["handover"]["status"] == "pending",
            "Không tạo được bàn giao mới")


# ================= F10 BÀN GIAO =================


@case("HO-01", "US10.3", "Hai bên xem lượt bàn giao của bài",
      steps=["A và B: GET /api/posts/:id/handover"], expected="Cả hai 200, cùng một lượt bàn giao pending")
def _(t: Ctx):
    a, b, post, _, ho = t.accepted()
    for who in (a, b):
        t.check(t.expect(t.get(f"/api/posts/{post['id']}/handover", who), 200)["handover"]["id"] == ho["id"], "Sai lượt")


@case("HO-02", "US10.3", "Người ngoài xem lượt bàn giao",
      steps=["C: GET /api/posts/:id/handover"],
      expected='403, "Chỉ chủ bài và người nhận được chọn mới xem được lượt bàn giao này"', kind="Phân quyền")
def _(t: Ctx):
    _, _, post, _, _ = t.accepted()
    t.expect(t.get(f"/api/posts/{post['id']}/handover", t.user()), 403,
             "Chỉ chủ bài và người nhận được chọn mới xem được lượt bàn giao này")


@case("HO-03", "US10.3", "Xem bàn giao của bài chưa chấp nhận ai",
      steps=["A: GET /api/posts/:id/handover (bài chưa có bàn giao)"], expected='404, "Bài đăng này chưa có lượt bàn giao"',
      priority="Thấp")
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    t.expect(t.get(f"/api/posts/{post['id']}/handover", a), 404, "Bài đăng này chưa có lượt bàn giao")


@case("HO-04", "US10.1, US10.2", "Hai bên xem liên hệ của nhau",
      pre="A (có SĐT) cho, B (có SĐT) nhận",
      steps=["A: GET /api/handovers/:id/contact", "B: GET /api/handovers/:id/contact"],
      expected="A thấy email, SĐT của B; B thấy email, SĐT của A")
def _(t: Ctx):
    a = t.user("Người Cho", phone="0911000001")
    b = t.user("Người Nhận", phone="0911000002")
    _, _, _, _, ho = t.accepted(a, b)
    ca = t.expect(t.get(f"/api/handovers/{ho['id']}/contact", a), 200)["contact"]
    cb = t.expect(t.get(f"/api/handovers/{ho['id']}/contact", b), 200)["contact"]
    t.check(ca["email"] == b.email and ca["phone"] == "0911000002", str(ca))
    t.check(cb["email"] == a.email and cb["phone"] == "0911000001", str(cb))


@case("HO-05", "US10.1", "Người ngoài xem liên hệ",
      steps=["C: GET /api/handovers/:id/contact"], expected="403, không lộ liên hệ", kind="Bảo mật")
def _(t: Ctx):
    _, _, _, _, ho = t.accepted()
    t.expect(t.get(f"/api/handovers/{ho['id']}/contact", t.user()), 403)


@case("HO-06", "US10.3", "Người cho cập nhật thời gian, địa điểm",
      steps=["A: PATCH /api/handovers/:id {meetingTime (tương lai, có múi giờ), meetingLocation}"],
      expected="200, lưu đúng thời gian và địa điểm")
def _(t: Ctx):
    a, _, _, _, ho = t.accepted()
    body = t.expect(t.patch(f"/api/handovers/{ho['id']}", a,
                            json={"meetingTime": FUTURE, "meetingLocation": "Cổng Parabol, ĐH Bách khoa"}), 200)
    t.check(body["handover"]["meetingLocation"] == "Cổng Parabol, ĐH Bách khoa"
            and body["handover"]["meetingTime"], str(body))


@case("HO-07", "US10.3", "Người nhận cập nhật thông tin bàn giao",
      steps=["B: PATCH /api/handovers/:id"], expected='403, "Chỉ chủ bài được cập nhật thông tin bàn giao"',
      kind="Phân quyền")
def _(t: Ctx):
    _, b, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/handovers/{ho['id']}", b, json={"meetingLocation": "Nhà B"}), 403,
             "Chỉ chủ bài được cập nhật thông tin bàn giao")


@case("HO-08", "US10.3", "Thời gian hẹn ở quá khứ hoặc thiếu múi giờ",
      steps=["PATCH {meetingTime: 2020-01-01T08:00:00Z}", "PATCH {meetingTime: 2030-01-01T08:00:00}"],
      expected='Cả hai 400 ở trường meetingTime: "Thời gian không được ở trong quá khứ" / yêu cầu ISO 8601 có múi giờ',
      priority="Trung bình")
def _(t: Ctx):
    a, _, _, _, ho = t.accepted()
    b1 = t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingTime": "2020-01-01T08:00:00Z"}), 400,
                  error_field="meetingTime")
    t.check(b1["errors"]["meetingTime"] == "Thời gian không được ở trong quá khứ", str(b1))
    t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingTime": "2030-01-01T08:00:00"}), 400,
             error_field="meetingTime")


@case("HO-09", "US10.3", "Xóa địa điểm đã ghi bằng null",
      steps=["PATCH /api/handovers/:id {meetingLocation: null}"], expected="400 (đã ghi thì không đặt lại về null)",
      priority="Thấp")
def _(t: Ctx):
    a, _, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingLocation": None}), 400,
             error_field="meetingLocation")


@case("HO-10", "US10.4", "Xác nhận đã bàn giao",
      pre="Bài còn yêu cầu của C đang chờ",
      steps=["A: PATCH /api/handovers/:id/complete"],
      expected='200; bàn giao completed; bài given; yêu cầu của C tự bị từ chối với lý do "Món đồ đã được trao"')
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    rb = t.send_request(t.user(), post["id"])
    rc = t.send_request(t.user(), post["id"])
    ho = t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)["handover"]
    body = t.expect(t.patch(f"/api/handovers/{ho['id']}/complete", a), 200)
    t.check(body["handover"]["status"] == "completed" and body["post"]["status"] == "given", str(body))
    row = t.db.execute("SELECT status, rejection_reason FROM receive_requests WHERE id = %s", (rc["id"],)).fetchone()
    t.check(row["status"] == "rejected" and row["rejection_reason"] == "Món đồ đã được trao", str(row))


@case("HO-11", "US10.4", "Người nhận tự xác nhận đã bàn giao",
      steps=["B: PATCH /api/handovers/:id/complete"], expected='403, "Chỉ chủ bài được xác nhận đã bàn giao"',
      kind="Phân quyền")
def _(t: Ctx):
    _, b, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/handovers/{ho['id']}/complete", b), 403, "Chỉ chủ bài được xác nhận đã bàn giao")


@case("HO-12", "US10.4, US9.4", "Thao tác trên bàn giao đã kết thúc",
      steps=["A xác nhận hoàn thành", "A xác nhận lại", "B hủy bàn giao"],
      expected='Cả hai lần sau 409, "Lượt bàn giao không còn ở trạng thái chờ bàn giao"')
def _(t: Ctx):
    a, b, _, _, ho = t.completed()
    t.expect(t.patch(f"/api/handovers/{ho['id']}/complete", a), 409, "Lượt bàn giao không còn ở trạng thái chờ bàn giao")
    t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", b), 409, "Lượt bàn giao không còn ở trạng thái chờ bàn giao")


@case("HO-13", "US9.4", "Người ngoài hủy bàn giao",
      steps=["C: PATCH /api/handovers/:id/cancel"],
      expected='403, "Chỉ chủ bài và người nhận được chọn mới hủy được lượt bàn giao này"', kind="Phân quyền")
def _(t: Ctx):
    _, _, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", t.user()), 403,
             "Chỉ chủ bài và người nhận được chọn mới hủy được lượt bàn giao này")


@case("HO-14", "US9.4", "Người nhận hủy bàn giao",
      steps=["B: PATCH /api/handovers/:id/cancel"], expected="200, cancelledBy = requester, bài về available",
      priority="Trung bình")
def _(t: Ctx):
    _, b, _, _, ho = t.accepted()
    body = t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", b), 200)
    t.check(body["request"]["cancelledBy"] == "requester" and body["post"]["status"] == "available", str(body))


@case("HO-15", "US10.5", "Xem lịch sử trao nhận theo vai trò",
      pre="A đã cho 1 món (hoàn thành), đã nhận 1 món (hoàn thành); 1 lượt khác của A đang chờ",
      steps=["A: GET /api/users/me/handovers", "?role=giver", "?role=receiver"],
      expected="Lần 1: 2 lượt (chỉ lượt completed). role=giver: 1 lượt; role=receiver: 1 lượt, có partner đúng")
def _(t: Ctx):
    a = t.user()
    b = t.user("Đối Tác B")
    t.completed(giver=a, receiver=b)
    t.completed(giver=t.user(), receiver=a)
    t.accepted(giver=a)
    t.check(len(t.expect(t.get("/api/users/me/handovers", a), 200)["data"]) == 2, "Sai tổng số lượt")
    giver = t.expect(t.get("/api/users/me/handovers", a, params={"role": "giver"}), 200)["data"]
    t.check(len(giver) == 1 and giver[0]["partner"]["id"] == b.id and giver[0]["role"] == "giver", str(giver))
    t.check(len(t.expect(t.get("/api/users/me/handovers", a, params={"role": "receiver"}), 200)["data"]) == 1,
            "Sai số lượt nhận")


@case("HO-16", "US10.3", "Lượt bàn giao không tồn tại",
      steps=["GET /api/handovers/999999/contact"], expected='404, "Không tìm thấy lượt bàn giao"', priority="Thấp")
def _(t: Ctx):
    t.expect(t.get("/api/handovers/999999/contact", t.user()), 404, "Không tìm thấy lượt bàn giao")
