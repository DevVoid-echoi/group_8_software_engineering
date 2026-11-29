// Form sửa hồ sơ trên trang cá nhân (US6.2).
import { updateMe } from '../api/me.api.js';
import { redirectToLoginExpired } from '../utils/auth-guard.js';
import { profilePatch } from '../utils/profile-form.js';
import { clearErrors, clearFieldError, focusFirstError, getFormValues, setFieldError, setFormAlert, setLoading, showErrors } from '../utils/form.js';

const FIELDS = ['fullName', 'email', 'phone', 'address'];

/**
 * @param {object} options
 * @param {HTMLFormElement} options.form
 * @param {() => void} options.onClose  đóng form (hủy hoặc lưu xong)
 * @param {(user: object) => void} options.onSaved  nhận User mới từ backend
 * @returns {{open: (user: object) => void}}
 */
export function profileEditor({ form, onClose, onSaved }) {
  const save = form.querySelector('button[type="submit"]');
  const cancel = form.querySelector('[data-action="cancel"]');
  let original = null;

  form.addEventListener('input', (event) => clearFieldError(form, event.target.name));
  form.addEventListener('focusout', (event) => {
    const { name } = event.target;
    if (!FIELDS.includes(name)) return;
    setFieldError(form, name, profilePatch(getFormValues(form), original).errors[name]);
  });
  cancel.addEventListener('click', onClose);

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearErrors(form);
    const { payload, errors } = profilePatch(getFormValues(form), original);
    if (Object.keys(errors).length) { showErrors(form, errors); focusFirstError(form); return; }
    if (!Object.keys(payload).length) { setFormAlert(form, 'Bạn chưa thay đổi thông tin nào.', 'info'); return; }

    setLoading(save, true, 'Đang lưu...');
    cancel.disabled = true;
    try {
      const result = await updateMe(payload);
      if (!result?.user?.id) throw new Error('Máy chủ chưa trả thông tin tài khoản. Hãy tải lại trang để kiểm tra.');
      onSaved(result.user);
    } catch (error) {
      if (error.status === 401) { redirectToLoginExpired(); return; }
      if (error.status === 409) setFieldError(form, 'email', error.errors?.email || error.message);
      else if (error.errors) {
        const unmatched = showErrors(form, error.errors);
        setFormAlert(form, unmatched.length ? unmatched.join('. ') : 'Vui lòng kiểm tra lại các ô được đánh dấu.');
      } else setFormAlert(form, error.message || 'Chưa lưu được hồ sơ, vui lòng thử lại.');
    } finally {
      setLoading(save, false);
      cancel.disabled = false;
    }
    focusFirstError(form);
  });

  return {
    open(user) {
      original = user;
      clearErrors(form);
      for (const name of FIELDS) form.elements[name].value = user[name] ?? '';
      form.elements.fullName.focus();
    },
  };
}
