// Khối "Xin xét duyệt nhận đồ" trong chi tiết bài của người khác (US7.5, US8.1–8.2).
import { createReceiveRequest, listMyRequests } from '../js/api/requests.api.js';
import { ROUTES } from '../js/config.js';
import { getToken, clearAuth } from '../js/utils/storage.js';
import { el, button } from '../js/utils/ui.js';
import { clearErrors, clearFieldError, focusFirstError, setFormAlert, setLoading, showErrors } from '../js/utils/form.js';
import { RECEIVE_METHODS } from '../js/utils/labels.js';

const UNAVAILABLE = { reserved: 'Món đồ đã được giữ cho người khác.', given: 'Món đồ đã được trao.' };

function loginUrl(postId, expired = false) {
  const query = new URLSearchParams({ next: `${location.pathname}${location.search}#post=${postId}` });
  if (expired) query.set('expired', '1');
  return `${ROUTES.login}?${query}`;
}

/** Duyệt hết các trang yêu cầu đã gửi để tìm yêu cầu còn hiệu lực với bài này. */
async function findBlockingRequest(postId) {
  for (let page = 1; ; page += 1) {
    const { data, pagination } = await listMyRequests({ page, limit: 50 });
    // Yêu cầu đã hủy thì được gửi lại (spec 8.13).
    const found = data.find((item) => item.post.id === postId && item.status !== 'cancelled');
    if (found || page >= pagination.totalPages) return found || null;
  }
}

const note = (text, ...actions) => [el('p', {}, text), actions.length ? el('div', { class: 'detail-actions' }, ...actions) : null];
const sentLink = () => el('a', { class: 'btn btn-ghost', href: ROUTES.myRequests }, 'Yêu cầu đã gửi');

/**
 * @param {object} post  đối tượng Post đầy đủ
 * @param {object|null} user  người dùng đã xác minh qua /users/me
 * @param {{onStale: (message: string) => void}} options  gọi khi trạng thái bài đã đổi, cần tải lại
 */
export function requestPanel(post, user, { onStale }) {
  const panel = el('section', { class: 'request-panel', 'aria-label': 'Xin nhận đồ' });
  const show = (...nodes) => panel.replaceChildren(...nodes.flat().filter(Boolean));

  if (!getToken()) {
    if (post.status !== 'available') show(note(UNAVAILABLE[post.status] || 'Món đồ hiện không nhận yêu cầu.'));
    else show(note('Bạn đang xem với tư cách khách. Đăng nhập để xin nhận món đồ này.', el('a', { class: 'btn btn-primary', href: loginUrl(post.id) }, 'Đăng nhập để xin nhận')));
    return panel;
  }
  if (!user) {
    show(note('Chưa xác minh được tài khoản.', button('Thử lại', 'btn-ghost', () => location.reload())));
    return panel;
  }

  const offer = () => {
    if (post.status !== 'available') { show(note(UNAVAILABLE[post.status] || 'Món đồ hiện không nhận yêu cầu.')); return; }
    show(el('div', { class: 'detail-actions' }, button('Xin xét duyệt nhận đồ', 'btn-primary', showForm)));
  };

  function showForm() {
    const message = el('textarea', { id: 'request-message', name: 'message', rows: '3', maxlength: '1000', placeholder: 'Ví dụ: Em đang cần áo khoác cho mùa đông.', 'aria-describedby': 'message-error' });
    const methods = Object.entries(RECEIVE_METHODS).map(([value, label]) => el('label', { class: 'choice' }, el('input', { type: 'radio', name: 'receiveMethod', value }), label));
    const submit = el('button', { type: 'submit', class: 'btn btn-primary' }, 'Gửi yêu cầu');
    const form = el('form', { novalidate: true }, el('div', { class: 'form-alert', hidden: true }),
      el('div', { class: 'field', 'data-field': 'receiveMethod' },
        el('fieldset', { 'aria-describedby': 'receiveMethod-error' }, el('legend', {}, 'Cách nhận đồ *'), ...methods),
        el('p', { class: 'field-error', id: 'receiveMethod-error' })),
      el('div', { class: 'field', 'data-field': 'message' },
        el('label', { for: 'request-message' }, 'Lời nhắn (không bắt buộc)'), message, el('p', { class: 'field-error', id: 'message-error' })),
      el('div', { class: 'detail-actions' }, button('Quay lại', 'btn-ghost', offer), submit));
    form.addEventListener('input', (event) => clearFieldError(form, event.target.name));
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      clearErrors(form);
      const receiveMethod = new FormData(form).get('receiveMethod');
      if (!receiveMethod) { showErrors(form, { receiveMethod: 'Vui lòng chọn cách nhận đồ.' }); focusFirstError(form); return; }
      const body = { receiveMethod };
      if (message.value.trim()) body.message = message.value.trim();
      setLoading(submit, true, 'Đang gửi…');
      try {
        await createReceiveRequest(post.id, body);
        show(el('p', { class: 'form-alert alert-success', role: 'status' }, 'Đã gửi yêu cầu. Yêu cầu đang chờ chủ bài duyệt.'),
          el('div', { class: 'detail-actions' }, el('a', { class: 'btn btn-primary', href: ROUTES.myRequests }, 'Theo dõi yêu cầu đã gửi')));
      } catch (error) {
        if (error.status === 401) { clearAuth(); location.assign(loginUrl(post.id, true)); return; }
        if (error.status === 404 || error.status === 409) { onStale(error.message); return; }
        setLoading(submit, false);
        const unmatched = error.errors ? showErrors(form, error.errors) : [];
        setFormAlert(form, unmatched.length ? unmatched.join(' ') : error.message);
        focusFirstError(form);
      }
    });
    show(el('h3', {}, 'Xin xét duyệt nhận đồ'), form);
    form.querySelector('input').focus();
  }

  show(note('Đang kiểm tra yêu cầu của bạn…'));
  findBlockingRequest(post.id).then((existing) => {
    if (existing?.status === 'pending') show(note('Bạn đã gửi yêu cầu cho món đồ này và đang chờ duyệt.', sentLink()));
    else if (existing?.status === 'accepted') show(note('Yêu cầu của bạn đã được chấp nhận.', el('a', { class: 'btn btn-primary', href: `${ROUTES.handover}?postId=${post.id}` }, 'Xem bàn giao')));
    else if (existing?.status === 'rejected') show(note(`Yêu cầu của bạn đã bị từ chối${existing.rejectionReason ? `: ${existing.rejectionReason}` : '.'}`, sentLink()));
    else offer();
  }).catch(() => offer()); // Không tra được lịch sử: vẫn cho gửi, backend kiểm tra khi nhận.

  return panel;
}
