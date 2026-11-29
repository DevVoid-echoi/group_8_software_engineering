// Bàn giao đồ (spec 8.15). Mọi API đều cần đăng nhập.
import { request } from './client.js';
import { withQuery } from '../utils/query.js';

const id = encodeURIComponent;

export const getPostHandover = (postId) => request(`/posts/${id(postId)}/handover`, { auth: true });
export const getHandoverContact = (handoverId) => request(`/handovers/${id(handoverId)}/contact`, { auth: true });
export const updateHandover = (handoverId, body) => request(`/handovers/${id(handoverId)}`, { method: 'PATCH', body, auth: true });
export const completeHandover = (handoverId) => request(`/handovers/${id(handoverId)}/complete`, { method: 'PATCH', auth: true });
export const cancelHandover = (handoverId) => request(`/handovers/${id(handoverId)}/cancel`, { method: 'PATCH', auth: true });
export const listMyHandovers = (query) => request(withQuery('/users/me/handovers', query), { auth: true });
