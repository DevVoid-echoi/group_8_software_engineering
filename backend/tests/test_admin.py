"""Feature 14: chức năng của admin (doc 8.24, 8.25; US14.1–14.7)."""
import unicodedata
import uuid

import pytest

from tests.conftest import PASSWORD
from tests.test_sprint2 import new_post, run_concurrently, send_request

LOCKED = {"message": "Tài khoản đã bị khóa"}
REASON = {"reason": "Vi phạm quy định"}


@pytest.fixture
def admin(make_user):
    return make_user(role="admin", full_name="Quản Trị")


@pytest.fixture
def ah(admin):
    return admin[1]


def login(client, user):
    return client.post("/api/auth/login", json={"email": user["email"], "password": PASSWORD})


def notifications(client, headers):
    return client.get("/api/users/me/notifications", headers=headers).json()["data"]


def finished_handover(client, oh, rh, post_payload, action="complete"):
    post = new_post(client, oh, post_payload)
    request = send_request(client, rh, post["id"]).json()["request"]
    handover = client.patch(f"/api/requests/{request['id']}/accept", headers=oh).json()["handover"]
    assert client.patch(f"/api/handovers/{handover['id']}/{action}", headers=oh).status_code == 200
    return post, handover


# ---------- Quyền ----------

ENDPOINTS = [
    ("GET", "/users"), ("PATCH", "/users/1/lock"), ("PATCH", "/users/1/unlock"),
    ("GET", "/posts"), ("GET", "/posts/1"), ("PATCH", "/posts/1/hide"), ("PATCH", "/posts/1/unhide"),
    ("POST", "/categories"), ("PATCH", "/categories/1"),
    ("GET", "/reviews"), ("PATCH", "/reviews/1/hide"), ("PATCH", "/reviews/1/unhide"),
]


def test_admin_only(client, make_user):
    _, uh = make_user()
    for method, path in ENDPOINTS:
        url = "/api/admin" + path
        assert client.request(method, url).status_code == 401, url
        res = client.request(method, url, headers=uh)
        assert (res.status_code, res.json()) == (403, {"message": "Bạn không có quyền quản trị"}), url


@pytest.mark.parametrize("path", ["/users/{}/lock", "/posts/{}/hide", "/reviews/{}/hide"])
def test_reason_is_required_and_limited(client, ah, path):
    url = "/api/admin" + path.format(999999999)
    for body, message in (
        ({}, "Vui lòng nhập lý do"),
        ({"reason": None}, "Vui lòng nhập lý do"),
        ({"reason": "   "}, "Vui lòng nhập lý do"),
        ({"reason": "x" * 501}, "Lý do tối đa 500 ký tự"),
    ):
        res = client.patch(url, json=body, headers=ah)
        assert res.status_code == 400 and res.json()["errors"] == {"reason": message}
    assert client.patch(url, headers=ah).status_code == 400
    assert client.patch(url, json={"reason": " " + "x" * 500 + " "}, headers=ah).status_code == 404


# ---------- US14.1: danh sách người dùng ----------

def test_list_users(client, ah, admin, make_user, post_payload):
    tag = uuid.uuid4().hex[:8]
    user, uh = make_user(full_name=f"Tìm {tag}")
    new_post(client, uh, post_payload)
    gone = new_post(client, uh, post_payload)
    _, other = make_user()
    request = send_request(client, other, gone["id"]).json()["request"]
    client.patch(f"/api/requests/{request['id']}/cancel", headers=other)
    assert client.delete(f"/api/posts/{gone['id']}", headers=uh).status_code == 204  # xóa mềm, vẫn được đếm

    def ids(**params):
        res = client.get("/api/admin/users", params=params, headers=ah)
        assert res.status_code == 200, res.text
        return [u["id"] for u in res.json()["data"]]

    res = client.get("/api/admin/users", params={"q": tag.upper()}, headers=ah).json()
    assert res["pagination"] == {"page": 1, "limit": 12, "total": 1, "totalPages": 1}
    assert res["data"] == [{**user, "status": "active", "lockedAt": None, "lockReason": None, "postCount": 2}]
    assert ids(q=user["email"]) == [user["id"]]
    assert ids(q="%") == []
    assert ids(q=tag, role="admin") == [] and ids(q=tag, role="user") == [user["id"]]
    assert ids(q=tag, status="locked") == []
    assert ids(q=admin[0]["email"], role="admin") == [admin[0]["id"]]
    client.patch(f"/api/admin/users/{user['id']}/lock", json=REASON, headers=ah)
    assert ids(q=tag, status="locked") == [user["id"]] and ids(q=tag, status="active") == []

    for params in ({"role": "boss"}, {"status": "x"}, {"page": 0}, {"limit": 51}):
        assert client.get("/api/admin/users", params=params, headers=ah).status_code == 400


# ---------- US14.2: khóa, mở khóa ----------

def test_lock_and_unlock(client, ah, make_user, post_payload):
    user, uh = make_user()
    _, other = make_user()
    post = new_post(client, uh, post_payload)
    url = f"/api/admin/users/{user['id']}"

    def public_ids():
        return [p["id"] for p in client.get("/api/posts", params={"q": post["title"]}).json()["data"]]

    assert public_ids() == [post["id"]]
    res = client.patch(f"{url}/lock", json={"reason": "  Đăng bài lừa đảo  "}, headers=ah)
    assert res.status_code == 200
    body = res.json()["user"]
    assert body["status"] == "locked" and body["lockReason"] == "Đăng bài lừa đảo" and body["lockedAt"]
    assert client.patch(f"{url}/lock", json=REASON, headers=ah).status_code == 409

    # Không đăng nhập được; sai mật khẩu vẫn là 401 để không lộ email nào bị khóa.
    res = login(client, user)
    assert (res.status_code, res.json()) == (403, LOCKED)
    res = client.post("/api/auth/login", json={"email": user["email"], "password": "sai-mat-khau"})
    assert res.status_code == 401
    # Token cũ mất hiệu lực ở mọi API cần đăng nhập.
    for path in ("/users/me", "/users/me/posts", "/users/me/notifications/unread-count", "/admin/users"):
        res = client.get("/api" + path, headers=uh)
        assert (res.status_code, res.json()) == (403, LOCKED), path
    # Bài tạm ẩn khỏi trang công khai và không nhận yêu cầu mới; admin vẫn thấy.
    assert public_ids() == []
    assert client.get(f"/api/posts/{post['id']}").status_code == 404
    assert send_request(client, other, post["id"]).status_code == 404
    seen = client.get(f"/api/admin/posts/{post['id']}", headers=ah).json()["post"]
    assert seen["owner"]["status"] == "locked" and seen["visibility"] == "visible"

    res = client.patch(f"{url}/unlock", headers=ah)
    assert res.status_code == 200
    body = res.json()["user"]
    assert (body["status"], body["lockedAt"], body["lockReason"]) == ("active", None, None)
    assert client.patch(f"{url}/unlock", headers=ah).status_code == 409
    assert login(client, user).status_code == 200
    assert client.get("/api/users/me", headers=uh).json() == {"user": user}  # response cũ không có thêm trường
    assert public_ids() == [post["id"]]
    assert send_request(client, other, post["id"]).status_code == 201


def test_unlock_keeps_admin_hidden_post_hidden(client, ah, make_user, post_payload):
    user, uh = make_user()
    post = new_post(client, uh, post_payload)
    client.patch(f"/api/admin/posts/{post['id']}/hide", json=REASON, headers=ah)
    client.patch(f"/api/admin/users/{user['id']}/lock", json=REASON, headers=ah)
    client.patch(f"/api/admin/users/{user['id']}/unlock", headers=ah)
    assert client.get(f"/api/posts/{post['id']}").status_code == 404


def test_cannot_lock_admins(client, admin, make_user):
    me, ah = admin
    other, _ = make_user(role="admin")
    res = client.patch(f"/api/admin/users/{me['id']}/lock", json=REASON, headers=ah)
    assert (res.status_code, res.json()["message"]) == (403, "Bạn không thể khóa tài khoản của chính mình")
    res = client.patch(f"/api/admin/users/{other['id']}/lock", json=REASON, headers=ah)
    assert (res.status_code, res.json()["message"]) == (403, "Không thể khóa tài khoản quản trị viên")
    for action in ("lock", "unlock"):
        assert client.patch(f"/api/admin/users/999999999/{action}", json=REASON, headers=ah).status_code == 404


def test_receiver_can_still_cancel_when_owner_is_locked(client, ah, make_user, post_payload):
    owner, oh = make_user()
    _, rh = make_user()
    post = new_post(client, oh, post_payload)
    request = send_request(client, rh, post["id"]).json()["request"]
    handover = client.patch(f"/api/requests/{request['id']}/accept", headers=oh).json()["handover"]
    client.patch(f"/api/admin/users/{owner['id']}/lock", json=REASON, headers=ah)

    assert client.get(f"/api/posts/{post['id']}/handover", headers=rh).status_code == 200
    res = client.patch(f"/api/handovers/{handover['id']}/cancel", headers=rh)
    assert res.status_code == 200 and res.json()["post"]["status"] == "available"


# ---------- US14.3: xem bài ----------

def test_list_and_view_posts(client, ah, make_user, post_payload):
    owner, oh = make_user(full_name="Chủ Bài")
    _, rh = make_user()
    visible, hidden, deleted = (new_post(client, oh, post_payload) for _ in range(3))
    client.patch(f"/api/admin/posts/{hidden['id']}/hide", json=REASON, headers=ah)
    request = send_request(client, rh, deleted["id"]).json()["request"]
    client.patch(f"/api/requests/{request['id']}/reject", headers=oh)
    assert client.delete(f"/api/posts/{deleted['id']}", headers=oh).status_code == 204

    def found(**params):
        res = client.get("/api/admin/posts", params={"ownerId": owner["id"], **params}, headers=ah)
        assert res.status_code == 200, res.text
        return {p["id"]: p for p in res.json()["data"]}

    everything = found()
    assert list(everything) == [deleted["id"], hidden["id"], visible["id"]]  # mới nhất trước
    assert {i: p["visibility"] for i, p in everything.items()} == {
        visible["id"]: "visible", hidden["id"]: "hidden", deleted["id"]: "deleted"}
    assert everything[visible["id"]] == {
        "id": visible["id"], "title": visible["title"], "imageUrl": visible["imageUrl"], "location": visible["location"],
        "status": "available", "category": visible["category"],
        "owner": {"id": owner["id"], "fullName": "Chủ Bài", "email": owner["email"], "status": "active"},
        "visibility": "visible", "hiddenAt": None, "deletedAt": None, "requestCount": 0,
        "createdAt": visible["createdAt"]}
    for value, post in (("visible", visible), ("hidden", hidden), ("deleted", deleted)):
        assert list(found(visibility=value)) == [post["id"]]
    assert len(found(q=post_payload["title"].upper())) == 3 and found(q="không có") == {}
    assert len(found(categoryId=2)) == 3 and found(categoryId=1) == {}
    assert len(found(status="available")) == 3 and found(status="given") == {}

    detail = client.get(f"/api/admin/posts/{deleted['id']}", headers=ah).json()["post"]
    assert set(detail) == set(visible) | {"visibility", "hiddenAt", "hiddenReason", "deletedAt", "requestCount"}
    assert detail["requestCount"] == 1 and detail["deletedAt"]
    assert client.get(f"/api/admin/posts/{hidden['id']}", headers=ah).json()["post"]["hiddenReason"] == REASON["reason"]
    assert client.get("/api/admin/posts/999999999", headers=ah).status_code == 404
    for params in ({"visibility": "x"}, {"status": "x"}, {"ownerId": "abc"}, {"categoryId": 0}):
        assert client.get("/api/admin/posts", params=params, headers=ah).status_code == 400


# ---------- US14.4: ẩn, hiện lại bài ----------

def test_hide_and_unhide_post(client, ah, db, make_user, post_payload):
    admin_id = client.get("/api/users/me", headers=ah).json()["user"]["id"]
    _, oh = make_user()
    _, waiting = make_user()
    _, cancelled = make_user()
    post = new_post(client, oh, post_payload)
    request = send_request(client, waiting, post["id"]).json()["request"]
    other = send_request(client, cancelled, post["id"]).json()["request"]
    client.patch(f"/api/requests/{other['id']}/cancel", headers=cancelled)
    url = f"/api/admin/posts/{post['id']}"

    assert client.patch(f"{url}/unhide", headers=ah).status_code == 409
    res = client.patch(f"{url}/hide", json=REASON, headers=ah)
    assert res.status_code == 200
    body = res.json()["post"]
    assert body["visibility"] == "hidden" and body["hiddenAt"] and body["hiddenReason"] == REASON["reason"]
    assert body["requestCount"] == 2
    assert db.execute("SELECT hidden_by FROM posts WHERE id = %s", (post["id"],)).fetchone()["hidden_by"] == admin_id
    assert client.patch(f"{url}/hide", json=REASON, headers=ah).status_code == 409

    # Với mọi người, bài như không tồn tại.
    assert client.get("/api/posts", params={"q": post["title"]}).json()["data"] == []
    assert client.get("/api/users/me/posts", headers=oh).json()["data"] == []
    assert client.get(f"/api/posts/{post['id']}").status_code == 404
    assert client.patch(f"/api/posts/{post['id']}", json={"title": "Tên mới"}, headers=oh).status_code == 404
    assert client.delete(f"/api/posts/{post['id']}", headers=oh).status_code == 404
    assert send_request(client, cancelled, post["id"]).status_code == 404

    # Yêu cầu đang chờ bị từ chối; yêu cầu đã hủy giữ nguyên và không có thông báo.
    mine = client.get("/api/users/me/requests", headers=waiting).json()["data"][0]
    assert (mine["status"], mine["rejectionReason"]) == ("rejected", "Bài đăng đã bị quản trị viên ẩn")
    assert client.get("/api/users/me/requests", headers=cancelled).json()["data"][0]["status"] == "cancelled"
    assert notifications(client, cancelled) == []
    [told] = notifications(client, waiting)
    assert (told["type"], told["actor"], told["requestId"]) == ("request_rejected", None, request["id"])
    assert told["message"] == f'Yêu cầu nhận "{post["title"]}" đã bị từ chối. Lý do: Bài đăng đã bị quản trị viên ẩn'
    told = notifications(client, oh)[0]
    assert (told["type"], told["actor"], told["postId"]) == ("post_hidden", None, post["id"])
    assert told["message"] == f'Bài "{post["title"]}" đã bị quản trị viên ẩn. Lý do: Vi phạm quy định'

    res = client.patch(f"{url}/unhide", headers=ah)
    assert res.status_code == 200
    body = res.json()["post"]
    assert (body["visibility"], body["hiddenAt"], body["hiddenReason"]) == ("visible", None, None)
    told = notifications(client, oh)[0]
    assert (told["type"], told["actor"]) == ("post_restored", None)
    assert client.get(f"/api/posts/{post['id']}").status_code == 200
    assert client.get("/api/users/me/requests", headers=waiting).json()["data"][0]["status"] == "rejected"


def test_hide_conflicts(client, ah, make_user, post_payload):
    _, oh = make_user()
    _, rh = make_user()
    post = new_post(client, oh, post_payload)
    request = send_request(client, rh, post["id"]).json()["request"]
    handover = client.patch(f"/api/requests/{request['id']}/accept", headers=oh).json()["handover"]
    url = f"/api/admin/posts/{post['id']}/hide"
    assert client.patch(url, json=REASON, headers=ah).status_code == 409  # đang bàn giao

    client.patch(f"/api/handovers/{handover['id']}/complete", headers=oh)
    assert client.patch(url, json=REASON, headers=ah).status_code == 200  # đã trao thì ẩn được
    for headers in (oh, rh):  # lịch sử và chi tiết bàn giao vẫn giữ
        assert client.get("/api/users/me/handovers", headers=headers).json()["pagination"]["total"] == 1
        assert client.get(f"/api/posts/{post['id']}/handover", headers=headers).status_code == 200

    deleted = new_post(client, oh, post_payload)
    request = send_request(client, rh, deleted["id"]).json()["request"]
    client.patch(f"/api/requests/{request['id']}/reject", headers=oh)
    client.delete(f"/api/posts/{deleted['id']}", headers=oh)
    for action in ("hide", "unhide"):
        assert client.patch(f"/api/admin/posts/{deleted['id']}/{action}", json=REASON, headers=ah).status_code == 409
        assert client.patch(f"/api/admin/posts/999999999/{action}", json=REASON, headers=ah).status_code == 404


def test_long_reason_fits_notification_and_admin_does_not_notify_self(client, admin, ah, make_user, post_payload):
    _, oh = make_user()
    post = new_post(client, oh, post_payload)
    assert client.patch(f"/api/admin/posts/{post['id']}/hide", json={"reason": "x" * 500}, headers=ah).status_code == 200
    message = notifications(client, oh)[0]["message"]
    assert len(message) == 500 and message.endswith("x…")

    own = new_post(client, ah, post_payload)
    assert client.patch(f"/api/admin/posts/{own['id']}/hide", json=REASON, headers=ah).status_code == 200
    assert notifications(client, ah) == []


def test_hide_while_requester_cancels_or_owner_accepts(client, admin, make_user, post_payload):
    """Bấm cùng lúc: không deadlock, không có bài vừa bị ẩn vừa đang bàn giao."""
    from app.admin import service as admin_service
    from app.receive_requests import service as requests_service

    owner, oh = make_user()
    requester, rh = make_user()
    for person in (owner, requester):
        person["full_name"] = person["fullName"]
    for action, actor in (("cancel_request", requester), ("accept_request", owner)) * 4:
        post = new_post(client, oh, post_payload)
        request = send_request(client, rh, post["id"]).json()["request"]
        results = run_concurrently([
            lambda conn: admin_service.hide_post(conn, admin[0], post["id"], "Vi phạm"),
            lambda conn: getattr(requests_service, action)(conn, actor, request["id"]),
        ])
        # cancel trước rồi ẩn thì cả hai đều thành công; còn lại đúng một bên thắng.
        expected = [["409", "ok"], ["ok", "ok"]] if action == "cancel_request" else [["409", "ok"]]
        assert sorted(map(str, results)) in expected


# ---------- US14.5: danh mục ----------

def test_categories(client, ah, make_user, post_payload):
    tag = uuid.uuid4().hex[:6]
    res = client.post("/api/admin/categories", json={"name": f"  Đồ chơi {tag} "}, headers=ah)
    assert res.status_code == 201
    category = res.json()["category"]
    assert category["name"] == f"Đồ chơi {tag}"
    assert category in client.get("/api/categories").json()["data"]

    for same in (f"đồ CHƠI {tag}", unicodedata.normalize("NFD", f"Đồ chơi {tag}")):
        res = client.post("/api/admin/categories", json={"name": same}, headers=ah)
        assert (res.status_code, res.json()) == (409, {"message": "Danh mục đã tồn tại"})
    for bad, message in ((" ", "Vui lòng nhập tên danh mục"), ("x" * 101, "Tên danh mục tối đa 100 ký tự")):
        res = client.post("/api/admin/categories", json={"name": bad}, headers=ah)
        assert res.status_code == 400 and res.json()["errors"] == {"name": message}

    _, uh = make_user()
    post = new_post(client, uh, {**post_payload, "categoryId": category["id"]})
    url = f"/api/admin/categories/{category['id']}"
    assert client.patch(url, json={"name": "QUẦN ÁO"}, headers=ah).status_code == 409
    assert client.patch(url, json={"name": f"ĐỒ CHƠI {tag}"}, headers=ah).status_code == 200  # chỉ đổi hoa thường
    res = client.patch(url, json={"name": f"Đồ trẻ em {tag}"}, headers=ah)
    assert res.json() == {"category": {"id": category["id"], "name": f"Đồ trẻ em {tag}"}}
    assert client.get(f"/api/posts/{post['id']}").json()["post"]["category"]["name"] == f"Đồ trẻ em {tag}"
    assert client.patch("/api/admin/categories/999999999", json={"name": "Mới"}, headers=ah).status_code == 404


def test_same_category_twice_at_once(client):
    from app.admin import service

    name = f"Song song {uuid.uuid4().hex[:6]}"
    results = run_concurrently([lambda conn: service.create_category(conn, name),
                                lambda conn: service.create_category(conn, name.upper())])
    assert sorted(map(str, results)) == ["409", "ok"]


# ---------- US14.6, US14.7: đánh giá ----------

def test_reviews(client, ah, db, make_user, post_payload):
    giver, oh = make_user(full_name="Người Cho")
    receiver, rh = make_user(full_name="Người Nhận")
    post, handover = finished_handover(client, oh, rh, post_payload)

    def add(reviewer, reviewee, rating, comment):  # API gửi đánh giá thuộc Feature 12
        return db.execute(
            "INSERT INTO reviews (handover_id, reviewer_id, reviewee_id, rating, comment) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id", (handover["id"], reviewer["id"], reviewee["id"], rating, comment),
        ).fetchone()["id"]

    of_giver = add(receiver, giver, 1, "Lời lẽ xúc phạm")
    of_receiver = add(giver, receiver, 5, None)

    def found(**params):
        res = client.get("/api/admin/reviews", params=params, headers=ah)
        assert res.status_code == 200, res.text
        return [r["id"] for r in res.json()["data"]]

    item = client.get("/api/admin/reviews", params={"reviewerId": receiver["id"]}, headers=ah).json()["data"][0]
    created_at = item.pop("createdAt")
    assert created_at.endswith("Z") and item == {
        "id": of_giver, "handoverId": handover["id"], "handoverStatus": "completed",
        "post": {"id": post["id"], "title": post["title"], "imageUrl": post["imageUrl"]},
        "reviewer": {"id": receiver["id"], "fullName": "Người Nhận"},
        "reviewee": {"id": giver["id"], "fullName": "Người Cho"}, "revieweeRole": "giver",
        "rating": 1, "comment": "Lời lẽ xúc phạm", "isHidden": False, "hiddenAt": None, "hiddenReason": None}
    assert found(revieweeId=receiver["id"]) == [of_receiver]
    assert found(revieweeId=receiver["id"], rating=1) == []
    assert found(reviewerId=giver["id"], rating=5) == [of_receiver]
    for params in ({"rating": 6}, {"rating": "x"}, {"isHidden": "1"}, {"reviewerId": 0}):
        assert client.get("/api/admin/reviews", params=params, headers=ah).status_code == 400

    url = f"/api/admin/reviews/{of_giver}"
    assert client.patch(f"{url}/unhide", headers=ah).status_code == 409
    body = client.patch(f"{url}/hide", json=REASON, headers=ah).json()["review"]
    assert body["isHidden"] is True and body["hiddenAt"] and body["hiddenReason"] == REASON["reason"]
    assert client.patch(f"{url}/hide", json=REASON, headers=ah).status_code == 409
    assert found(revieweeId=giver["id"], isHidden="true") == [of_giver]
    assert found(revieweeId=giver["id"], isHidden="false") == []
    body = client.patch(f"{url}/unhide", headers=ah).json()["review"]
    assert (body["isHidden"], body["hiddenAt"], body["hiddenReason"]) == (False, None, None)
    for action in ("hide", "unhide"):
        assert client.patch(f"/api/admin/reviews/999999999/{action}", json=REASON, headers=ah).status_code == 404
