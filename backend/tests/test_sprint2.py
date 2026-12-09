"""Kiểm tra các API Sprint 2 (doc 8.9–8.18): hồ sơ, yêu cầu nhận đồ, xét duyệt, bàn giao, luật xóa bài."""
import threading
from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.rows import dict_row

from app.core.errors import ApiError
from tests.conftest import PASSWORD, new_email, schema_conninfo
from tests.test_api import ISO_UTC, SUMMARY_KEYS, USER_KEYS

REQUEST_KEYS = {"id", "postId", "requester", "message", "receiveMethod", "status", "rejectionReason",
                "cancelledBy", "createdAt", "updatedAt"}
MY_REQUEST_KEYS = (REQUEST_KEYS - {"postId", "requester"}) | {"post"}
HANDOVER_KEYS = {"id", "postId", "requestId", "giverId", "receiverId", "receiveMethod", "meetingTime",
                 "meetingLocation", "status", "createdAt", "updatedAt", "completedAt"}


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def future(days: int = 3) -> str:
    return iso(datetime.now(timezone.utc) + timedelta(days=days))


def new_post(client, headers, payload) -> dict:
    res = client.post("/api/posts", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()["post"]


def send_request(client, headers, post_id, *, method="direct", message=None):
    body = {"receiveMethod": method}
    if message is not None:
        body["message"] = message
    return client.post(f"/api/posts/{post_id}/requests", json=body, headers=headers)


def accepted_flow(client, make_user, payload):
    """Chủ bài đăng bài, một người xin nhận và được chấp nhận. Trả dict tiện dùng cho test bàn giao."""
    owner, oh = make_user(full_name="Chủ Bài")
    receiver, rh = make_user(full_name="Người Nhận")
    post = new_post(client, oh, payload)
    request = send_request(client, rh, post["id"], method="shipping").json()["request"]
    body = client.patch(f"/api/requests/{request['id']}/accept", headers=oh).json()
    return {"owner": owner, "oh": oh, "receiver": receiver, "rh": rh, "post": post,
            "request": body["request"], "handover": body["handover"]}


# ---------- Doc 8.9: query danh sách sai thì 400 ----------

def test_list_queries_reject_invalid_values(client, make_user):
    _, headers = make_user()
    cases = [
        ("/api/posts", {"limit": 0}, "limit"),
        ("/api/posts", {"page": 0}, "page"),
        ("/api/posts", {"status": "lost"}, "status"),
        ("/api/users/me/posts", {"limit": 51}, "limit"),
        ("/api/users/me/posts", {"status": "sold"}, "status"),
        ("/api/users/me/requests", {"status": "waiting"}, "status"),
        ("/api/users/me/requests", {"page": "abc"}, "page"),
        ("/api/users/me/handovers", {"role": "buyer"}, "role"),
    ]
    for url, params, field in cases:
        res = client.get(url, params=params, headers=headers)
        assert res.status_code == 400, (url, params)
        assert set(res.json()["errors"]) == {field}, (url, params)


# ---------- Feature 6: hồ sơ ----------

def test_update_me_changes_only_sent_fields(client, make_user, db):
    user, headers = make_user()
    res = client.patch("/api/users/me", json={"fullName": "  Tên Mới  ", "phone": "0987654321",
                                               "address": "Cầu Giấy", "role": "admin", "id": 1}, headers=headers)
    assert res.status_code == 200
    updated = res.json()["user"]
    assert set(updated) == USER_KEYS
    assert updated["fullName"] == "Tên Mới" and updated["phone"] == "0987654321" and updated["address"] == "Cầu Giấy"
    assert updated["email"] == user["email"]  # không gửi thì giữ nguyên
    assert updated["role"] == "user" and updated["id"] == user["id"]  # id, role không sửa được

    cleared = client.patch("/api/users/me", json={"phone": "", "address": None}, headers=headers).json()["user"]
    assert cleared["phone"] is None and cleared["address"] is None  # rỗng hoặc null = xóa

    assert client.patch("/api/users/me", json={}, headers=headers).json()["user"] == cleared
    assert client.get("/api/users/me", headers=headers).json()["user"] == cleared


def test_update_me_email_then_login_with_new_email(client, make_user):
    _, headers = make_user()
    email = new_email()
    res = client.patch("/api/users/me", json={"email": email.upper()}, headers=headers)
    assert res.status_code == 200 and res.json()["user"]["email"] == email  # lưu dạng chữ thường
    assert client.get("/api/users/me", headers=headers).status_code == 200  # token cũ vẫn dùng được
    assert client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200


def test_update_me_validation_and_conflict(client, make_user):
    other, _ = make_user()
    me, headers = make_user()
    assert client.patch("/api/users/me", json={"fullName": "Tên"}).status_code == 401

    bad = client.patch("/api/users/me", json={"fullName": None, "email": "sai", "phone": "123"}, headers=headers)
    assert bad.status_code == 400
    assert bad.json()["errors"] == {"fullName": "Vui lòng nhập họ và tên", "email": "Email không đúng định dạng",
                                    "phone": "Số điện thoại phải gồm đúng 10 chữ số"}
    assert client.patch("/api/users/me", json={"email": None}, headers=headers).json()["errors"] == {
        "email": "Vui lòng nhập email"}

    taken = client.patch("/api/users/me", json={"email": other["email"].upper()}, headers=headers)
    assert taken.status_code == 409 and taken.json() == {"message": "Email đã được sử dụng"}
    assert client.patch("/api/users/me", json={"email": me["email"]}, headers=headers).status_code == 200  # email của chính mình


def test_my_posts_only_mine_with_filter(client, make_user, post_payload):
    _, headers = make_user()
    _, other_headers = make_user()
    first = new_post(client, headers, post_payload)
    second = new_post(client, headers, {**post_payload, "title": post_payload["title"] + " B"})
    new_post(client, other_headers, post_payload)

    assert client.get("/api/users/me/posts").status_code == 401
    body = client.get("/api/users/me/posts", headers=headers).json()
    assert [p["id"] for p in body["data"]] == [second["id"], first["id"]]  # mới nhất trước, không có bài người khác
    assert all(set(p) == SUMMARY_KEYS for p in body["data"])
    assert body["pagination"] == {"page": 1, "limit": 12, "total": 2, "totalPages": 1}

    paged = client.get("/api/users/me/posts", params={"limit": 1, "page": 2}, headers=headers).json()
    assert [p["id"] for p in paged["data"]] == [first["id"]] and paged["pagination"]["totalPages"] == 2
    empty = client.get("/api/users/me/posts", params={"status": "given"}, headers=headers).json()
    assert empty == {"data": [], "pagination": {"page": 1, "limit": 12, "total": 0, "totalPages": 0}}


# ---------- Feature 8: gửi, xem, hủy yêu cầu ----------

def test_create_request_success_and_validation(client, make_user, post_payload):
    _, oh = make_user()
    requester, rh = make_user(full_name="Người Xin")
    post = new_post(client, oh, post_payload)

    assert send_request(client, {}, post["id"]).status_code == 401
    missing = client.post(f"/api/posts/{post['id']}/requests", json={"message": "x" * 1001}, headers=rh)
    assert missing.status_code == 400
    assert set(missing.json()["errors"]) == {"receiveMethod", "message"}
    bad_method = send_request(client, rh, post["id"], method="bay")
    assert bad_method.status_code == 400 and set(bad_method.json()["errors"]) == {"receiveMethod"}

    res = send_request(client, rh, post["id"], message="  Em đang cần áo  ")
    assert res.status_code == 201
    request = res.json()["request"]
    assert set(request) == REQUEST_KEYS
    assert request["postId"] == post["id"]
    assert request["requester"] == {"id": requester["id"], "fullName": "Người Xin"}
    assert request["message"] == "Em đang cần áo" and request["receiveMethod"] == "direct"
    assert request["status"] == "pending" and request["rejectionReason"] is None and request["cancelledBy"] is None
    assert ISO_UTC.match(request["createdAt"])
    assert client.get(f"/api/posts/{post['id']}").json()["post"]["status"] == "available"  # gửi yêu cầu không đổi bài

    no_message = send_request(client, make_user()[1], post["id"], method="shipping", message="   ")
    assert no_message.status_code == 201 and no_message.json()["request"]["message"] is None


def test_create_request_forbidden_and_conflicts(client, make_user, post_payload):
    _, oh = make_user()
    _, rh = make_user()
    post = new_post(client, oh, post_payload)

    assert send_request(client, rh, 999999999).status_code == 404
    assert client.post("/api/posts/abc/requests", json={"receiveMethod": "direct"}, headers=rh).status_code == 404
    own = send_request(client, oh, post["id"])
    assert own.status_code == 403 and own.json() == {"message": "Bạn không thể xin nhận món đồ của chính mình"}

    assert send_request(client, rh, post["id"]).status_code == 201
    again = send_request(client, rh, post["id"])
    assert again.status_code == 409 and again.json() == {"message": "Bạn đã gửi yêu cầu nhận món đồ này"}


def test_send_request_twice_at_once_creates_only_one(client, make_user, post_payload):
    # Bấm "Gửi" 2 lần thật nhanh: chạy song song 2 request thật, DB chỉ nhận 1.
    from app.receive_requests import service
    from app.receive_requests.schemas import CreateRequestBody

    _, oh = make_user()
    requester, _ = make_user()
    requester["full_name"] = requester["fullName"]  # service nhận user theo tên cột DB
    post = new_post(client, oh, post_payload)
    results = run_concurrently(
        [lambda conn: service.create_request(conn, requester, post["id"], CreateRequestBody(receive_method="direct"))] * 2
    )
    assert sorted(map(str, results)) == ["409", "ok"]


def test_my_requests_and_cancel(client, make_user, post_payload):
    _, oh = make_user()
    _, rh = make_user()
    _, stranger = make_user()
    post = new_post(client, oh, post_payload)
    request = send_request(client, rh, post["id"]).json()["request"]
    url = f"/api/requests/{request['id']}/cancel"

    listing = client.get("/api/users/me/requests", headers=rh).json()
    assert listing["pagination"]["total"] == 1
    item = listing["data"][0]
    assert set(item) == MY_REQUEST_KEYS
    assert item["post"] == {"id": post["id"], "title": post["title"], "imageUrl": post["imageUrl"], "status": "available"}

    assert client.patch(url).status_code == 401
    assert client.patch("/api/requests/999999999/cancel", headers=rh).status_code == 404
    assert client.patch(url, headers=stranger).status_code == 403
    assert client.patch(url, headers=oh).status_code == 403  # chủ bài không hủy hộ, chỉ từ chối được

    res = client.patch(url, headers=rh)
    assert res.status_code == 200
    assert res.json()["request"]["status"] == "cancelled" and res.json()["request"]["cancelledBy"] == "requester"
    again = client.patch(url, headers=rh)
    assert again.status_code == 409 and again.json() == {"message": "Chỉ hủy được yêu cầu đang chờ duyệt"}

    assert client.get("/api/users/me/requests", params={"status": "pending"}, headers=rh).json()["data"] == []
    assert send_request(client, rh, post["id"]).status_code == 201  # đã hủy thì được gửi lại


# ---------- Feature 9: xét duyệt ----------

def test_post_requests_list_owner_only(client, make_user, post_payload):
    _, oh = make_user()
    _, a = make_user()
    _, b = make_user()
    post = new_post(client, oh, post_payload)
    first = send_request(client, a, post["id"]).json()["request"]
    second = send_request(client, b, post["id"]).json()["request"]
    url = f"/api/posts/{post['id']}/requests"

    assert client.get(url).status_code == 401
    assert client.get(url, headers=a).status_code == 403
    assert client.get("/api/posts/999999999/requests", headers=oh).status_code == 404

    body = client.get(url, headers=oh).json()
    assert [r["id"] for r in body["data"]] == [second["id"], first["id"]]
    assert all(set(r) == REQUEST_KEYS for r in body["data"])
    client.patch(f"/api/requests/{first['id']}/cancel", headers=a)
    pending = client.get(url, params={"status": "pending"}, headers=oh).json()
    assert [r["id"] for r in pending["data"]] == [second["id"]]


def test_reject_request(client, make_user, post_payload):
    _, oh = make_user()
    _, a = make_user()
    _, b = make_user()
    post = new_post(client, oh, post_payload)
    ra = send_request(client, a, post["id"]).json()["request"]
    rb = send_request(client, b, post["id"]).json()["request"]

    assert client.patch(f"/api/requests/{ra['id']}/reject", headers=a).status_code == 403
    too_long = client.patch(f"/api/requests/{ra['id']}/reject", json={"reason": "x" * 1001}, headers=oh)
    assert too_long.status_code == 400 and set(too_long.json()["errors"]) == {"reason"}

    with_reason = client.patch(f"/api/requests/{ra['id']}/reject", json={"reason": "Đã hẹn người khác"}, headers=oh)
    assert with_reason.status_code == 200
    assert with_reason.json()["request"]["status"] == "rejected"
    assert with_reason.json()["request"]["rejectionReason"] == "Đã hẹn người khác"
    no_body = client.patch(f"/api/requests/{rb['id']}/reject", headers=oh)  # FE không gửi body khi không có lý do
    assert no_body.status_code == 200 and no_body.json()["request"]["rejectionReason"] is None

    again = client.patch(f"/api/requests/{ra['id']}/reject", headers=oh)
    assert again.status_code == 409 and again.json() == {"message": "Yêu cầu này không còn ở trạng thái chờ duyệt"}
    resend = send_request(client, a, post["id"])  # bị từ chối thì không gửi lại cho bài đó
    assert resend.status_code == 409
    assert resend.json() == {"message": "Yêu cầu nhận món đồ này của bạn đã bị từ chối nên không gửi lại được"}
    assert client.get(f"/api/posts/{post['id']}").json()["post"]["status"] == "available"


def test_accept_request_reserves_post_and_opens_handover(client, make_user, post_payload):
    _, oh = make_user()
    receiver, rh = make_user()
    _, other = make_user()
    post = new_post(client, oh, post_payload)
    chosen = send_request(client, rh, post["id"], method="shipping").json()["request"]
    waiting = send_request(client, other, post["id"]).json()["request"]

    assert client.patch(f"/api/requests/{chosen['id']}/accept", headers=rh).status_code == 403
    assert client.patch("/api/requests/999999999/accept", headers=oh).status_code == 404

    res = client.patch(f"/api/requests/{chosen['id']}/accept", headers=oh)
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"request", "post", "handover"}
    assert body["request"]["status"] == "accepted"
    assert body["post"]["status"] == "reserved" and body["post"]["id"] == post["id"]
    handover = body["handover"]
    assert set(handover) == HANDOVER_KEYS
    assert handover["status"] == "pending" and handover["receiveMethod"] == "shipping"  # sao chép từ yêu cầu
    assert handover["requestId"] == chosen["id"] and handover["postId"] == post["id"]
    assert handover["giverId"] == post["owner"]["id"] and handover["receiverId"] == receiver["id"]
    assert handover["meetingTime"] is None and handover["completedAt"] is None

    statuses = {r["id"]: r["status"] for r in client.get(f"/api/posts/{post['id']}/requests", headers=oh).json()["data"]}
    assert statuses == {chosen["id"]: "accepted", waiting["id"]: "pending"}  # yêu cầu khác vẫn chờ

    second = client.patch(f"/api/requests/{waiting['id']}/accept", headers=oh)
    assert second.status_code == 409 and second.json() == {"message": "Món đồ không còn ở trạng thái có thể nhận"}
    again = client.patch(f"/api/requests/{chosen['id']}/accept", headers=oh)
    assert again.status_code == 409 and again.json() == {"message": "Yêu cầu này không còn ở trạng thái chờ duyệt"}

    late = send_request(client, make_user()[1], post["id"])
    assert late.status_code == 409 and late.json() == {"message": "Món đồ không còn ở trạng thái có thể nhận"}
    accepted_again = send_request(client, rh, post["id"])
    assert accepted_again.json() == {"message": "Yêu cầu nhận món đồ này của bạn đã được chấp nhận"}


def test_accept_two_requests_at_once_only_one_wins(client, make_user, post_payload, db):
    # Chủ bài bấm "Chấp nhận" cho 2 người cùng lúc: chạy song song thật, chỉ 1 người được chọn.
    from app.receive_requests import service

    owner, oh = make_user()
    post = new_post(client, oh, post_payload)
    ids = [send_request(client, make_user()[1], post["id"]).json()["request"]["id"] for _ in range(2)]
    results = run_concurrently([lambda conn, rid=rid: service.accept_request(conn, owner, rid) for rid in ids])
    assert sorted(map(str, results)) == ["409", "ok"]
    counts = db.execute(
        "SELECT (SELECT count(*) FROM receive_requests WHERE post_id = %(p)s AND status = 'accepted') AS accepted, "
        "(SELECT count(*) FROM handovers WHERE post_id = %(p)s) AS handovers", {"p": post["id"]},
    ).fetchone()
    assert counts == {"accepted": 1, "handovers": 1}


def run_concurrently(actions) -> list:
    """Chạy các hàm service cùng lúc, mỗi hàm một kết nối DB riêng. Trả 'ok' hoặc mã lỗi của từng hàm."""
    barrier = threading.Barrier(len(actions))
    results: list = []

    def worker(action):
        with psycopg.connect(schema_conninfo(), autocommit=True, prepare_threshold=None, row_factory=dict_row) as conn:
            barrier.wait()
            try:
                action(conn)
                results.append("ok")
            except ApiError as error:
                results.append(error.status_code)

    threads = [threading.Thread(target=worker, args=(action,)) for action in actions]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    return results


# ---------- Feature 10: bàn giao ----------

def test_view_handover_and_contact(client, make_user, post_payload):
    f = accepted_flow(client, make_user, post_payload)
    _, stranger = make_user()
    url = f"/api/posts/{f['post']['id']}/handover"

    for headers in (f["oh"], f["rh"]):
        res = client.get(url, headers=headers)
        assert res.status_code == 200 and res.json() == {"handover": f["handover"]}
    assert client.get(url).status_code == 401
    assert client.get(url, headers=stranger).status_code == 403
    no_handover = client.get(f"/api/posts/{new_post(client, f['oh'], post_payload)['id']}/handover", headers=f["oh"])
    assert no_handover.status_code == 404 and no_handover.json() == {"message": "Bài đăng này chưa có lượt bàn giao"}

    contact_url = f"/api/handovers/{f['handover']['id']}/contact"
    client.patch("/api/users/me", json={"phone": "0912345678", "address": "Hai Bà Trưng"}, headers=f["rh"])
    owner_view = client.get(contact_url, headers=f["oh"]).json()["contact"]
    assert owner_view == {"id": f["receiver"]["id"], "fullName": "Người Nhận", "email": f["receiver"]["email"],
                          "phone": "0912345678", "address": "Hai Bà Trưng"}
    assert client.get(contact_url, headers=f["rh"]).json()["contact"]["id"] == f["owner"]["id"]
    assert client.get(contact_url, headers=stranger).status_code == 403
    assert client.get("/api/handovers/999999999/contact", headers=f["oh"]).status_code == 404


def test_update_handover(client, make_user, post_payload):
    f = accepted_flow(client, make_user, post_payload)
    url = f"/api/handovers/{f['handover']['id']}"
    when = future()

    assert client.patch(url, json={"meetingLocation": "Cổng trường"}, headers=f["rh"]).status_code == 403
    res = client.patch(url, json={"receiveMethod": "direct", "meetingTime": when,
                                  "meetingLocation": "  Cổng trường Bách khoa  "}, headers=f["oh"])
    assert res.status_code == 200
    handover = res.json()["handover"]
    assert handover["receiveMethod"] == "direct" and handover["meetingLocation"] == "Cổng trường Bách khoa"
    assert datetime.fromisoformat(handover["meetingTime"]) == datetime.fromisoformat(when)
    assert client.get(f"/api/posts/{f['post']['id']}/handover", headers=f["rh"]).json()["handover"] == handover

    errors = client.patch(url, json={"meetingTime": iso(datetime.now(timezone.utc) - timedelta(hours=1))},
                          headers=f["oh"]).json()["errors"]
    assert errors == {"meetingTime": "Thời gian không được ở trong quá khứ"}
    bad = client.patch(url, json={"meetingTime": "2026-12-01T08:00:00", "meetingLocation": "   ",
                                  "receiveMethod": "bay"}, headers=f["oh"])
    assert bad.status_code == 400
    assert bad.json()["errors"] == {
        "meetingTime": "Thời gian phải theo dạng ISO 8601 có múi giờ, ví dụ 2026-11-25T08:00:00Z",
        "meetingLocation": "Vui lòng nhập địa điểm",
        "receiveMethod": "Hình thức nhận không hợp lệ (chỉ nhận 'direct' or 'shipping')",
    }
    nulls = client.patch(url, json={"meetingTime": None, "meetingLocation": None}, headers=f["oh"])
    assert set(nulls.json()["errors"]) == {"meetingTime", "meetingLocation"}  # đã ghi thì không xóa về null


def test_complete_handover(client, make_user, post_payload, db):
    f = accepted_flow(client, make_user, post_payload)
    _, late = make_user()
    late_request = send_request(client, late, f["post"]["id"])
    assert late_request.status_code == 409  # bài đang reserved
    # Một người khác đã gửi trước khi được chấp nhận vẫn đang chờ: tạo trực tiếp để kiểm tra bước "từ chối hết"
    waiting_user, waiting_headers = make_user()
    db.execute("INSERT INTO receive_requests (post_id, requester_id, receive_method) VALUES (%s, %s, 'direct')",
               (f["post"]["id"], waiting_user["id"]))
    url = f"/api/handovers/{f['handover']['id']}/complete"

    assert client.patch(url, headers=f["rh"]).status_code == 403  # người nhận không xác nhận được
    res = client.patch(url, headers=f["oh"])
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"handover", "post"}
    assert body["handover"]["status"] == "completed" and ISO_UTC.match(body["handover"]["completedAt"])
    assert body["post"]["status"] == "given"

    mine = client.get("/api/users/me/requests", headers=waiting_headers).json()["data"][0]
    assert mine["status"] == "rejected" and mine["rejectionReason"] == "Món đồ đã được trao"
    chosen = client.get("/api/users/me/requests", headers=f["rh"]).json()["data"][0]
    assert chosen["status"] == "accepted"  # người được chọn giữ accepted

    again = client.patch(url, headers=f["oh"])
    assert again.status_code == 409 and again.json() == {"message": "Lượt bàn giao không còn ở trạng thái chờ bàn giao"}
    assert client.get(f"/api/handovers/{f['handover']['id']}/contact", headers=f["oh"]).status_code == 409
    assert client.patch(f"/api/handovers/{f['handover']['id']}", json={"meetingLocation": "X"},
                        headers=f["oh"]).status_code == 409
    assert client.patch(f"/api/handovers/{f['handover']['id']}/cancel", headers=f["rh"]).status_code == 409
    view = client.get(f"/api/posts/{f['post']['id']}/handover", headers=f["rh"]).json()["handover"]
    assert view["status"] == "completed"  # vẫn xem lại được lượt đã hoàn thành


def test_history(client, make_user, post_payload):
    f = accepted_flow(client, make_user, post_payload)
    client.patch(f"/api/handovers/{f['handover']['id']}/complete", headers=f["oh"])

    giver = client.get("/api/users/me/handovers", headers=f["oh"]).json()
    assert giver["pagination"]["total"] == 1
    item = giver["data"][0]
    assert set(item) == {"id", "post", "role", "partner", "completedAt"}
    assert item["role"] == "giver" and item["partner"] == {"id": f["receiver"]["id"], "fullName": "Người Nhận"}
    assert item["post"] == {"id": f["post"]["id"], "title": f["post"]["title"], "imageUrl": f["post"]["imageUrl"]}

    receiver = client.get("/api/users/me/handovers", headers=f["rh"]).json()["data"][0]
    assert receiver["role"] == "receiver" and receiver["partner"]["fullName"] == "Chủ Bài"
    assert client.get("/api/users/me/handovers", params={"role": "receiver"}, headers=f["oh"]).json()["data"] == []
    assert client.get("/api/users/me/handovers", params={"role": "giver"}, headers=f["oh"]).json()["pagination"]["total"] == 1


def test_cancel_handover_reopens_post(client, make_user, post_payload):
    owner, oh = make_user()
    _, a = make_user()
    _, b = make_user()
    _, stranger = make_user()
    post = new_post(client, oh, post_payload)
    ra = send_request(client, a, post["id"]).json()["request"]
    rb = send_request(client, b, post["id"]).json()["request"]
    first = client.patch(f"/api/requests/{ra['id']}/accept", headers=oh).json()["handover"]

    assert client.patch(f"/api/handovers/{first['id']}/cancel", headers=stranger).status_code == 403
    res = client.patch(f"/api/handovers/{first['id']}/cancel", headers=a)  # người nhận hủy
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"handover", "request", "post"}
    assert body["handover"]["status"] == "cancelled" and body["post"]["status"] == "available"
    assert body["request"]["status"] == "cancelled" and body["request"]["cancelledBy"] == "requester"
    assert client.get(f"/api/posts/{post['id']}/handover", headers=oh).status_code == 404  # lượt đã hủy không trả về

    # Yêu cầu chờ khác vẫn còn, chủ bài chọn tiếp được; lần này chủ bài hủy
    second = client.patch(f"/api/requests/{rb['id']}/accept", headers=oh).json()["handover"]
    owner_cancel = client.patch(f"/api/handovers/{second['id']}/cancel", headers=oh).json()
    assert owner_cancel["request"]["cancelledBy"] == "owner"
    assert send_request(client, a, post["id"]).status_code == 201  # yêu cầu đã hủy thì gửi lại được


# ---------- Doc 8.17: luật xóa bài Sprint 2 ----------

def test_delete_rules(client, make_user, post_payload, db):
    _, oh = make_user()
    requester, rh = make_user()
    post = new_post(client, oh, post_payload)
    url = f"/api/posts/{post['id']}"
    request = send_request(client, rh, post["id"]).json()["request"]

    pending = client.delete(url, headers=oh)
    assert pending.status_code == 409
    assert pending.json() == {"message": "Bài đăng đang có yêu cầu chờ duyệt, hãy xử lý các yêu cầu trước khi xóa"}

    handover = client.patch(f"/api/requests/{request['id']}/accept", headers=oh).json()["handover"]
    reserved = client.delete(url, headers=oh)
    assert reserved.status_code == 409
    assert reserved.json() == {"message": "Món đồ đang được giữ cho người nhận, hãy hủy bàn giao trước khi xóa"}

    client.patch(f"/api/handovers/{handover['id']}/cancel", headers=oh)  # bài về available, chỉ còn yêu cầu đã hủy
    res = client.delete(url, headers=oh)
    assert res.status_code == 204
    row = db.execute("SELECT deleted_at FROM posts WHERE id = %s", (post["id"],)).fetchone()
    assert row is not None and row["deleted_at"] is not None  # từng có yêu cầu -> chỉ ẩn, giữ lịch sử

    assert client.get(url).status_code == 404
    assert client.patch(url, json={"description": "Sửa bài đã ẩn"}, headers=oh).status_code == 404
    assert client.delete(url, headers=oh).status_code == 404
    assert client.get(f"{url}/requests", headers=oh).status_code == 404
    assert send_request(client, make_user()[1], post["id"]).status_code == 404
    assert post["id"] not in [p["id"] for p in client.get("/api/users/me/posts", headers=oh).json()["data"]]
    keyword = post_payload["title"].split()[-1]
    assert client.get("/api/posts", params={"q": keyword}).json()["data"] == []
    history = client.get("/api/users/me/requests", headers=rh).json()["data"]
    assert [r["id"] for r in history] == [request["id"]]  # người xin nhận vẫn thấy lịch sử của mình


def test_delete_given_post_409(client, make_user, post_payload):
    f = accepted_flow(client, make_user, post_payload)
    client.patch(f"/api/handovers/{f['handover']['id']}/complete", headers=f["oh"])
    res = client.delete(f"/api/posts/{f['post']['id']}", headers=f["oh"])
    assert res.status_code == 409 and res.json() == {"message": "Không thể xóa bài đăng đã trao để giữ lịch sử"}
