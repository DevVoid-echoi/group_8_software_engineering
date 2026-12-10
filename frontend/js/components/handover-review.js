// Khung "Đánh giá" ở trang Bàn giao (US12.1, US12.2, US12.5): hiện ngay khi lượt bàn giao kết thúc,
// để người dùng đánh giá đối phương tại chỗ thay vì phải tự tìm sang trang Lịch sử.
import { listPendingReviews, listMyReviews } from '../api/reviews.api.js';
import { ROUTES } from '../config.js';
import { openReviewDialog } from './review-dialog.js';
import { personLink, stars } from './review-card.js';
import { el, button, handledAuthError } from '../utils/ui.js';

/**
 * @param {number} handoverId  lượt đã hoàn thành hoặc đã hủy
 * @returns {HTMLElement} section, nội dung tự tải sau
 */
export function handoverReviewPanel(handoverId) {
  const panel = el('section', { class: 'panel handover-review', 'aria-live': 'polite' },
    el('h2', {}, 'Đánh giá'), el('p', { class: 'hint' }, 'Đang tải…'));

  function showReviewed(review) {
    // replaceChildren() không tự bỏ giá trị false/null như el(), nên lọc trước.
    panel.replaceChildren(...[
      el('h2', {}, 'Đánh giá của bạn'),
      el('p', {}, 'Bạn đã đánh giá ', personLink(review.reviewee), ' ', stars(review.rating)),
      review.comment && el('p', { class: 'review-comment' }, `“${review.comment}”`),
      review.isHidden && el('p', { class: 'hint' }, 'Quản trị viên đã ẩn đánh giá này.'),
      el('div', { class: 'actions' }, el('a', { class: 'btn btn-ghost', href: `${ROUTES.profile}#sent-reviews` }, 'Đánh giá đã gửi')),
    ].filter(Boolean));
  }

  async function load() {
    try {
      // Lượt vừa kết thúc đứng đầu danh sách chờ (mới nhất trước), nên 50 mục là đủ.
      const pending = await listPendingReviews({ page: 1, limit: 50 });
      const item = pending.data.find((d) => d.handoverId === handoverId);
      if (item) {
        const partnerRole = item.role === 'giver' ? 'người nhận' : 'người cho';
        panel.replaceChildren(el('h2', {}, `Đánh giá ${partnerRole}`),
          el('p', {}, 'Lượt trao nhận đã kết thúc. Hãy chia sẻ trải nghiệm của bạn với ', personLink(item.partner), '.'),
          el('p', { class: 'hint' }, 'Mỗi lượt chỉ đánh giá một lần, đánh giá đã gửi không sửa được.'),
          el('div', { class: 'actions' }, button(`Đánh giá ${item.partner.fullName}`, 'btn-primary',
            () => openReviewDialog({ item, onDone: showReviewed }))));
        return;
      }
      const mine = await listMyReviews({ page: 1, limit: 50 });
      const review = mine.data.find((r) => r.handoverId === handoverId);
      if (review) { showReviewed(review); return; }
      panel.replaceChildren(el('h2', {}, 'Đánh giá của bạn'), el('p', {}, 'Bạn đã đánh giá lượt trao nhận này.'));
    } catch (error) {
      if (handledAuthError(error)) return;
      panel.replaceChildren(el('h2', {}, 'Đánh giá'),
        el('p', { class: 'form-alert alert-error' }, `Chưa tải được phần đánh giá. ${error.message}`),
        button('Thử lại', 'btn-ghost', load));
    }
  }

  load();
  return panel;
}
