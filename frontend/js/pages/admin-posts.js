// Quản lý bài đăng (US14.3, US14.4).
import { startAdminPage, moderate } from '../components/admin-page.js';
import { listAdminPosts, getAdminPost, hidePost, unhidePost } from '../api/admin.api.js';
import { getCategories } from '../../posts/posts.api.js';
import { CONDITION_LABELS } from '../../posts/validators.js';
import { filteredList } from '../utils/filtered-list.js';
import { el, button, badge, facts, thumbnail, formatDateTime, notice, stateBox, handledAuthError } from '../utils/ui.js';
import { POST_STATUS, POST_VISIBILITY } from '../utils/labels.js';

const page = startAdminPage();
if (page) init(page);

async function init({ root, flash }) {
  root.replaceChildren(stateBox('Đang tải…'));
  let categories = [];
  try {
    categories = (await getCategories()).data;
  } catch (error) {
    notice(flash, `Chưa tải được danh mục để lọc: ${error.message}`, 'error');
  }
  const list = filteredList({
    root,
    fields: [
      { name: 'q', label: 'Tiêu đề', maxlength: '150', placeholder: 'Ví dụ: áo khoác' },
      { name: 'categoryId', label: 'Danh mục', options: [['', 'Tất cả'], ...categories.map((c) => [String(c.id), c.name])] },
      { name: 'status', label: 'Trạng thái', options: [['', 'Tất cả'], ...Object.entries(POST_STATUS)] },
      { name: 'visibility', label: 'Hiển thị', options: [['', 'Tất cả'], ...Object.entries(POST_VISIBILITY)] },
      { name: 'ownerId', label: 'Mã chủ bài', type: 'id' },
    ],
    load: listAdminPosts,
    empty: ['Không tìm thấy bài đăng nào', 'Thử đổi từ khóa hoặc bộ lọc.'],
    render: renderPost,
  });

  const hide = (post) => moderate({
    flash, reload: list.reload, askReason: true, title: 'Ẩn bài đăng này?',
    message: `“${post.title}” sẽ không còn hiển thị công khai. Các yêu cầu đang chờ bị từ chối; chủ bài nhận được thông báo kèm lý do.`,
    confirmText: 'Ẩn bài', action: (reason) => hidePost(post.id, reason), done: `Đã ẩn bài “${post.title}”.`,
  });
  const unhide = (post) => moderate({
    flash, reload: list.reload, title: 'Hiển thị lại bài này?',
    message: `“${post.title}” sẽ hiển thị lại và chủ bài được thông báo. Các yêu cầu đã bị từ chối vẫn giữ nguyên.`,
    confirmText: 'Hiển thị lại', action: () => unhidePost(post.id), done: `Đã hiển thị lại bài “${post.title}”.`,
  });

  const badges = (post) => el('div', { class: 'badges' }, badge(POST_STATUS, post.status), badge(POST_VISIBILITY, post.visibility));
  const owner = (post) => `${post.owner.fullName} (${post.owner.email})${post.owner.status === 'locked' ? ' · đang bị khóa' : ''}`;

  function renderPost(post) {
    const visible = post.visibility === 'visible';
    const reserved = visible && post.status === 'reserved';
    const hideButton = visible && button('Ẩn bài', 'btn-danger', () => hide(post));
    if (reserved) hideButton.disabled = true;
    return el('article', { class: 'item' }, thumbnail(post.imageUrl, post.title), el('div', { class: 'item-body' },
      el('div', { class: 'item-head' }, el('h2', {}, post.title), badges(post)),
      facts([
        ['Chủ bài', owner(post)], ['Danh mục', post.category.name], ['Khu vực', post.location],
        ['Ngày đăng', formatDateTime(post.createdAt)], ['Số yêu cầu', String(post.requestCount)],
      ]),
      el('div', { class: 'actions' }, button('Xem chi tiết', 'btn-ghost', () => showDetail(post.id)),
        hideButton, post.visibility === 'hidden' && button('Hiển thị lại', 'btn-primary', () => unhide(post))),
      reserved && el('p', { class: 'hint' }, 'Bài đang được bàn giao. Chỉ ẩn được khi bàn giao xong hoặc bị hủy.'),
      visible && post.owner.status === 'locked' && el('p', { class: 'hint' }, 'Chủ bài đang bị khóa nên bài tạm không hiện công khai.')));
  }

  async function showDetail(postId) {
    let post;
    try {
      ({ post } = await getAdminPost(postId));
    } catch (error) {
      if (!handledAuthError(error)) notice(flash, error.message, 'error');
      return;
    }
    const dialog = el('dialog', { class: 'confirm-dialog admin-detail', 'aria-labelledby': 'detail-title' },
      el('div', { class: 'item-head' }, el('h2', { id: 'detail-title' }, post.title), badges(post)),
      post.imageUrl && thumbnail(post.imageUrl, post.title),
      facts([
        ['Mô tả', post.description], ['Tình trạng món đồ', CONDITION_LABELS[post.itemCondition]],
        ['Danh mục', post.category.name], ['Khu vực', post.location], ['Chủ bài', owner(post)],
        ['Tổng số yêu cầu', String(post.requestCount)],
        ['Ngày đăng', formatDateTime(post.createdAt)], ['Cập nhật', formatDateTime(post.updatedAt)],
        ...(post.hiddenAt ? [['Ẩn lúc', formatDateTime(post.hiddenAt)], ['Lý do ẩn', post.hiddenReason]] : []),
        ...(post.deletedAt ? [['Chủ bài xóa lúc', formatDateTime(post.deletedAt)]] : []),
      ]),
      el('div', { class: 'actions end' }, button('Đóng', 'btn-ghost', () => dialog.close())));
    dialog.addEventListener('close', () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();
  }
}
