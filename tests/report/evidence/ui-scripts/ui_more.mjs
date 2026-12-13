// Các ca giao diện còn lại mà checklist hồi quy (mục B) yêu cầu khi sửa header.js và handovers:
// UI-CMN-01…05, UI-ADM-01, UI-NOTI-01, 02, UI-HO-01, 05, UI-APR-01, 02.
// node ui_more.mjs <thư mục ảnh> <schema tạm> <repo>
import { chromium } from 'playwright-core';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import fs from 'node:fs';

const [OUT, SCHEMA, REPO] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const API = 'http://localhost:3001/api';
const FE = 'http://localhost:5501';
const CHROME = process.env.CHROME_PATH || `${process.env.HOME}/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell`;
const PASSWORD = 'matkhau-test-123';
const results = [];

async function api(method, path, who, body) {
  const res = await fetch(API + path, {
    method,
    headers: { 'Content-Type': 'application/json', ...(who ? { Authorization: `Bearer ${who.token}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  if (!res.ok) throw new Error(`${method} ${path} -> ${res.status} ${text}`);
  return text ? JSON.parse(text) : {};
}
let seq = 0;
async function newUser(fullName, extra = {}) {
  const email = `ui2-${Date.now()}-${++seq}@example.com`;
  await api('POST', '/auth/register', null, { fullName, email, password: PASSWORD });
  let who = await api('POST', '/auth/login', null, { email, password: PASSWORD });
  if (Object.keys(extra).length) who = { ...who, user: (await api('PATCH', '/users/me', who, extra)).user ?? who.user };
  return { ...who, email };
}
const newPost = async (owner, title) => (await api('POST', '/posts', owner, {
  title, categoryId: 3, description: 'Còn dùng tốt', itemCondition: 'used', location: 'Hai Bà Trưng, Hà Nội' })).post;
const sendRequest = async (who, post) => (await api('POST', `/posts/${post.id}/requests`, who, { receiveMethod: 'direct' })).request;
async function acceptedHandover(giver, receiver, title) {
  const post = await newPost(giver, title);
  const request = await sendRequest(receiver, post);
  const { handover } = await api('PATCH', `/requests/${request.id}/accept`, giver);
  return { post, handover };
}
async function loginAs(page, who) {
  await page.goto(`${FE}/index.html`);
  await page.evaluate(({ token, user }) => {
    localStorage.setItem('auth_token', token);
    localStorage.setItem('auth_user', JSON.stringify(user));
  }, who);
}
const shotPath = (name) => `${OUT}/${name}.jpg`;
function record(id, ok, actual, shot) {
  results.push({ id, ok, actual, shot });
  console.log(`${ok ? 'ĐẠT ' : 'KHÔNG ĐẠT'} ${id}: ${actual}${shot ? `  [${shot.split('/').pop()}]` : ''}`);
}
async function run(id, fn) {
  try { await fn(); } catch (e) { record(id, false, `lỗi khi chạy: ${e.message.split('\n')[0]}`); }
}

const browser = await chromium.launch({ executablePath: CHROME });
const newContext = (opts = {}) => browser.newContext({ viewport: { width: 1280, height: 820 }, locale: 'vi-VN', timezoneId: 'Asia/Ho_Chi_Minh', ...opts });
const errors = [];
async function newPage(ctx) {
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errors.push(`${page.url()}: ${e.message}`));
  return page;
}

await run('UI-CMN-01', async () => {
  const ctx = await newContext(); const page = await newPage(ctx);
  await page.route('http://localhost:3001/**', (r) => r.abort('connectionrefused'));  // backend không chạy
  await page.goto(`${FE}/index.html`);
  await page.getByText('Chưa tải được danh sách đồ').waitFor();
  const blank = await page.evaluate(() => document.body.innerText.trim().length < 20);
  record('UI-CMN-01', !blank, 'backend không trả lời: trang chủ hiện "Chưa tải được danh sách đồ", không trắng trang');
  await ctx.close();
});

await run('UI-CMN-02', async () => {
  const ctx = await newContext(); const page = await newPage(ctx);
  await page.goto(`${FE}/pages/history.html`);
  await page.waitForURL(/login\.html\?next=/);
  await page.getByText('Bạn cần đăng nhập để tiếp tục.').waitFor();
  record('UI-CMN-02', true, `chuyển sang ${new URL(page.url()).pathname.split('/').pop()}${new URL(page.url()).search}, có câu "Bạn cần đăng nhập để tiếp tục."`);
  await ctx.close();
});

await run('UI-CMN-03', async () => {
  const someone = await newUser('Người Thử Token');
  const bad = someone.token.slice(0, -3) + (someone.token.endsWith('aaa') ? 'bbb' : 'aaa');  // sửa chữ ký
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, { token: bad, user: someone.user });
  await page.goto(`${FE}/pages/my-posts.html`);
  await page.waitForURL(/login\.html\?expired=1/, { waitUntil: 'commit' });
  await page.getByText('Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.').waitFor();
  const left = await page.evaluate(() => [localStorage.getItem('auth_token'), localStorage.getItem('auth_user')]);
  const url = new URL(page.url());
  record('UI-CMN-03', left.every((v) => v === null) && url.searchParams.get('next') === '/pages/my-posts.html',
    `token sai chữ ký: chuyển sang login.html${url.search}, báo hết phiên, localStorage còn token=${left[0]}, user=${left[1]}`);
  await ctx.close();
});

await run('UI-CMN-04', async () => {
  const someone = await newUser('Người Đăng Xuất');
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, someone);
  await page.goto(`${FE}/index.html`);
  await page.getByRole('button', { name: 'Đăng xuất' }).click();
  await page.waitForLoadState('load');
  const token = await page.evaluate(() => localStorage.getItem('auth_token'));
  await page.goto(`${FE}/pages/my-requests.html`);
  await page.waitForURL(/login\.html\?next=/);
  record('UI-CMN-04', token === null, `bấm "Đăng xuất": token=${token}; mở my-requests.html bị chuyển sang trang đăng nhập`);
  await ctx.close();
});

await run('UI-CMN-05', async () => {
  const ctx = await newContext({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true }); const page = await newPage(ctx);
  await page.goto(`${FE}/index.html`);
  await page.waitForLoadState('networkidle');
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  const shot = shotPath('UI-CMN-05-dien-thoai-sau-khi-sua');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80 });
  record('UI-CMN-05', width === 375, `khung 375 × 812: scrollWidth = ${width}`, shot);
  await ctx.close();
});

await run('UI-ADM-01', async () => {
  const someone = await newUser('Người Thường');
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, someone);
  await page.goto(`${FE}/pages/admin-users.html`);
  await page.getByText('Bạn không có quyền quản trị').waitFor();
  const rows = await page.locator('table tbody tr').count();
  record('UI-ADM-01', rows === 0, `người thường mở admin-users.html: "Bạn không có quyền quản trị", ${rows} dòng dữ liệu`);
  await ctx.close();
});

await run('UI-NOTI-01', async () => {
  const B = await newUser('Trần Thị Bích');
  const C = await newUser('Lê Hoàng Cường');
  const post = await newPost(B, 'Máy tính bỏ túi Casio fx-580');
  await sendRequest(C, post);
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, B);
  await page.goto(`${FE}/index.html`);
  await page.waitForLoadState('networkidle');
  const badge = page.locator('#notif-unread-badge');
  await badge.waitFor({ state: 'visible' });
  const before = await badge.textContent();
  await page.click('.notif-bell-btn');
  const row = page.locator('.notif-dropdown > div', { hasText: 'muốn nhận' }).first();
  await row.waitFor();
  const text = (await row.innerText()).split('\n')[0];
  const shot = shotPath('UI-NOTI-01-chuong-sau-khi-sua');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80, clip: { x: 420, y: 0, width: 860, height: 300 } });
  await row.click();
  await page.waitForURL(/post-requests\.html\?postId=/);
  await page.waitForLoadState('networkidle');
  const after = await page.locator('#notif-unread-badge').isVisible();
  const ok = before === '1' && text.startsWith('Lê Hoàng Cường muốn nhận') && page.url().includes(`postId=${post.id}`) && !after;
  record('UI-NOTI-01', ok, `chuông ${before}; "${text}"; bấm mở ${page.url().split('/').pop()}; số trên chuông ${after ? 'vẫn còn' : 'đã mất'}`, shot);
  await ctx.close();
});

await run('UI-NOTI-02', async () => {
  const B = await newUser('Phan Văn Bảo');
  const C = await newUser('Đinh Thu Cúc');
  const admin = await newUser('Quản Trị Viên');
  execFileSync(`${REPO}/backend/.venv/bin/python`, [fileURLToPath(new URL('./make_admin.py', import.meta.url)), REPO, SCHEMA, admin.email]);
  const { handover } = await acceptedHandover(B, C, 'Đèn bàn học LED');                         // 1. được chấp nhận
  await api('PATCH', `/handovers/${handover.id}`, B, { meetingLocation: 'Thư viện Tạ Quang Bửu' }); // 2. bàn giao đổi
  await api('PATCH', `/handovers/${handover.id}/complete`, B);                                    // 3. hoàn thành
  await api('POST', `/handovers/${handover.id}/reviews`, B, { rating: 5, comment: 'Nhận đồ đúng hẹn' }); // 4. được đánh giá
  const cPost = await newPost(C, 'Sách tiếng Anh cũ');
  await api('PATCH', `/admin/posts/${cPost.id}/hide`, admin, { reason: 'Nội dung không phù hợp' }); // 5. bài bị ẩn
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, C);
  await page.goto(`${FE}/index.html`);
  await page.waitForLoadState('networkidle');
  const before = await page.locator('#notif-unread-badge').textContent();
  await page.click('.notif-bell-btn');
  await page.locator('.notif-dropdown > div', { hasText: 'quản trị viên ẩn' }).first().waitFor();
  const rows = (await page.locator('.notif-dropdown > div').allInnerTexts()).slice(1).map((t) => t.split('\n'));
  const shot = shotPath('UI-NOTI-02-du-loai-thong-bao-sau-khi-sua');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80, clip: { x: 420, y: 0, width: 860, height: 520 } });
  await page.getByText('Đánh dấu tất cả đã đọc').click();
  await page.waitForTimeout(800);
  const after = await page.locator('#notif-unread-badge').isVisible();
  const expectOrder = ['quản trị viên ẩn', 'đã đánh giá bạn', 'đã hoàn thành', 'đã thay đổi', 'được chấp nhận'];
  const orderOk = expectOrder.every((k, i) => rows[i]?.[0].includes(k));
  const timeOk = rows.every((r) => r[1] && r[1].length > 0);
  record('UI-NOTI-02', before === '5' && rows.length === 5 && orderOk && timeOk && !after,
    `chuông ${before}; ${rows.length} thông báo, mới nhất trước: ${rows.map((r) => `"${r[0]}" (${r[1]})`).join('; ')}; đánh dấu tất cả thì số trên chuông ${after ? 'vẫn còn' : 'mất'}`, shot);
  await ctx.close();
});

await run('UI-HO-01', async () => {
  const B = await newUser('Ngô Bảo Châu');
  const C = await newUser('Lý Minh Cảnh');
  const { post, handover } = await acceptedHandover(B, C, 'Ổ cắm điện Điện Quang');
  const d = new Date(Date.now() + 7 * 864e5 + 7 * 36e5).toISOString().slice(0, 10);
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, B);
  await page.goto(`${FE}/pages/handover.html?postId=${post.id}`);
  await page.locator('#handover-meetingTime').fill(`${d}T09:00`);
  await page.locator('#handover-meetingLocation').fill('Cổng thư viện Tạ Quang Bửu');
  await page.getByRole('button', { name: 'Lưu thông tin' }).click();
  await page.getByText('Đã lưu thông tin bàn giao').waitFor();
  const saved = (await api('GET', `/posts/${post.id}/handover`, C)).handover;
  const shot = shotPath('UI-HO-01-luu-thong-tin-ban-giao');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80 });
  const ok = saved.meetingLocation === 'Cổng thư viện Tạ Quang Bửu' && new Date(saved.meetingTime).getTime() === new Date(`${d}T09:00:00+07:00`).getTime();
  record('UI-HO-01', ok, `"Đã lưu thông tin bàn giao…"; API trả meetingTime=${saved.meetingTime}, địa điểm "${saved.meetingLocation}" (handover ${handover.id})`, shot);
  await ctx.close();
});

await run('UI-HO-05', async () => {
  const B = await newUser('Hồ Thị Bình');
  const C = await newUser('Tạ Quang Cảnh');
  const { handover } = await acceptedHandover(B, C, 'Bình giữ nhiệt Lock&Lock');
  await api('PATCH', `/handovers/${handover.id}/complete`, B);
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, B);
  await page.goto(`${FE}/pages/history.html`);
  const pending = page.locator('#cho-danh-gia');
  await pending.getByText('Bình giữ nhiệt Lock&Lock').waitFor();
  await page.locator('#list').getByText('Bình giữ nhiệt Lock&Lock').waitFor();
  const shot = shotPath('UI-HO-05-lich-su-sau-khi-sua');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80 });
  await page.locator('#list').getByRole('button', { name: 'Đã nhận' }).click();
  await page.locator('#list').getByText('Chưa có lượt trao nhận nào').waitFor();
  record('UI-HO-05', true, 'mục "Chờ đánh giá" có lượt vừa xong; danh sách có lượt "Bạn cho"; lọc "Đã nhận" hiện "Chưa có lượt trao nhận nào"', shot);
  await ctx.close();
});

await run('UI-APR-01', async () => {
  const B = await newUser('Vương Bảo Anh');
  const C = await newUser('Lâm Chí Công', { phone: '0912345678' });
  const post = await newPost(B, 'Cặp sách học sinh');
  await sendRequest(C, post);
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, B);
  await page.goto(`${FE}/pages/post-requests.html?postId=${post.id}`);
  await page.getByRole('button', { name: 'Chấp nhận', exact: true }).first().click();  // exact: tránh khớp tab "Đã chấp nhận"
  await page.locator('dialog.confirm-dialog').getByRole('button', { name: 'Chấp nhận', exact: true }).click();
  await page.waitForURL(/handover\.html\?postId=.*accepted=1/);
  await page.getByText(C.email).waitFor();
  const body = await page.locator('main').innerText();
  const shot = shotPath('UI-APR-01-chap-nhan-sau-khi-sua');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80 });
  record('UI-APR-01', body.includes('0912345678') && body.includes(C.email), `chuyển sang ${page.url().split('/').pop()}; thấy SĐT ${body.includes('0912345678') ? 'có' : 'không'}, email ${body.includes(C.email) ? 'có' : 'không'}`, shot);
  await ctx.close();
});

await run('UI-APR-02', async () => {
  const A = await newUser('Mai Anh Tuấn');
  const C = await newUser('Kiều Chi');
  const post = await newPost(A, 'Bộ màu nước Winsor');
  await sendRequest(C, post);
  const ctx = await newContext(); const page = await newPage(ctx);
  await loginAs(page, A);
  await page.goto(`${FE}/pages/post-requests.html?postId=${post.id}`);
  await page.getByRole('button', { name: 'Từ chối', exact: true }).first().click();  // exact: tránh khớp tab "Bị từ chối"
  const dialog = page.locator('dialog.confirm-dialog');
  await dialog.locator('#confirm-input').fill('Mình đã hẹn cho bạn khác trước');
  await dialog.getByRole('button', { name: 'Từ chối', exact: true }).click();
  await page.getByText('Đã từ chối yêu cầu.').waitFor();
  await page.getByText('Mình đã hẹn cho bạn khác trước').waitFor();
  const shot = shotPath('UI-APR-02-tu-choi-kem-ly-do');
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80 });
  const card = await page.locator('main').innerText();
  record('UI-APR-02', card.includes('Bị từ chối'), `"Đã từ chối yêu cầu."; thẻ yêu cầu ${card.includes('Bị từ chối') ? 'chuyển "Bị từ chối"' : 'CHƯA đổi trạng thái'} và hiện lý do`, shot);
  await ctx.close();
});

await browser.close();
console.log(errors.length ? `Lỗi JS chưa bắt:\n${errors.join('\n')}` : 'Không có lỗi JS chưa bắt trên mọi trang đã mở');
fs.writeFileSync(`${OUT}/results.json`, JSON.stringify({ results, jsErrors: errors }, null, 2));
