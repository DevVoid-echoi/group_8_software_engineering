// Hộp thoại chấm sao và viết nhận xét cho một lượt trao nhận (US12.1, US12.2).
import { createReview } from '../api/reviews.api.js';
import { refreshPendingReviewCount } from './header.js';
import { el, button, handledAuthError } from '../utils/ui.js';

const STAR_LABELS = { 1: 'Rất tệ', 2: 'Chưa tốt', 3: 'Bình thường', 4: 'Tốt', 5: 'Rất tốt' };
const COMMENT_MAX = 1000;

/**
 * @param {object} options
 * @param {{handoverId: number, post: {title: string}, role: 'giver'|'receiver', partner: {fullName: string}}} options.item
 *        một dòng của GET /users/me/reviews/pending
 * @param {(review: object) => void} options.onDone  gọi sau khi gửi thành công
 */
export function openReviewDialog({ item, onDone }) {
  const partnerRole = item.role === 'giver' ? 'người nhận' : 'người cho';

  // 5 nút radio ẩn + nhãn hình ngôi sao: bàn phím (mũi tên trái/phải) và trình đọc màn hình vẫn dùng được.
  const caption = el('span', { class: 'star-caption', 'aria-live': 'polite' }, 'Chọn số sao');
  const stars = el('div', { class: 'star-input', role: 'radiogroup', 'aria-label': 'Số sao' },
    ...[5, 4, 3, 2, 1].map((value) => [
      el('input', { type: 'radio', name: 'rating', id: `star-${value}`, value: String(value) }),
      el('label', { for: `star-${value}`, title: `${value} sao: ${STAR_LABELS[value]}` },
        el('span', { class: 'visually-hidden' }, `${value} sao`), '★'),
    ]).flat());
  stars.addEventListener('change', (event) => {
    caption.textContent = `${event.target.value} sao · ${STAR_LABELS[event.target.value]}`;
    ratingError.hidden = true;
  });
  const ratingError = el('p', { class: 'field-error', role: 'alert', hidden: true });

  const comment = el('textarea', { id: 'review-comment', rows: '4', maxlength: String(COMMENT_MAX),
    placeholder: `Chia sẻ trải nghiệm của bạn với ${partnerRole} (không bắt buộc)` });
  const counter = el('span', { class: 'char-count' }, `0 / ${COMMENT_MAX}`);
  comment.addEventListener('input', () => { counter.textContent = `${comment.value.length} / ${COMMENT_MAX}`; });

  const error = el('p', { class: 'form-alert alert-error', role: 'alert', hidden: true });
  const cancel = button('Để sau', 'btn-ghost', () => dialog.close());
  const submit = button('Gửi đánh giá', 'btn-primary', send);

  async function send() {
    const checked = stars.querySelector('input:checked');
    if (!checked) {  // kiểm tra ngay trên giao diện; backend vẫn kiểm tra lại
      ratingError.textContent = 'Vui lòng chọn số sao';
      ratingError.hidden = false;
      stars.querySelector('input').focus();
      return;
    }
    cancel.disabled = submit.disabled = true;
    submit.textContent = 'Đang gửi…';
    error.hidden = true;
    try {
      const { review } = await createReview(item.handoverId, {
        rating: Number(checked.value),
        comment: comment.value.trim() || null,
      });
      dialog.close();
      refreshPendingReviewCount();  // lượt vừa đánh giá rời danh sách chờ: giảm số trên menu
      onDone?.(review);
    } catch (err) {
      if (handledAuthError(err)) return;
      error.textContent = err.errors ? Object.values(err.errors).join(' ') : err.message;
      error.hidden = false;
      cancel.disabled = submit.disabled = false;
      submit.textContent = 'Gửi đánh giá';
    }
  }

  const dialog = el('dialog', { class: 'confirm-dialog review-dialog', 'aria-labelledby': 'review-title' },
    el('h2', { id: 'review-title' }, `Đánh giá ${partnerRole}`),
    el('p', { class: 'muted' }, `${item.partner.fullName} · “${item.post.title}”`),
    el('div', { class: 'field' }, el('span', { class: 'field-label' }, 'Số sao'), stars, caption, ratingError),
    el('div', { class: 'field' }, el('label', { for: 'review-comment' }, 'Nhận xét'), comment, counter),
    el('p', { class: 'hint' }, 'Đánh giá đã gửi không sửa hoặc xóa được.'),
    error, el('div', { class: 'actions end' }, cancel, submit));
  dialog.addEventListener('cancel', (event) => { if (cancel.disabled) event.preventDefault(); });
  dialog.addEventListener('close', () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}
