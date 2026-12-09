// Danh sách có nhiều ô lọc + phân trang, dùng cho các trang quản trị. Bộ lọc được lưu trên URL.
// (paged-list.js dành cho trang chỉ có một bộ lọc dạng tab.)
import { el, button, stateBox, handledAuthError } from './ui.js';

const PAGE_SIZE = 12;

function control(field) {
  const attrs = { id: `filter-${field.name}`, name: field.name };
  if (field.options) return el('select', attrs, ...field.options.map(([value, label]) => el('option', { value }, label)));
  if (field.type === 'id') return el('input', { ...attrs, type: 'number', min: '1', step: '1', placeholder: 'Ví dụ: 3' });
  return el('input', { ...attrs, type: 'search', maxlength: field.maxlength, placeholder: field.placeholder });
}

/**
 * @param {object} options
 * @param {HTMLElement} options.root
 * @param {{name: string, label: string, options?: [string, string][], type?: 'id', maxlength?: string, placeholder?: string}[]} options.fields
 *        có options thì là ô chọn (value '' = tất cả), type 'id' là ô nhập mã số, còn lại là ô tìm kiếm
 * @param {(query: object) => Promise<{data: any[], pagination: object}>} options.load
 * @param {(item: any) => Node} options.render
 * @param {[string, string]} options.empty  [tiêu đề, mô tả]
 * @returns {{reload: () => Promise<void>}}
 */
export function filteredList({ root, fields, load, render, empty }) {
  const params = new URLSearchParams(location.search);
  let page = Math.max(1, Number.parseInt(params.get('page'), 10) || 1);
  let ticket = 0;

  const controls = fields.map(control);
  const form = el('form', { class: 'admin-filters', role: 'search', 'aria-label': 'Tìm kiếm và lọc' },
    ...fields.map((field, i) => el('div', { class: 'field' }, el('label', { for: controls[i].id }, field.label), controls[i])),
    el('div', { class: 'actions' }, el('button', { type: 'submit', class: 'btn btn-primary' }, 'Tìm kiếm'),
      button('Xóa lọc', 'btn-ghost', () => { for (const input of controls) input.value = ''; apply(); })));
  const count = el('p', { class: 'hint', role: 'status' });
  const body = el('div', { class: 'list' });
  const pager = el('nav', { class: 'pager', 'aria-label': 'Phân trang' });

  // Giá trị lạ trên URL: ô chọn và ô số tự về trống.
  for (const input of controls) {
    input.value = params.get(input.name) ?? '';
    if (input.tagName === 'SELECT' && input.selectedIndex < 0) input.value = '';
  }
  let applied = read();
  root.replaceChildren(form, count, body, pager);

  function read() {
    return Object.fromEntries(controls.map((input) => [input.name, input.value.trim()]));
  }

  function apply() {
    applied = read();
    page = 1;
    reload();
  }
  form.addEventListener('submit', (event) => { event.preventDefault(); apply(); });
  form.addEventListener('change', (event) => { if (event.target.tagName === 'SELECT') apply(); });

  function syncUrl() {
    const url = new URL(location.href);
    for (const [name, value] of Object.entries({ ...applied, page: page > 1 ? page : '' })) {
      if (value) url.searchParams.set(name, value); else url.searchParams.delete(name);
    }
    history.replaceState(null, '', url);
  }

  async function reload() {
    const current = ++ticket;
    syncUrl();
    pager.replaceChildren();
    count.textContent = '';
    body.replaceChildren(stateBox('Đang tải…'));
    try {
      const { data, pagination } = await load({ ...applied, page, limit: PAGE_SIZE });
      if (current !== ticket) return;
      // Trang hiện tại không còn dữ liệu (vd. vừa ẩn mục cuối khi đang lọc) thì lùi về trang cuối.
      const last = Math.max(1, pagination.totalPages);
      if (page > last) { page = last; await reload(); return; }
      if (!data.length) { body.replaceChildren(stateBox(...empty)); return; }
      count.textContent = `${pagination.total} kết quả`;
      body.replaceChildren(...data.map(render));
      if (last > 1) {
        const go = (step) => () => { page += step; reload(); root.scrollIntoView({ block: 'start' }); };
        const previous = button('← Trang trước', 'btn-ghost', go(-1));
        const next = button('Trang sau →', 'btn-ghost', go(1));
        previous.disabled = page <= 1;
        next.disabled = page >= last;
        pager.append(previous, el('span', {}, `Trang ${page} / ${last}`), next);
      }
    } catch (error) {
      if (current !== ticket || handledAuthError(error)) return;
      const detail = error.errors ? Object.values(error.errors).join('. ') : error.message;
      body.replaceChildren(stateBox('Chưa tải được danh sách', detail, button('Thử lại', 'btn-primary', reload)));
    }
  }

  reload();
  return { reload };
}
