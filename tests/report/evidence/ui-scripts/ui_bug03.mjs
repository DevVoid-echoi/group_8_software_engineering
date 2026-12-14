// BUG-03: hết phiên đăng nhập thì phải về login.html?expired=1&next=…, không được về trang chủ.
// node ui_bug03.mjs <thư mục ảnh> <repo> <số lần lặp UI-CMN-03>
import { chromium } from 'playwright-core';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import fs from 'node:fs';

const [OUT, REPO, RUNS = '10'] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const API = 'http://localhost:3001/api';
const FE = 'http://localhost:5501';
const CHROME = process.env.CHROME_PATH || `${process.env.HOME}/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell`;
const PASSWORD = 'matkhau-test-123';
const results = [];
const hhmmss = () => new Date().toLocaleTimeString('vi-VN', { hour12: false, timeZone: 'Asia/Ho_Chi_Minh' });

async function api(method, path, body) {
  const res = await fetch(API + path, { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  if (!res.ok) throw new Error(`${method} ${path} -> ${res.status} ${await res.text()}`);
  return res.json();
}
let seq = 0;
async function newUser(fullName) {
  const email = `bug03-${Date.now()}-${++seq}@example.com`;
  await api('POST', '/auth/register', { fullName, email, password: PASSWORD });
  return api('POST', '/auth/login', { email, password: PASSWORD });
}
function record(id, ok, actual, shot) {
  results.push({ id, ok, actual, shot });
  console.log(`${ok ? 'ĐẠT ' : 'KHÔNG ĐẠT'} ${id}: ${actual}${shot ? `  [${shot.split('/').pop()}]` : ''}`);
}
const browser = await chromium.launch({ executablePath: CHROME });
async function freshPage(who) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 820 }, locale: 'vi-VN', timezoneId: 'Asia/Ho_Chi_Minh' });
  const page = await ctx.newPage();
  const navs = [];
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Network.enable');
  cdp.on('Network.requestWillBeSent', (e) => {
    if (e.type !== 'Document') return;
    const by = e.initiator?.stack?.callFrames?.slice(0, 2).map((f) => `${f.functionName}@${f.url.split('/').slice(-2).join('/')}:${f.lineNumber + 1}`).join(' < ');
    navs.push(`${e.request.url.replace(FE, '')}${by ? ` (do ${by})` : ''}`);
  });
  await page.goto(`${FE}/index.html`);
  await page.evaluate(({ token, user }) => {
    localStorage.setItem('auth_token', token);
    localStorage.setItem('auth_user', JSON.stringify(user));
  }, who);
  navs.length = 0;
  return { ctx, page, navs };
}

// 1. UI-CMN-03 lặp nhiều lần: token sai chữ ký, mở trang cần đăng nhập. Kết quả không được phụ thuộc lời gọi nào về trước.
const someone = await newUser('Người Thử Token');
const bad = someone.token.slice(0, -3) + (someone.token.endsWith('aaa') ? 'bbb' : 'aaa');
const tally = {};
let firstWrong = null;
for (let i = 1; i <= Number(RUNS); i++) {
  const { ctx, page, navs } = await freshPage({ token: bad, user: someone.user });
  await page.goto(`${FE}/pages/my-posts.html`);
  await page.waitForURL((u) => !u.pathname.endsWith('/my-posts.html'), { waitUntil: 'load', timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(700);
  const u = new URL(page.url());
  const where = `${u.pathname.split('/').pop()}${u.searchParams.get('expired') ? '?expired=1' : ''}`;
  tally[where] = (tally[where] || 0) + 1;
  if (where !== 'login.html?expired=1' && !firstWrong) firstWrong = navs.at(-1);
  await ctx.close();
}
const okRuns = tally['login.html?expired=1'] || 0;
record(`UI-CMN-03 lặp ${RUNS} lần`, okRuns === Number(RUNS),
  `token sai chữ ký, mở my-posts.html: ${Object.entries(tally).map(([k, v]) => `${v} lần về ${k}`).join(', ')}${firstWrong ? `; lần sai chuyển trang bởi ${firstWrong}` : ''}`);

// 2. Token hết hạn khi đang mở trang và đang nhập dở (chuông hỏi lại server 30 giây một lần).
{
  const who = await newUser('Người Hết Phiên');
  const short = execFileSync(`${REPO}/backend/.venv/bin/python`, [fileURLToPath(new URL('./make_token.py', import.meta.url)), REPO, String(who.user.id), '15']).toString().trim();
  const { ctx, page, navs } = await freshPage({ token: short, user: who.user });
  await page.goto(`${FE}/pages/profile.html`);
  await page.click('#edit-btn');
  await page.locator('#edit-address').fill('Số 1 Đại Cồ Việt (đang nhập dở, chưa lưu)');
  const t0 = hhmmss();
  await page.waitForURL((u) => !u.pathname.endsWith('/profile.html'), { waitUntil: 'load', timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(800);
  const u = new URL(page.url());
  const message = await page.getByText('Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.').count() > 0;
  const shot = `${OUT}/UI-CMN-03-het-phien-khi-dang-nhap-do.jpg`;
  await page.screenshot({ path: shot, type: 'jpeg', quality: 80 });
  const ok = u.pathname.endsWith('/login.html') && u.searchParams.get('expired') === '1' && u.searchParams.get('next') === '/pages/profile.html' && message;
  record('UI-CMN-03 hết hạn khi đang nhập dở', ok,
    `token còn 15 giây, ${t0} đang sửa hồ sơ dở; ${hhmmss()} trang chuyển sang ${u.pathname.split('/').pop()}${u.search} (bởi ${navs.at(-1) ?? 'không chuyển'}); câu "Phiên đăng nhập đã hết hạn": ${message ? 'có' : 'không'}`, shot);
  await ctx.close();
}

await browser.close();
fs.writeFileSync(`${OUT}/results.json`, JSON.stringify(results, null, 2));
