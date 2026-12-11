// Bàn giao đồ (US9.4, US10.1–10.4).
import { renderHeader, refreshPendingReviewCount } from '../components/header.js';
import { requireAuth } from '../utils/auth-guard.js';
import { getMe } from '../api/auth.api.js';
import { getPost } from '../../posts/posts.api.js';
import { getPostHandover, getHandoverContact, updateHandover, completeHandover, cancelHandover } from '../api/handovers.api.js';
import { handoverReviewPanel } from '../components/handover-review.js';
import { ROUTES } from '../config.js';
import { el, button, badge, facts, formatDateTime, notice, stateBox, confirmDialog, handledAuthError } from '../utils/ui.js';
import { clearErrors, showErrors, focusFirstError, setFormAlert, setLoading } from '../utils/form.js';
import { handoverPatch, toLocalInput } from '../utils/handover-form.js';
import { HANDOVER_STATUS, POST_STATUS, RECEIVE_METHODS } from '../utils/labels.js';

const params = new URLSearchParams(location.search);
const postId = Number(params.get('postId'));
const flash = document.getElementById('flash');
const root = document.getElementById('handover');

if (requireAuth()) {
  renderHeader();
  if (params.get('accepted') === '1') {
    notice(flash, 'Đã chấp nhận yêu cầu. Món đồ đang được giữ cho người nhận.');
    const url = new URL(location.href);
    url.searchParams.delete('accepted');
    history.replaceState(null, '', url);
  }
  load();
}

const myRequestsLink = () => el('a', { class: 'btn btn-ghost', href: ROUTES.myRequests }, 'Yêu cầu đã gửi');
const myPostsLink = () => el('a', { class: 'btn btn-ghost', href: ROUTES.myPosts }, 'Bài đăng của tôi');

/** Bài bị admin ẩn hoặc chủ bài bị khóa thì API công khai trả 404, nhưng hai bên vẫn phải xem và hủy được bàn giao. */
async function loadPost(handover) {
  try {
    return (await getPost(postId)).post;
  } catch (error) {
    if (error.status !== 404) throw error;
    return { id: postId, title: 'Bài đăng hiện không hiển thị', status: handover.status === 'completed' ? 'given' : 'reserved', unavailable: true };
  }
}

async function load() {
  if (!Number.isInteger(postId) || postId < 1) {
    root.replaceChildren(stateBox('Chưa chọn bài đăng', 'Mở bàn giao từ Bài đăng của tôi hoặc Yêu cầu đã gửi.', myPostsLink(), myRequestsLink()));
    return;
  }
  root.replaceChildren(stateBox('Đang tải thông tin bàn giao…'));
  try {
    const [{ user }, { handover }] = await Promise.all([getMe(), getPostHandover(postId)]);
    const post = await loadPost(handover);
    // Liên hệ chỉ được cấp khi lượt bàn giao còn chờ; lỗi ở đây không chặn cả trang.
    let contact = null;
    let contactError = null;
    if (handover.status === 'pending') {
      try {
        ({ contact } = await getHandoverContact(handover.id));
      } catch (error) {
        if (error.status === 401) throw error;
        contactError = error;
      }
    }
    render({ handover, post, contact, contactError, isOwner: user.id === handover.giverId });
  } catch (error) {
    if (handledAuthError(error)) return;
    const titles = { 403: 'Bạn không được xem bàn giao này', 404: 'Chưa có lượt bàn giao' };
    const retry = titles[error.status] ? [] : [button('Thử lại', 'btn-primary', load)];
    root.replaceChildren(stateBox(titles[error.status] || 'Chưa tải được thông tin bàn giao', error.message, ...retry, myPostsLink(), myRequestsLink()));
  }
}

function render({ handover, post, contact, contactError, isOwner }) {
  const pending = handover.status === 'pending';
  const shipping = handover.receiveMethod === 'shipping';
  const overview = el('section', { class: 'panel' },
    el('div', { class: 'item-head' }, el('h2', {}, post.title), badge(HANDOVER_STATUS, handover.status)),
    el('p', { class: 'hint' }, `Bạn là ${isOwner ? 'người cho' : 'người nhận'} · Bài đăng: ${POST_STATUS[post.status]}`),
    facts([
      ['Cách trao nhận', RECEIVE_METHODS[handover.receiveMethod]],
      [shipping ? 'Thời gian dự kiến' : 'Thời gian gặp', handover.meetingTime ? formatDateTime(handover.meetingTime) : 'Chưa thống nhất'],
      [shipping ? 'Địa chỉ giao hàng' : 'Địa điểm gặp', handover.meetingLocation || 'Chưa thống nhất'],
      ...(handover.completedAt ? [['Hoàn thành lúc', formatDateTime(handover.completedAt)]] : []),
    ]),
    el('div', { class: 'actions' }, !post.unavailable && el('a', { class: 'btn btn-ghost', href: `${ROUTES.home}#post=${post.id}` }, 'Xem bài đăng'),
      !pending && el('a', { class: 'btn btn-ghost', href: ROUTES.history }, 'Lịch sử trao nhận')));

  const sections = [overview];
  if (pending) {
    sections.push(contactPanel(handover, contact, contactError, isOwner));
    if (isOwner) sections.push(editPanel(handover, contact));
    sections.push(resultPanel(handover, isOwner));
  } else {
    sections.push(handoverReviewPanel(handover.id));  // lượt đã xong: đánh giá đối phương ngay tại đây
  }
  root.replaceChildren(...sections);
}

function contactPanel(handover, contact, error, isOwner) {
  const panel = el('section', { class: 'panel' }, el('h2', {}, isOwner ? 'Liên hệ người nhận' : 'Liên hệ người tặng'));
  if (!contact) {
    panel.append(el('p', { class: 'form-alert alert-error' }, error?.message || 'Chưa tải được liên hệ.'), button('Tải lại', 'btn-ghost', load));
    return panel;
  }
  panel.append(facts([
    ['Họ tên', contact.fullName],
    ['Email', contact.email],
    ['Số điện thoại', contact.phone],
    [isOwner && handover.receiveMethod === 'shipping' ? 'Địa chỉ giao hàng (theo hồ sơ)' : 'Địa chỉ', contact.address],
  ]));
  if (!isOwner) panel.append(el('p', { class: 'hint' }, 'Hãy liên hệ để thống nhất cách trao nhận. Người tặng sẽ ghi lại thời gian và địa điểm.'));
  return panel;
}

function field(name, label, control) {
  control.id = `handover-${name}`;
  control.name = name;
  control.setAttribute('aria-describedby', `${name}-error`);
  return el('div', { class: 'field', 'data-field': name }, el('label', { for: control.id }, label), control, el('p', { class: 'field-error', id: `${name}-error` }));
}

function editPanel(handover, contact) {
  const method = el('select', {}, ...Object.entries(RECEIVE_METHODS).map(([value, label]) => el('option', { value }, label)));
  method.value = handover.receiveMethod;
  const time = el('input', { type: 'datetime-local' });
  time.value = toLocalInput(handover.meetingTime);
  const place = el('input', { maxlength: '255', placeholder: 'Ví dụ: Cổng trường Đại học Bách khoa Hà Nội' });
  place.value = handover.meetingLocation || '';
  const save = el('button', { type: 'submit', class: 'btn btn-primary' }, 'Lưu thông tin');
  const form = el('form', { novalidate: true }, el('div', { class: 'form-alert', hidden: true }),
    field('receiveMethod', 'Cách trao nhận', method),
    field('meetingTime', 'Thời gian', time),
    field('meetingLocation', 'Địa điểm gặp / địa chỉ giao hàng', place),
    el('div', { class: 'actions' }, save,
      contact?.address && button('Dùng địa chỉ của người nhận', 'btn-ghost', () => { place.value = contact.address.slice(0, 255); })));

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearErrors(form);
    // Trình duyệt trả value rỗng khi ngày giờ nhập dở.
    if (time.validity.badInput) { showErrors(form, { meetingTime: 'Vui lòng nhập đủ ngày và giờ.' }); focusFirstError(form); return; }
    const { payload, errors } = handoverPatch({ receiveMethod: method.value, meetingTime: time.value, meetingLocation: place.value }, handover);
    if (Object.keys(errors).length) { showErrors(form, errors); focusFirstError(form); return; }
    if (!Object.keys(payload).length) { setFormAlert(form, 'Bạn chưa thay đổi thông tin nào.', 'info'); return; }
    setLoading(save, true, 'Đang lưu…');
    try {
      await updateHandover(handover.id, payload);
      await load();
      notice(flash, 'Đã lưu thông tin bàn giao. Cả hai bên đều xem được.');
    } catch (error) {
      if (handledAuthError(error)) return;
      setLoading(save, false);
      if (error.status === 409) { await load(); notice(flash, error.message, 'error'); return; }
      const unmatched = error.errors ? showErrors(form, error.errors) : [];
      setFormAlert(form, unmatched.length ? unmatched.join(' ') : error.message);
      focusFirstError(form);
    }
  });

  return el('section', { class: 'panel' }, el('h2', {}, 'Thời gian và địa điểm'),
    el('p', { class: 'hint' }, 'Có thể cập nhật lại nếu còn chờ hoặc cần đổi lịch.'), form);
}

function resultPanel(handover, isOwner) {
  // Chạy thao tác kết thúc lượt bàn giao; 409 thì tải lại để hiện trạng thái mới.
  const finish = async (action, done) => {
    try {
      await action(handover.id);
    } catch (error) {
      if (error.status !== 409) throw error;
      await load();
      notice(flash, error.message, 'error');
      return;
    }
    await done();
  };

  const complete = () => confirmDialog({
    title: 'Xác nhận đã bàn giao thành công?',
    message: 'Chỉ xác nhận khi đã trao trực tiếp hoặc người nhận đã nhận hàng. Bài chuyển sang Đã trao, các yêu cầu còn chờ sẽ bị từ chối. Không thể hoàn tác.',
    confirmText: 'Xác nhận đã bàn giao',
    onConfirm: () => finish(completeHandover, async () => {
      refreshPendingReviewCount();  // lượt vừa kết thúc vào danh sách chờ đánh giá của cả hai bên
      await load();
      notice(flash, 'Bàn giao thành công. Cảm ơn bạn đã sẻ chia!');
    }),
  });

  const cancel = () => confirmDialog({
    title: 'Hủy bàn giao?',
    message: 'Lượt bàn giao và yêu cầu được chọn chuyển sang Đã hủy. Món đồ trở lại trạng thái Còn đồ.',
    confirmText: 'Hủy bàn giao', danger: true,
    onConfirm: () => finish(cancelHandover, () => {
      refreshPendingReviewCount();  // lượt đã hủy cũng được đánh giá (doc 8.22)
      notice(flash, 'Đã hủy bàn giao. Món đồ đã mở lại để nhận yêu cầu.');
      // Lượt đã hủy không còn đọc được qua GET /posts/:id/handover (spec 8.15).
      root.replaceChildren(stateBox('Lượt bàn giao đã hủy',
        isOwner ? 'Bạn có thể xét tiếp các yêu cầu đang chờ.' : 'Bạn có thể xem lại trong Yêu cầu đã gửi.',
        isOwner ? el('a', { class: 'btn btn-primary', href: `${ROUTES.postRequests}?postId=${postId}` }, 'Xét các yêu cầu còn chờ') : myRequestsLink(),
        el('a', { class: 'btn btn-ghost', href: ROUTES.home }, 'Về danh sách đồ')),
        handoverReviewPanel(handover.id));  // lượt đã hủy cũng được đánh giá (doc 8.22)
    }),
  });

  return el('section', { class: 'panel' }, el('h2', {}, 'Kết quả bàn giao'),
    el('p', { class: 'hint' }, isOwner ? 'Xác nhận sau khi trao thành công, hoặc hủy nếu không thể tiếp tục.' : 'Nếu không thể tiếp tục, bạn có thể hủy. Người tặng sẽ xác nhận khi bàn giao xong.'),
    el('div', { class: 'actions' }, isOwner && button('Đã bàn giao thành công', 'btn-primary', complete), button('Hủy bàn giao', 'btn-danger', cancel)));
}
