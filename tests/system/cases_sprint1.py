"""Test case Sprint 1: quy ước chung, tài khoản (US01–US03), danh mục, bài đăng (US04–US09)."""
import base64
import json
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from framework import PASSWORD, Ctx, case

# ================= CHUNG =================


@case("CMN-01", "Chung", "Kiểm tra server và kết nối database",
      steps=["GET /api/health"], expected="200, backend kết nối được database", priority="Cao")
def _(t: Ctx):
    t.expect(t.get("/api/health"), 200)


@case("CMN-02", "Chung", "Gọi đường dẫn không tồn tại",
      steps=["GET /api/khong-ton-tai"], expected='404, message "Không tìm thấy dữ liệu"', priority="Thấp")
def _(t: Ctx):
    t.expect(t.get("/api/khong-ton-tai"), 404, "Không tìm thấy dữ liệu")


@case("CMN-03", "Chung", "Gọi sai phương thức HTTP",
      steps=["DELETE /api/categories"], expected='405, message "Phương thức không được hỗ trợ"', priority="Thấp")
def _(t: Ctx):
    t.expect(t.delete("/api/categories"), 405, "Phương thức không được hỗ trợ")


@case("CMN-04", "Chung", "Gửi body không phải JSON hợp lệ",
      steps=["POST /api/auth/login với body `{email:` (JSON hỏng)"],
      expected='400, message "Dữ liệu không hợp lệ"', priority="Trung bình")
def _(t: Ctx):
    res = t.post("/api/auth/login", content=b"{email:", headers={"Content-Type": "application/json"})
    t.expect(res, 400)


@case("CMN-05", "Chung", "Lỗi dữ liệu có đúng format { message, errors }",
      steps=["POST /api/auth/register với body rỗng {}"],
      expected="400, có message và errors theo từng trường fullName, email, password (spec 8.3)", priority="Trung bình")
def _(t: Ctx):
    body = t.expect(t.post("/api/auth/register", json={}), 400)
    t.check(isinstance(body.get("message"), str), "Thiếu message")
    t.check({"fullName", "email", "password"} <= set(body.get("errors", {})), f"errors thiếu trường: {body}")


@case("CMN-06", "Chung", "Mã không phải số trong đường dẫn",
      steps=["GET /api/posts/abc"], expected='404 "Không tìm thấy dữ liệu" (quy ước nhóm, không lộ lỗi kiểu dữ liệu)',
      priority="Thấp")
def _(t: Ctx):
    t.expect(t.get("/api/posts/abc"), 404)


# ================= TÀI KHOẢN =================


@case("AUTH-01", "US01", "Đăng ký thành công",
      pre="Email chưa có trong hệ thống",
      steps=["POST /api/auth/register {fullName, email, password ≥ 8 ký tự, phone, address}"],
      expected="201, trả user có role = user, không có mật khẩu hay passwordHash")
def _(t: Ctx):
    body = t.expect(t.post("/api/auth/register", json={
        "fullName": "Nguyễn Test", "email": "dangky-moi-01@example.com", "password": PASSWORD,
        "phone": "0912345678", "address": "Cầu Giấy, Hà Nội"}), 201)
    user = body["user"]
    t.check(user["role"] == "user" and user["email"] == "dangky-moi-01@example.com", f"Sai user: {user}")
    t.check("password" not in user and "passwordHash" not in user, "Lộ mật khẩu trong response")


@case("AUTH-02", "US01", "Đăng ký trùng email (khác hoa thường)",
      pre="Đã có tài khoản email x@example.com",
      steps=["POST /api/auth/register với email X@EXAMPLE.COM"],
      expected='409, message "Email đã được sử dụng"')
def _(t: Ctx):
    u = t.user()
    t.expect(t.post("/api/auth/register", json={"fullName": "Trùng", "email": u.email.upper(), "password": PASSWORD}),
             409, "Email đã được sử dụng")


@case("AUTH-03", "US01", "Đăng ký thiếu trường bắt buộc",
      steps=["POST /api/auth/register chỉ có email"],
      expected="400, errors có fullName và password", priority="Trung bình")
def _(t: Ctx):
    body = t.expect(t.post("/api/auth/register", json={"email": "thieu@example.com"}), 400)
    t.check({"fullName", "password"} <= set(body["errors"]), f"errors: {body['errors']}")


@case("AUTH-04", "US01", "Mật khẩu ngắn hơn 8 ký tự",
      steps=["POST /api/auth/register với password = 1234567"], expected="400, lỗi ở trường password",
      priority="Trung bình")
def _(t: Ctx):
    t.expect(t.post("/api/auth/register", json={"fullName": "Ngắn", "email": "ngan@example.com", "password": "1234567"}),
             400, error_field="password")


@case("AUTH-05", "US01", "Mật khẩu dài quá 72 byte (giới hạn bcrypt)",
      steps=["POST /api/auth/register với password 73 ký tự"],
      expected='400, errors.password = "Mật khẩu quá dài (tối đa 72 ký tự không dấu)"', priority="Thấp")
def _(t: Ctx):
    body = t.expect(t.post("/api/auth/register", json={"fullName": "Dài", "email": "dai@example.com",
                                                        "password": "a" * 73}), 400, error_field="password")
    t.check(body["errors"]["password"] == "Mật khẩu quá dài (tối đa 72 ký tự không dấu)", str(body["errors"]))


@case("AUTH-06", "US01", "Email sai định dạng và số điện thoại sai",
      steps=["POST /api/auth/register với email = abc, phone = 123"],
      expected='400, errors.email và errors.phone = "Số điện thoại phải gồm đúng 10 chữ số"', priority="Trung bình")
def _(t: Ctx):
    body = t.expect(t.post("/api/auth/register", json={"fullName": "Sai", "email": "abc", "password": PASSWORD,
                                                        "phone": "123"}), 400)
    t.check("email" in body["errors"], str(body["errors"]))
    t.check(body["errors"].get("phone") == "Số điện thoại phải gồm đúng 10 chữ số", str(body["errors"]))


@case("AUTH-07", "US01", "Họ tên chỉ có 1 ký tự",
      steps=["POST /api/auth/register với fullName = A"], expected="400, lỗi ở trường fullName (2–100 ký tự)",
      priority="Thấp")
def _(t: Ctx):
    t.expect(t.post("/api/auth/register", json={"fullName": "A", "email": "mot@example.com", "password": PASSWORD}),
             400, error_field="fullName")


@case("AUTH-08", "US02", "Đăng nhập thành công",
      pre="Đã có tài khoản",
      steps=["POST /api/auth/login {email, password đúng}"],
      expected="200, trả token JWT và user; dùng token gọi GET /api/users/me được 200")
def _(t: Ctx):
    u = t.user()
    body = t.expect(t.post("/api/auth/login", json={"email": u.email, "password": PASSWORD}), 200)
    t.check(body["token"].count(".") == 2, "Token không phải JWT")
    me = t.expect(t.get("/api/users/me", headers={"Authorization": f"Bearer {body['token']}"}), 200)
    t.check(me["user"]["id"] == u.id, "Sai người dùng")


@case("AUTH-09", "US02", "Đăng nhập sai mật khẩu",
      steps=["POST /api/auth/login với mật khẩu sai"], expected='401, message "Email hoặc mật khẩu không đúng"')
def _(t: Ctx):
    u = t.user()
    t.expect(t.post("/api/auth/login", json={"email": u.email, "password": "sai-mat-khau"}), 401,
             "Email hoặc mật khẩu không đúng")


@case("AUTH-10", "US02", "Đăng nhập email chưa đăng ký",
      steps=["POST /api/auth/login với email không tồn tại"],
      expected="401, cùng câu thông báo như sai mật khẩu (không lộ email nào đã đăng ký)", kind="Bảo mật")
def _(t: Ctx):
    t.expect(t.post("/api/auth/login", json={"email": "khong-ton-tai@example.com", "password": PASSWORD}), 401,
             "Email hoặc mật khẩu không đúng")


@case("AUTH-11", "US02", "Đăng nhập thiếu trường",
      steps=["POST /api/auth/login {email: ''}"], expected="400, lỗi ở email và password", priority="Trung bình")
def _(t: Ctx):
    body = t.expect(t.post("/api/auth/login", json={"email": ""}), 400)
    t.check({"email", "password"} <= set(body["errors"]), str(body["errors"]))


@case("AUTH-12", "US03", "Xem tài khoản khi chưa đăng nhập",
      steps=["GET /api/users/me không gửi token"], expected="401", kind="Phân quyền")
def _(t: Ctx):
    t.expect(t.get("/api/users/me"), 401)


@case("AUTH-13", "US03", "Token sai hoặc bị sửa",
      steps=["GET /api/users/me với token = abc.def.ghi"],
      expected='401, message "Phiên đăng nhập không hợp lệ hoặc đã hết hạn"', kind="Bảo mật")
def _(t: Ctx):
    t.expect(t.get("/api/users/me", headers={"Authorization": "Bearer abc.def.ghi"}), 401,
             "Phiên đăng nhập không hợp lệ hoặc đã hết hạn")


@case("AUTH-14", "US01", "Mật khẩu lưu dạng băm bcrypt",
      pre="Vừa đăng ký một tài khoản",
      steps=["Đọc cột password_hash trong bảng users"], expected="Bắt đầu bằng $2b$, không chứa mật khẩu gốc",
      kind="Bảo mật")
def _(t: Ctx):
    u = t.user()
    row = t.db.execute("SELECT password_hash FROM users WHERE id = %s", (u.id,)).fetchone()
    t.check(row["password_hash"].startswith("$2b$") and PASSWORD not in row["password_hash"], "Mật khẩu chưa băm")


# Token tự ký bằng đúng secret của server, để thử token hết hạn và token bị sửa (AUTH-15…17).
INVALID_SESSION = "Phiên đăng nhập không hợp lệ hoặc đã hết hạn"


def _b64(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()


def _sign(user_id: int, *, secret: str | None = None, **override) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "role": "user", "iat": now, "exp": now + timedelta(days=1), **override}
    return jwt.encode(payload, secret or s.jwt_secret, algorithm=s.jwt_algorithm)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@case("AUTH-15", "US03", "Token thật nhưng đã hết hạn",
      pre="Token ký đúng secret của server, exp sớm hơn hiện tại 1 giây",
      steps=["GET /api/users/me với token còn hạn (đối chứng)", "GET /api/users/me với token đã hết hạn"],
      expected='Token còn hạn: 200. Token hết hạn: 401 "Phiên đăng nhập không hợp lệ hoặc đã hết hạn"',
      kind="Bảo mật")
def _(t: Ctx):
    u = t.user()
    t.expect(t.get("/api/users/me", headers=_bearer(_sign(u.id))), 200)
    expired = _sign(u.id, exp=datetime.now(timezone.utc) - timedelta(seconds=1))
    t.expect(t.get("/api/users/me", headers=_bearer(expired)), 401, INVALID_SESSION)


@case("AUTH-16", "US03, US14.1", "Sửa nội dung token để mạo danh người khác hoặc lên admin",
      pre="Có token thật của A",
      steps=["Đổi sub trong token sang id của B, role thành admin, giữ nguyên chữ ký",
             "GET /api/users/me", "GET /api/admin/users"],
      expected='Cả hai 401 "Phiên đăng nhập không hợp lệ hoặc đã hết hạn": chữ ký không khớp nội dung',
      kind="Bảo mật")
def _(t: Ctx):
    a, b = t.user(), t.user()
    header, payload, signature = a.token.split(".")
    data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    forged = f"{header}.{_b64({**data, 'sub': str(b.id), 'role': 'admin'})}.{signature}"
    t.expect(t.get("/api/users/me", headers=_bearer(forged)), 401, INVALID_SESSION)
    t.expect(t.get("/api/admin/users", headers=_bearer(forged)), 401, INVALID_SESSION)


@case("AUTH-17", "US03", "Token ký bằng secret khác hoặc không có chữ ký",
      steps=["GET /api/users/me với token ký bằng secret khác",
             "GET /api/users/me với token alg = none, không có chữ ký"],
      expected='Cả hai 401 "Phiên đăng nhập không hợp lệ hoặc đã hết hạn"', kind="Bảo mật")
def _(t: Ctx):
    u = t.user()
    wrong = _sign(u.id, secret="khong-phai-secret-cua-server-0123456789")
    unsigned = f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64({'sub': str(u.id), 'exp': 4102444800})}."
    t.expect(t.get("/api/users/me", headers=_bearer(wrong)), 401, INVALID_SESSION)
    t.expect(t.get("/api/users/me", headers=_bearer(unsigned)), 401, INVALID_SESSION)


# ================= DANH MỤC =================


@case("CAT-01", "US06, US7.2", "Lấy danh sách danh mục",
      steps=["GET /api/categories"], expected="200, có 5 danh mục mẫu (Sách vở, Quần áo, Đồ gia dụng, Đồ điện tử, Đồ dùng học tập)")
def _(t: Ctx):
    names = {c["name"] for c in t.expect(t.get("/api/categories"), 200)["data"]}
    t.check({"Sách vở", "Quần áo", "Đồ gia dụng", "Đồ điện tử", "Đồ dùng học tập"} <= names, str(names))


# ================= BÀI ĐĂNG =================


@case("POST-01", "US06", "Đăng bài thành công",
      pre="Đã đăng nhập",
      steps=["POST /api/posts {title, categoryId, description, itemCondition, location, imageUrl}"],
      expected="201, bài có status = available, owner là người đăng")
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    t.check(post["status"] == "available" and post["owner"]["id"] == u.id, str(post))


@case("POST-02", "US06", "Đăng bài khi chưa đăng nhập",
      steps=["POST /api/posts không gửi token"], expected="401", kind="Phân quyền")
def _(t: Ctx):
    t.expect(t.post("/api/posts", json=Ctx.post_payload()), 401)


@case("POST-03", "US06", "Tên món đồ ngắn hơn 5 ký tự",
      steps=["POST /api/posts với title = Áo"], expected="400, lỗi ở trường title", priority="Trung bình")
def _(t: Ctx):
    t.expect(t.post("/api/posts", t.user(), json=Ctx.post_payload(title="Áo")), 400, error_field="title")


@case("POST-04", "US06", "Danh mục không tồn tại",
      steps=["POST /api/posts với categoryId = 9999"], expected="400, lỗi ở trường categoryId", priority="Trung bình")
def _(t: Ctx):
    t.expect(t.post("/api/posts", t.user(), json=Ctx.post_payload(categoryId=9999)), 400, error_field="categoryId")


@case("POST-05", "US06", "Link ảnh không phải http/https",
      steps=["POST /api/posts với imageUrl = javascript:alert(1)"],
      expected='400, errors.imageUrl = "Link ảnh phải bắt đầu bằng http:// hoặc https://"', kind="Bảo mật")
def _(t: Ctx):
    body = t.expect(t.post("/api/posts", t.user(), json=Ctx.post_payload(imageUrl="javascript:alert(1)")), 400,
                    error_field="imageUrl")
    t.check(body["errors"]["imageUrl"] == "Link ảnh phải bắt đầu bằng http:// hoặc https://", str(body["errors"]))


@case("POST-06", "US06", "Tình trạng món đồ ngoài danh sách",
      steps=["POST /api/posts với itemCondition = broken"], expected="400, lỗi ở trường itemCondition",
      priority="Thấp")
def _(t: Ctx):
    t.expect(t.post("/api/posts", t.user(), json=Ctx.post_payload(itemCondition="broken")), 400,
             error_field="itemCondition")


@case("POST-07", "US04", "Xem danh sách bài có phân trang",
      pre="Có ít nhất 3 bài đăng",
      steps=["GET /api/posts?page=1&limit=2"],
      expected="200, data có tối đa 2 bài, pagination có page, limit, total, totalPages; bài mới nhất đứng đầu")
def _(t: Ctx):
    u = t.user()
    for _ in range(3):
        last = t.new_post(u)
    body = t.expect(t.get("/api/posts", params={"page": 1, "limit": 2}), 200)
    t.check(len(body["data"]) == 2, f"Có {len(body['data'])} bài")
    t.check({"page", "limit", "total", "totalPages"} <= set(body["pagination"]), str(body["pagination"]))
    t.check(body["data"][0]["id"] == last["id"], "Bài mới nhất không đứng đầu")


@case("POST-08", "US04", "Tham số phân trang sai",
      steps=["GET /api/posts?page=0", "GET /api/posts?limit=51"],
      expected='Cả hai 400: "Số trang phải là số nguyên từ 1 trở lên", "Số mục mỗi trang phải là số nguyên từ 1 đến 50"',
      priority="Trung bình")
def _(t: Ctx):
    b1 = t.expect(t.get("/api/posts", params={"page": 0}), 400, error_field="page")
    b2 = t.expect(t.get("/api/posts", params={"limit": 51}), 400, error_field="limit")
    t.check(b1["errors"]["page"] == "Số trang phải là số nguyên từ 1 trở lên", str(b1))
    t.check(b2["errors"]["limit"] == "Số mục mỗi trang phải là số nguyên từ 1 đến 50", str(b2))


@case("POST-09", "US05, US7.5", "Xem chi tiết bài đăng",
      steps=["GET /api/posts/:id"], expected="200, có mô tả, tình trạng, khu vực, danh mục, chủ bài (không có email/SĐT chủ bài)")
def _(t: Ctx):
    post = t.new_post(t.user())
    body = t.expect(t.get(f"/api/posts/{post['id']}"), 200)["post"]
    t.check(body["description"] and body["category"]["id"] == 2 and body["owner"]["fullName"], str(body))
    t.check("email" not in body["owner"] and "phone" not in body["owner"], "Lộ liên hệ chủ bài")


@case("POST-10", "US05", "Xem chi tiết bài không tồn tại",
      steps=["GET /api/posts/999999"], expected='404, message "Không tìm thấy bài đăng"', priority="Trung bình")
def _(t: Ctx):
    t.expect(t.get("/api/posts/999999"), 404, "Không tìm thấy bài đăng")


@case("POST-11", "US7.1", "Tìm theo từ khóa, không phân biệt hoa thường",
      steps=["Tạo bài tiêu đề chứa 'Quạt Điện Senko'", "GET /api/posts?q=quạt điện"],
      expected="200, kết quả có bài vừa tạo, mọi bài trong kết quả đều chứa từ khóa")
def _(t: Ctx):
    post = t.new_post(t.user(), title="Quạt Điện Senko để bàn")
    data = t.expect(t.get("/api/posts", params={"q": "quạt điện", "limit": 50}), 200)["data"]
    t.check(post["id"] in [p["id"] for p in data], "Không tìm thấy bài")
    t.check(all("quạt điện" in p["title"].lower() for p in data), "Có bài không chứa từ khóa")


@case("POST-12", "US7.2", "Lọc theo danh mục",
      steps=["GET /api/posts?categoryId=1"], expected="200, mọi bài có category.id = 1")
def _(t: Ctx):
    t.new_post(t.user(), categoryId=1)
    data = t.expect(t.get("/api/posts", params={"categoryId": 1, "limit": 50}), 200)["data"]
    t.check(data and all(p["category"]["id"] == 1 for p in data), "Lọc danh mục sai")


@case("POST-13", "US7.3", "Lọc theo khu vực",
      steps=["Tạo bài ở 'Thanh Xuân, Hà Nội'", "GET /api/posts?location=thanh xuân"],
      expected="200, mọi bài có location chứa 'Thanh Xuân'")
def _(t: Ctx):
    t.new_post(t.user(), location="Thanh Xuân, Hà Nội")
    data = t.expect(t.get("/api/posts", params={"location": "thanh xuân", "limit": 50}), 200)["data"]
    t.check(data and all("thanh xuân" in p["location"].lower() for p in data), "Lọc khu vực sai")


@case("POST-14", "US7.4", "Lọc theo trạng thái và giá trị trạng thái sai",
      steps=["GET /api/posts?status=reserved", "GET /api/posts?status=abc"],
      expected="Lần 1: 200, mọi bài đều reserved. Lần 2: 400 lỗi ở trường status")
def _(t: Ctx):
    t.accepted()
    data = t.expect(t.get("/api/posts", params={"status": "reserved", "limit": 50}), 200)["data"]
    t.check(data and all(p["status"] == "reserved" for p in data), "Lọc trạng thái sai")
    t.expect(t.get("/api/posts", params={"status": "abc"}), 400, error_field="status")


@case("POST-15", "US7.1", "Từ khóa chứa ký tự SQL đặc biệt",
      steps=["GET /api/posts?q=' OR 1=1 --", "GET /api/posts?q=100%"],
      expected="200, không lỗi 500, không trả về toàn bộ bài (từ khóa được xử lý như chữ thường)", kind="Bảo mật")
def _(t: Ctx):
    data = t.expect(t.get("/api/posts", params={"q": "' OR 1=1 --"}), 200)["data"]
    t.check(data == [], f"Trả về {len(data)} bài")
    t.expect(t.get("/api/posts", params={"q": "100%"}), 200)


@case("POST-16", "US07", "Chủ bài sửa bài",
      steps=["PATCH /api/posts/:id {title mới, location mới}"], expected="200, chỉ 2 trường đó đổi, trường khác giữ nguyên")
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    body = t.expect(t.patch(f"/api/posts/{post['id']}", u, json={"title": "Tên mới đã sửa", "location": "Đống Đa"}),
                    200)["post"]
    t.check(body["title"] == "Tên mới đã sửa" and body["location"] == "Đống Đa", str(body))
    t.check(body["description"] == post["description"], "Trường không gửi bị đổi")


@case("POST-17", "US07", "Người khác sửa bài",
      steps=["Người B gọi PATCH /api/posts/:id của người A"],
      expected='403, message "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình"', kind="Phân quyền")
def _(t: Ctx):
    post = t.new_post(t.user())
    t.expect(t.patch(f"/api/posts/{post['id']}", t.user(), json={"title": "Sửa trộm bài"}), 403,
             "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình")


@case("POST-18", "US07", "Sửa bài với giá trị null hoặc rỗng",
      steps=["PATCH /api/posts/:id {title: null}", "PATCH /api/posts/:id {description: '   '}"],
      expected="Cả hai 400, bài không đổi", priority="Trung bình")
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    t.expect(t.patch(f"/api/posts/{post['id']}", u, json={"title": None}), 400, error_field="title")
    t.expect(t.patch(f"/api/posts/{post['id']}", u, json={"description": "   "}), 400, error_field="description")


@case("POST-19", "US09", "Không cho đổi trạng thái bài bằng tay",
      steps=["PATCH /api/posts/:id {status: given}"],
      expected='409, message "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn giao"')
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    t.expect(t.patch(f"/api/posts/{post['id']}", u, json={"status": "given"}), 409,
             "Trạng thái bài chỉ thay đổi qua xét duyệt và bàn giao")


@case("POST-20", "US08", "Xóa bài chưa có yêu cầu",
      steps=["DELETE /api/posts/:id", "GET /api/posts/:id"], expected="204, sau đó xem chi tiết trả 404")
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    t.expect(t.delete(f"/api/posts/{post['id']}", u), 204)
    t.expect(t.get(f"/api/posts/{post['id']}"), 404)


@case("POST-21", "US08", "Xóa bài đang có yêu cầu chờ duyệt",
      steps=["Người B gửi yêu cầu", "Chủ bài DELETE /api/posts/:id"],
      expected='409, "Bài đăng đang có yêu cầu chờ duyệt, hãy xử lý các yêu cầu trước khi xóa"')
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    t.send_request(t.user(), post["id"])
    t.expect(t.delete(f"/api/posts/{post['id']}", u), 409,
             "Bài đăng đang có yêu cầu chờ duyệt, hãy xử lý các yêu cầu trước khi xóa")


@case("POST-22", "US08", "Xóa bài đang giữ cho người nhận",
      steps=["Chủ bài chấp nhận yêu cầu (bài reserved)", "DELETE /api/posts/:id"],
      expected='409, "Món đồ đang được giữ cho người nhận, hãy hủy bàn giao trước khi xóa"')
def _(t: Ctx):
    giver, _, post, _, _ = t.accepted()
    t.expect(t.delete(f"/api/posts/{post['id']}", giver), 409,
             "Món đồ đang được giữ cho người nhận, hãy hủy bàn giao trước khi xóa")


@case("POST-23", "US08", "Xóa bài đã trao",
      steps=["Bàn giao hoàn thành (bài given)", "DELETE /api/posts/:id"],
      expected='409, "Không thể xóa bài đăng đã trao để giữ lịch sử"')
def _(t: Ctx):
    giver, _, post, _, _ = t.completed()
    t.expect(t.delete(f"/api/posts/{post['id']}", giver), 409, "Không thể xóa bài đăng đã trao để giữ lịch sử")


@case("POST-24", "US08", "Người khác xóa bài",
      steps=["Người B gọi DELETE /api/posts/:id của người A"], expected="403", kind="Phân quyền")
def _(t: Ctx):
    post = t.new_post(t.user())
    t.expect(t.delete(f"/api/posts/{post['id']}", t.user()), 403, "Bạn chỉ có thể sửa hoặc xóa bài đăng của mình")


@case("POST-25", "US08", "Xóa bài có yêu cầu đã xử lý xong là xóa mềm",
      pre="Bài có một yêu cầu đã bị từ chối",
      steps=["Chủ bài DELETE /api/posts/:id", "Đọc bảng posts"],
      expected="204; bản ghi còn trong DB với deleted_at khác null (giữ lịch sử yêu cầu)", kind="Ràng buộc dữ liệu",
      priority="Trung bình")
def _(t: Ctx):
    u = t.user()
    post = t.new_post(u)
    req = t.send_request(t.user(), post["id"])
    t.expect(t.patch(f"/api/requests/{req['id']}/reject", u, json={}), 200)
    t.expect(t.delete(f"/api/posts/{post['id']}", u), 204)
    row = t.db.execute("SELECT deleted_at FROM posts WHERE id = %s", (post["id"],)).fetchone()
    t.check(row is not None and row["deleted_at"] is not None, f"Bản ghi: {row}")


@case("POST-26", "US06", "Nội dung có thẻ HTML được lưu nguyên dạng chữ",
      steps=["POST /api/posts với title = <b>Áo</b><script>x</script>", "GET /api/posts/:id"],
      expected="201; API trả nguyên chuỗi, không chạy mã (giao diện hiển thị dạng chữ, xem UI-POST-07)",
      kind="Bảo mật", priority="Trung bình")
def _(t: Ctx):
    title = "<b>Áo</b><script>x</script>"
    post = t.new_post(t.user(), title=title)
    t.check(t.expect(t.get(f"/api/posts/{post['id']}"), 200)["post"]["title"] == title, "Nội dung bị đổi")
