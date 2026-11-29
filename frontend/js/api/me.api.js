// Bài đăng của người dùng hiện tại (spec 8.10, US6.3) — lối vào màn xét duyệt.
import { request } from './client.js';
import { withQuery } from '../utils/query.js';

export const listMyPosts = (query) => request(withQuery('/users/me/posts', query), { auth: true });
