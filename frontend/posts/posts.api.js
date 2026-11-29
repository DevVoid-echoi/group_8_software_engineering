import { request } from '../js/api/client.js';
import { withQuery } from '../js/utils/query.js';

export const getCategories = () => request('/categories');
/** filters: q, categoryId, location, status (spec 8.11) — backend kết hợp bằng AND. */
export const listPosts = ({ page = 1, limit = 12, ...filters } = {}) => request(withQuery('/posts', { ...filters, page, limit }));
export const getPost = (id) => request(`/posts/${encodeURIComponent(id)}`);
export const createPost = (body) => request('/posts', { method: 'POST', body, auth: true });
export const updatePost = (id, body) => request(`/posts/${encodeURIComponent(id)}`, { method: 'PATCH', body, auth: true });
export const deletePost = (id) => request(`/posts/${encodeURIComponent(id)}`, { method: 'DELETE', auth: true });
