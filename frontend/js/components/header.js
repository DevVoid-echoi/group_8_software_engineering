// Thanh điều hướng dùng chung. Mỗi trang đặt <header id="site-header"></header>
// rồi gọi renderHeader(). Header đổi theo trạng thái đăng nhập.
import { ROUTES, userProfileUrl } from '../config.js';
import { isLoggedIn, getCurrentUser } from '../utils/storage.js';
import { logout } from '../utils/auth-guard.js';
import {
  fetchUnreadCount,
  fetchNotifications,
  markNotificationRead,
  markAllNotificationsRead,
} from '../api/notifications.js';
import { listPendingReviews } from '../api/reviews.api.js';

let pollTimer = null;

function el(tag, attrs = {}, text) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}

function formatTimeAgo(isoString) {
  const diff = Math.floor((Date.now() - new Date(isoString).getTime()) / 1000);
  if (diff < 60) return 'Vừa xong';
  if (diff < 3600) return `${Math.floor(diff / 60)} phút trước`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} giờ trước`;
  return new Date(isoString).toLocaleDateString('vi-VN');
}

function getTargetUrl(notif) {
  switch (notif.type) {
    case 'request_received':
    case 'request_cancelled':
      return notif.postId ? `${ROUTES.postRequests}?postId=${notif.postId}` : ROUTES.myPosts;
    case 'request_accepted':
    case 'handover_updated':
      return notif.postId ? `${ROUTES.handover}?postId=${notif.postId}` : ROUTES.myRequests;
    case 'request_rejected':
      return ROUTES.myRequests;
    case 'handover_completed':
    case 'handover_cancelled':
      return `${ROUTES.history}#cho-danh-gia`;  // US11.7: mở thẳng mục chờ đánh giá
    case 'review_received': {
      // US11.9: mở trang cá nhân công khai của chính mình, nơi đánh giá vừa nhận đứng đầu danh sách.
      const me = getCurrentUser();
      return me?.id ? userProfileUrl(me.id) : ROUTES.profile;
    }
    case 'post_restored':
      return notif.postId ? `${ROUTES.home}#post=${notif.postId}` : ROUTES.myPosts;
    case 'post_hidden':
    default:
      return null;
  }
}

function createNotificationBell() {
  const NOTIF_LIMIT = 12;
  let currentPage = 1;
  let loadedCount = 0;

  const wrapper = el('div', { class: 'notif-wrapper', style: 'position:relative;display:inline-block;margin-right:8px;' });

  const bellBtn = el('button', {
    type: 'button',
    class: 'btn btn-ghost notif-bell-btn',
    'aria-label': 'Thông báo',
    style: 'position:relative;font-size:1.1rem;padding:6px 10px;',
  }, '🔔');

  const badge = el('span', {
    id: 'notif-unread-badge',
    style: 'display:none;position:absolute;top:0;right:2px;background:#e11d48;color:#fff;font-size:11px;font-weight:700;border-radius:999px;padding:1px 5px;line-height:1.2;',
  }, '0');
  bellBtn.append(badge);

  const dropdown = el('div', {
    class: 'notif-dropdown',
    style: 'display:none;position:absolute;right:0;top:110%;width:340px;max-height:420px;overflow-y:auto;background:#fff;border:1px solid #e5e7eb;border-radius:10px;box-shadow:0 10px 25px rgba(0,0,0,0.12);z-index:1000;color:#111827;',
  });

  const updateBadge = (count) => {
    if (count > 0) {
      badge.textContent = count > 99 ? '99+' : String(count);
      badge.style.display = 'inline-block';
    } else {
      badge.style.display = 'none';
    }
  };

  const refreshCount = async () => {
    try {
      const res = await fetchUnreadCount();
      updateBadge(res.unreadCount || 0);
    } catch (_) {
      // Bỏ qua lỗi mạng tạm thời khi polling
    }
  };

  const createNotifRow = (item) => {
    const row = el('div', {
      style: `padding:10px 14px;border-bottom:1px solid #f3f4f6;cursor:pointer;background:${item.isRead ? '#ffffff' : '#eff6ff'};`,
    });
    row.append(
      el('div', { style: `font-size:13.5px;line-height:1.4;font-weight:${item.isRead ? '400' : '600'};` }, item.message),
      el('div', { style: 'font-size:11.5px;color:#6b7280;margin-top:4px;' }, formatTimeAgo(item.createdAt)),
    );

    row.addEventListener('click', async () => {
      if (!item.isRead) {
        await markNotificationRead(item.id).catch(() => {});
        item.isRead = true;
        row.style.background = '#ffffff';
        row.firstChild.style.fontWeight = '400';
        refreshCount();
      }
      const url = getTargetUrl(item);
      if (url) {
        window.location.href = url;
      }
    });

    return row;
  };

  const loadMoreBtn = el('button', {
    type: 'button',
    class: 'notif-load-more',
    style: 'display:none;width:100%;padding:10px;background:#f9fafb;border:none;border-top:1px solid #f3f4f6;color:#2563eb;font-size:13px;font-weight:500;cursor:pointer;',
  }, 'Xem thêm thông báo cũ');

  let isLoadingMore = false;
  loadMoreBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    if (isLoadingMore) return;
    isLoadingMore = true;
    loadMoreBtn.textContent = 'Đang tải...';
    await loadDropdownList(currentPage + 1, true);
    loadMoreBtn.textContent = 'Xem thêm thông báo cũ';
    isLoadingMore = false;
  });

  const loadDropdownList = async (page = 1, append = false) => {
    if (!append) {
      currentPage = 1;
      loadedCount = 0;
      dropdown.replaceChildren();

      const headerRow = el('div', {
        style: 'display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-bottom:1px solid #f3f4f6;font-weight:600;',
      });
      headerRow.append(el('span', {}, 'Thông báo'));

      const readAllBtn = el('button', {
        type: 'button',
        style: 'background:none;border:none;color:#2563eb;font-size:12px;cursor:pointer;',
      }, 'Đánh dấu tất cả đã đọc');

      readAllBtn.addEventListener('click', async (e) => {
        e.stopPropagation();
        await markAllNotificationsRead();
        updateBadge(0);
        await loadDropdownList(1, false);
      });
      headerRow.append(readAllBtn);
      dropdown.append(headerRow);
      dropdown.append(loadMoreBtn);
    }

    try {
      const res = await fetchNotifications({ page, limit: NOTIF_LIMIT });
      updateBadge(res.unreadCount || 0);

      const items = res.data || [];
      if (!append && items.length === 0) {
        loadMoreBtn.style.display = 'none';
        dropdown.insertBefore(
          el('div', { style: 'padding:20px;text-align:center;color:#6b7280;font-size:14px;' }, 'Chưa có thông báo nào'),
          loadMoreBtn
        );
        return;
      }

      for (const item of items) {
        dropdown.insertBefore(createNotifRow(item), loadMoreBtn);
      }

      currentPage = page;
      loadedCount += items.length;

      // Hiện nút "Xem thêm" nếu vẫn còn trang sau
      const total = res.pagination?.total ?? res.total;
      const hasMore = typeof total === 'number'
        ? loadedCount < total
        : items.length === NOTIF_LIMIT;
      loadMoreBtn.style.display = hasMore ? 'block' : 'none';
    } catch (err) {
      if (!append) {
        loadMoreBtn.style.display = 'none';
        dropdown.insertBefore(
          el('div', { style: 'padding:16px;color:#dc2626;font-size:13px;' }, err.message),
          loadMoreBtn
        );
      }
    }
  };

  bellBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    const isOpen = dropdown.style.display === 'block';
    dropdown.style.display = isOpen ? 'none' : 'block';
    if (!isOpen) await loadDropdownList(1, false);
  });

  document.addEventListener('click', (e) => {
    if (!wrapper.contains(e.target)) dropdown.style.display = 'none';
  });

  refreshCount();
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(refreshCount, 30000);

  wrapper.append(bellBtn, dropdown);
  return wrapper;
}

export function renderHeader(container = document.getElementById('site-header')) {
  if (!container) return;
  container.className = 'site-header';
  container.replaceChildren();

  const inner = el('div', { class: 'container header-inner' });
  inner.append(el('a', { href: ROUTES.home, class: 'brand' }, 'Cho & Nhận'));

  const nav = el('nav', { class: 'nav', 'aria-label': 'Tài khoản' });
  const here = window.location.pathname;

  if (isLoggedIn()) {
    const user = getCurrentUser();
    const bell = createNotificationBell();
    const profileLink = el('a', { href: ROUTES.profile, class: 'nav-user' }, `Xin chào, ${user?.fullName || 'bạn'}`);
    if (here === ROUTES.profile) profileLink.setAttribute('aria-current', 'page');
    const logoutBtn = el('button', { type: 'button', class: 'btn btn-ghost' }, 'Đăng xuất');
    logoutBtn.addEventListener('click', logout);
    nav.append(bell, profileLink, logoutBtn);
  } else {
    const loginLink = el('a', { href: ROUTES.login, class: 'btn btn-ghost' }, 'Đăng nhập');
    const registerLink = el('a', { href: ROUTES.register, class: 'btn btn-primary' }, 'Đăng ký');
    if (here === ROUTES.login) loginLink.setAttribute('aria-current', 'page');
    if (here === ROUTES.register) registerLink.setAttribute('aria-current', 'page');
    nav.append(loginLink, registerLink);
  }

  inner.append(nav);
  container.append(inner);
  if (isLoggedIn()) container.append(activityNav(here));
}

function activityNav(here) {
  const bar = el('nav', { class: 'container activity-nav', 'aria-label': 'Trao nhận đồ' });
  const links = [
    [ROUTES.home, 'Tìm đồ'], [ROUTES.myPosts, 'Bài đăng của tôi'],
    [ROUTES.myRequests, 'Yêu cầu đã gửi'], [ROUTES.history, 'Lịch sử trao nhận'],
  ];
  if (getCurrentUser()?.role === 'admin') links.push([ROUTES.adminUsers, 'Quản trị']);
  for (const [href, label] of links) {
    const link = el('a', { href }, label);
    if (here === href || (href === ROUTES.adminUsers && /\/admin-[a-z]+\.html$/.test(here))) link.setAttribute('aria-current', 'page');
    if (href === ROUTES.history) trackPendingReviewCount(link);
    bar.append(link);
  }
  return bar;
}

// ---------- Số lượt chờ đánh giá cạnh "Lịch sử trao nhận" (US12.5) ----------

const PENDING_REVIEWS_CHANGED = 'pending-reviews-changed';
let pendingReviewLink = null;  // link "Lịch sử trao nhận" của header đang hiển thị

/**
- Gọi sau thao tác làm đổi số lượt chờ đánh giá (vừa gửi đánh giá, vừa hoàn thành hoặc hủy bàn giao),
- để số trên menu cập nhật ngay mà không phải tải lại trang.
 */
export function refreshPendingReviewCount() {
  window.dispatchEvent(new Event(PENDING_REVIEWS_CHANGED));
}

function trackPendingReviewCount(link) {
  if (!pendingReviewLink) {  // chỉ đăng ký một lần, kể cả khi trang vẽ lại header
    window.addEventListener(PENDING_REVIEWS_CHANGED, () => showPendingReviewCount(pendingReviewLink));
  }
  pendingReviewLink = link;
  showPendingReviewCount(link);
}

async function showPendingReviewCount(link) {
  try {
    const { pagination } = await listPendingReviews({ page: 1, limit: 1 });
    link.querySelector('.nav-count')?.remove();
    if (!pagination.total) return;
    const count = el('span', { class: 'nav-count', 'aria-label': `${pagination.total} lượt chờ đánh giá`,
      title: `${pagination.total} lượt chờ đánh giá` }, String(pagination.total));
    link.append(count);
  } catch {
    // Không hiện số thì menu vẫn dùng được; lỗi đăng nhập do các phần khác của trang xử lý.
  }
}
