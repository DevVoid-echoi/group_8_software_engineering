"""Test tái hiện và kiểm chứng các lỗi phát hiện khi review (DR10-DR11)."""
import threading
import time

import psycopg
import pytest

from app.reviews.repository import rating_summary
from tests.conftest import schema_conninfo
from tests.test_sprint2 import accepted_flow, new_post, send_request


def _wait_until_blocked(db, timeout: float = 5.0) -> None:
    """Chờ tới khi có một kết nối của app đang đợi khóa trong Postgres."""
    end = time.time() + timeout
    while time.time() < end:
        row = db.execute(
            "SELECT count(*) AS n FROM pg_stat_activity "
            "WHERE wait_event_type = 'Lock' AND datname = current_database()"
        ).fetchone()
        if row["n"]:
            return
        time.sleep(0.05)
    raise AssertionError("Request không đi vào trạng thái chờ khóa")


def test_update_handover_locks_post_before_handover(client, make_user, db, post_payload):
    """Người cho sửa bàn giao trong lúc một luồng khác (hủy/hoàn thành) đang giữ khóa bài."""
    flow = accepted_flow(client, make_user, post_payload)
    handover_id, post_id = flow["handover"]["id"], flow["post"]["id"]
    result = {}

    def update():
        result["res"] = client.patch(
            f"/api/handovers/{handover_id}", json={"meetingLocation": "Cổng trường"}, headers=flow["oh"]
        )

    with psycopg.connect(schema_conninfo(), prepare_threshold=None) as other:
        with other.transaction():
            other.execute("SELECT id FROM posts WHERE id = %s FOR UPDATE", (post_id,))  # bước 1 của hủy
            thread = threading.Thread(target=update)
            thread.start()
            _wait_until_blocked(db)
            other.execute("SELECT id FROM handovers WHERE id = %s FOR UPDATE", (handover_id,))  # bước 2
    thread.join(15)
    assert result["res"].status_code == 200, result["res"].text


def test_cannot_accept_request_of_locked_user(client, make_user, db, post_payload):
    _, owner_headers = make_user(full_name="Chủ Bài")
    receiver, receiver_headers = make_user(full_name="Người Bị Khóa")
    post = new_post(client, owner_headers, post_payload)
    request = send_request(client, receiver_headers, post["id"]).json()["request"]
    _, admin_headers = make_user(role="admin")
    locked = client.patch(f"/api/admin/users/{receiver['id']}/lock", json={"reason": "Vi phạm"}, headers=admin_headers)
    assert locked.status_code == 200, locked.text

    res = client.patch(f"/api/requests/{request['id']}/accept", headers=owner_headers)

    assert res.status_code == 409, res.text
    status = db.execute("SELECT status FROM posts WHERE id = %s", (post["id"],)).fetchone()["status"]
    assert status == "available"


def test_many_concurrent_requests_do_not_exhaust_pool(client):
    """60 request đọc đồng thời (nhiều hơn 40 luồng của threadpool) đều phải trả 200."""
    codes = []
    barrier = threading.Barrier(60)

    def call():
        barrier.wait()
        codes.append(client.get("/api/categories").status_code)

    threads = [threading.Thread(target=call) for _ in range(60)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert codes == [200] * 60


@pytest.mark.parametrize(
    ("ratings", "expected"),
    [([5, 4, 4, 4], 4.3), ([2, 1, 1, 1], 1.3), ([5, 4, 4], 4.3), ([5, 5], 5.0), ([], None)],
)
def test_rating_average_rounds_half_up(ratings, expected):
    """Doc 8: điểm trung bình làm tròn 1 chữ số thập phân (4.25 -> 4.3)."""
    rows = [{"rating": star, "n": ratings.count(star)} for star in set(ratings)]

    class FakeConn:
        def execute(self, *_args):
            return self

        def fetchall(self):
            return rows

    assert rating_summary(FakeConn(), 1)["average"] == expected
