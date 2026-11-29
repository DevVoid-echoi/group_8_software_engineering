// Tiện ích dựng giao diện cho các trang trao nhận. Luôn dùng textContent để tránh XSS.
import { isHttpUrl } from '../../posts/validators.js';
import { redirectToLoginExpired } from './auth-guard.js';

export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? '' : value);
  }
  node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

export const button = (text, className, onclick) => el('button', { type: 'button', class: `btn ${className}`, onclick }, text);

export const badge = (labels, status) => el('span', { class: `badge badge-${status}` }, labels[status] || 'Chưa rõ');

export function formatDateTime(value) {
  const date = new Date(value);
  if (!value || Number.isNaN(date.getTime())) return 'Chưa cập nhật';
  return date.toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' });
}

export function facts(entries) {
  return el('dl', { class: 'facts' }, ...entries.map(([term, value]) => el('div', {}, el('dt', {}, term), el('dd', {}, value || 'Chưa cập nhật'))));
}

export function thumbnail(url, title) {
  const box = el('div', { class: 'thumb' });
  const fallback = () => box.replaceChildren(el('span', { 'aria-hidden': 'true' }, '↻'));
  if (typeof url !== 'string' || !isHttpUrl(url)) { fallback(); return box; }
  const image = el('img', { alt: title, loading: 'lazy', referrerpolicy: 'no-referrer' });
  image.addEventListener('error', fallback, { once: true });
  image.src = url;
  box.append(image);
  return box;
}

/** Khối trạng thái: đang tải, trống, lỗi. */
export function stateBox(title, description, ...actions) {
  return el('div', { class: 'state-box', role: 'status' }, el('h2', {}, title), description && el('p', {}, description),
    actions.length > 0 && el('div', { class: 'actions center' }, ...actions));
}

/** Thông báo đầu trang. message trống thì xóa thông báo cũ. */
export function notice(container, message, type = 'success') {
  container.replaceChildren();
  if (!message) return;
  container.append(el('p', { class: `form-alert alert-${type}`, role: type === 'error' ? 'alert' : 'status' }, message));
  container.scrollIntoView({ block: 'nearest' });
}

/** Trả true nếu lỗi là 401 và đã chuyển sang trang đăng nhập. */
export function handledAuthError(error) {
  if (error.status !== 401) return false;
  redirectToLoginExpired();
  return true;
}

/**
 * Hộp thoại xác nhận. onConfirm chạy khi bấm nút đồng ý; nếu ném lỗi thì hiện lỗi ngay trong hộp.
 * field (tùy chọn): { label, maxlength } thêm một ô nhập, giá trị được truyền vào onConfirm.
 */
export function confirmDialog({ title, message, confirmText, danger = false, field, onConfirm }) {
  const input = field ? el('textarea', { id: 'confirm-input', rows: '3', maxlength: field.maxlength }) : null;
  const error = el('p', { class: 'form-alert alert-error', role: 'alert', hidden: true });
  const cancel = button('Quay lại', 'btn-ghost', () => dialog.close());
  const confirm = button(confirmText, danger ? 'btn-danger' : 'btn-primary', async () => {
    cancel.disabled = confirm.disabled = true;
    confirm.textContent = 'Đang xử lý…';
    error.hidden = true;
    try {
      await onConfirm(input?.value.trim());
      dialog.close();
    } catch (err) {
      if (handledAuthError(err)) return;
      error.textContent = err.errors ? Object.values(err.errors).join(' ') : err.message;
      error.hidden = false;
      cancel.disabled = confirm.disabled = false;
      confirm.textContent = confirmText;
    }
  });
  const dialog = el('dialog', { class: 'confirm-dialog', 'aria-labelledby': 'confirm-title' },
    el('h2', { id: 'confirm-title' }, title), el('p', {}, message),
    field && el('div', { class: 'field' }, el('label', { for: 'confirm-input' }, field.label), input),
    error, el('div', { class: 'actions end' }, cancel, confirm));
  dialog.addEventListener('cancel', (event) => { if (cancel.disabled) event.preventDefault(); });
  dialog.addEventListener('close', () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}
