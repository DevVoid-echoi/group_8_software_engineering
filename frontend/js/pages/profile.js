// Trang "Tài khoản của tôi": thông tin từ GET /api/users/me và bài đã đăng từ GET /api/users/me/posts.
// Sửa hồ sơ qua PATCH /api/users/me (spec 8.10).
import { getMe } from '../api/auth.api.js';
import { renderHeader } from '../components/header.js';
import { myPostsList } from '../components/my-posts-list.js';
import { profileEditor } from '../components/profile-editor.js';
import { renderSentReviews } from '../components/sent-reviews.js';
import { requireAuth, redirectToLoginExpired, logout } from '../utils/auth-guard.js';
import { saveUser } from '../utils/storage.js';
import { userProfileUrl } from '../config.js';

const ROLE_LABELS = { user: 'Người dùng', admin: 'Quản trị viên' };

if (requireAuth()) init();

async function init() {
  renderHeader();
  document.getElementById('logout-btn').addEventListener('click', logout);
  // Tải độc lập: lỗi ở danh sách bài không che thông tin cá nhân và ngược lại.
  myPostsList(document.getElementById('my-posts'), { headingTag: 'h3' });
  renderSentReviews(document.getElementById('sent-reviews'));  // US12.4

  const status = document.getElementById('profile-status');
  const card = document.getElementById('profile-card');

  try {
    const { user } = await getMe();
    show(user);
    // Thông báo review_received mở trang này (US11.9): dẫn tiếp sang điểm và đánh giá mình nhận được.
    document.getElementById('public-profile-link').href = userProfileUrl(user.id);
    setupEditor(user);
    status.hidden = true;
    card.hidden = false;
  } catch (err) {
    if (err.status === 401) {
      redirectToLoginExpired();
      return;
    }
    status.textContent = err.message || 'Không tải được thông tin tài khoản.';
    status.classList.add('alert-error');
  }
}

/** Đồng bộ phiên, header (tên có thể đổi) và thẻ thông tin. */
function show(user) {
  saveUser(user);
  renderHeader();
  fill(user);
}

function setupEditor(initialUser) {
  let user = initialUser;
  const byId = (id) => document.getElementById(id);
  const form = byId('profile-form');
  const view = [document.querySelector('.profile-info'), byId('edit-btn').parentElement];
  const toggle = (editing) => {
    form.hidden = !editing;
    for (const node of view) node.hidden = editing;
    byId('profile-saved').hidden = true;
  };
  const close = () => { toggle(false); byId('edit-btn').focus(); };
  const editor = profileEditor({
    form,
    onClose: close,
    onSaved: (saved) => {
      user = saved;
      show(user);
      close();
      byId('profile-saved').hidden = false;
    },
  });
  byId('edit-btn').addEventListener('click', () => { toggle(true); editor.open(user); });
}

function fill(user) {
  const set = (key, value) => {
    const node = document.querySelector(`[data-user="${key}"]`);
    if (!node) return;
    node.textContent = value || 'Chưa cập nhật';
    node.classList.toggle('muted', !value);
  };
  set('fullName', user.fullName);
  set('email', user.email);
  set('phone', user.phone);
  set('address', user.address);
  set('role', ROLE_LABELS[user.role] || user.role);
  set('createdAt', user.createdAt ? new Date(user.createdAt).toLocaleDateString('vi-VN') : '');
  document.getElementById('avatar').textContent = initials(user.fullName);
}

function initials(name = '') {
  const parts = name.trim().split(/\s+/);
  const last = parts[parts.length - 1] || '';
  return last.charAt(0).toUpperCase() || '?';
}
