// Bài đăng của tôi (US6.3): lối vào xét duyệt yêu cầu và bàn giao.
import { renderHeader } from '../components/header.js';
import { requireAuth } from '../utils/auth-guard.js';
import { listMyPosts } from '../api/me.api.js';
import { ROUTES } from '../config.js';
import { pagedList } from '../utils/paged-list.js';
import { el, badge, facts, thumbnail, formatDateTime } from '../utils/ui.js';
import { POST_STATUS } from '../utils/labels.js';

if (requireAuth()) {
  renderHeader();
  pagedList({
    root: document.getElementById('list'),
    filter: { name: 'status', label: 'Lọc theo trạng thái bài', options: [['', 'Tất cả'], ...Object.entries(POST_STATUS)] },
    load: listMyPosts,
    empty: ['Chưa có bài đăng nào', 'Bài bạn đăng sẽ xuất hiện ở đây.'],
    render: (post) => el('article', { class: 'item' }, thumbnail(post.imageUrl, post.title),
      el('div', { class: 'item-body' },
        el('div', { class: 'item-head' }, el('h2', {}, post.title), badge(POST_STATUS, post.status)),
        facts([['Danh mục', post.category?.name], ['Khu vực', post.location], ['Ngày đăng', formatDateTime(post.createdAt)]]),
        el('div', { class: 'actions' },
          el('a', { class: 'btn btn-ghost', href: `${ROUTES.home}#post=${post.id}` }, 'Xem bài đăng'),
          el('a', { class: 'btn btn-primary', href: `${ROUTES.postRequests}?postId=${post.id}` }, 'Yêu cầu nhận đồ'),
          post.status !== 'available' && el('a', { class: 'btn btn-ghost', href: `${ROUTES.handover}?postId=${post.id}` }, 'Bàn giao')))),
  });
}
