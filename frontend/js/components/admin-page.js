// Khung chung của các trang quản trị: kiểm tra quyền, thanh chuyển mục, hộp thoại thao tác.
// Đây chỉ là giao diện; backend mới là nơi chặn người không phải admin (403).
import { ROUTES } from '../config.js';
import { renderHeader } from './header.js';
import { requireAuth } from '../utils/auth-guard.js';
import { getCurrentUser } from '../utils/storage.js';
import { el, notice, stateBox, confirmDialog } from '../utils/ui.js';

const SECTIONS = [
  [ROUTES.adminUsers, 'Người dùng'], [ROUTES.adminPosts, 'Bài đăng'],
  [ROUTES.adminCategories, 'Danh mục'], [ROUTES.adminReviews, 'Đánh giá'],
];
export const REASON_MAX = 500;

/** Trả về { root, flash } nếu là admin, ngược lại null (đã hiện thông báo hoặc chuyển sang đăng nhập). */
export function startAdminPage() {
  if (!requireAuth()) return null;
  renderHeader();
  const root = document.getElementById('list');
  if (getCurrentUser()?.role !== 'admin') {
    root.replaceChildren(stateBox('Bạn không có quyền quản trị', 'Trang này chỉ dành cho quản trị viên.',
      el('a', { class: 'btn btn-primary', href: ROUTES.home }, 'Về trang chủ')));
    return null;
  }
  const nav = document.getElementById('admin-nav');
  nav.append(...SECTIONS.map(([href, label]) => el('a', {
    class: 'btn tab', href, 'aria-current': location.pathname === href ? 'page' : null,
  }, label)));
  return { root, flash: document.getElementById('flash') };
}

/**
 * Xác nhận rồi gọi API. askReason: thêm ô lý do bắt buộc (1–500 ký tự).
 * 409 nghĩa là người khác vừa đổi trạng thái: báo lỗi ở đầu trang và tải lại danh sách.
 */
export function moderate({ flash, title, message, confirmText, askReason = false, action, done, reload }) {
  confirmDialog({
    title, message, confirmText, danger: askReason,
    field: askReason ? { label: `Lý do (bắt buộc, tối đa ${REASON_MAX} ký tự)`, maxlength: String(REASON_MAX) } : undefined,
    onConfirm: async (reason) => {
      if (askReason && !reason) throw new Error('Vui lòng nhập lý do');
      try {
        await action(reason);
        notice(flash, done);
      } catch (error) {
        if (error.status !== 409) throw error;
        notice(flash, `${error.message}. Danh sách đã được tải lại.`, 'error');
      }
      reload();
    },
  });
}
