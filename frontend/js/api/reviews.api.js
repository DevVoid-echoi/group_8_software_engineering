// Đánh giá người cho, người nhận (spec 8.22, US12.1–12.5). Mọi API đều cần đăng nhập.
import { request } from './client.js';
import { withQuery } from '../utils/query.js';

const id = encodeURIComponent;

/** Gửi đánh giá cho lượt bàn giao đã hoàn thành hoặc đã hủy. body = { rating: 1–5, comment?: string }. */
export const createReview = (handoverId, body) =>
  request(`/handovers/${id(handoverId)}/reviews`, { method: 'POST', body, auth: true });

/** Các lượt đang chờ mình đánh giá, lượt kết thúc gần nhất trước. query = { page, limit }. */
export const listPendingReviews = (query) => request(withQuery('/users/me/reviews/pending', query), { auth: true });

/** Đánh giá mình đã gửi, gồm cả đánh giá bị admin ẩn (isHidden = true). */
export const listMyReviews = (query) => request(withQuery('/users/me/reviews', query), { auth: true });

/** Hồ sơ công khai: điểm đánh giá, số lượt cho / nhận. Không có email, SĐT, địa chỉ. */
export const getPublicUser = (userId) => request(`/users/${id(userId)}`, { auth: true });

/** Đánh giá người đó nhận được. query = { role: 'giver' | 'receiver', rating: 1–5, page, limit }. */
export const listUserReviews = (userId, query) =>
  request(withQuery(`/users/${id(userId)}/reviews`, query), { auth: true });
