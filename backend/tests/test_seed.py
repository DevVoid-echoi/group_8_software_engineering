"""scripts/seed_demo.py phải chạy được nhiều lần và tạo dữ liệu đúng luật Sprint 2."""
from scripts import seed_demo
from tests.conftest import schema_conninfo


def test_seed_demo_runs_twice_and_data_is_consistent(client, db, monkeypatch):
    monkeypatch.setattr(seed_demo, "_conninfo", schema_conninfo)
    seed_demo.main()
    seed_demo.main()  # lần 2 không tạo trùng

    demo = {r["title"]: r for r in db.execute(
        """
        SELECT p.title, p.status,
               array_agg(r.status ORDER BY r.id) FILTER (WHERE r.id IS NOT NULL) AS requests,
               (SELECT h.status FROM handovers h WHERE h.post_id = p.id) AS handover
        FROM posts p
        JOIN users u ON u.id = p.owner_id AND u.email IN ('a@gmail.com', 'b@gmail.com', 'c@gmail.com')
        LEFT JOIN receive_requests r ON r.post_id = p.id
        GROUP BY p.id
        """
    )}
    assert len(demo) == 5
    assert demo["Áo khoác mùa đông"]["requests"] == ["pending"]
    assert demo["Chuột máy tính có dây Logitech"]["requests"] == ["rejected"]
    assert (demo["Nồi cơm điện mini 1.2L"]["status"], demo["Nồi cơm điện mini 1.2L"]["handover"]) == ("reserved", "pending")
    assert (demo["Bàn học gấp gọn gỗ thông"]["status"], demo["Bàn học gấp gọn gỗ thông"]["handover"]) == ("given", "completed")
    assert demo["Giáo trình Giải tích 1 và Đại số tuyến tính"]["requests"] is None

    # Đăng nhập được bằng mật khẩu mẫu, và người nhận xem được bàn giao qua API thật
    token = client.post("/api/auth/login", json={"email": "b@gmail.com", "password": "matkhau123"}).json()["token"]
    mine = client.get("/api/users/me/requests", headers={"Authorization": f"Bearer {token}"}).json()["data"]
    assert {r["post"]["title"]: r["status"] for r in mine} == {
        "Nồi cơm điện mini 1.2L": "accepted", "Chuột máy tính có dây Logitech": "rejected"}
