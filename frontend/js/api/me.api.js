// Hồ sơ và bài đăng của người dùng hiện tại (spec 8.10, US6.2–6.3).
import { request } from './client.js';
import { withQuery } from '../utils/query.js';

export const updateMe = (body) => request('/users/me', { method: 'PATCH', body, auth: true });
export const listMyPosts = (query) => request(withQuery('/users/me/posts', query), { auth: true });
