# Script chạy lại ca giao diện (vòng 2)

Các script đã dùng để kiểm lại BUG-01, BUG-02, BUG-03 và chạy lại các ca giao diện theo mục B của
[checklist hồi quy](../../05-regression-checklist.md). Kết quả: [../ui-regression-run.log](../ui-regression-run.log).

| File | Việc |
|---|---|
| `serve_isolated.py` | Chạy backend trên cổng riêng, trỏ vào một schema PostgreSQL tạm `pytest_<giờ>_<mã>` dựng từ `schema.sql` + `seed.sql`; tắt (Ctrl+C) thì xóa schema |
| `make_admin.py` | Nâng một tài khoản lên admin trong schema tạm (dùng cho UI-NOTI-02) |
| `make_token.py` | Ký token đúng secret của server, còn hạn vài giây (dùng cho BUG-03) |
| `ui_run.mjs` | UI-NOTI-03 (BUG-02); thêm `after` thì chạy UI-HO-02, 03, 04, UI-RVW-01 (BUG-01) |
| `ui_more.mjs` | UI-CMN-01…05, UI-ADM-01, UI-NOTI-01, 02, UI-HO-01, 05, UI-APR-01, 02 |
| `ui_bug03.mjs` | UI-CMN-03 lặp nhiều lần, và trường hợp token hết hạn khi đang nhập dở (BUG-03) |

## Cách chạy (macOS, Linux)

```bash
# 1. Backend riêng, máy chủ giả lập giờ UTC (cần backend/.env trỏ tới database của nhóm)
cd backend
TZ=UTC CORS_ORIGINS='["http://localhost:5501"]' .venv/bin/python ../tests/report/evidence/ui-scripts/serve_isolated.py .. 3001
#    dòng đầu in ra tên schema tạm: SCHEMA pytest_...

# 2. Bản sao frontend trỏ tới cổng 3001
cp -r frontend /tmp/fe && sed -i.bak 's#localhost:3000/api#localhost:3001/api#' /tmp/fe/js/config.js
python3 -m http.server 5501 --directory /tmp/fe

# 3. Playwright (thư mục riêng, không thêm vào package.json của dự án)
mkdir -p /tmp/pw && cp tests/report/evidence/ui-scripts/* /tmp/pw && cd /tmp/pw
npm i playwright-core && npx playwright install chromium-headless-shell
export CHROME_PATH=<đường dẫn chrome-headless-shell vừa cài>
node ui_run.mjs after ./anh
node ui_more.mjs ./anh <schema tạm> <thư mục repo>
node ui_bug03.mjs ./anh <thư mục repo> 10
```

Không chạy trên schema `public`: `serve_isolated.py` tự tạo và xóa schema tạm, `make_admin.py` từ chối schema
không bắt đầu bằng `pytest_`.
