// Quản lý danh mục (US14.5): thêm, đổi tên. Không có xóa vì bài đăng đang tham chiếu danh mục.
import { startAdminPage } from '../components/admin-page.js';
import { createCategory, renameCategory } from '../api/admin.api.js';
import { getCategories } from '../../posts/posts.api.js';
import { el, button, notice, stateBox, handledAuthError } from '../utils/ui.js';
import { clearErrors, focusFirstError, setFieldError, setLoading } from '../utils/form.js';

const NAME_MAX = 100;
const page = startAdminPage();
if (page) init(page);

function init({ root, flash }) {
  const rows = el('div', { class: 'list' });
  const addForm = nameForm({
    id: 'new-category', label: 'Tên danh mục mới', submitText: 'Thêm danh mục',
    save: async (name) => {
      const { category } = await createCategory(name);
      addForm.reset();
      notice(flash, `Đã thêm danh mục “${category.name}”.`);
      await load();
    },
  });
  root.replaceChildren(el('section', { class: 'panel' }, addForm), rows);
  load();

  async function load() {
    try {
      const { data } = await getCategories();
      rows.replaceChildren(...(data.length ? data.map(renderCategory) : [stateBox('Chưa có danh mục nào')]));
    } catch (error) {
      rows.replaceChildren(stateBox('Chưa tải được danh mục', error.message, button('Thử lại', 'btn-primary', load)));
    }
  }

  function renderCategory(category) {
    const row = el('article', { class: 'item no-thumb' });
    const view = () => {
      const edit = button('Đổi tên', 'btn-ghost', () => {
        const form = nameForm({
          id: `category-${category.id}`, label: 'Tên danh mục', submitText: 'Lưu', value: category.name,
          onCancel: () => view().focus(),
          save: async (name) => {
            if (name !== category.name) {
              ({ category } = await renameCategory(category.id, name));
              notice(flash, `Đã đổi tên thành “${category.name}”.`);
            }
            view().focus();
          },
        });
        row.replaceChildren(form);
        form.elements.name.select();
      });
      row.replaceChildren(el('div', { class: 'admin-row' }, el('h2', {}, category.name), edit));
      return edit;
    };
    view();
    return row;
  }
}

function nameForm({ id, label, submitText, value = '', save, onCancel }) {
  const submit = el('button', { type: 'submit', class: 'btn btn-primary' }, submitText);
  const form = el('form', { class: 'admin-name-form', novalidate: true },
    el('div', { class: 'field', 'data-field': 'name' },
      el('label', { for: id }, label),
      el('input', { id, name: 'name', value, maxlength: String(NAME_MAX), autocomplete: 'off', 'aria-describedby': `${id}-error` }),
      el('p', { class: 'field-error', id: `${id}-error` })),
    el('div', { class: 'actions' }, submit, onCancel && button('Hủy', 'btn-ghost', onCancel)));
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearErrors(form);
    const name = form.elements.name.value.trim();
    if (!name) {
      setFieldError(form, 'name', 'Vui lòng nhập tên danh mục');
      focusFirstError(form);
      return;
    }
    setLoading(submit, true, 'Đang lưu…');
    try {
      await save(name);
    } catch (error) {
      if (handledAuthError(error)) return;
      setFieldError(form, 'name', error.errors?.name || error.message);
      focusFirstError(form);
    } finally {
      setLoading(submit, false);
    }
  });
  return form;
}
