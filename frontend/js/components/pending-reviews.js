// Mục "Chờ đánh giá" (US12.5): các lượt đã hoàn thành hoặc đã hủy mà mình chưa đánh giá.
// Không đồng bộ ?page= lên URL như paged-list.js, để đặt chung trang với danh sách lịch sử.
import { listPendingReviews } from '../api/reviews.api.js';
import { openReviewDialog } from './review-dialog.js';
import { el, button, facts, thumbnail, formatDateTime, stateBox, notice, handledAuthError } from '../utils/ui.js';

const ROLES = { giver: 'Bạn cho', receiver: 'Bạn nhận' };
const ENDED = { completed: 'Hoàn thành', cancelled: 'Đã hủy' };
const PAGE_SIZE = 5;

/**
 * @param {HTMLElement} root   nơi vẽ danh sách
 * @param {HTMLElement} flash  nơi hiện thông báo "Đã gửi đánh giá"
 */
export function renderPendingReviews(root, flash) {
  let page = 1;
  const count = el('span', { class: 'count-badge', hidden: true });
  const body = el('div', { class: 'list' });
  const pager = el('nav', { class: 'pager', 'aria-label': 'Phân trang chờ đánh giá' });
  root.replaceChildren(el('div', { class: 'section-head' }, el('h2', {}, 'Chờ đánh giá'), count), body, pager);

  function row(item) {
    return el('article', { class: 'item' }, thumbnail(item.post.imageUrl, item.post.title),
      el('div', { class: 'item-body' },
        el('div', { class: 'item-head' }, el('h3', {}, item.post.title),
          el('span', { class: `badge badge-${item.role}` }, ROLES[item.role] || item.role)),
        facts([
          [item.role === 'giver' ? 'Người nhận' : 'Người tặng', item.partner.fullName],
          [ENDED[item.handoverStatus] || 'Kết thúc', formatDateTime(item.endedAt)],
        ]),
        el('div', { class: 'actions' }, button('Đánh giá', 'btn-primary', () => openReviewDialog({
          item,
          onDone: (review) => {
            notice(flash, `Đã gửi đánh giá ${review.rating} sao cho ${review.reviewee.fullName}.`);
            reload();
          },
        })))));
  }

  async function reload() {
    body.replaceChildren(stateBox('Đang tải…'));
    pager.replaceChildren();
    try {
      const { data, pagination } = await listPendingReviews({ page, limit: PAGE_SIZE });
      if (page > Math.max(1, pagination.totalPages)) { page = Math.max(1, pagination.totalPages); await reload(); return; }
      count.hidden = pagination.total === 0;
      count.textContent = String(pagination.total);
      if (!data.length) {
        body.replaceChildren(stateBox('Không có lượt nào chờ đánh giá', 'Sau mỗi lượt trao nhận kết thúc, bạn có thể đánh giá đối phương tại đây.'));
        return;
      }
      body.replaceChildren(...data.map(row));
      if (pagination.totalPages > 1) {
        const previous = button('← Trước', 'btn-ghost', () => { page -= 1; reload(); });
        const next = button('Sau →', 'btn-ghost', () => { page += 1; reload(); });
        previous.disabled = page <= 1;
        next.disabled = page >= pagination.totalPages;
        pager.append(previous, el('span', {}, `Trang ${page} / ${pagination.totalPages}`), next);
      }
    } catch (error) {
      if (handledAuthError(error)) return;
      body.replaceChildren(stateBox('Chưa tải được danh sách chờ đánh giá', error.message, button('Thử lại', 'btn-primary', reload)));
    }
  }

  reload();
  return { reload };
}
