// Kiểm tra và tạo payload PATCH /api/users/me (spec 8.10, US6.2).
import { validateFullName, validateEmail, validatePhone } from './validators.js';

const OPTIONAL = ['phone', 'address'];

/** Chỉ gửi trường thay đổi. Để trống số điện thoại / địa chỉ nghĩa là xóa (gửi null). */
export function profilePatch(values, original) {
  const errors = {};
  const checks = {
    fullName: validateFullName(values.fullName),
    email: validateEmail(values.email),
    phone: validatePhone(values.phone),
  };
  for (const [name, message] of Object.entries(checks)) if (message) errors[name] = message;

  const payload = {};
  for (const name of ['fullName', 'email', 'phone', 'address']) {
    const text = (values[name] ?? '').trim();
    const next = OPTIONAL.includes(name) && !text ? null : text;
    const previous = original[name] || (OPTIONAL.includes(name) ? null : '');
    if (next !== previous) payload[name] = next;
  }
  return { payload, errors };
}
