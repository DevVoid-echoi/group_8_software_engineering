// Lịch sử trao nhận (US10.5): chỉ các lượt đã bàn giao.
// Phía trên là mục "Chờ đánh giá" (US12.5); thông báo bàn giao kết thúc dẫn tới #cho-danh-gia (US11.7).
import { renderHeader } from '../components/header.js';
import { renderPendingReviews } from '../components/pending-reviews.js';
import { personLink } from '../components/review-card.js';
import { requireAuth } from '../utils/auth-guard.js';
import { listMyHandovers } from '../api/handovers.api.js';
import { ROUTES } from '../config.js';
import { pagedList } from '../utils/paged-list.js';
import { el, facts, thumbnail, formatDateTime } from '../utils/ui.js';

const ROLES = { giver: 'Bạn cho', receiver: 'Bạn nhận' };

if (requireAuth()) {
  renderHeader();
  renderPendingReviews(document.getElementById('cho-danh-gia'), document.getElementById('flash'));
  pagedList({
    root: document.getElementById('list'),
    filter: { name: 'role', label: 'Lọc theo vai trò', options: [['', 'Tất cả'], ['giver', 'Đã cho'], ['receiver', 'Đã nhận']] },
    load: listMyHandovers,
    empty: ['Chưa có lượt trao nhận nào', 'Các lượt bàn giao thành công sẽ được lưu tại đây.'],
    render: (item) => el('article', { class: 'item' }, thumbnail(item.post.imageUrl, item.post.title),
      el('div', { class: 'item-body' },
        el('div', { class: 'item-head' }, el('h2', {}, item.post.title), el('span', { class: `badge badge-${item.role}` }, ROLES[item.role] || item.role)),
        facts([[item.role === 'giver' ? 'Người nhận' : 'Người tặng', personLink(item.partner)], ['Hoàn thành', formatDateTime(item.completedAt)]]),
        el('div', { class: 'actions' }, el('a', { class: 'btn btn-ghost', href: `${ROUTES.handover}?postId=${item.post.id}` }, 'Xem chi tiết')))),
  });
}
