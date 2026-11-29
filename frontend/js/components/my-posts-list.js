// Danh sách bài của người dùng hiện tại (US6.3), dùng ở trang cá nhân và "Bài đăng của tôi".
import { listMyPosts } from '../api/me.api.js';
import { ROUTES } from '../config.js';
import { pagedList } from '../utils/paged-list.js';
import { el, badge, facts, thumbnail, formatDateTime } from '../utils/ui.js';
import { POST_STATUS } from '../utils/labels.js';

/**
 * @param {HTMLElement} root
 * @param {{headingTag?: 'h2'|'h3'}} options  cấp tiêu đề của từng bài, theo cấu trúc trang chứa
 */
export function myPostsList(root, { headingTag = 'h2' } = {}) {
  return pagedList({
    root,
    filter: { name: 'status', label: 'Lọc theo trạng thái bài', options: [['', 'Tất cả'], ...Object.entries(POST_STATUS)] },
    load: listMyPosts,
    empty: ['Chưa có bài đăng nào', 'Bài bạn đăng sẽ xuất hiện ở đây.'],
    render: (post) => el('article', { class: 'item' }, thumbnail(post.imageUrl, post.title),
      el('div', { class: 'item-body' },
        el('div', { class: 'item-head' }, el(headingTag, {}, post.title), badge(POST_STATUS, post.status)),
        facts([['Danh mục', post.category?.name], ['Khu vực', post.location], ['Ngày đăng', formatDateTime(post.createdAt)]]),
        el('div', { class: 'actions' },
          el('a', { class: 'btn btn-ghost', href: `${ROUTES.home}#post=${post.id}` }, 'Xem bài đăng'),
          el('a', { class: 'btn btn-primary', href: `${ROUTES.postRequests}?postId=${post.id}` }, 'Yêu cầu nhận đồ'),
          post.status !== 'available' && el('a', { class: 'btn btn-ghost', href: `${ROUTES.handover}?postId=${post.id}` }, 'Bàn giao')))),
  });
}
