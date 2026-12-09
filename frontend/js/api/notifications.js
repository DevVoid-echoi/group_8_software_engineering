import { API_BASE } from '../config.js';
import { getToken } from '../utils/storage.js';
import { logout, isLockedError, redirectToLoginLocked } from '../utils/auth-guard.js';

async function request(path, options = {}) {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });

  if (res.status === 401 || res.status === 403) {
    const data = await res.json().catch(() => ({}));
    if (res.status === 401) logout();
    else if (isLockedError(res.status, data?.message)) redirectToLoginLocked();
    throw new Error(data?.message || 'Không có quyền truy cập');
  }

  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data?.message || 'Có lỗi xảy ra');
  }
  return res.json();
}

export function fetchUnreadCount() {
  return request('/users/me/notifications/unread-count');
}

export function fetchNotifications({ isRead = null, page = 1, limit = 12 } = {}) {
  const params = new URLSearchParams({ page: String(page), limit: String(limit) });
  if (isRead !== null) params.set('isRead', String(isRead));
  return request(`/users/me/notifications?${params.toString()}`);
}

export function markNotificationRead(id) {
  return request(`/notifications/${id}/read`, { method: 'PATCH' });
}

export function markAllNotificationsRead() {
  return request('/notifications/read-all', { method: 'PATCH' });
}