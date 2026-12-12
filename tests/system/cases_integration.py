"""Test case tích hợp: ràng buộc trong database (lớp cuối cùng giữ dữ liệu đúng khi backend có lỗi)
và kịch bản end-to-end đi qua nhiều chức năng như người dùng thật."""
import psycopg

from framework import PASSWORD, Ctx, case


def _db_rejects(t: Ctx, sql: str, params: tuple, error=psycopg.errors.IntegrityError):
    try:
        t.db.execute(sql, params)
    except error:
        return
    t.check(False, f"Database không chặn câu lệnh: {sql}")


# ================= RÀNG BUỘC DATABASE =================


@case("DB-01", "US01", "Database chặn trùng email và sai định dạng",
      steps=["INSERT users trùng email đã có", "INSERT users với email = abc"],
      expected="Cả hai bị từ chối (UNIQUE, chk_users_email_format)", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    u = t.user()
    sql = "INSERT INTO users (full_name, email, password_hash) VALUES ('Trùng Email', %s, 'x')"
    _db_rejects(t, sql, (u.email,))
    _db_rejects(t, sql, ("abc",))


@case("DB-02", "US06", "Database chặn bài sai dữ liệu",
      steps=["INSERT posts với title 3 ký tự", "INSERT posts với status = sold"],
      expected="Cả hai bị từ chối (chk_posts_title_length, chk_posts_status)", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    u = t.user()
    sql = ("INSERT INTO posts (owner_id, category_id, title, description, item_condition, location, status) "
           "VALUES (%s, 1, %s, 'Mô tả', 'used', 'Hà Nội', %s)")
    _db_rejects(t, sql, (u.id, "Áo", "available"))
    _db_rejects(t, sql, (u.id, "Áo khoác dày", "sold"))


@case("DB-03", "US14.5", "Không xóa được danh mục đang có bài",
      steps=["DELETE FROM categories WHERE id = <danh mục có bài>"],
      expected="Bị từ chối (ON DELETE RESTRICT), bài không mất danh mục", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    post = t.new_post(t.user(), categoryId=3)
    _db_rejects(t, "DELETE FROM categories WHERE id = %s", (post["category"]["id"],))


@case("DB-04", "US8.1", "Mỗi người chỉ một yêu cầu còn hiệu lực cho mỗi bài",
      pre="B đã có yêu cầu pending cho bài",
      steps=["INSERT thêm receive_requests pending của B cho cùng bài"],
      expected="Bị từ chối (uq_requests_active_per_requester)", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    b = t.user()
    post = t.new_post(t.user())
    t.send_request(b, post["id"])
    _db_rejects(t, "INSERT INTO receive_requests (post_id, requester_id, receive_method) VALUES (%s, %s, 'direct')",
                (post["id"], b.id))


@case("DB-05", "US9.2", "Mỗi bài tối đa một yêu cầu được chấp nhận",
      pre="Bài đã có yêu cầu accepted",
      steps=["UPDATE yêu cầu pending khác của bài sang accepted"],
      expected="Bị từ chối (uq_requests_one_accepted_per_post)", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    a = t.user()
    post = t.new_post(a)
    rb = t.send_request(t.user(), post["id"])
    rc = t.send_request(t.user(), post["id"])
    t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)
    _db_rejects(t, "UPDATE receive_requests SET status = 'accepted' WHERE id = %s", (rc["id"],))


@case("DB-06", "US10.4", "Trạng thái bàn giao và thời điểm hoàn thành phải khớp",
      steps=["UPDATE handovers SET status = 'completed' nhưng completed_at vẫn null"],
      expected="Bị từ chối (chk_handovers_completed_at)", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    _, _, _, _, ho = t.accepted()
    _db_rejects(t, "UPDATE handovers SET status = 'completed' WHERE id = %s", (ho["id"],))


@case("DB-07", "US12.1", "Database chặn đánh giá sai luật",
      steps=["INSERT reviews cho lượt bàn giao còn pending", "INSERT reviews tự đánh giá mình",
             "INSERT reviews do người ngoài viết"],
      expected="Cả ba bị từ chối (trigger trg_reviews_rules, chk_reviews_not_self)", kind="Ràng buộc dữ liệu")
def _(t: Ctx):
    a, b, _, _, pending = t.accepted()
    sql = "INSERT INTO reviews (handover_id, reviewer_id, reviewee_id, rating) VALUES (%s, %s, %s, 5)"
    _db_rejects(t, sql, (pending["id"], b.id, a.id))
    _, d, _, _, done = t.completed()
    _db_rejects(t, sql, (done["id"], d.id, d.id))
    _db_rejects(t, sql, (done["id"], t.user().id, d.id))


@case("DB-08", "US14.2", "Khóa tài khoản phải có thời điểm khóa",
      steps=["UPDATE users SET status = 'locked' nhưng locked_at null"],
      expected="Bị từ chối (chk_users_locked_at)", kind="Ràng buộc dữ liệu", priority="Trung bình")
def _(t: Ctx):
    _db_rejects(t, "UPDATE users SET status = 'locked' WHERE id = %s", (t.user().id,))


# ================= END-TO-END =================


@case("E2E-01", "US01, 02, 06, 8.1, 9.2, 10.1–10.5, 11.1–11.7, 12.1–12.5", "Một vòng trao tặng trọn vẹn",
      steps=["A, B đăng ký và đăng nhập", "A đăng bài", "B tìm bài theo từ khóa, gửi yêu cầu kèm lời nhắn",
             "A nhận thông báo, xem yêu cầu, chấp nhận", "A ghi thời gian, địa điểm; B nhận thông báo và xem liên hệ của A",
             "A xác nhận đã bàn giao", "B và A đánh giá nhau", "Xem lịch sử và hồ sơ công khai"],
      expected="Mọi bước thành công; bài given; lịch sử 2 bên có lượt này; hồ sơ A 5 sao, B 4 sao; không còn lượt chờ đánh giá",
      kind="E2E")
def _(t: Ctx):
    a, b = t.user("An Cho Đồ"), t.user("Bình Nhận Đồ", phone="0933444555")
    post = t.new_post(a, title="Bàn phím cơ E2E Akko")
    found = t.expect(t.get("/api/posts", params={"q": "bàn phím cơ e2e"}), 200)["data"]
    t.check([p["id"] for p in found] == [post["id"]], "Tìm không ra bài")
    req = t.send_request(b, post["id"], message="Mình là sinh viên năm nhất")
    t.check(t.notifications(a)[0]["type"] == "request_received", "A thiếu thông báo yêu cầu")
    reqs = t.expect(t.get(f"/api/posts/{post['id']}/requests", a), 200)["data"]
    t.check(reqs[0]["message"] == "Mình là sinh viên năm nhất", "Sai lời nhắn")
    ho = t.expect(t.patch(f"/api/requests/{req['id']}/accept", a), 200)["handover"]
    from cases_sprint2 import FUTURE
    t.expect(t.patch(f"/api/handovers/{ho['id']}", a, json={"meetingTime": FUTURE, "meetingLocation": "Thư viện"}), 200)
    t.check(t.notifications(b)[0]["type"] == "handover_updated", "B thiếu thông báo đổi bàn giao")
    t.check(t.expect(t.get(f"/api/handovers/{ho['id']}/contact", b), 200)["contact"]["email"] == a.email, "Sai liên hệ")
    t.check(t.expect(t.get(f"/api/handovers/{ho['id']}/contact", a), 200)["contact"]["phone"] == "0933444555", "Sai SĐT")
    done = t.expect(t.patch(f"/api/handovers/{ho['id']}/complete", a), 200)
    t.check(done["post"]["status"] == "given", "Bài chưa given")
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", b, json={"rating": 5, "comment": "Đồ như mô tả"}), 201)
    t.expect(t.post(f"/api/handovers/{ho['id']}/reviews", a, json={"rating": 4}), 201)
    for who in (a, b):
        t.check(t.expect(t.get("/api/users/me/handovers", who), 200)["data"][0]["id"] == ho["id"], "Thiếu lịch sử")
        t.check(t.expect(t.get("/api/users/me/reviews/pending", who), 200)["data"] == [], "Còn lượt chờ đánh giá")
    t.check(t.expect(t.get(f"/api/users/{a.id}", b), 200)["user"]["rating"]["average"] == 5.0, "Sai điểm A")
    t.check(t.expect(t.get(f"/api/users/{b.id}", a), 200)["user"]["rating"]["average"] == 4.0, "Sai điểm B")


@case("E2E-02", "US8.1, 9.2, 9.4, 10.4, 11.7, 12.1", "Người nhận bỏ cuộc, đồ được trao cho người khác",
      steps=["B và C cùng xin một món của A", "A chấp nhận B", "B hủy bàn giao", "A chấp nhận C và hoàn thành",
             "A đánh giá B (lượt đã hủy) 2 sao"],
      expected="Bài về available rồi sang given cho C; lịch sử A chỉ có lượt với C; A vẫn đánh giá được B", kind="E2E")
def _(t: Ctx):
    a, b, c = t.user(), t.user(), t.user()
    post = t.new_post(a)
    rb = t.send_request(b, post["id"])
    rc = t.send_request(c, post["id"])
    h1 = t.expect(t.patch(f"/api/requests/{rb['id']}/accept", a), 200)["handover"]
    t.check(t.expect(t.patch(f"/api/handovers/{h1['id']}/cancel", b), 200)["post"]["status"] == "available", "Lỗi")
    h2 = t.expect(t.patch(f"/api/requests/{rc['id']}/accept", a), 200)["handover"]
    t.expect(t.patch(f"/api/handovers/{h2['id']}/complete", a), 200)
    hist = t.expect(t.get("/api/users/me/handovers", a), 200)["data"]
    t.check([h["id"] for h in hist] == [h2["id"]] and hist[0]["partner"]["id"] == c.id, str(hist))
    t.expect(t.post(f"/api/handovers/{h1['id']}/reviews", a, json={"rating": 2, "comment": "Hủy sát giờ"}), 201)


@case("E2E-03", "US14.3, 14.4, 11.2, 8.5", "Kiểm duyệt bài vi phạm",
      steps=["A đăng bài, B và C xin nhận", "Admin ẩn bài kèm lý do", "B, C xem yêu cầu đã gửi; A xem thông báo",
             "Admin hiện lại bài", "B thử gửi lại yêu cầu"],
      expected="Bài biến khỏi trang chủ; yêu cầu của B, C bị từ chối kèm lý do; A được báo; hiện lại thì bài về trang chủ nhưng yêu cầu cũ vẫn rejected",
      kind="E2E")
def _(t: Ctx):
    admin, a, b, c = t.admin(), t.user(), t.user(), t.user()
    post = t.new_post(a, title="Đồ vi phạm E2E kiểm duyệt")
    t.send_request(b, post["id"])
    t.send_request(c, post["id"])
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/hide", admin, json={"reason": "Hàng giả"}), 200)
    t.check(t.expect(t.get("/api/posts", params={"q": "E2E kiểm duyệt"}), 200)["data"] == [], "Bài còn hiện")
    for who in (b, c):
        r = t.expect(t.get("/api/users/me/requests", who), 200)["data"][0]
        t.check(r["status"] == "rejected" and r["rejectionReason"] == "Bài đăng đã bị quản trị viên ẩn", str(r))
    t.check("Hàng giả" in t.notifications(a)[0]["message"], "A không thấy lý do")
    t.expect(t.patch(f"/api/admin/posts/{post['id']}/unhide", admin), 200)
    t.check(len(t.expect(t.get("/api/posts", params={"q": "E2E kiểm duyệt"}), 200)["data"]) == 1, "Bài chưa hiện lại")
    t.expect(t.post(f"/api/posts/{post['id']}/requests", b, json={"receiveMethod": "direct"}), 409)


@case("E2E-04", "US14.1, 14.2, 02, 9.4", "Khóa tài khoản đang có giao dịch dở",
      steps=["A đang bàn giao cho B", "Admin tìm A và khóa", "A gọi API bằng token cũ, rồi đăng nhập lại",
             "B hủy bàn giao", "Admin mở khóa, A đăng nhập"],
      expected="A bị chặn ngay (403) cả token cũ lẫn đăng nhập mới; B vẫn hủy được; mở khóa thì A đăng nhập bình thường",
      kind="E2E")
def _(t: Ctx):
    admin = t.admin()
    a, b, _, _, ho = t.accepted()
    t.check(t.expect(t.get("/api/admin/users", admin, params={"q": a.email}), 200)["data"][0]["id"] == a.id, "Không tìm thấy")
    t.expect(t.patch(f"/api/admin/users/{a.id}/lock", admin, json={"reason": "Bị báo cáo"}), 200)
    t.expect(t.get("/api/users/me/posts", a), 403, "Tài khoản đã bị khóa")
    t.expect(t.post("/api/auth/login", json={"email": a.email, "password": PASSWORD}), 403, "Tài khoản đã bị khóa")
    t.expect(t.patch(f"/api/handovers/{ho['id']}/cancel", b), 200)
    t.expect(t.patch(f"/api/admin/users/{a.id}/unlock", admin), 200)
    t.expect(t.post("/api/auth/login", json={"email": a.email, "password": PASSWORD}), 200)
