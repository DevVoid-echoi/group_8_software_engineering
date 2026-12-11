// Xét duyệt yêu cầu của một bài (US9.1–9.3). Chỉ chủ bài xem được; backend kiểm tra quyền.
import { renderHeader } from '../components/header.js';
import { requireAuth } from '../utils/auth-guard.js';
import { getPost } from '../../posts/posts.api.js';
import { listPostRequests, acceptRequest, rejectRequest } from '../api/requests.api.js';
import { ROUTES } from '../config.js';
import { personLink } from '../components/review-card.js';
import { pagedList } from '../utils/paged-list.js';
import { el, button, badge, facts, formatDateTime, notice, stateBox, confirmDialog } from '../utils/ui.js';
import { REQUEST_STATUS, POST_STATUS, RECEIVE_METHODS, CANCELLED_BY } from '../utils/labels.js';

const postId = Number(new URLSearchParams(location.search).get('postId'));
const flash = document.getElementById('flash');
const summary = document.getElementById('post-summary');
const root = document.getElementById('list');
let post = null;
let list;

if (requireAuth()) {
  renderHeader();
  init();
}

async function loadPost() {
  ({ post } = await getPost(postId));
  summary.replaceChildren(el('div', { class: 'summary' },
    el('div', {}, el('h2', {}, post.title), badge(POST_STATUS, post.status)),
    el('div', { class: 'actions' },
      el('a', { class: 'btn btn-ghost', href: `${ROUTES.home}#post=${post.id}` }, 'Xem bài đăng'),
      post.status !== 'available' && el('a', { class: 'btn btn-primary', href: `${ROUTES.handover}?postId=${post.id}` }, 'Xem bàn giao'))));
}

async function init() {
  if (!Number.isInteger(postId) || postId < 1) {
    root.replaceChildren(stateBox('Chưa chọn bài đăng', 'Hãy chọn một bài trong Bài đăng của tôi.', el('a', { class: 'btn btn-primary', href: ROUTES.myPosts }, 'Bài đăng của tôi')));
    return;
  }
  root.replaceChildren(stateBox('Đang tải…'));
  try {
    await loadPost();
  } catch (error) {
    root.replaceChildren(stateBox('Chưa tải được bài đăng', error.message, button('Thử lại', 'btn-primary', init)));
    return;
  }
  list = pagedList({
    root,
    filter: { name: 'status', label: 'Lọc theo trạng thái yêu cầu', options: [['', 'Tất cả'], ...Object.entries(REQUEST_STATUS)] },
    load: (query) => listPostRequests(postId, query),
    empty: ['Chưa có yêu cầu nào', 'Khi có người xin nhận, yêu cầu sẽ xuất hiện ở đây.'],
    render: renderRequest,
  });
}

/** 409: trạng thái đã đổi — tải lại bài và danh sách, báo trạng thái mới. */
async function refreshAfterConflict(error) {
  try { await loadPost(); } catch { /* giữ thông tin cũ, danh sách vẫn được tải lại */ }
  notice(flash, `${error.message}. Trạng thái bài hiện tại: ${POST_STATUS[post.status]}. Danh sách đã được tải lại.`, 'error');
  list.reload();
}

function accept(item) {
  confirmDialog({
    title: 'Chấp nhận yêu cầu này?',
    message: `Món đồ sẽ được giữ cho ${item.requester.fullName}. Các yêu cầu khác tiếp tục chờ duyệt.`,
    confirmText: 'Chấp nhận',
    onConfirm: async () => {
      try {
        await acceptRequest(item.id);
      } catch (error) {
        if (error.status !== 409) throw error;
        await refreshAfterConflict(error);
        return;
      }
      location.assign(`${ROUTES.handover}?postId=${postId}&accepted=1`);
    },
  });
}

function reject(item) {
  confirmDialog({
    title: 'Từ chối yêu cầu này?',
    message: `${item.requester.fullName} sẽ thấy kết quả trong Yêu cầu đã gửi.`,
    confirmText: 'Từ chối', danger: true,
    field: { label: 'Lý do (không bắt buộc, tối đa 1000 ký tự)', maxlength: '1000' },
    onConfirm: async (reason) => {
      try {
        await rejectRequest(item.id, reason);
      } catch (error) {
        if (error.status !== 409) throw error;
        await refreshAfterConflict(error);
        return;
      }
      notice(flash, 'Đã từ chối yêu cầu.');
      list.reload();
    },
  });
}

function renderRequest(item) {
  const body = el('div', { class: 'item-body' },
    // Bấm tên người xin để xem hồ sơ và đánh giá trước khi chọn (US12.3).
    el('div', { class: 'item-head' }, el('h2', {}, personLink(item.requester)), badge(REQUEST_STATUS, item.status)),
    facts([
      ['Lời nhắn', item.message || 'Không có'],
      ['Hình thức nhận', RECEIVE_METHODS[item.receiveMethod]],
      ['Ngày gửi', formatDateTime(item.createdAt)],
      ...(item.status === 'rejected' ? [['Lý do từ chối', item.rejectionReason || 'Không có lý do']] : []),
      ...(item.status === 'cancelled' ? [['Bên hủy', CANCELLED_BY[item.cancelledBy]]] : []),
    ]));
  const card = el('article', { class: 'item no-thumb' }, body);
  if (item.status === 'pending') {
    const available = post.status === 'available';
    const acceptButton = button('Chấp nhận', 'btn-primary', () => accept(item));
    acceptButton.disabled = !available;
    // "Để sau" không gọi API: yêu cầu giữ nguyên Chờ duyệt (spec 8.14).
    const later = button('Để sau', 'btn-ghost', () => {
      card.classList.add('postponed');
      notice(flash, 'Yêu cầu vẫn ở trạng thái Chờ duyệt.', 'info');
    });
    body.append(el('div', { class: 'actions' }, acceptButton, button('Từ chối', 'btn-danger', () => reject(item)), later));
    if (!available) body.append(el('p', { class: 'hint' }, 'Chỉ có thể chấp nhận khi bài còn đồ.'));
  }
  return card;
}
