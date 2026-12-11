// Hiển thị một đánh giá ở chế độ chỉ đọc. Dùng cho "Đánh giá đã gửi" (US12.4)
// và danh sách đánh giá trên hồ sơ công khai (US12.3).
import { userProfileUrl } from '../config.js';
import { el, thumbnail, formatDateTime } from '../utils/ui.js';

const ROLE_OF_REVIEWEE = { giver: 'người cho', receiver: 'người nhận' };

/** Tên người, bấm vào mở hồ sơ công khai (US12.3). person = { id, fullName }. */
export function personLink(person) {
  if (!person?.id) return person?.fullName || '';
  return el('a', { class: 'person-link', href: userProfileUrl(person.id) }, person.fullName);
}

/** Dãy 5 ngôi sao, tô vàng số sao được chấm. Trình đọc màn hình đọc "4 trên 5 sao". */
export function stars(rating) {
  return el('span', { class: 'stars', role: 'img', 'aria-label': `${rating} trên 5 sao` },
    el('span', { class: 'stars-on', 'aria-hidden': 'true' }, '★'.repeat(rating)),
    el('span', { class: 'stars-off', 'aria-hidden': 'true' }, '★'.repeat(5 - rating)));
}

/**
 * @param {object} review  object Review (spec 8.20)
 * @param {'sent'|'received'} perspective
 *        sent: mình là người viết, hiện "Bạn đánh giá <người được đánh giá>" và nhãn bị ẩn
 *        received: đang xem đánh giá người khác nhận được, hiện "<người viết> đánh giá"
 */
export function reviewCard(review, perspective) {
  const role = ROLE_OF_REVIEWEE[review.revieweeRole] || '';
  const who = perspective === 'sent'
    ? ['Bạn đánh giá ', personLink(review.reviewee), ` (${role})`]
    : [personLink(review.reviewer), ` đánh giá khi người này là ${role}`];

  return el('article', { class: `item review-card${review.isHidden ? ' is-hidden' : ''}` },
    thumbnail(review.post.imageUrl, review.post.title),
    el('div', { class: 'item-body' },
      el('div', { class: 'item-head' }, el('h3', {}, review.post.title),
        review.isHidden && el('span', { class: 'badge badge-rejected' }, 'Bị ẩn')),
      el('p', { class: 'review-who' }, ...who),
      el('div', { class: 'review-rating' }, stars(review.rating),
        el('span', { class: 'muted' }, formatDateTime(review.createdAt))),
      review.comment
        ? el('p', { class: 'review-comment' }, review.comment)
        : el('p', { class: 'review-comment muted' }, 'Không có nhận xét.'),
      review.isHidden && el('p', { class: 'hint' },
        'Quản trị viên đã ẩn đánh giá này: người khác không thấy và không tính vào điểm.')));
}
