// Yêu cầu nhận đồ (spec 8.13, 8.14). Mọi API đều cần đăng nhập.
import { request } from './client.js';
import { withQuery } from '../utils/query.js';

const id = encodeURIComponent;

export const createReceiveRequest = (postId, body) => request(`/posts/${id(postId)}/requests`, { method: 'POST', body, auth: true });
export const listMyRequests = (query) => request(withQuery('/users/me/requests', query), { auth: true });
export const cancelRequest = (requestId) => request(`/requests/${id(requestId)}/cancel`, { method: 'PATCH', auth: true });
export const listPostRequests = (postId, query) => request(withQuery(`/posts/${id(postId)}/requests`, query), { auth: true });
export const acceptRequest = (requestId) => request(`/requests/${id(requestId)}/accept`, { method: 'PATCH', auth: true });
export const rejectRequest = (requestId, reason) => request(`/requests/${id(requestId)}/reject`, { method: 'PATCH', body: reason ? { reason } : undefined, auth: true });
