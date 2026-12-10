// Hồ sơ công khai của một người (US12.3): GET /api/users/:id và GET /api/users/:id/reviews.
// Chỉ có họ tên, ngày tham gia, số lượt cho / nhận và đánh giá; email, SĐT, địa chỉ được giữ riêng tư.
import { getPublicUser, listUserReviews } from '../api/reviews.api.js';
import { renderHeader } from '../components/header.js';
import { reviewCard, stars } from '../components/review-card.js';
import { requireAuth } from '../utils/auth-guard.js';
import { getCurrentUser } from '../utils/storage.js';
import { localPagedList } from '../utils/local-paged-list.js';
import { el, button, stateBox, handledAuthError } from '../utils/ui.js';

const ROLE_FILTERS = [['', 'Tất cả'], ['giver', 'Khi là người cho'], ['receiver', 'Khi là người nhận']];
const RATING_FILTERS = [['', 'Mọi số sao'], ...[5, 4, 3, 2, 1].map((n) => [String(n), `${n} sao`])];

if (requireAuth()) init();

async function init() {
  renderHeader();
  const root = document.getElementById('profile');
  const userId = new URLSearchParams(location.search).get('id');
  if (!/^[1-9]\d*$/.test(userId || '')) {
    root.replaceChildren(stateBox('Không tìm thấy người dùng', 'Đường dẫn hồ sơ không hợp lệ.'));
    return;
  }

  root.replaceChildren(stateBox('Đang tải hồ sơ…'));
  try {
    const { user } = await getPublicUser(userId);
    document.title = `${user.fullName} | Cho & Nhận`;
    root.replaceChildren(summary(user));
    renderReviews(document.getElementById('received-reviews'), user);
  } catch (error) {
    if (handledAuthError(error)) return;
    root.replaceChildren(stateBox(error.status === 404 ? 'Không tìm thấy người dùng' : 'Chưa tải được hồ sơ', error.message,
      error.status === 404 ? null : button('Thử lại', 'btn-primary', init)));
  }
}

function summary(user) {
  const isMe = getCurrentUser()?.id === user.id;
  const { average, count, distribution } = user.rating;
  const joined = new Date(user.createdAt).toLocaleDateString('vi-VN');

  // Thanh phân bố: độ dài = tỉ lệ số đánh giá của mức sao đó trên tổng.
  const bars = el('div', { class: 'rating-bars' }, ...[5, 4, 3, 2, 1].map((star) => {
    const n = distribution[String(star)] || 0;
    const percent = count ? Math.round((n / count) * 100) : 0;
    return el('div', { class: 'rating-bar' },
      el('span', {}, `${star} ★`),
      el('span', { class: 'bar', role: 'img', 'aria-label': `${star} sao: ${n} đánh giá` },
        el('span', { class: 'bar-fill', style: `width: ${percent}%` })),
      el('span', { class: 'muted' }, String(n)));
  }));

  return el('section', { class: 'panel public-profile', 'aria-labelledby': 'profile-name' },
    el('div', { class: 'public-head' },
      el('div', { class: 'avatar', 'aria-hidden': 'true' }, initials(user.fullName)),
      el('div', {},
        el('h1', { id: 'profile-name' }, user.fullName),
        el('p', { class: 'muted' }, `Tham gia từ ${joined}`),
        isMe && el('p', { class: 'hint' }, 'Đây là trang công khai của bạn: người khác thấy giống như thế này.'))),
    el('div', { class: 'public-stats' },
      el('div', { class: 'stat' }, el('strong', {}, String(user.givenCount)), el('span', {}, 'lượt đã cho')),
      el('div', { class: 'stat' }, el('strong', {}, String(user.receivedCount)), el('span', {}, 'lượt đã nhận')),
      el('div', { class: 'stat' }, el('strong', {}, average === null ? '–' : average.toFixed(1)),
        average === null ? el('span', {}, 'chưa có đánh giá') : stars(Math.round(average)),
        el('span', {}, `${count} đánh giá`))),
    count > 0 && bars);
}

function renderReviews(root, user) {
  let role = '';
  let rating = '';
  const body = el('div', { class: 'list' });
  const pager = el('nav', { class: 'pager', 'aria-label': 'Phân trang đánh giá nhận được' });

  const roleTabs = el('div', { class: 'tabs', role: 'group', 'aria-label': 'Lọc theo vai trò' });
  const drawTabs = () => roleTabs.replaceChildren(...ROLE_FILTERS.map(([value, label]) => {
    const tab = button(label, 'tab', () => { role = value; drawTabs(); list.restart(); });
    tab.setAttribute('aria-pressed', String(value === role));
    return tab;
  }));
  const ratingSelect = el('select', { id: 'rating-filter', 'aria-label': 'Lọc theo số sao' },
    ...RATING_FILTERS.map(([value, label]) => el('option', { value }, label)));
  ratingSelect.addEventListener('change', () => { rating = ratingSelect.value; list.restart(); });

  root.replaceChildren(
    el('div', { class: 'section-head' }, el('h2', { id: 'received-title' }, 'Đánh giá nhận được')),
    el('div', { class: 'review-filters' }, roleTabs, ratingSelect),
    body, pager);
  root.hidden = false;
  drawTabs();

  const list = localPagedList({
    body,
    pager,
    load: (query) => listUserReviews(user.id, { ...query, role, rating }),
    render: (review) => reviewCard(review, 'received'),
    empty: () => (role || rating
      ? ['Không có đánh giá phù hợp', 'Hãy thử bỏ bớt bộ lọc.']
      : ['Chưa có đánh giá nào', `${user.fullName} chưa nhận được đánh giá nào.`]),
    errorTitle: 'Chưa tải được đánh giá',
  });
}

function initials(name = '') {
  const parts = name.trim().split(/\s+/);
  return (parts[parts.length - 1] || '?').charAt(0).toUpperCase();
}
