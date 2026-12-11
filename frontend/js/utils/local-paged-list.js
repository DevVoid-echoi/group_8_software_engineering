// Danh sách có phân trang nhưng KHÔNG ghi ?page= lên URL, để một trang đặt được nhiều danh sách
// (vd. trang Lịch sử có "Chờ đánh giá" + "Đã bàn giao"; trang Tài khoản có "Bài đã đăng" + "Đánh giá đã gửi").
import { el, button, stateBox, handledAuthError } from './ui.js';

/**
 * @param {object} options
 * @param {HTMLElement} options.body   nơi vẽ các mục
 * @param {HTMLElement} options.pager  nơi vẽ nút chuyển trang
 * @param {(query: {page: number, limit: number}) => Promise<{data: any[], pagination: object}>} options.load
 * @param {(item: any) => Node} options.render
 * @param {[string, string] | (() => [string, string])} options.empty  [tiêu đề, mô tả] khi không có mục nào;
 *        truyền hàm nếu câu thông báo đổi theo bộ lọc đang chọn
 * @param {string} options.errorTitle
 * @param {number} [options.pageSize]
 * @param {(pagination: object) => void} [options.onLoaded]  vd. cập nhật số đếm cạnh tiêu đề
 * @returns {{reload: () => Promise<void>, restart: () => Promise<void>}}
 *          restart: về trang 1 rồi tải lại, dùng khi đổi bộ lọc
 */
export function localPagedList({ body, pager, load, render, empty, errorTitle, pageSize = 5, onLoaded }) {
  let page = 1;
  let ticket = 0;

  async function reload() {
    const current = ++ticket;
    body.replaceChildren(stateBox('Đang tải…'));
    pager.replaceChildren();
    try {
      const { data, pagination } = await load({ page, limit: pageSize });
      if (current !== ticket) return;
      // Trang hiện tại không còn dữ liệu (vd. vừa đánh giá mục cuối) thì lùi về trang cuối.
      if (page > Math.max(1, pagination.totalPages)) { page = Math.max(1, pagination.totalPages); await reload(); return; }
      onLoaded?.(pagination);
      if (!data.length) { body.replaceChildren(stateBox(...(typeof empty === 'function' ? empty() : empty))); return; }
      body.replaceChildren(...data.map(render));
      if (pagination.totalPages > 1) {
        const previous = button('← Trước', 'btn-ghost', () => { page -= 1; reload(); });
        const next = button('Sau →', 'btn-ghost', () => { page += 1; reload(); });
        previous.disabled = page <= 1;
        next.disabled = page >= pagination.totalPages;
        pager.append(previous, el('span', {}, `Trang ${page} / ${pagination.totalPages}`), next);
      }
    } catch (error) {
      if (current !== ticket || handledAuthError(error)) return;
      body.replaceChildren(stateBox(errorTitle, error.message, button('Thử lại', 'btn-primary', reload)));
    }
  }

  reload();
  return { reload, restart: () => { page = 1; return reload(); } };
}
