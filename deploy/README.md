# Deploy bằng 1 container (Docker + Render)

Cả frontend và backend chạy trong **một container, một cổng**. Database vẫn là Supabase, nằm ngoài container.

## Cách hoạt động

`Dockerfile` ở thư mục gốc build một image, trong đó uvicorn chạy `deploy/serve.py`: đó là backend `app.main` như cũ, có gắn thêm thư mục `frontend/`.

| Đường dẫn | Phục vụ |
|---|---|
| `/api/...` | API của backend |
| `/docs` | Trang thử API |
| `/api/version` | Commit đang chạy (CD dùng để biết bản mới đã lên chưa) |
| Còn lại | File trong `frontend/`: `/`, `/pages/login.html`, `/js/...`, `/css/...` |

- Lúc build image, dòng `API_BASE` trong `frontend/js/config.js` được đổi thành `'/api'`. Frontend và backend cùng origin nên không cần CORS. File trong repo không đổi, nên `./start.sh` trên máy vẫn chạy như cũ.
- Thông tin database và `JWT_SECRET` truyền vào bằng biến môi trường, cùng tên với `backend/.env`.
- Image có 2 stage:
  - `test`: có thêm `backend/tests`, CI chạy pytest trong đó.
  - `runtime`: image deploy, là stage mặc định. Chạy bằng user thường, không chứa `.env`, tài liệu hay test.

## Chạy thử trên máy

```bash
docker build -t cho-nhan .
docker run --rm -p 8000:8000 --env-file backend/.env cho-nhan
deploy/smoke-test.sh http://localhost:8000      # kiểm tra nhanh, chỉ gửi GET
```

Mở http://localhost:8000. Dùng `backend/.env` nghĩa là đang nối vào **Supabase thật của nhóm**.

## Deploy lên Render (làm một lần)

1. Tạo tài khoản ở https://render.com, chọn gói Free.
2. **New → Web Service → Public Git Repository**, dán `https://github.com/DevVoid-echoi/group_8_software_engineering`.
   Nếu chủ repo đã kết nối GitHub với Render thì chọn thẳng repo cũng được.
3. Điền:
   - **Name**: ví dụ `cho-nhan`, khi đó địa chỉ web là `https://cho-nhan.onrender.com`
   - **Branch**: `deploy`
   - **Language / Runtime**: Docker (Render tự tìm `Dockerfile` ở thư mục gốc)
   - **Region**: Singapore (gần Supabase `ap-south-1` nhất)
   - **Instance Type**: Free
   - **Health Check Path** (trong Advanced): `/api/health`
   - **Auto-Deploy**: Off nếu có lựa chọn này. CD sẽ gọi deploy sau khi test đạt.
4. **Environment Variables**: thêm giống `backend/.env`:
   `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `JWT_SECRET`.
   - Không cần `PORT` (Render tự đặt) và không cần `CORS_ORIGINS`.
   - Nên tạo `JWT_SECRET` mới cho web: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.
5. Bấm **Create Web Service**. Render build lần đầu, xong thì mở địa chỉ web để kiểm tra.
6. **Settings → Deploy Hook**: copy URL. Giữ bí mật URL này, vì ai có nó cũng deploy được.

## Bật CD trên GitHub (chủ repo làm)

Chỉ người có quyền admin repo mới thêm được secret. Vào **Settings → Secrets and variables → Actions**:

- Tab **Secrets → New repository secret**: `RENDER_DEPLOY_HOOK_URL` = URL ở bước 6.
- Tab **Variables → New repository variable**: `APP_URL` = địa chỉ web, ví dụ `https://cho-nhan.onrender.com`.

## Luồng CI/CD

Mỗi lần push lên nhánh `deploy`, workflow **CD** (`.github/workflows/deploy.yml`) chạy:

1. **Build image và test**:
   - Build stage `test`, chạy pytest trong image trên PostgreSQL 16 tạm của GitHub (không đụng Supabase).
   - Build image deploy, dựng bảng từ `database/init.sql`, chạy container rồi chạy `deploy/smoke-test.sh`.
2. **Test frontend**: `npm run test:posts`.
3. **Deploy lên Render** (chỉ khi 1 và 2 đạt):
   - Gọi Deploy Hook. Render build lại từ `Dockerfile` và deploy commit mới nhất của nhánh `deploy`.
   - CD chờ đến khi `/api/version` trả đúng commit vừa push (tối đa 20 phút), rồi chạy `smoke-test.sh` trên web thật.

Bước nào lỗi thì dừng, web vẫn chạy bản cũ. Chưa có secret thì bước 3 chỉ cảnh báo và bỏ qua.
Muốn chạy lại bằng tay: tab **Actions → CD → Run workflow**, chọn nhánh `deploy`.
Workflow `CI` cũ (`ci.yml`) vẫn chạy trên mọi nhánh như trước.

## Giới hạn của gói Free trên Render

- Không có request trong 15 phút thì service ngủ. Lần mở tiếp theo phải chờ khoảng 1 phút, nên mở web trước buổi demo vài phút.
- Mỗi workspace có 750 giờ chạy miễn phí mỗi tháng, đủ cho 1 service chạy cả tháng.
- File ghi trong container mất khi service ngủ hoặc deploy lại. App không lưu file nên không ảnh hưởng, dữ liệu nằm ở Supabase.
- Service tạo từ Public Git Repository không tự deploy khi push, nên CD dùng Deploy Hook.

## Lưu ý

- Web deploy dùng **chung database Supabase** với máy của nhóm: dữ liệu tạo trên web hiện ra ở máy và ngược lại. Các tài khoản mẫu tạo bằng `backend/scripts/seed_demo.py` dùng được luôn trên web.
- Muốn deploy từ `main` thay vì `deploy`: đổi `branches: [deploy]` và điều kiện `refs/heads/deploy` trong `deploy.yml`, rồi đổi Branch trên Render.
