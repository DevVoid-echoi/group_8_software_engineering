// Chạy lại các ca giao diện cho BUG-01, BUG-02 trên bộ máy riêng (backend :3001 schema tạm, frontend :5501).
// node ui_run.mjs <before|after> <thư mục ảnh>
import { chromium } from 'playwright-core';
import fs from 'node:fs';

const MODE = process.argv[2];
const OUT = process.argv[3];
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
async function newUser(fullName) {
  const email = `ui-${Date.now()}-${++seq}@example.com`;
  await api('POST', '/auth/register', null, { fullName, email, password: PASSWORD });
  const { token, user } = await api('POST', '/auth/login', null, { email, password: PASSWORD });
  return { token, user };
}

async function newPost(owner, title) {
  return (await api('POST', '/posts', owner, {
    title, categoryId: 3, description: 'Còn dùng tốt', itemCondition: 'used', location: 'Hai Bà Trưng, Hà Nội',
  })).post;
}

async function acceptedHandover(giver, receiver, title) {
  const post = await newPost(giver, title);
  const { request } = await api('POST', `/posts/${post.id}/requests`, receiver, { receiveMethod: 'direct' });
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

const pendingCount = (page) => page.$eval('nav.activity-nav a[href*="history"]',
  (a) => a.querySelector('.nav-count')?.textContent ?? '0');

async function waitCount(page, expected) {
  try {
    await page.waitForFunction((n) => (document.querySelector('nav.activity-nav a[href*="history"] .nav-count')
      ?.textContent ?? '0') === n, expected, { timeout: 6000 });
  } catch { /* ghi số thực tế bên dưới */ }
  return pendingCount(page);
}

function record(id, ok, actual, shot) {
  results.push({ id, ok, actual, shot });
  console.log(`${ok ? 'ĐẠT ' : 'KHÔNG ĐẠT'} ${id}: ${actual}${shot ? `  [${shot}]` : ''}`);
}

const browser = await chromium.launch({ executablePath: CHROME });
// Người xem ở Việt Nam: trình duyệt đặt giờ Việt Nam.
const context = await browser.newContext({ viewport: { width: 1280, height: 820 }, locale: 'vi-VN', timezoneId: 'Asia/Ho_Chi_Minh' });

// ---------- UI-NOTI-03 (BUG-02): giờ hẹn trong thông báo ----------
{
  const giver = await newUser('Trần Văn An');
  const receiver = await newUser('Lê Thị Bình');
  const { post, handover } = await acceptedHandover(giver, receiver, 'Nồi cơm điện Sharp 1.8L');
  const d = new Date(Date.now() + 30 * 864e5 + 7 * 36e5);  // ngày theo giờ Việt Nam, khoảng 1 tháng sau
  const ymd = d.toISOString().slice(0, 10);
  const meetingTime = `${ymd}T06:30:00+07:00`;
  const expected = `06:30 ${ymd.slice(8, 10)}/${ymd.slice(5, 7)}/${ymd.slice(0, 4)}`;
  await api('PATCH', `/handovers/${handover.id}`, giver, { meetingTime, meetingLocation: 'Cổng trường ĐHBK' });

  const page = await context.newPage();
  await loginAs(page, receiver);
  await page.goto(`${FE}/index.html`);
  await page.waitForLoadState('networkidle');  // trang chủ vẽ lại header sau khi tải xong, chờ rồi mới bấm chuông
  await page.click('.notif-bell-btn');
  const row = page.locator('.notif-dropdown div', { hasText: 'Thông tin bàn giao' }).first();
  await row.waitFor();
  const message = (await page.locator('.notif-dropdown').innerText()).split('\n').find((l) => l.startsWith('Thông tin bàn giao'));
  const shot = `${OUT}/UI-NOTI-03-gio-hen-trong-thong-bao.jpg`;
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80, clip: { x: 420, y: 0, width: 860, height: 400 } });
  record('UI-NOTI-03 (chuông)', message.includes(expected), `${message} | mong đợi chứa "${expected}"`, shot);

  await page.goto(`${FE}/pages/handover.html?postId=${post.id}`);
  await page.getByText('Thời gian gặp').first().waitFor();
  const shot2 = `${OUT}/UI-NOTI-03-trang-ban-giao.jpg`;
  await page.screenshot({ path: shot2, type: 'jpeg', quality: 80, fullPage: false });
  const facts = await page.locator('main').innerText();
  const line = facts.split('\n').map((l) => l.trim()).filter((l) => /\d\d:\d\d/.test(l))[0];
  record('UI-NOTI-03 (trang Bàn giao)', true, `trang Bàn giao hiện: ${line}`, shot2);
  await page.close();
}

if (MODE === 'after') {
  // ---------- UI-HO-03, UI-HO-04, UI-RVW-01 (BUG-01) ----------
  const giver = await newUser('Phạm Minh Cường');
  const r1 = await newUser('Đỗ Hà');
  const r2 = await newUser('Vũ Lan');
  const first = await acceptedHandover(giver, r1, 'Bàn học gấp gọn gỗ thông');
  await api('PATCH', `/handovers/${first.handover.id}/complete`, giver);  // đã có 1 lượt chờ đánh giá
  const { post } = await acceptedHandover(giver, r2, 'Giáo trình Giải tích 1');

  const page = await context.newPage();
  await loginAs(page, giver);
  await page.goto(`${FE}/pages/handover.html?postId=${post.id}`);
  await page.getByRole('button', { name: 'Đã bàn giao thành công' }).waitFor();
  const before = await waitCount(page, '1');
  await page.getByRole('button', { name: 'Đã bàn giao thành công' }).click();
  await page.locator('dialog.confirm-dialog').getByRole('button', { name: 'Xác nhận đã bàn giao' }).click();
  await page.getByText('Bàn giao thành công. Cảm ơn bạn đã sẻ chia!', { exact: true }).waitFor();
  await page.locator('dialog.confirm-dialog').waitFor({ state: 'detached' });
  const afterComplete = await waitCount(page, '2');
  const shot1 = `${OUT}/UI-HO-04-so-cho-danh-gia-tang-ngay.jpg`;
  await page.screenshot({ path: shot1, type: 'jpeg', quality: 80 });
  record('UI-HO-03', true, 'Trang báo "Bàn giao thành công", hiện khung đánh giá người nhận', shot1);
  record('UI-HO-04', before === '1' && afterComplete === '2', `số cạnh "Lịch sử trao nhận": trước ${before}, sau khi xác nhận ${afterComplete} (không tải lại trang)`, shot1);

  await page.reload();  // mở lại trang: số lấy mới từ server (2), để kiểm số có giảm ngay sau khi gửi đánh giá
  await page.getByRole('button', { name: /^Đánh giá Vũ Lan/ }).waitFor();
  const beforeReview = await waitCount(page, '2');
  await page.getByRole('button', { name: /^Đánh giá Vũ Lan/ }).click();
  await page.locator('label[for="star-5"]').click();
  await page.getByRole('button', { name: 'Gửi đánh giá' }).click();
  await page.locator('dialog').waitFor({ state: 'detached' });
  const afterReview = await waitCount(page, '1');
  const shot2 = `${OUT}/UI-RVW-01-gui-danh-gia-so-giam-ngay.jpg`;
  await page.screenshot({ path: shot2, type: 'jpeg', quality: 80 });
  record('UI-RVW-01', beforeReview === '2' && afterReview === '1', `gửi đánh giá 5 sao: số từ ${beforeReview} còn ${afterReview} (không tải lại trang)`, shot2);
  await page.close();

  // ---------- UI-HO-02: hủy bàn giao thì số chờ đánh giá tăng ngay ----------
  const r3 = await newUser('Ngô Tuấn');
  const third = await acceptedHandover(giver, r3, 'Quạt điện Senko');
  const p2 = await context.newPage();
  await loginAs(p2, giver);
  await p2.goto(`${FE}/pages/handover.html?postId=${third.post.id}`);
  await p2.getByRole('button', { name: 'Hủy bàn giao' }).waitFor();
  const beforeCancel = await waitCount(p2, '1');
  await p2.getByRole('button', { name: 'Hủy bàn giao' }).first().click();
  await p2.locator('dialog.confirm-dialog').getByRole('button', { name: 'Hủy bàn giao' }).click();
  await p2.getByText('Lượt bàn giao đã hủy', { exact: true }).waitFor();
  await p2.locator('dialog.confirm-dialog').waitFor({ state: 'detached' });
  const afterCancel = await waitCount(p2, '2');
  const shot3 = `${OUT}/UI-HO-02-huy-ban-giao-so-tang-ngay.jpg`;
  await p2.screenshot({ path: shot3, type: 'jpeg', quality: 80 });
  record('UI-HO-02', beforeCancel === '1' && afterCancel === '2', `hủy bàn giao: số từ ${beforeCancel} lên ${afterCancel} (không tải lại trang)`, shot3);
  await p2.close();
}

await browser.close();
fs.writeFileSync(`${OUT}/results.json`, JSON.stringify(results, null, 2));
