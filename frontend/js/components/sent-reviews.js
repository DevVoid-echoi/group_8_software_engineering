// Mục "Đánh giá đã gửi" (US12.4): chỉ đọc, gồm cả đánh giá bị admin ẩn.
import { listMyReviews } from '../api/reviews.api.js';
import { ROUTES } from '../config.js';
import { reviewCard } from './review-card.js';
import { localPagedList } from '../utils/local-paged-list.js';
import { el } from '../utils/ui.js';

/** @param {HTMLElement} root */
export function renderSentReviews(root) {
  const count = el('span', { class: 'count-badge muted-badge', hidden: true });
  const body = el('div', { class: 'list' });
  const pager = el('nav', { class: 'pager', 'aria-label': 'Phân trang đánh giá đã gửi' });
  root.replaceChildren(
    el('div', { class: 'section-head' }, el('h2', { id: 'sent-reviews-title' }, 'Đánh giá đã gửi'), count,
      el('a', { class: 'btn btn-ghost section-link', href: `${ROUTES.history}#cho-danh-gia` }, 'Lượt chờ đánh giá')),
    body, pager);

  return localPagedList({
    body,
    pager,
    load: listMyReviews,
    render: (review) => reviewCard(review, 'sent'),
    empty: ['Bạn chưa gửi đánh giá nào', 'Sau mỗi lượt trao nhận kết thúc, hãy đánh giá đối phương ở trang Lịch sử trao nhận.'],
    errorTitle: 'Chưa tải được đánh giá đã gửi',
    onLoaded: (pagination) => {
      count.hidden = pagination.total === 0;
      count.textContent = String(pagination.total);
    },
  });
}
