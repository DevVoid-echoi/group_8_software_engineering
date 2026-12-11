// Mục "Chờ đánh giá" (US12.5): các lượt đã hoàn thành hoặc đã hủy mà mình chưa đánh giá.
import { listPendingReviews } from '../api/reviews.api.js';
import { openReviewDialog } from './review-dialog.js';
import { personLink } from './review-card.js';
import { localPagedList } from '../utils/local-paged-list.js';
import { el, button, facts, thumbnail, formatDateTime, notice } from '../utils/ui.js';

const ROLES = { giver: 'Bạn cho', receiver: 'Bạn nhận' };
const ENDED = { completed: 'Hoàn thành', cancelled: 'Đã hủy' };

/**
 * @param {HTMLElement} root   nơi vẽ danh sách
 * @param {HTMLElement} flash  nơi hiện thông báo "Đã gửi đánh giá"
 */
export function renderPendingReviews(root, flash) {
  const count = el('span', { class: 'count-badge', hidden: true });
  const body = el('div', { class: 'list' });
  const pager = el('nav', { class: 'pager', 'aria-label': 'Phân trang chờ đánh giá' });
  root.replaceChildren(el('div', { class: 'section-head' }, el('h2', {}, 'Chờ đánh giá'), count), body, pager);

  const row = (item) => el('article', { class: 'item' }, thumbnail(item.post.imageUrl, item.post.title),
    el('div', { class: 'item-body' },
      el('div', { class: 'item-head' }, el('h3', {}, item.post.title),
        el('span', { class: `badge badge-${item.role}` }, ROLES[item.role] || item.role)),
      facts([
        [item.role === 'giver' ? 'Người nhận' : 'Người tặng', personLink(item.partner)],
        [ENDED[item.handoverStatus] || 'Kết thúc', formatDateTime(item.endedAt)],
      ]),
      el('div', { class: 'actions' }, button('Đánh giá', 'btn-primary', () => openReviewDialog({
        item,
        onDone: (review) => {
          notice(flash, `Đã gửi đánh giá ${review.rating} sao cho ${review.reviewee.fullName}.`);
          list.reload();
        },
      })))));

  const list = localPagedList({
    body,
    pager,
    load: listPendingReviews,
    render: row,
    empty: ['Không có lượt nào chờ đánh giá', 'Sau mỗi lượt trao nhận kết thúc, bạn có thể đánh giá đối phương tại đây.'],
    errorTitle: 'Chưa tải được danh sách chờ đánh giá',
    onLoaded: (pagination) => {
      count.hidden = pagination.total === 0;
      count.textContent = String(pagination.total);
    },
  });
  return list;
}
