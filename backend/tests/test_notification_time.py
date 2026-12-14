"""BUG-02: giờ hẹn trong thông báo handover_updated phải là giờ Việt Nam (doc 8.21, US11.3).

Câu thông báo được ghép sẵn giờ rồi lưu vào database. Trước đây giờ được đổi theo múi giờ của máy chạy
server, nên server chạy UTC (cloud, Docker, CI) ghi lệch 7 tiếng, có khi lệch cả ngày.
"""
import time
from datetime import datetime, timedelta, timezone

import pytest

from app.handovers.service import _format_handover_detail
from tests.test_sprint2 import accepted_flow

VN = timezone(timedelta(hours=7))


@pytest.fixture
def server_in_utc(monkeypatch):
    """Giả lập máy chạy server đặt múi giờ UTC, như máy chủ cloud, Docker, GitHub Actions.
    Windows không đổi được múi giờ của tiến trình đang chạy nên bỏ qua bước giả lập; CI chạy Ubuntu (UTC)."""
    if not hasattr(time, "tzset"):
        yield
        return
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def test_handover_detail_uses_vietnam_time(server_in_utc):
    # 23:30 UTC ngày 15/01 = 06:30 sáng 16/01 giờ Việt Nam: sai múi giờ thì lệch cả giờ lẫn ngày.
    meeting = datetime(2027, 1, 15, 23, 30, tzinfo=timezone.utc)
    assert _format_handover_detail("direct", meeting, "Cổng trường") == \
        "nhận trực tiếp - 06:30 16/01/2027 - tại Cổng trường"


def test_handover_updated_notification_uses_vietnam_time(client, make_user, post_payload, server_in_utc):
    f = accepted_flow(client, make_user, post_payload)
    # Chủ bài hẹn 06:30 sáng giờ Việt Nam, khoảng một tháng sau (giờ UTC là 23:30 hôm trước).
    meeting = (datetime.now(VN) + timedelta(days=30)).replace(hour=6, minute=30, second=0, microsecond=0)
    res = client.patch(f"/api/handovers/{f['handover']['id']}", headers=f["oh"],
                       json={"meetingTime": meeting.isoformat(), "meetingLocation": "Cổng trường ĐHBK"})
    assert res.status_code == 200
    saved = datetime.fromisoformat(res.json()["handover"]["meetingTime"])
    assert saved == meeting and saved.astimezone(timezone.utc).day != meeting.day  # API vẫn trả UTC, đúng

    notif = client.get("/api/users/me/notifications", headers=f["rh"]).json()["data"][0]
    assert notif["type"] == "handover_updated"
    assert f"{meeting:%H:%M %d/%m/%Y} - tại Cổng trường ĐHBK" in notif["message"], notif["message"]
