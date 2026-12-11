// Cấu hình chung cho frontend.

// Nếu FE và BE chạy chung origin (Express serve luôn thư mục frontend) thì để '/api'.
// Nếu chạy khác cổng (vd. Live Server :5500, BE :3000) thì đổi thành 'http://localhost:3000/api'
// và nhờ BE bật CORS.
export const API_BASE = 'http://localhost:3000/api';

// Đường dẫn các trang, viết tương đối so với thư mục frontend.
// File này nằm ở frontend/js/ nên '../' chính là frontend/. Nhờ vậy site chạy được
// dù server lấy thư mục nào làm gốc (frontend/, website_tu_thien/, ...).
const APP_ROOT = new URL('../', import.meta.url);
const page = (relativePath) => new URL(relativePath, APP_ROOT).pathname;

export const ROUTES = {
  home: page('index.html'),
  login: page('pages/login.html'),
  register: page('pages/register.html'),
  profile: page('pages/profile.html'),
  myPosts: page('pages/my-posts.html'),
  myRequests: page('pages/my-requests.html'),
  postRequests: page('pages/post-requests.html'),
  handover: page('pages/handover.html'),
  history: page('pages/history.html'),
  userProfile: page('pages/user.html'),  // hồ sơ công khai: ?id=<mã người dùng>
  adminUsers: page('pages/admin-users.html'),
  adminPosts: page('pages/admin-posts.html'),
  adminCategories: page('pages/admin-categories.html'),
  adminReviews: page('pages/admin-reviews.html'),
};

/** Link tới hồ sơ công khai của một người (US12.3). */
export const userProfileUrl = (userId) => `${ROUTES.userProfile}?id=${encodeURIComponent(userId)}`;
