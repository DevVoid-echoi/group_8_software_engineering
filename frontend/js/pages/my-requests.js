// Yêu cầu đã gửi (US8.3–8.5): theo dõi kết quả, hủy khi còn chờ.
import { renderHeader } from '../components/header.js';
import { requireAuth } from '../utils/auth-guard.js';
import { listMyRequests, cancelRequest } from '../api/requests.api.js';
import { ROUTES } from '../config.js';
import { pagedList } from '../utils/paged-list.js';
import { el, button, badge, facts, thumbnail, formatDateTime, notice, confirmDialog } from '../utils/ui.js';
import { REQUEST_STATUS, POST_STATUS, RECEIVE_METHODS, CANCELLED_BY } from '../utils/labels.js';

if (requireAuth()) init();

function init() {
  renderHeader();
  const flash = document.getElementById('flash');

  const list = pagedList({
    root: document.getElementById('list'),
    filter: { name: 'status', label: 'Lọc theo trạng thái yêu cầu', options: [['', 'Tất cả'], ...Object.entries(REQUEST_STATUS)] },
    load: listMyRequests,
    empty: ['Chưa có yêu cầu nào', 'Tìm một món đồ bạn cần và gửi yêu cầu xin nhận.'],
    render: renderRequest,
  });

  function cancel(item) {
    confirmDialog({
      title: 'Hủy yêu cầu này?', message: `Yêu cầu xin nhận “${item.post.title}” sẽ chuyển sang Đã hủy.`,
      confirmText: 'Hủy yêu cầu', danger: true,
      onConfirm: async () => {
        try {
          await cancelRequest(item.id);
        } catch (error) {
          if (error.status !== 409) throw error;
          notice(flash, error.message, 'error');
          list.reload();
          return;
        }
        notice(flash, 'Đã hủy yêu cầu.');
        list.reload();
      },
    });
  }

  function renderRequest(item) {
    return el('article', { class: 'item' }, thumbnail(item.post.imageUrl, item.post.title),
      el('div', { class: 'item-body' },
        el('div', { class: 'item-head' }, el('h2', {}, item.post.title), badge(REQUEST_STATUS, item.status)),
        facts([
          ['Trạng thái bài', POST_STATUS[item.post.status]],
          ['Cách nhận', RECEIVE_METHODS[item.receiveMethod]],
          ['Lời nhắn', item.message || 'Không có'],
          ['Ngày gửi', formatDateTime(item.createdAt)],
          ...(item.status === 'rejected' ? [['Lý do từ chối', item.rejectionReason || 'Không có lý do']] : []),
          ...(item.status === 'cancelled' ? [['Bên hủy', CANCELLED_BY[item.cancelledBy]]] : []),
        ]),
        el('div', { class: 'actions' },
          el('a', { class: 'btn btn-ghost', href: `${ROUTES.home}#post=${item.post.id}` }, 'Xem bài đăng'),
          item.status === 'accepted' && el('a', { class: 'btn btn-primary', href: `${ROUTES.handover}?postId=${item.post.id}` }, 'Xem bàn giao'),
          item.status === 'pending' && button('Hủy yêu cầu', 'btn-danger', () => cancel(item)))));
  }
}
