// Kiểm thử giao diện Feature 12 (đánh giá người cho, người nhận) trên trình duyệt thật bằng Playwright.
//
// Chạy trên dữ liệu mẫu mới tạo (database/init.sql rồi backend/scripts/seed_demo.py), backend ở cổng 3000,
// frontend ở cổng 5500. Mỗi ca chụp một ảnh vào docs/feature-12-danh-gia/evidence/ và in Pass/Fail.
// Cách chạy: xem docs/feature-12-danh-gia/README.md, mục "Chạy lại kiểm thử giao diện".
//
//   node frontend/tests/reviews.ui.mjs
//
// Biến môi trường (không bắt buộc): FE_URL (mặc định http://localhost:5500), EVIDENCE_DIR, HEADED=1.
import { mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium, expect } = loadPlaywright();

const FE = process.env.FE_URL || 'http://localhost:5500';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const EVIDENCE = process.env.EVIDENCE_DIR || join(ROOT, 'docs', 'feature-12-danh-gia', 'evidence');
const PASSWORD = 'matkhau123';
const DEMO = {  // tài khoản và dữ liệu do seed_demo.py tạo
  admin: 'admin@gmail.com', a: 'a@gmail.com', b: 'b@gmail.com', c: 'c@gmail.com',
  bTable: 'Bàn học gấp gọn gỗ thông',   // B đã trao cho C (bàn giao completed)
  aRiceCooker: 'Nồi cơm điện mini 1.2L', // A đang giữ cho B (bàn giao pending)
};

function loadPlaywright() {
  try {
    const { chromium, expect } = require('playwright/test');  // có cả khi cài gói playwright hoặc @playwright/test
    return { chromium, expect };
  } catch {
    console.error('Chưa có Playwright. Trong thư mục frontend chạy: npm install --no-save playwright && npx playwright install chromium');
    process.exit(2);
  }
}

const results = [];
let browser;

async function login(email) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 2, locale: 'vi-VN' });
  const page = await context.newPage();
  await page.goto(`${FE}/pages/login.html`);
  await page.fill('#email', email);
  await page.fill('#password', PASSWORD);
  await page.click('button[type=submit]');
  await page.waitForURL((url) => !url.pathname.endsWith('/login.html'));
  return page;
}

const historyLink = (page) => page.locator('.activity-nav a', { hasText: 'Lịch sử trao nhận' });

async function userId(page) {
  return page.evaluate(() => JSON.parse(localStorage.getItem(Object.keys(localStorage).find((k) => /user/i.test(k)))).id);
}

async function step(id, title, page, run) {
  const file = `${id}.jpg`;
  try {
    await run();
    results.push({ id, title, ok: true, file });
    console.log(`PASS ${id} ${title}`);
  } catch (error) {
    results.push({ id, title, ok: false, file, error: error.message.split('\n')[0] });
    console.log(`FAIL ${id} ${title}\n     ${error.message.split('\n').slice(0, 3).join('\n     ')}`);
  } finally {
    await page.screenshot({ path: join(EVIDENCE, file), quality: 80 }).catch(() => {});
  }
}

async function main() {
  mkdirSync(EVIDENCE, { recursive: true });
  browser = await chromium.launch({ headless: !process.env.HEADED });

  // ---------- Người nhận (C) đánh giá người cho (B) từ mục Chờ đánh giá ----------
  const c = await login(DEMO.c);
  await step('TC-01', 'Menu hiện số lượt chờ đánh giá, mục Chờ đánh giá liệt kê lượt đã kết thúc (US12.5)', c, async () => {
    await expect(historyLink(c).locator('.nav-count')).toHaveText('1');
    await c.goto(`${FE}/pages/history.html`);
    const pending = c.locator('#cho-danh-gia');
    await expect(pending.locator('article', { hasText: DEMO.bTable })).toBeVisible();
    await expect(pending.locator('article')).toContainText('Trần Thị B');
    await expect(pending.locator('.count-badge')).toHaveText('1');
  });

  await step('TC-02', 'Gửi khi chưa chọn sao thì báo lỗi ngay trên hộp thoại (US12.1)', c, async () => {
    await c.locator('#cho-danh-gia article', { hasText: DEMO.bTable }).getByRole('button', { name: 'Đánh giá' }).click();
    const dialog = c.locator('dialog.review-dialog');
    await expect(dialog.getByRole('heading')).toHaveText('Đánh giá người cho');
    await dialog.getByRole('button', { name: 'Gửi đánh giá' }).click();
    await expect(dialog.locator('.field-error')).toHaveText('Vui lòng chọn số sao');
  });

  await step('TC-03', 'Chọn 4 sao, viết nhận xét, gửi thành công; lượt rời danh sách chờ và số trên menu (US12.1, US12.5)', c, async () => {
    const dialog = c.locator('dialog.review-dialog');
    await dialog.locator('label[for=star-4]').click();
    await expect(dialog.locator('.star-caption')).toHaveText('4 sao · Tốt');
    await dialog.locator('#review-comment').fill('Chị B nhiệt tình, bàn còn rất mới. Cảm ơn chị!');
    await dialog.getByRole('button', { name: 'Gửi đánh giá' }).click();
    await expect(c.locator('#flash')).toContainText('Đã gửi đánh giá 4 sao cho Trần Thị B.');
    await expect(c.locator('#cho-danh-gia')).toContainText('Không có lượt nào chờ đánh giá');
    await expect(historyLink(c).locator('.nav-count')).toHaveCount(0);  // số trên menu cập nhật, không cần tải lại
  });

  await step('TC-04', 'Đánh giá đã gửi hiện ở trang Tài khoản (US12.4)', c, async () => {
    await c.goto(`${FE}/pages/profile.html#sent-reviews`);
    const card = c.locator('#sent-reviews article', { hasText: DEMO.bTable });
    await expect(card).toContainText('Bạn đánh giá Trần Thị B (người cho)');
    await expect(card.locator('.stars')).toHaveAttribute('aria-label', '4 trên 5 sao');
    await expect(card).toContainText('Chị B nhiệt tình');
    await card.scrollIntoViewIfNeeded();
  });

  await step('TC-05', 'Bấm tên người trong đánh giá mở hồ sơ công khai của người đó (US12.3)', c, async () => {
    await c.locator('#sent-reviews article', { hasText: DEMO.bTable }).getByRole('link', { name: 'Trần Thị B' }).click();
    await c.waitForURL(/\/pages\/user\.html\?id=\d+$/);
    await expect(c.locator('#profile-name')).toHaveText('Trần Thị B');
  });

  await step('TC-06', 'Hồ sơ công khai: điểm trung bình, phân bố sao, đánh giá nhận được, không lộ liên hệ (US12.3)', c, async () => {
    const profile = c.locator('.public-profile');
    await expect(profile.locator('.public-stats')).toContainText('4.0');
    await expect(profile.locator('.public-stats')).toContainText('1 đánh giá');
    await expect(profile.locator('.rating-bar').filter({ hasText: '4 ★' })).toContainText('1');
    await expect(c.locator('#received-reviews article')).toContainText('Lê Hoàng C đánh giá khi người này là người cho');
    const text = await c.locator('main').innerText();
    for (const secret of ['b@gmail.com', '0987654321', 'Cầu Giấy']) expect(text).not.toContain(secret);
  });

  await step('TC-07', 'Bộ lọc số sao trên hồ sơ công khai (US12.3)', c, async () => {
    await c.selectOption('#rating-filter', '5');
    await expect(c.locator('#received-reviews')).toContainText('Không có đánh giá phù hợp');
    await c.selectOption('#rating-filter', '4');
    await expect(c.locator('#received-reviews article')).toHaveCount(1);
  });

  // ---------- Người cho (B) nhận thông báo, rồi đánh giá người nhận (C) ngay ở trang Bàn giao ----------
  const b = await login(DEMO.b);
  await step('TC-08', 'Người được đánh giá nhận thông báo, bấm vào mở hồ sơ công khai của mình (US11.9)', b, async () => {
    await b.locator('.notif-bell-btn').click();
    const item = b.locator('.notif-dropdown').getByText('Lê Hoàng C đã đánh giá bạn 4 sao');
    await expect(item).toBeVisible();
    await b.screenshot({ path: join(EVIDENCE, 'TC-08a-thong-bao.jpg'), quality: 80 });
    await item.click();
    await b.waitForURL(new RegExp(`/pages/user\\.html\\?id=${await userId(b)}$`));
    await expect(b.locator('.public-profile .hint')).toContainText('Đây là trang công khai của bạn');
  });

  const tablePostId = await b.evaluate(async (title) => {
    const res = await fetch(`http://localhost:3000/api/posts?q=${encodeURIComponent(title)}&status=given`);
    return (await res.json()).data[0].id;
  }, DEMO.bTable);
  await step('TC-09', 'Trang Bàn giao của lượt đã xong có khung đánh giá; người cho đánh giá người nhận 5 sao (US12.2)', b, async () => {
    await b.goto(`${FE}/pages/handover.html?postId=${tablePostId}`);
    const panel = b.locator('.handover-review');
    await expect(panel.getByRole('heading')).toHaveText('Đánh giá người nhận');
    await panel.getByRole('button', { name: 'Đánh giá Lê Hoàng C' }).click();
    const dialog = b.locator('dialog.review-dialog');
    await dialog.locator('label[for=star-5]').click();
    await dialog.getByRole('button', { name: 'Gửi đánh giá' }).click();
    await expect(panel.getByRole('heading')).toHaveText('Đánh giá của bạn');
    await expect(panel.locator('.stars')).toHaveAttribute('aria-label', '5 trên 5 sao');
    await expect(historyLink(b).locator('.nav-count')).toHaveCount(0);
    await panel.scrollIntoViewIfNeeded();
  });

  await step('TC-10', 'Đã đánh giá thì không còn nút đánh giá lại cho lượt đó (luật một lần mỗi lượt)', c, async () => {
    await c.goto(`${FE}/pages/handover.html?postId=${tablePostId}`);
    const panel = c.locator('.handover-review');
    await expect(panel.getByRole('heading')).toHaveText('Đánh giá của bạn');
    await expect(panel.getByRole('button', { name: /^Đánh giá / })).toHaveCount(0);
    await expect(panel).toContainText('Bạn đã đánh giá Trần Thị B');
    await panel.scrollIntoViewIfNeeded();
  });

  // ---------- Bàn giao vừa hoàn thành thì khung đánh giá hiện ngay ----------
  const a = await login(DEMO.a);
  const cookerPostId = await a.evaluate(async (title) => {
    const res = await fetch(`http://localhost:3000/api/posts?q=${encodeURIComponent(title)}&status=reserved`);
    return (await res.json()).data[0].id;
  }, DEMO.aRiceCooker);
  await step('TC-11', 'Chủ bài xác nhận đã bàn giao thì khung đánh giá người nhận hiện ngay trên trang (US12.2, US12.5)', a, async () => {
    await a.goto(`${FE}/pages/handover.html?postId=${cookerPostId}`);
    await a.getByRole('button', { name: 'Đã bàn giao thành công' }).click();
    await a.locator('dialog.confirm-dialog').getByRole('button').last().click();
    const panel = a.locator('.handover-review');
    await expect(panel.getByRole('heading')).toHaveText('Đánh giá người nhận');
    await expect(panel.getByRole('button', { name: 'Đánh giá Trần Thị B' })).toBeVisible();
    await expect(historyLink(a).locator('.nav-count')).toHaveText('1');
    await panel.scrollIntoViewIfNeeded();
  });

  // ---------- Admin ẩn đánh giá: hồ sơ công khai và điểm tính lại; người viết vẫn thấy ----------
  const admin = await login(DEMO.admin);
  await step('TC-12', 'Admin ẩn đánh giá 4 sao của C về B (US14.7)', admin, async () => {
    await admin.goto(`${FE}/pages/admin-reviews.html`);
    const card = admin.locator('article', { hasText: 'Chị B nhiệt tình' });
    await card.getByRole('button', { name: 'Ẩn đánh giá' }).click();
    const dialog = admin.locator('dialog.confirm-dialog');
    await dialog.locator('#confirm-input').fill('Kiểm thử kiểm duyệt đánh giá');
    await dialog.getByRole('button', { name: 'Ẩn đánh giá' }).click();
    await expect(admin.getByText('Đã ẩn đánh giá.')).toBeVisible();
    const hidden = admin.locator('article', { hasText: 'Chị B nhiệt tình' });
    await expect(hidden.locator('.badge')).toHaveText('Bị ẩn');
    await expect(hidden).toContainText('Kiểm thử kiểm duyệt đánh giá');
    await hidden.scrollIntoViewIfNeeded();
  });

  await step('TC-13', 'Sau khi ẩn: hồ sơ công khai của B không còn đánh giá đó, điểm về "chưa có đánh giá" (US12.3, US14.7)', b, async () => {
    await b.goto(`${FE}/pages/user.html?id=${await userId(b)}`);
    await expect(b.locator('.public-stats')).toContainText('chưa có đánh giá');
    await expect(b.locator('.public-stats')).toContainText('0 đánh giá');
    await expect(b.locator('#received-reviews')).toContainText('Chưa có đánh giá nào');
  });

  await step('TC-14', 'Người viết vẫn thấy đánh giá của mình, có nhãn "Bị ẩn" (US12.4)', c, async () => {
    await c.goto(`${FE}/pages/profile.html#sent-reviews`);
    const card = c.locator('#sent-reviews article', { hasText: DEMO.bTable });
    await expect(card.locator('.badge')).toHaveText('Bị ẩn');
    await expect(card).toContainText('Quản trị viên đã ẩn đánh giá này');
    await card.scrollIntoViewIfNeeded();
  });

  await step('TC-15', 'Admin hiện lại đánh giá thì điểm của B trở về 4.0 (US14.7)', b, async () => {
    await admin.locator('article', { hasText: 'Chị B nhiệt tình' }).getByRole('button', { name: 'Hiển thị lại' }).click();
    await admin.locator('dialog.confirm-dialog').getByRole('button', { name: 'Hiển thị lại' }).click();
    await expect(admin.getByText('Đã hiển thị lại đánh giá.')).toBeVisible();
    await b.reload();
    await expect(b.locator('.public-stats')).toContainText('4.0');
    await expect(b.locator('#received-reviews article')).toHaveCount(1);
  });

  await browser.close();
  const passed = results.filter((r) => r.ok).length;
  console.log(`\n${passed}/${results.length} ca đạt. Ảnh bằng chứng: ${EVIDENCE}`);
  process.exit(passed === results.length ? 0 : 1);
}

main().catch(async (error) => {
  console.error(error);
  await browser?.close();
  process.exit(1);
});
