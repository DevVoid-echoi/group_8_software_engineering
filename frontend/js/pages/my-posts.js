// Bài đăng của tôi (US6.3): lối vào xét duyệt yêu cầu và bàn giao.
import { renderHeader } from '../components/header.js';
import { myPostsList } from '../components/my-posts-list.js';
import { requireAuth } from '../utils/auth-guard.js';

if (requireAuth()) {
  renderHeader();
  myPostsList(document.getElementById('list'));
}
