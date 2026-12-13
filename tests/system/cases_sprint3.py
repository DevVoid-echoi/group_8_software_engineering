"""Test case Sprint 3: thông báo (F11), đánh giá (F12), quản trị (F14)."""
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import psycopg

from framework import PASSWORD, Ctx, case

# ================= F11 THÔNG BÁO =================


@case("NOTI-01", "US11.1", "Chủ bài nhận thông báo khi có yêu cầu mới",
      steps=["B gửi yêu cầu cho bài của A", "A: GET /api/users/me/notifications"],
      expected='Có thông báo request_received, nội dung "<tên B> muốn nhận "<tên bài>"", chưa đọc')
def _(t: Ctx):
    a, b = t.user(), t.user("Bình Gửi")
    post = t.new_post(a)
    t.send_request(b, post["id"])
    n = t.notifications(a)[0]
    t.check(n["type"] == "request_received" and n["message"] == f'Bình Gửi muốn nhận "{post["title"]}"'
            and n["isRead"] is False and n["postId"] == post["id"], str(n))


@case("NOTI-02", "US11.2", "Người gửi nhận thông báo được chấp nhận",
      steps=["A chấp nhận yêu cầu của B", "B xem thông báo"],
      expected='request_accepted: "Yêu cầu nhận "<tên bài>" của bạn đã được chấp nhận", có handoverId')
def _(t: Ctx):
    _, b, post, _, ho = t.accepted()
    n = t.notifications(b)[0]
    t.check(n["type"] == "request_accepted" and n["handoverId"] == ho["id"]
            and n["message"] == f'Yêu cầu nhận "{post["title"]}" của bạn đã được chấp nhận', str(n))


@case("NOTI-03", "US11.2", "Người gửi nhận thông báo bị từ chối kèm lý do",
      steps=["A từ chối yêu cầu của B với lý do", "B xem thông báo"],
      expected='request_rejected: "Yêu cầu nhận "<tên bài>" đã bị từ chối. Lý do: <lý do>"')
def _(t: Ctx):
    a, b = t.user(), t.user()
    post = t.new_post(a)
    req = t.send_request(b, post["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={"reason": "Đã cho người khác"}), 200)
    n = t.notifications(b)[0]
    t.check(n["type"] == "request_rejected"
            and n["message"] == f'Yêu cầu nhận "{post["title"]}" đã bị từ chối. Lý do: Đã cho người khác', str(n))


@case("NOTI-04", "US11.3", "Người nhận được báo khi thông tin bàn giao đổi",
      steps=["A cập nhật địa điểm bàn giao", "B xem thông báo"],
      expected="handover_updated, nội dung có địa điểm mới; A không tự nhận thông báo của mình")
def _(t: Ctx):
    a, b, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingLocation": "Thư viện Tạ Quang Bửu"}), 200)
    n = t.notifications(b)[0]
    t.check(n["type"] == "handover_updated" and "Thư viện Tạ Quang Bửu" in n["message"], str(n))
    t.check("handover_updated" not in t.notification_types(a), "Người thao tác tự nhận thông báo")


@case("NOTI-05", "US11.7", "Thông báo khi bàn giao hoàn thành",
      steps=["A xác nhận đã bàn giao", "B xem thông báo"],
      expected='handover_completed: "Bàn giao "<tên bài>" đã hoàn thành. Hãy đánh giá người cho!"')
def _(t: Ctx):
    _, b, post, _, _ = t.completed()
    n = t.notifications(b)[0]
    t.check(n["type"] == "handover_completed"
            and n["message"] == f'Bàn giao "{post["title"]}" đã hoàn thành. Hãy đánh giá người cho!', str(n))


@case("NOTI-06", "US11.7", "Thông báo khi bàn giao bị hủy",
      steps=["B hủy bàn giao", "A xem thông báo"],
      expected='handover_cancelled: "<tên B> đã hủy bàn giao "<tên bài>""')
def _(t: Ctx):
    a, b = t.user(), t.user("Người Nhận Hủy")
    _, _, post, _, ho = t.accepted(a, b)
    t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", b), 200)
    n = t.notifications(a)[0]
    t.check(n["type"] == "handover_cancelled"
            and n["message"] == f'Người Nhận Hủy đã hủy bàn giao "{post["title"]}"', str(n))


@case("NOTI-07", "US11.8", "Chủ bài được báo khi yêu cầu bị hủy",
      steps=["B hủy yêu cầu đang chờ", "A xem thông báo"],
      expected='request_cancelled: "<tên B> đã hủy yêu cầu nhận "<tên bài>""')
def _(t: Ctx):
    a, b = t.user(), t.user("Bé Hủy")
    post = t.new_post(a)
    req = t.send_request(b, post["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/cancel", b), 200)
    n = t.notifications(a)[0]
    t.check(n["type"] == "request_cancelled" and n["message"] == f'Bé Hủy đã hủy yêu cầu nhận "{post["title"]}"', str(n))


@case("NOTI-08", "US11.2", "Yêu cầu còn chờ bị từ chối tự động khi đồ đã trao",
      pre="Bài có yêu cầu của B (được chấp nhận) và C (đang chờ)",
      steps=["A xác nhận đã bàn giao cho B", "C xem thông báo"],
      expected='C nhận request_rejected với lý do "Món đồ đã được trao"')
def _(t: Ctx):
    a, c = t.user(), t.user()
    post = t.new_post(a)
    rb = t.send_request(t.user(), post["id"])
    t.send_request(c, post["id"])
    ho = t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)["handover"]
    t.expect(t.patch(f"/api/handovers/{ho['id']}/complete", a), 200)
    n = t.notifications(c)[0]
    t.check(n["type"] == "request_rejected" and n["message"].endswith("Lý do: Món đồ đã được trao"), str(n))


@case("NOTI-09", "US11.4", "Xem danh sách, số chưa đọc và lọc theo đã đọc",
      pre="B có 2 thông báo chưa đọc",
      steps=["B: GET /api/users/me/notifications", "GET /api/users/me/notifications/unread-count",
             "GET /api/users/me/notifications?isRead=false"],
      expected="Danh sách mới nhất trước, unreadCount = 2 ở cả hai API; lọc isRead=false trả đúng 2")
def _(t: Ctx):
    a, b = t.user(), t.user()
    _, _, _, _, ho = t.accepted(a, b)
    t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingLocation": "Cổng trường"}), 200)
    body = t.expect(t.get("/api/users/me/notifications", b), 200)
    t.check(body["unreadCount"] == 2 and body["data"][0]["type"] == "handover_updated", str(body))
    t.check(t.expect(t.get("/api/users/me/notifications/unread-count", b), 200)["unreadCount"] == 2, "Sai số chưa đọc")
    t.check(len(t.notifications(b, isRead="false")) == 2, "Lọc chưa đọc sai")


@case("NOTI-10", "US11.5, US11.6", "Đánh dấu một thông báo đã đọc",
      steps=["B: PATCH /api/notifications/:id/read", "GET unread-count"],
      expected="200, isRead = true, có readAt; số chưa đọc giảm 1")
def _(t: Ctx):
    _, b, _, _, _ = t.accepted()
    n = t.notifications(b)[0]
    body = t.expect(t.patch(f"/api/notifications/{n['id']}/read", b), 200)["notification"]
    t.check(body["isRead"] is True and body["readAt"], str(body))
    t.check(t.expect(t.get("/api/users/me/notifications/unread-count", b), 200)["unreadCount"] == 0, "Chưa giảm")


@case("NOTI-11", "US11.5", "Đánh dấu tất cả đã đọc",
      pre="B có 2 thông báo chưa đọc",
      steps=["B: PATCH /api/notifications/read-all"], expected="200, updated = 2, số chưa đọc về 0")
def _(t: Ctx):
    a, b = t.user(), t.user()
    _, _, _, _, ho = t.accepted(a, b)
    t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingLocation": "Cổng trường"}), 200)
    t.check(t.expect(t.patch("/api/notifications/read-all", b), 200)["updated"] == 2, "Sai số cập nhật")
    t.check(t.expect(t.get("/api/users/me/notifications/unread-count", b), 200)["unreadCount"] == 0, "Còn chưa đọc")


@case("NOTI-12", "US11.5", "Đánh dấu thông báo của người khác",
      steps=["C: PATCH /api/notifications/:id/read (thông báo của B)"],
      expected='403, "Bạn không có quyền thao tác với thông báo này"', kind="Phân quyền")
def _(t: Ctx):
    _, b, _, _, _ = t.accepted()
    n = t.notifications(b)[0]
    t.expect(t.patch(f"/api/notifications/{n['id']}/read", t.user()), 403, "Bạn không có quyền thao tác với thông báo này")


@case("NOTI-13", "US11.5", "Thông báo không tồn tại và tham số lọc sai",
      steps=["PATCH /api/notifications/999999/read", "GET /api/users/me/notifications?isRead=abc"],
      expected='404 "Không tìm thấy thông báo"; 400 "isRead phải là true hoặc false"', priority="Thấp")
def _(t: Ctx):
    u = t.user()
    t.expect(t.patch("/api/notifications/999999/read", u), 404, "Không tìm thấy thông báo")
    t.expect(t.get("/api/users/me/notifications", u, params={"isRead": "abc"}), 400)


@case("NOTI-14", "US11.4", "Xem thông báo khi chưa đăng nhập",
      steps=["GET /api/users/me/notifications không token"], expected="401", kind="Phân quyền", priority="Trung bình")
def _(t: Ctx):
    t.expect(t.get("/api/users/me/notifications"), 401)


@case("NOTI-15", "US11.3", "Giờ hẹn trong thông báo đổi bàn giao là giờ Việt Nam (BUG-02)",
      pre="Server chạy múi giờ UTC, như máy chủ cloud, Docker, CI (bộ chạy tự giả lập trên macOS, Linux)",
      steps=["A đặt lịch bàn giao 06:30 sáng giờ Việt Nam (giờ UTC là 23:30 hôm trước)", "B xem thông báo"],
      expected='handover_updated ghi "06:30 <ngày theo giờ Việt Nam>", không ghi "23:30 <hôm trước>"')
def _(t: Ctx):
    vn = timezone(timedelta(hours=7))
    meeting = (datetime.now(vn) + timedelta(days=30)).replace(hour=6, minute=30, second=0, microsecond=0)
    old_tz = os.environ.get("TZ")
    if hasattr(time, "tzset"):
        os.environ["TZ"] = "UTC"
        time.tzset()
    try:
        a, b, _, _, ho = t.accepted()
        t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingTime": meeting.isoformat()}), 200)
        n = t.notifications(b)[0]
    finally:
        if hasattr(time, "tzset"):
            if old_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old_tz
            time.tzset()
    t.check(n["type"] == "handover_updated" and f"{meeting:%H:%M %d/%m/%Y}" in n["message"], n["message"])


# ================= F12 ĐÁNH GIÁ =================


@case("RVW-01", "US12.1", "Người nhận đánh giá người cho",
      pre="Bàn giao A → B đã hoàn thành",
      steps=["B: POST /api/handovers/:id/reviews {rating: 5, comment}"],
      expected="201, reviewee là A, revieweeRole = giver; A nhận thông báo review_received")
def _(t: Ctx):
    a, b, _, _, ho = t.completed()
    r = t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5, "comment": "Rất nhiệt tình"}),
                 201)["review"]
    t.check(r["reviewee"]["id"] == a.id and r["revieweeRole"] == "giver" and r["rating"] == 5, str(r))
    t.check(t.notifications(a)[0]["type"] == "review_received", "Thiếu thông báo")


@case("RVW-02", "US12.2", "Người cho đánh giá người nhận",
      steps=["A: POST /api/handovers/:id/reviews {rating: 4}"], expected="201, reviewee là B, revieweeRole = receiver")
def _(t: Ctx):
    a, b, _, _, ho = t.completed()
    r = t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", a, json={"rating": 4}), 201)["review"]
    t.check(r["reviewee"]["id"] == b.id and r["revieweeRole"] == "receiver" and r["comment"] is None, str(r))


@case("RVW-03", "US12.1", "Đánh giá khi bàn giao chưa kết thúc",
      steps=["B đánh giá lượt bàn giao đang pending"],
      expected='409, "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy"')
def _(t: Ctx):
    _, b, _, _, ho = t.accepted()
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5}), 409,
             "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy")


@case("RVW-04", "US12.1", "Đánh giá sau khi bàn giao bị hủy",
      steps=["B hủy bàn giao", "A đánh giá B 2 sao"], expected="201 (lượt đã hủy vẫn được đánh giá)",
      priority="Trung bình")
def _(t: Ctx):
    a, b, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", b), 200)
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", a, json={"rating": 2, "comment": "Hủy sát giờ"}), 201)


@case("RVW-05", "US12.1", "Người ngoài đánh giá lượt trao nhận",
      steps=["C: POST /api/handovers/:id/reviews"],
      expected='403, "Chỉ người cho và người nhận của lượt trao nhận này mới được đánh giá"', kind="Phân quyền")
def _(t: Ctx):
    _, _, _, _, ho = t.completed()
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", t.user(), json={"rating": 5}), 403,
             "Chỉ người cho và người nhận của lượt trao nhận này mới được đánh giá")


@case("RVW-06", "US12.1", "Đánh giá hai lần cùng một lượt",
      steps=["B đánh giá", "B đánh giá lại"], expected='409, "Bạn đã đánh giá lượt trao nhận này"')
def _(t: Ctx):
    _, b, _, _, ho = t.completed()
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5}), 201)
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 1}), 409, "Bạn đã đánh giá lượt trao nhận này")


@case("RVW-07", "US12.1", "Số sao ngoài khoảng 1–5 hoặc sai kiểu",
      steps=["rating = 0", "rating = 6", 'rating = "5"', "rating = 4.5"],
      expected='Cả 4 lần 400, errors.rating = "Số sao phải là số nguyên từ 1 đến 5"', priority="Trung bình")
def _(t: Ctx):
    _, b, _, _, ho = t.completed()
    for bad in (0, 6, "5", 4.5):
        body = t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": bad}), 400, error_field="rating")
        t.check(body["errors"]["rating"] == "Số sao phải là số nguyên từ 1 đến 5", f"{bad}: {body}")


@case("RVW-08", "US12.1", "Nhận xét dài quá 1000 ký tự",
      steps=["comment 1001 ký tự"], expected="400, lỗi ở trường comment", priority="Thấp")
def _(t: Ctx):
    _, b, _, _, ho = t.completed()
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5, "comment": "a" * 1001}), 400,
             error_field="comment")


@case("RVW-09", "US12.5", "Danh sách chờ đánh giá",
      steps=["B: GET /api/users/me/reviews/pending", "B đánh giá", "Xem lại danh sách chờ"],
      expected="Lần 1 có lượt vừa xong (partner = A, role = receiver); sau khi đánh giá thì lượt đó biến mất")
def _(t: Ctx):
    a, b, _, _, ho = t.completed()
    data = t.expect(t.get("/api/users/me/reviews/pending", b), 200)["data"]
    t.check(len(data) == 1 and data[0]["handoverId"] == ho["id"] and data[0]["partner"]["id"] == a.id
            and data[0]["role"] == "receiver", str(data))
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5}), 201)
    t.check(t.expect(t.get("/api/users/me/reviews/pending", b), 200)["data"] == [], "Vẫn còn trong danh sách chờ")


@case("RVW-10", "US12.4", "Xem lại đánh giá đã gửi",
      steps=["B đánh giá A", "B: GET /api/users/me/reviews"], expected="200, có đánh giá vừa gửi với đúng số sao và nhận xét")
def _(t: Ctx):
    _, b, _, _, ho = t.completed()
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 3, "comment": "Ổn"}), 201)
    data = t.expect(t.get("/api/users/me/reviews", b), 200)["data"]
    t.check(len(data) == 1 and data[0]["rating"] == 3 and data[0]["comment"] == "Ổn", str(data))


@case("RVW-11", "US12.3", "Xem hồ sơ công khai và điểm trung bình",
      pre="A được đánh giá 5 sao (vai người cho) và 4 sao (vai người nhận)",
      steps=["C: GET /api/users/:idA"],
      expected="200; average = 4.5, count = 2, distribution đúng; givenCount = 1, receivedCount = 1; không có email, SĐT, địa chỉ")
def _(t: Ctx):
    a = t.user("Người Được Xem", phone="0912345678")
    _, b, _, _, h1 = t.completed(giver=a)
    t.expect(t.post(f"/api/handovers/{h1['id']}/reviews", b, json={"rating": 5}), 201)
    g, _, _, _, h2 = t.completed(receiver=a)
    t.expect(t.post(f"/api/handovers/{h2['id']}/reviews", g, json={"rating": 4}), 201)
    u = t.expect(t.get(f"/api/users/{a.id}", t.user()), 200)["user"]
    t.check(u["rating"]["average"] == 4.5 and u["rating"]["count"] == 2
            and u["rating"]["distribution"]["5"] == 1 and u["rating"]["distribution"]["4"] == 1, str(u))
    t.check(u["givenCount"] == 1 and u["receivedCount"] == 1, str(u))
    t.check(not {"email", "phone", "address"} & set(u), "Lộ thông tin riêng")


@case("RVW-12", "US12.3", "Lọc đánh giá nhận được theo vai trò và số sao",
      steps=["GET /api/users/:idA/reviews?role=giver", "?rating=4"], expected="Mỗi lần chỉ trả đánh giá khớp điều kiện")
def _(t: Ctx):
    a = t.user()
    _, b, _, _, h1 = t.completed(giver=a)
    t.expect(t.post(f"/api/handovers/{h1['id']}/reviews", b, json={"rating": 5}), 201)
    g, _, _, _, h2 = t.completed(receiver=a)
    t.expect(t.post(f"/api/handovers/{h2['id']}/reviews", g, json={"rating": 4}), 201)
    viewer = t.user()
    giver = t.expect(t.get(f"/api/users/{a.id}/reviews", viewer, params={"role": "giver"}), 200)["data"]
    t.check(len(giver) == 1 and giver[0]["rating"] == 5, str(giver))
    four = t.expect(t.get(f"/api/users/{a.id}/reviews", viewer, params={"rating": 4}), 200)["data"]
    t.check(len(four) == 1 and four[0]["revieweeRole"] == "receiver", str(four))


@case("RVW-13", "US12.3", "Hồ sơ người dùng không tồn tại",
      steps=["GET /api/users/999999", "GET /api/users/0"], expected='Cả hai 404 "Không tìm thấy người dùng"',
      priority="Thấp")
def _(t: Ctx):
    u = t.user()
    t.expect(t.get("/api/users/999999", u), 404, "Không tìm thấy người dùng")
    t.expect(t.get("/api/users/0", u), 404)


@case("RVW-14", "US11.9", "Thông báo khi có đánh giá mới",
      steps=["B đánh giá A 5 sao", "A xem thông báo"], expected='review_received: "<tên B> đã đánh giá bạn 5 sao"')
def _(t: Ctx):
    a, b = t.user(), t.user("Bảo Đánh Giá")
    _, _, _, _, ho = t.completed(a, b)
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5}), 201)
    n = t.notifications(a)[0]
    t.check(n["type"] == "review_received" and n["message"] == "Bảo Đánh Giá đã đánh giá bạn 5 sao", str(n))


@case("RVW-15", "US12.1", "Database chặn sửa đánh giá đã gửi",
      steps=["UPDATE reviews SET rating = 1 trực tiếp trong DB"],
      expected='Trigger trg_reviews_rules báo lỗi "Đánh giá đã gửi không sửa được"', kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    _, b, _, _, ho = t.completed()
    r = t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5}), 201)["review"]
    try:
        t.db.execute("UPDATE reviews SET rating = 1 WHERE id = %s", (r["id"],))
    except psycopg.errors.CheckViolation as exc:
        t.check("không sửa được" in str(exc), str(exc))
    else:
        t.check(False, "DB cho sửa số sao")


# ================= F14 QUẢN TRỊ =================


@case("ADM-01", "US14.1", "Người dùng thường gọi API quản trị",
      steps=["User thường: GET /api/admin/users", "Không token: GET /api/admin/users"],
      expected='403 "Bạn không có quyền quản trị"; 401', kind="Phân quyền")
def _(t: Ctx):
    t.expect(t.get("/api/admin/users", t.user()), 403, "Bạn không có quyền quản trị")
    t.expect(t.get("/api/admin/users"), 401)


@case("ADM-02", "US14.1", "Admin xem và tìm người dùng",
      steps=["Admin: GET /api/admin/users?q=<email>", "?status=locked"],
      expected="200; tìm đúng người, có status, postCount; lọc locked chỉ trả tài khoản bị khóa")
def _(t: Ctx):
    admin, u = t.admin(), t.user()
    t.new_post(u)
    data = t.expect(t.get("/api/admin/users", admin, params={"q": u.email}), 200)["data"]
    t.check(len(data) == 1 and data[0]["id"] == u.id and data[0]["postCount"] == 1 and data[0]["status"] == "active",
            str(data))
    locked = t.expect(t.get("/api/admin/users", admin, params={"status": "locked", "limit": 50}), 200)["data"]
    t.check(all(x["status"] == "locked" for x in locked), "Lọc trạng thái sai")


@case("ADM-03", "US14.2", "Khóa tài khoản",
      steps=["Admin: PATCH /api/admin/users/:id/lock {reason}", "Người bị khóa đăng nhập",
             "Người bị khóa dùng token cũ gọi GET /api/users/me"],
      expected='200 status = locked, lockReason đúng; đăng nhập 403 "Tài khoản đã bị khóa"; token cũ 403 cùng câu')
def _(t: Ctx):
    admin, u = t.admin(), t.user()
    body = t.expect(t.patch(f"/api/admin/users/{u.id}/lock", admin, json={"reason": "Đăng bài lừa đảo"}), 200)["user"]
    t.check(body["status"] == "locked" and body["lockReason"] == "Đăng bài lừa đảo", str(body))
    t.expect(t.post("/api/auth/login", json={"email": u.email, "password": PASSWORD}), 403, "Tài khoản đã bị khóa")
    t.expect(t.get("/api/users/me", u), 403, "Tài khoản đã bị khóa")


@case("ADM-04", "US14.2", "Bài của tài khoản bị khóa tạm ẩn",
      steps=["A có bài đăng", "Admin khóa A", "GET /api/posts", "Admin mở khóa A", "GET /api/posts"],
      expected="Khi khóa: bài không có trong danh sách công khai. Mở khóa: bài hiện lại")
def _(t: Ctx):
    admin, a = t.admin(), t.user()
    post = t.new_post(a, title="Bài của người sắp bị khóa")
    q = {"q": "Bài của người sắp bị khóa", "limit": 50}
    t.expect(t.patch(f"/api/admin/users/{a.id}/lock", admin, json={"reason": "Vi phạm"}), 200)
    t.check(post["id"] not in [p["id"] for p in t.expect(t.get("/api/posts", params=q), 200)["data"]], "Bài vẫn hiện")
    t.expect(t.patch(f"/api/admin/users/{a.id}/unlock", admin), 200)
    t.check(post["id"] in [p["id"] for p in t.expect(t.get("/api/posts", params=q), 200)["data"]], "Bài không hiện lại")


@case("ADM-05", "US14.2", "Khóa chính mình hoặc admin khác",
      steps=["Admin khóa chính mình", "Admin khóa admin khác"],
      expected='403 "Bạn không thể khóa tài khoản của chính mình"; 403 "Không thể khóa tài khoản quản trị viên"',
      kind="Phân quyền")
def _(t: Ctx):
    admin, other = t.admin(), t.admin()
    t.expect(t.patch(f"/api/admin/users/{admin.id}/lock", admin, json={"reason": "x"}), 403,
             "Bạn không thể khóa tài khoản của chính mình")
    t.expect(t.patch(f"/api/admin/users/{other.id}/lock", admin, json={"reason": "x"}), 403,
             "Không thể khóa tài khoản quản trị viên")


@case("ADM-06", "US14.2", "Khóa thiếu lý do, khóa lần hai, mở khóa tài khoản đang mở",
      steps=["lock {reason: ''}", "lock 2 lần", "unlock tài khoản đang active"],
      expected='400 lỗi reason; 409 "Tài khoản này đang bị khóa"; 409 "Tài khoản này đang không bị khóa"',
      priority="Trung bình")
def _(t: Ctx):
    admin, u, v = t.admin(), t.user(), t.user()
    t.expect(t.patch(f"/api/admin/users/{u.id}/lock", admin, json={"reason": "  "}), 400, error_field="reason")
    t.expect(t.patch(f"/api/admin/users/{u.id}/lock", admin, json={"reason": "Spam"}), 200)
    t.expect(t.patch(f"/api/admin/users/{u.id}/lock", admin, json={"reason": "Spam"}), 409, "Tài khoản này đang bị khóa")
    t.expect(t.patch(f"/api/admin/users/{v.id}/unlock", admin), 409, "Tài khoản này đang không bị khóa")


@case("ADM-07", "US14.2", "Mở khóa thì đăng nhập lại được",
      steps=["Admin khóa rồi mở khóa A", "A đăng nhập"], expected="Mở khóa 200, status = active, lockReason = null; đăng nhập 200")
def _(t: Ctx):
    admin, u = t.admin(), t.user()
    t.expect(t.patch(f"/api/admin/users/{u.id}/lock", admin, json={"reason": "Tạm khóa"}), 200)
    body = t.expect(t.patch(f"/api/admin/users/{u.id}/unlock", admin), 200)["user"]
    t.check(body["status"] == "active" and body["lockReason"] is None, str(body))
    t.expect(t.post("/api/auth/login", json={"email": u.email, "password": PASSWORD}), 200)


@case("ADM-08", "US14.2", "Bên nhận vẫn hủy được bàn giao khi chủ bài bị khóa",
      steps=["Bàn giao A → B đang chờ", "Admin khóa A", "B hủy bàn giao"], expected="200, bàn giao cancelled",
      priority="Trung bình")
def _(t: Ctx):
    admin = t.admin()
    a, b, _, _, ho = t.accepted()
    t.expect(t.patch(f"/api/admin/users/{a.id}/lock", admin, json={"reason": "Vi phạm"}), 200)
    t.check(t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", b), 200)["handover"]["status"] == "cancelled", "Lỗi")


@case("ADM-09", "US14.3", "Admin xem mọi bài, kể cả đã xóa",
      steps=["A đăng rồi xóa một bài", "Admin: GET /api/admin/posts?visibility=deleted", "GET /api/admin/posts/:id"],
      expected="Bài đã xóa có trong danh sách với visibility = deleted; xem chi tiết 200")
def _(t: Ctx):
    admin, a = t.admin(), t.user()
    post = t.new_post(a)
    req = t.send_request(t.user(), post["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", a, json={}), 200)
    t.expect(t.delete(f"/api/posts/{post['id']}", a), 204)
    data = t.expect(t.get("/api/admin/posts", admin, params={"visibility": "deleted", "limit": 50}), 200)["data"]
    found = [p for p in data if p["id"] == post["id"]]
    t.check(found and found[0]["visibility"] == "deleted", str(found))
    t.expect(t.get(f"/api/admin/posts/{post['id']}", admin), 200)


@case("ADM-10", "US14.4", "Ẩn bài đăng vi phạm",
      pre="Bài của A có yêu cầu đang chờ của B",
      steps=["Admin: PATCH /api/admin/posts/:id/hide {reason}", "GET /api/posts/:id", "A và B xem thông báo"],
      expected='200; công khai 404; yêu cầu B rejected ("Bài đăng đã bị quản trị viên ẩn"); A nhận post_hidden kèm lý do, B nhận request_rejected')
def _(t: Ctx):
    admin, a, b = t.admin(), t.user(), t.user()
    post = t.new_post(a)
    req = t.send_request(b, post["id"])
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/hide", admin, json={"reason": "Hàng cấm"}), 200)
    t.expect(t.get(f"/api/posts/{post['id']}"), 404)
    row = t.db.execute("SELECT status, rejection_reason FROM receive_requests WHERE id = %s", (req["id"],)).fetchone()
    t.check(row["status"] == "rejected" and row["rejection_reason"] == "Bài đăng đã bị quản trị viên ẩn", str(row))
    na = t.notifications(a)[0]
    t.check(na["type"] == "post_hidden" and na["message"].endswith("Lý do: Hàng cấm"), str(na))
    t.check(t.notifications(b)[0]["type"] == "request_rejected", "B thiếu thông báo")


@case("ADM-11", "US14.4", "Ẩn bài đang bàn giao, đã ẩn hoặc đã xóa",
      steps=["Ẩn bài reserved", "Ẩn bài đã ẩn"],
      expected='409 "Bài đăng đang được bàn giao, hãy chờ bàn giao xong hoặc bị hủy rồi mới ẩn"; 409 "Bài đăng này đang bị ẩn"')
def _(t: Ctx):
    admin = t.admin()
    _, _, reserved, _, _ = t.accepted()
    t.expect(t.patch(f"/api/admin/posts/{reserved['id']}/hide", admin, json={"reason": "x"}), 409,
             "Bài đăng đang được bàn giao, hãy chờ bàn giao xong hoặc bị hủy rồi mới ẩn")
    post = t.new_post(t.user())
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/hide", admin, json={"reason": "x"}), 200)
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/hide", admin, json={"reason": "x"}), 409, "Bài đăng này đang bị ẩn")


@case("ADM-12", "US14.4", "Hiện lại bài đã ẩn",
      steps=["Admin ẩn rồi hiện lại bài", "GET /api/posts/:id", "A xem thông báo", "Hiện lại lần nữa"],
      expected='200; công khai xem được; A nhận post_restored; lần hai 409 "Bài đăng này đang không bị ẩn"')
def _(t: Ctx):
    admin, a = t.admin(), t.user()
    post = t.new_post(a)
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/hide", admin, json={"reason": "Kiểm tra"}), 200)
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/unhide", admin), 200)
    t.expect(t.get(f"/api/posts/{post['id']}"), 200)
    t.check(t.notifications(a)[0]["type"] == "post_restored", "Thiếu thông báo")
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/unhide", admin), 409, "Bài đăng này đang không bị ẩn")


@case("ADM-13", "US14.5", "Thêm danh mục",
      steps=["POST /api/admin/categories {name: Đồ chơi <mã>}", "Thêm lại tên viết HOA", "Thêm tên rỗng"],
      expected='201 và có trong GET /api/categories; 409 "Danh mục đã tồn tại"; 400')
def _(t: Ctx):
    admin = t.admin()
    name = f"Đồ chơi {uuid.uuid4().hex[:6]}"
    cat = t.expect(t.post("/api/admin/categories", admin, json={"name": name}), 201)["category"]
    t.check(cat["id"] in [c["id"] for c in t.expect(t.get("/api/categories"), 200)["data"]], "Không thấy danh mục")
    t.expect(t.post("/api/admin/categories", admin, json={"name": name.upper()}), 409, "Danh mục đã tồn tại")
    t.expect(t.post("/api/admin/categories", admin, json={"name": "   "}), 400, error_field="name")


@case("ADM-14", "US14.5", "Đổi tên danh mục",
      steps=["PATCH /api/admin/categories/:id {name mới}", "Xem bài thuộc danh mục", "Đổi sang tên trùng danh mục khác",
             "Đổi danh mục không tồn tại"],
      expected="200 và bài hiện tên mới; 409 khi trùng; 404 khi không tồn tại")
def _(t: Ctx):
    admin, tag = t.admin(), uuid.uuid4().hex[:6]
    cat = t.expect(t.post("/api/admin/categories", admin, json={"name": f"Tạm {tag}"}), 201)["category"]
    post = t.new_post(t.user(), categoryId=cat["id"])
    t.expect(t.patch(f"/api/admin/categories/{cat['id']}", admin, json={"name": f"Đã đổi {tag}"}), 200)
    t.check(t.expect(t.get(f"/api/posts/{post['id']}"), 200)["post"]["category"]["name"] == f"Đã đổi {tag}", "Chưa đổi")
    t.expect(t.patch(f"/api/admin/categories/{cat['id']}", admin, json={"name": "Sách vở"}), 409)
    t.expect(t.patch("/api/admin/categories/999999", admin, json={"name": "Bất kỳ"}), 404)


@case("ADM-15", "US14.6, US14.7", "Ẩn đánh giá: biến khỏi hồ sơ công khai, điểm tính lại",
      pre="A có 2 đánh giá: 5 sao và 1 sao",
      steps=["Admin: GET /api/admin/reviews?revieweeId=A", "Ẩn đánh giá 1 sao", "Xem hồ sơ A", "Người viết xem đánh giá đã gửi"],
      expected="Danh sách admin có 2 đánh giá; sau khi ẩn: hồ sơ A average = 5.0, count = 1; người viết vẫn thấy (isHidden = true)")
def _(t: Ctx):
    admin, a = t.admin(), t.user()
    _, b, _, _, h1 = t.completed(giver=a)
    t.expect(t.post(f"/api/handovers/{h1['id']}/reviews", b, json={"rating": 5}), 201)
    _, c, _, _, h2 = t.completed(giver=a)
    bad = t.expect(t.post(f"/api/handovers/{h2['id']}/reviews", c, json={"rating": 1, "comment": "Nói tục"}),
                   201)["review"]
    t.check(len(t.expect(t.get("/api/admin/reviews", admin, params={"revieweeId": a.id}), 200)["data"]) == 2, "Thiếu")
    t.expect(t.patch(f"/api/admin/reviews/{bad['id']}/hide", admin, json={"reason": "Ngôn từ không phù hợp"}), 200)
    rating = t.expect(t.get(f"/api/users/{a.id}", b), 200)["user"]["rating"]
    t.check(rating["average"] == 5.0 and rating["count"] == 1, str(rating))
    mine = t.expect(t.get("/api/users/me/reviews", c), 200)["data"]
    t.check(mine and mine[0]["isHidden"] is True, str(mine))


@case("ADM-16", "US14.7", "Hiện lại đánh giá và các lỗi trạng thái",
      steps=["Ẩn đánh giá 2 lần", "Hiện lại", "Hiện lại lần nữa", "Ẩn đánh giá không tồn tại"],
      expected='409 "Đánh giá này đang bị ẩn"; 200; 409 "Đánh giá này đang không bị ẩn"; 404 "Không tìm thấy đánh giá"',
      priority="Trung bình")
def _(t: Ctx):
    admin = t.admin()
    _, b, _, _, ho = t.completed()
    r = t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 2}), 201)["review"]
    t.expect(t.patch(f"/api/admin/reviews/{r['id']}/hide", admin, json={"reason": "x"}), 200)
    t.expect(t.patch(f"/api/admin/reviews/{r['id']}/hide", admin, json={"reason": "x"}), 409, "Đánh giá này đang bị ẩn")
    t.expect(t.patch(f"/api/admin/reviews/{r['id']}/unhide", admin), 200)
    t.expect(t.patch(f"/api/admin/reviews/{r['id']}/unhide", admin), 409, "Đánh giá này đang không bị ẩn")
    t.expect(t.patch("/api/admin/reviews/999999/hide", admin, json={"reason": "x"}), 404, "Không tìm thấy đánh giá")


@case("ADM-17", "US14.1", "Đổi quyền trong database có hiệu lực ngay với token cũ",
      pre="Quyền chỉ đổi được bằng SQL (không có API đổi quyền)",
      steps=["Admin X gọi GET /api/admin/users", "UPDATE users SET role = 'user' cho X; X dùng token cũ gọi lại",
             "User Y (token ghi role user) gọi GET /api/admin/users", "UPDATE role = 'admin' cho Y; Y gọi lại bằng token cũ"],
      expected='200; 403 "Bạn không có quyền quản trị"; 403; 200: backend đọc quyền từ database, không đọc từ token',
      kind="Phân quyền")
def _(t: Ctx):
    x, y = t.admin(), t.user()
    t.expect(t.get("/api/admin/users", x), 200)
    t.db.execute("UPDATE users SET role = 'user' WHERE id = %s", (x.id,))
    t.expect(t.get("/api/admin/users", x), 403, "Bạn không có quyền quản trị")
    t.expect(t.get("/api/admin/users", y), 403, "Bạn không có quyền quản trị")
    t.db.execute("UPDATE users SET role = 'admin' WHERE id = %s", (y.id,))
    t.expect(t.get("/api/admin/users", y), 200)
