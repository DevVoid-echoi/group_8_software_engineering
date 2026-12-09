// Kiểm duyệt đánh giá (US14.6, US14.7).
import { startAdminPage, moderate } from '../components/admin-page.js';
import { listAdminReviews, hideReview, unhideReview } from '../api/admin.api.js';
import { filteredList } from '../utils/filtered-list.js';
import { el, button, badge, facts, formatDateTime } from '../utils/ui.js';
import { HANDOVER_STATUS, REVIEW_VISIBILITY } from '../utils/labels.js';

const ROLES = { giver: 'người cho', receiver: 'người nhận' };
const page = startAdminPage();
if (page) init(page);

function stars(rating) {
  return el('span', { class: 'stars', role: 'img', 'aria-label': `${rating} trên 5 sao` }, '★'.repeat(rating) + '☆'.repeat(5 - rating));
}

function init({ root, flash }) {
  const list = filteredList({
    root,
    fields: [
      { name: 'reviewerId', label: 'Mã người viết', type: 'id' },
      { name: 'revieweeId', label: 'Mã người được đánh giá', type: 'id' },
      { name: 'rating', label: 'Số sao', options: [['', 'Tất cả'], ...[5, 4, 3, 2, 1].map((n) => [String(n), `${n} sao`])] },
      { name: 'isHidden', label: 'Hiển thị', options: [['', 'Tất cả'], ...Object.entries(REVIEW_VISIBILITY)] },
    ],
    load: listAdminReviews,
    empty: ['Không tìm thấy đánh giá nào', 'Thử đổi bộ lọc. Mã người dùng xem ở mục Người dùng.'],
    render: renderReview,
  });

  const hide = (review) => moderate({
    flash, reload: list.reload, askReason: true, title: 'Ẩn đánh giá này?',
    message: `Đánh giá của ${review.reviewer.fullName} về ${review.reviewee.fullName} sẽ không hiển thị công khai và không tính vào điểm trung bình.`,
    confirmText: 'Ẩn đánh giá', action: (reason) => hideReview(review.id, reason), done: 'Đã ẩn đánh giá.',
  });
  const unhide = (review) => moderate({
    flash, reload: list.reload, title: 'Hiển thị lại đánh giá này?',
    message: `Đánh giá sẽ hiện lại ở trang cá nhân của ${review.reviewee.fullName} và được tính vào điểm trung bình.`,
    confirmText: 'Hiển thị lại', action: () => unhideReview(review.id), done: 'Đã hiển thị lại đánh giá.',
  });

  function renderReview(review) {
    const person = (user) => `${user.fullName} (mã ${user.id})`;
    return el('article', { class: 'item no-thumb' }, el('div', { class: 'item-body' },
      el('div', { class: 'item-head' }, el('h2', {}, stars(review.rating)), badge(REVIEW_VISIBILITY, String(review.isHidden))),
      facts([
        ['Nhận xét', review.comment || 'Không có nhận xét'],
        ['Người viết', person(review.reviewer)],
        ['Người được đánh giá', `${person(review.reviewee)} · ${ROLES[review.revieweeRole]}`],
        ['Món đồ', review.post.title], ['Lượt bàn giao', HANDOVER_STATUS[review.handoverStatus]],
        ['Ngày viết', formatDateTime(review.createdAt)],
        ...(review.isHidden ? [['Ẩn lúc', formatDateTime(review.hiddenAt)], ['Lý do ẩn', review.hiddenReason]] : []),
      ]),
      el('div', { class: 'actions' }, review.isHidden
        ? button('Hiển thị lại', 'btn-primary', () => unhide(review))
        : button('Ẩn đánh giá', 'btn-danger', () => hide(review)))));
  }
}
