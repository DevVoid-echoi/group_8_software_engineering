"""Test tái hiện và kiểm chứng các lỗi phát hiện khi review (DR10-DR11)."""
import threading
import time

import psycopg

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
