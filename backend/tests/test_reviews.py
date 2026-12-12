"""Feature 12: đánh giá người cho, người nhận (doc 8.20, 8.22; US12.1–12.5)."""
import psycopg
import pytest

from app.reviews import service
from app.reviews.schemas import CreateReviewBody
from tests.test_sprint2 import new_post, run_concurrently, send_request

REVIEW_KEYS = {"id", "handoverId", "handoverStatus", "post", "reviewer", "reviewee", "revieweeRole",
               "rating", "comment", "isHidden", "createdAt"}
PENDING_KEYS = {"handoverId", "handoverStatus", "endedAt", "post", "role", "partner"}
PUBLIC_USER_KEYS = {"id", "fullName", "createdAt", "rating", "givenCount", "receivedCount"}


def trade(client, make_user, post_payload, *, finish="complete"):
    """Người cho đăng bài, người nhận xin và được chấp nhận; finish = complete | cancel | None (để pending)."""
    giver, gh = make_user(full_name="Người Cho")
    receiver, rh = make_user(full_name="Người Nhận")
    post = new_post(client, gh, post_payload)
    request = send_request(client, rh, post["id"]).json()["request"]
    handover = client.patch(f"/api/requests/{request['id']}/accept", headers=gh).json()["handover"]
    if finish:
        assert client.patch(f"/api/handovers/{handover['id']}/{finish}", headers=gh).status_code == 200
    return {"giver": giver, "gh": gh, "receiver": receiver, "rh": rh, "post": post, "handover": handover}


def review(client, headers, handover_id, body):
    return client.post(f"/api/handovers/{handover_id}/reviews", json=body, headers=headers)


def ids(res) -> list[int]:
    return [item["id"] for item in res.json()["data"]]


# ---------- US12.1, US12.2: gửi đánh giá ----------

def test_both_sides_review_after_completed_handover(client, make_user, post_payload):
    t = trade(client, make_user, post_payload)
    url = f"/api/handovers/{t['handover']['id']}/reviews"

    res = review(client, t["rh"], t["handover"]["id"], {"rating": 5, "comment": "  Người cho nhiệt tình  "})
    assert res.status_code == 201
    got = res.json()["review"]
    assert set(got) == REVIEW_KEYS
    assert got["handoverId"] == t["handover"]["id"] and got["handoverStatus"] == "completed"
    assert got["post"] == {"id": t["post"]["id"], "title": t["post"]["title"], "imageUrl": t["post"]["imageUrl"]}
    assert got["reviewer"] == {"id": t["receiver"]["id"], "fullName": "Người Nhận"}
    assert got["reviewee"] == {"id": t["giver"]["id"], "fullName": "Người Cho"}  # backend tự suy ra
    assert got["revieweeRole"] == "giver"
    assert got["rating"] == 5 and got["comment"] == "Người cho nhiệt tình" and got["isHidden"] is False

    # Người cho đánh giá lại người nhận; nhận xét toàn khoảng trắng coi như không viết.
    back = client.post(url, json={"rating": 3, "comment": "   "}, headers=t["gh"]).json()["review"]
    assert back["reviewee"]["id"] == t["receiver"]["id"] and back["revieweeRole"] == "receiver"
    assert back["comment"] is None


def test_review_after_cancelled_handover_is_allowed(client, make_user, post_payload):
    t = trade(client, make_user, post_payload, finish="cancel")
    res = review(client, t["gh"], t["handover"]["id"], {"rating": 2})
    assert res.status_code == 201
    assert res.json()["review"]["handoverStatus"] == "cancelled"


def test_review_rules_and_errors(client, make_user, post_payload):
    t = trade(client, make_user, post_payload, finish=None)
    _, outsider = make_user()
    hid = t["handover"]["id"]

    assert review(client, None, hid, {"rating": 5}).status_code == 401
    assert review(client, t["rh"], 999_999_999, {"rating": 5}).json() == {"message": "Không tìm thấy lượt bàn giao"}
    assert review(client, outsider, hid, {"rating": 5}).status_code == 403
    pending = review(client, t["rh"], hid, {"rating": 5})  # lượt còn pending: chưa được đánh giá
    assert pending.status_code == 409
    assert pending.json() == {"message": "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy"}

    assert client.patch(f"/api/handovers/{hid}/complete", headers=t["gh"]).status_code == 200
    assert review(client, outsider, hid, {"rating": 5}).status_code == 403  # vẫn không phải người trong cuộc
    assert review(client, t["rh"], hid, {"rating": 4}).status_code == 201
    again = review(client, t["rh"], hid, {"rating": 5})
    assert again.status_code == 409 and again.json() == {"message": "Bạn đã đánh giá lượt trao nhận này"}


def test_review_body_validation(client, make_user, post_payload):
    t = trade(client, make_user, post_payload)
    hid = t["handover"]["id"]
    cases = [
        ({}, "Vui lòng chọn số sao"),
        ({"rating": None}, "Số sao phải là số nguyên từ 1 đến 5"),
        ({"rating": 0}, "Số sao phải là số nguyên từ 1 đến 5"),
        ({"rating": 6}, "Số sao phải là số nguyên từ 1 đến 5"),
        ({"rating": "5"}, "Số sao phải là số nguyên từ 1 đến 5"),  # chuỗi không được nhận
        ({"rating": 4.5}, "Số sao phải là số nguyên từ 1 đến 5"),
        ({"rating": True}, "Số sao phải là số nguyên từ 1 đến 5"),
    ]
    for body, message in cases:
        res = review(client, t["rh"], hid, body)
        assert res.status_code == 400, body
        assert res.json()["errors"] == {"rating": message}, body
    too_long = review(client, t["rh"], hid, {"rating": 5, "comment": "x" * 1001})
    assert too_long.status_code == 400 and too_long.json()["errors"] == {"comment": "Nhận xét tối đa 1000 ký tự"}
    # Dữ liệu sai không làm mất lượt: gửi đúng sau đó vẫn được.
    assert review(client, t["rh"], hid, {"rating": 5, "comment": "x" * 1000}).status_code == 201


def test_review_creates_notification_for_reviewee_only(client, make_user, post_payload):
    t = trade(client, make_user, post_payload)
    created = review(client, t["rh"], t["handover"]["id"], {"rating": 4}).json()["review"]

    notes = client.get("/api/users/me/notifications", headers=t["gh"]).json()["data"]
    received = [n for n in notes if n["type"] == "review_received"]
    assert len(received) == 1
    assert received[0]["message"] == "Người Nhận đã đánh giá bạn 4 sao"
    assert received[0]["reviewId"] == created["id"] and received[0]["handoverId"] == t["handover"]["id"]
    assert received[0]["actor"] == {"id": t["receiver"]["id"], "fullName": "Người Nhận"}
    mine = client.get("/api/users/me/notifications", headers=t["rh"]).json()["data"]
    assert not [n for n in mine if n["type"] == "review_received"]  # người viết không tự nhận thông báo


def test_send_review_twice_at_once_creates_only_one(client, make_user, post_payload, db):
    # Bấm "Gửi" 2 lần thật nhanh: chạy song song 2 request thật, DB chỉ nhận 1.
    t = trade(client, make_user, post_payload)
    me = {"id": t["receiver"]["id"], "full_name": t["receiver"]["fullName"]}
    body = CreateReviewBody(rating=5)
    results = run_concurrently([lambda conn: service.create_review(conn, me, t["handover"]["id"], body)] * 2)
    assert sorted(map(str, results)) == ["409", "ok"]
    count = db.execute("SELECT count(*) AS n FROM reviews WHERE handover_id = %s", (t["handover"]["id"],)).fetchone()
    assert count["n"] == 1


# ---------- Luật đánh giá do chính DB giữ (trigger trg_reviews_rules) ----------

def test_database_enforces_review_rules(client, make_user, post_payload, db):
    # Ghi thẳng vào bảng, không qua backend: DB vẫn phải chặn dữ liệu sai.
    pending = trade(client, make_user, post_payload, finish=None)
    done = trade(client, make_user, post_payload)
    outsider, _ = make_user()
    insert = ("INSERT INTO reviews (handover_id, reviewer_id, reviewee_id, rating) VALUES (%s, %s, %s, 5) RETURNING id")

    def rejected(params, message):
        with pytest.raises(psycopg.errors.CheckViolation) as error:
            db.execute(insert, params)
        assert message in str(error.value)

    hid = done["handover"]["id"]
    giver, receiver = done["giver"]["id"], done["receiver"]["id"]
    rejected((pending["handover"]["id"], pending["receiver"]["id"], pending["giver"]["id"]),
             "Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy")
    rejected((hid, outsider["id"], giver), "Chỉ người cho và người nhận của lượt bàn giao được đánh giá nhau")
    rejected((hid, receiver, outsider["id"]), "Chỉ người cho và người nhận của lượt bàn giao được đánh giá nhau")

    review_id = db.execute(insert, (hid, receiver, giver)).fetchone()["id"]  # đúng luật thì DB nhận
    with pytest.raises(psycopg.errors.CheckViolation, match="Đánh giá đã gửi không sửa được"):
        db.execute("UPDATE reviews SET rating = 1 WHERE id = %s", (review_id,))
    with pytest.raises(psycopg.errors.CheckViolation, match="Đánh giá đã gửi không sửa được"):
        db.execute("UPDATE reviews SET comment = 'Sửa lại' WHERE id = %s", (review_id,))
    # Admin ẩn / hiện vẫn được.
    db.execute("UPDATE reviews SET hidden_at = now(), hidden_reason = 'Vi phạm' WHERE id = %s", (review_id,))
    db.execute("UPDATE reviews SET hidden_at = NULL, hidden_reason = NULL WHERE id = %s", (review_id,))
    with pytest.raises(psycopg.errors.UniqueViolation):  # mỗi người một lần mỗi lượt
        db.execute(insert, (hid, receiver, giver))


# ---------- US12.5: lượt chờ đánh giá ----------

def test_pending_reviews(client, make_user, post_payload):
    t = trade(client, make_user, post_payload, finish=None)
    url = "/api/users/me/reviews/pending"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=t["rh"]).json()["pagination"]["total"] == 0  # pending chưa vào danh sách

    assert client.patch(f"/api/handovers/{t['handover']['id']}/complete", headers=t["gh"]).status_code == 200
    item = client.get(url, headers=t["rh"]).json()["data"][0]
    assert set(item) == PENDING_KEYS
    assert item["handoverId"] == t["handover"]["id"] and item["handoverStatus"] == "completed"
    assert item["role"] == "receiver" and item["partner"] == {"id": t["giver"]["id"], "fullName": "Người Cho"}
    assert client.get(url, headers=t["gh"]).json()["data"][0]["role"] == "giver"

    review(client, t["rh"], t["handover"]["id"], {"rating": 5})
    assert client.get(url, headers=t["rh"]).json()["data"] == []  # đã đánh giá thì biến mất
    assert client.get(url, headers=t["gh"]).json()["pagination"]["total"] == 1  # bên kia vẫn còn chờ

    # Lượt kết thúc sau đứng trước.
    post2 = new_post(client, t["gh"], {**post_payload, "title": "Quạt điện để bàn test"})
    request2 = send_request(client, t["rh"], post2["id"]).json()["request"]
    handover2 = client.patch(f"/api/requests/{request2['id']}/accept", headers=t["gh"]).json()["handover"]
    client.patch(f"/api/handovers/{handover2['id']}/cancel", headers=t["rh"])
    data = client.get(url, headers=t["gh"]).json()["data"]
    assert [d["handoverId"] for d in data] == [handover2["id"], t["handover"]["id"]]
    assert data[0]["handoverStatus"] == "cancelled"


# ---------- US12.4: đánh giá đã gửi, kể cả bị ẩn ----------

def test_my_reviews_include_hidden_ones(client, make_user, post_payload, db):
    t = trade(client, make_user, post_payload)
    created = review(client, t["rh"], t["handover"]["id"], {"rating": 1, "comment": "Thử"}).json()["review"]
    db.execute("UPDATE reviews SET hidden_at = now(), hidden_reason = 'Vi phạm' WHERE id = %s", (created["id"],))

    mine = client.get("/api/users/me/reviews", headers=t["rh"])
    assert ids(mine) == [created["id"]] and mine.json()["data"][0]["isHidden"] is True
    assert client.get("/api/users/me/reviews", headers=t["gh"]).json()["data"] == []  # chỉ của người viết
    # Bị ẩn rồi cũng không gửi lại được cho lượt đó.
    assert review(client, t["rh"], t["handover"]["id"], {"rating": 5}).status_code == 409
    # Người được đánh giá không thấy và không bị tính điểm.
    public = client.get(f"/api/users/{t['giver']['id']}/reviews", headers=t["rh"]).json()
    assert public["data"] == []
    rating = client.get(f"/api/users/{t['giver']['id']}", headers=t["rh"]).json()["user"]["rating"]
    assert rating["count"] == 0 and rating["average"] is None


# ---------- US14.7 nối với US12.3: admin ẩn / hiện lại đánh giá qua API thật ----------

def test_admin_hide_and_unhide_recomputes_public_rating(client, make_user, post_payload):
    # Một người cho trao 2 món cho 2 người nhận khác nhau; cả 2 người nhận đánh giá qua API gửi đánh giá.
    good = trade(client, make_user, post_payload)
    giver, gh = good["giver"], good["gh"]
    rude, rude_h = make_user(full_name="Người Nhận Hai")
    post2 = new_post(client, gh, {**post_payload, "title": "Nồi cơm điện test"})
    req2 = send_request(client, rude_h, post2["id"]).json()["request"]
    h2 = client.patch(f"/api/requests/{req2['id']}/accept", headers=gh).json()["handover"]
    assert client.patch(f"/api/handovers/{h2['id']}/complete", headers=gh).status_code == 200

    kept = review(client, good["rh"], good["handover"]["id"], {"rating": 5}).json()["review"]
    bad = review(client, rude_h, h2["id"], {"rating": 1, "comment": "Lời lẽ xúc phạm"}).json()["review"]
    _, ah = make_user(role="admin", full_name="Quản Trị")

    profile_url = f"/api/users/{giver['id']}"
    both = {"average": 3.0, "count": 2, "distribution": {"1": 1, "2": 0, "3": 0, "4": 0, "5": 1}}
    only_kept = {"average": 5.0, "count": 1, "distribution": {"1": 0, "2": 0, "3": 0, "4": 0, "5": 1}}

    def public_rating(headers):
        return client.get(profile_url, headers=headers).json()["user"]["rating"]

    assert public_rating(good["rh"]) == both
    assert ids(client.get(f"{profile_url}/reviews", headers=good["rh"])) == [bad["id"], kept["id"]]

    hidden = client.patch(f"/api/admin/reviews/{bad['id']}/hide", json={"reason": "Vi phạm quy định"}, headers=ah)
    assert hidden.status_code == 200 and hidden.json()["review"]["isHidden"] is True

    # Ẩn rồi: không hiện ở hồ sơ công khai, không tính điểm, với cả người xem khác lẫn chính người được đánh giá.
    for viewer in (good["rh"], gh):
        assert public_rating(viewer) == only_kept
        assert ids(client.get(f"{profile_url}/reviews", headers=viewer)) == [kept["id"]]
    assert ids(client.get(f"{profile_url}/reviews", params={"rating": 1}, headers=gh)) == []
    # Người viết vẫn thấy đánh giá của mình (bị ẩn) và lượt đó không quay lại mục chờ đánh giá.
    mine = client.get("/api/users/me/reviews", headers=rude_h).json()["data"]
    assert [(r["id"], r["isHidden"]) for r in mine] == [(bad["id"], True)]
    pending = client.get("/api/users/me/reviews/pending", headers=rude_h).json()["data"]
    assert h2["id"] not in [p["handoverId"] for p in pending]

    # Hiện lại: điểm và danh sách trở về như trước khi ẩn.
    assert client.patch(f"/api/admin/reviews/{bad['id']}/unhide", headers=ah).status_code == 200
    assert public_rating(gh) == both
    assert ids(client.get(f"{profile_url}/reviews", headers=gh)) == [bad["id"], kept["id"]]


# ---------- US12.3: hồ sơ công khai và đánh giá nhận được ----------

def test_public_profile_and_received_reviews(client, make_user, post_payload):
    t1 = trade(client, make_user, post_payload)
    giver, gh = t1["giver"], t1["gh"]
    # Cùng người cho, thêm một lượt với người nhận khác, và một lượt mà người cho đó là người nhận.
    other, oh = make_user(full_name="Người Nhận Hai")
    post2 = new_post(client, gh, {**post_payload, "title": "Sách giải tích test"})
    req2 = send_request(client, oh, post2["id"]).json()["request"]
    h2 = client.patch(f"/api/requests/{req2['id']}/accept", headers=gh).json()["handover"]
    client.patch(f"/api/handovers/{h2['id']}/complete", headers=gh)
    post3 = new_post(client, oh, {**post_payload, "title": "Bàn học test"})
    req3 = send_request(client, gh, post3["id"]).json()["request"]
    h3 = client.patch(f"/api/requests/{req3['id']}/accept", headers=oh).json()["handover"]
    client.patch(f"/api/handovers/{h3['id']}/complete", headers=oh)

    r1 = review(client, t1["rh"], t1["handover"]["id"], {"rating": 5}).json()["review"]   # giver được 5 sao
    r2 = review(client, oh, h2["id"], {"rating": 4}).json()["review"]                    # giver được 4 sao
    r3 = review(client, oh, h3["id"], {"rating": 2}).json()["review"]                    # khi giver là người nhận

    url = f"/api/users/{giver['id']}"
    profile = client.get(url, headers=oh)
    assert profile.status_code == 200
    user = profile.json()["user"]
    assert set(user) == PUBLIC_USER_KEYS  # không có email, phone, address
    assert user["id"] == giver["id"] and user["fullName"] == "Người Cho"
    assert user["givenCount"] == 2 and user["receivedCount"] == 1
    assert user["rating"] == {"average": 3.7, "count": 3,
                              "distribution": {"1": 0, "2": 1, "3": 0, "4": 1, "5": 1}}

    reviews = f"{url}/reviews"
    assert ids(client.get(reviews, headers=oh)) == [r3["id"], r2["id"], r1["id"]]  # mới nhất trước
    assert ids(client.get(reviews, params={"role": "giver"}, headers=oh)) == [r2["id"], r1["id"]]
    assert ids(client.get(reviews, params={"role": "receiver"}, headers=oh)) == [r3["id"]]
    assert ids(client.get(reviews, params={"rating": 4}, headers=oh)) == [r2["id"]]
    assert ids(client.get(reviews, params={"role": "", "rating": ""}, headers=oh)) == [r3["id"], r2["id"], r1["id"]]

    # Xem được trang của chính mình; /users/me vẫn là hồ sơ riêng tư như cũ.
    assert client.get(url, headers=gh).json()["user"]["id"] == giver["id"]
    me = client.get("/api/users/me", headers=gh).json()["user"]
    assert me["email"] == giver["email"]


def test_public_profile_errors(client, make_user):
    user, headers = make_user()
    assert client.get(f"/api/users/{user['id']}").status_code == 401
    assert client.get("/api/users/999999999", headers=headers).json() == {"message": "Không tìm thấy người dùng"}
    assert client.get("/api/users/999999999/reviews", headers=headers).status_code == 404
    assert client.get("/api/users/0", headers=headers).status_code in (400, 404)
    fresh = client.get(f"/api/users/{user['id']}", headers=headers).json()["user"]
    assert fresh["rating"] == {"average": None, "count": 0,
                               "distribution": {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}}
    assert fresh["givenCount"] == 0 and fresh["receivedCount"] == 0
    for params, field in (({"rating": 6}, "rating"), ({"rating": "x"}, "rating"), ({"role": "admin"}, "role"),
                          ({"limit": 51}, "limit")):
        res = client.get(f"/api/users/{user['id']}/reviews", params=params, headers=headers)
        assert res.status_code == 400 and set(res.json()["errors"]) == {field}, params
