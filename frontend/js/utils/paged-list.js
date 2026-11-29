// Danh sách có lọc theo trạng thái + phân trang, dùng cho các trang "của tôi".
import { el, button, stateBox, handledAuthError } from './ui.js';

/**
 * @param {object} options
 * @param {HTMLElement} options.root
 * @param {{name: string, label: string, options: [string, string][]}} options.filter  lựa chọn "Tất cả" có value ''
 * @param {(query: object) => Promise<{data: any[], pagination: object}>} options.load
 * @param {(item: any) => Node} options.render
 * @param {[string, string]} options.empty  [tiêu đề, mô tả]
 * @returns {{reload: () => Promise<void>}}
 */
export function pagedList({ root, filter, load, render, empty }) {
  const params = new URLSearchParams(location.search);
  const allowed = filter.options.map(([value]) => value);
  let selected = allowed.includes(params.get(filter.name)) ? params.get(filter.name) : '';
  let page = Math.max(1, Number.parseInt(params.get('page'), 10) || 1);
  let ticket = 0;

  const tabs = el('div', { class: 'tabs', role: 'group', 'aria-label': filter.label });
  const body = el('div', { class: 'list', 'aria-live': 'polite' });
  const pager = el('nav', { class: 'pager', 'aria-label': 'Phân trang' });
  root.replaceChildren(tabs, body, pager);

  function syncUrl() {
    const url = new URL(location.href);
    if (selected) url.searchParams.set(filter.name, selected); else url.searchParams.delete(filter.name);
    if (page > 1) url.searchParams.set('page', page); else url.searchParams.delete('page');
    history.replaceState(null, '', url);
  }

  function drawTabs() {
    tabs.replaceChildren(...filter.options.map(([value, label]) => {
      const tab = button(label, 'tab', () => { selected = value; page = 1; drawTabs(); reload(); });
      tab.setAttribute('aria-pressed', String(value === selected));
      return tab;
    }));
  }

  async function reload() {
    const current = ++ticket;
    syncUrl();
    pager.replaceChildren();
    body.replaceChildren(stateBox('Đang tải…'));
    try {
      const result = await load({ [filter.name]: selected, page, limit: 12 });
      if (current !== ticket) return;
      const { data, pagination } = result || {};
      if (!Array.isArray(data) || !pagination) throw new Error('Danh sách trả về chưa đúng định dạng API.');
      // Trang hiện tại không còn dữ liệu (vd. vừa hủy mục cuối) thì lùi về trang cuối.
      if (page > Math.max(1, pagination.totalPages)) { page = Math.max(1, pagination.totalPages); await reload(); return; }
      if (!data.length) { body.replaceChildren(stateBox(...empty)); return; }
      body.replaceChildren(...data.map(render));
      if (pagination.totalPages > 1) {
        const previous = button('← Trang trước', 'btn-ghost', () => { page -= 1; reload(); });
        const next = button('Trang sau →', 'btn-ghost', () => { page += 1; reload(); });
        previous.disabled = page <= 1;
        next.disabled = page >= pagination.totalPages;
        pager.append(previous, el('span', {}, `Trang ${page} / ${pagination.totalPages}`), next);
      }
    } catch (error) {
      if (current !== ticket || handledAuthError(error)) return;
      body.replaceChildren(stateBox('Chưa tải được danh sách', error.message, button('Thử lại', 'btn-primary', reload)));
    }
  }

  drawTabs();
  reload();
  return { reload };
}
