// API quản trị (spec 8.24). Chỉ tài khoản admin gọi được; người khác nhận 403.
import { request } from './client.js';
import { withQuery } from '../utils/query.js';

const id = encodeURIComponent;
const get = (path, query) => request(withQuery(`/admin${path}`, query), { auth: true });
const patch = (path, body) => request(`/admin${path}`, { method: 'PATCH', body, auth: true });

export const listUsers = (query) => get('/users', query);
export const lockUser = (userId, reason) => patch(`/users/${id(userId)}/lock`, { reason });
export const unlockUser = (userId) => patch(`/users/${id(userId)}/unlock`);

export const listAdminPosts = (query) => get('/posts', query);
export const getAdminPost = (postId) => get(`/posts/${id(postId)}`);
export const hidePost = (postId, reason) => patch(`/posts/${id(postId)}/hide`, { reason });
export const unhidePost = (postId) => patch(`/posts/${id(postId)}/unhide`);

export const createCategory = (name) => request('/admin/categories', { method: 'POST', body: { name }, auth: true });
export const renameCategory = (categoryId, name) => patch(`/categories/${id(categoryId)}`, { name });

export const listAdminReviews = (query) => get('/reviews', query);
export const hideReview = (reviewId, reason) => patch(`/reviews/${id(reviewId)}/hide`, { reason });
export const unhideReview = (reviewId) => patch(`/reviews/${id(reviewId)}/unhide`);
