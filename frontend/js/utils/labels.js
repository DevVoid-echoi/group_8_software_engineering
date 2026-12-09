// Nhãn tiếng Việt cho các giá trị cố định (spec 8.2, 8.9).
export { STATUS_LABELS as POST_STATUS } from '../../posts/validators.js';
export const REQUEST_STATUS = { pending: 'Chờ duyệt', accepted: 'Được chấp nhận', rejected: 'Bị từ chối', cancelled: 'Đã hủy' };
export const HANDOVER_STATUS = { pending: 'Chờ bàn giao', completed: 'Đã bàn giao', cancelled: 'Đã hủy' };
export const RECEIVE_METHODS = { direct: 'Nhận trực tiếp', shipping: 'Nhận qua vận chuyển' };
export const USER_ROLES = { user: 'Người dùng', admin: 'Quản trị viên' };
export const USER_STATUS = { active: 'Đang hoạt động', locked: 'Bị khóa' };
export const POST_VISIBILITY = { visible: 'Đang hiển thị', hidden: 'Bị ẩn', deleted: 'Đã xóa' };
export const REVIEW_VISIBILITY = { false: 'Đang hiển thị', true: 'Bị ẩn' }; // theo isHidden
export const CANCELLED_BY = { requester: 'Người xin nhận', owner: 'Chủ bài' };
