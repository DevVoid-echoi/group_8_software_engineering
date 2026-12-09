// Quản lý người dùng (US14.1, US14.2).
import { startAdminPage, moderate } from '../components/admin-page.js';
import { listUsers, lockUser, unlockUser } from '../api/admin.api.js';
import { ROUTES } from '../config.js';
import { filteredList } from '../utils/filtered-list.js';
import { el, button, badge, facts, formatDateTime } from '../utils/ui.js';
import { USER_ROLES, USER_STATUS } from '../utils/labels.js';

const page = startAdminPage();
if (page) init(page);

function init({ root, flash }) {
  const list = filteredList({
    root,
    fields: [
      { name: 'q', label: 'Tên hoặc email', maxlength: '255', placeholder: 'Ví dụ: a@gmail.com' },
      { name: 'role', label: 'Vai trò', options: [['', 'Tất cả'], ...Object.entries(USER_ROLES)] },
      { name: 'status', label: 'Trạng thái', options: [['', 'Tất cả'], ...Object.entries(USER_STATUS)] },
    ],
    load: listUsers,
    empty: ['Không tìm thấy tài khoản nào', 'Thử đổi từ khóa hoặc bộ lọc.'],
    render: renderUser,
  });

  const lock = (user) => moderate({
    flash, reload: list.reload, askReason: true, title: 'Khóa tài khoản này?',
    message: `${user.fullName} (${user.email}) sẽ bị đăng xuất, không đăng nhập được và các bài đăng tạm ẩn khỏi trang công khai.`,
    confirmText: 'Khóa tài khoản', action: (reason) => lockUser(user.id, reason), done: `Đã khóa tài khoản ${user.email}.`,
  });
  const unlock = (user) => moderate({
    flash, reload: list.reload, title: 'Mở khóa tài khoản này?',
    message: `${user.fullName} (${user.email}) đăng nhập lại được. Bài đăng không bị ẩn riêng sẽ hiển thị lại.`,
    confirmText: 'Mở khóa', action: () => unlockUser(user.id), done: `Đã mở khóa tài khoản ${user.email}.`,
  });

  function renderUser(user) {
    const locked = user.status === 'locked';
    return el('article', { class: 'item no-thumb' }, el('div', { class: 'item-body' },
      el('div', { class: 'item-head' }, el('h2', {}, user.fullName), el('div', { class: 'badges' },
        user.role === 'admin' && badge(USER_ROLES, 'admin'), badge(USER_STATUS, user.status))),
      facts([
        ['Mã người dùng', String(user.id)], ['Email', user.email], ['Số điện thoại', user.phone], ['Địa chỉ', user.address],
        ['Ngày tham gia', formatDateTime(user.createdAt)], ['Số bài đã đăng', String(user.postCount)],
        ...(locked ? [['Khóa lúc', formatDateTime(user.lockedAt)], ['Lý do khóa', user.lockReason]] : []),
      ]),
      el('div', { class: 'actions' },
        el('a', { class: 'btn btn-ghost', href: `${ROUTES.adminPosts}?ownerId=${user.id}` }, 'Bài đăng'),
        el('a', { class: 'btn btn-ghost', href: `${ROUTES.adminReviews}?revieweeId=${user.id}` }, 'Đánh giá đã nhận'),
        el('a', { class: 'btn btn-ghost', href: `${ROUTES.adminReviews}?reviewerId=${user.id}` }, 'Đánh giá đã viết'),
        locked && button('Mở khóa', 'btn-primary', () => unlock(user)),
        // Không khóa được tài khoản admin (kể cả chính mình) nên không hiện nút.
        !locked && user.role !== 'admin' && button('Khóa tài khoản', 'btn-danger', () => lock(user)))));
  }
}
