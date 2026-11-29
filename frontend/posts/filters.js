// Bộ lọc tìm kiếm (spec 8.11), lưu trên URL để tải lại trang vẫn giữ.
import { STATUS_LABELS } from './validators.js';

const NAMES = ['q', 'categoryId', 'location', 'status'];

/** Đọc bộ lọc từ query string; bỏ tham số trống hoặc sai định dạng. */
export function readFilters(search) {
  const params = new URLSearchParams(search);
  const filters = {};
  for (const name of NAMES) {
    const value = (params.get(name) || '').trim();
    if (!value) continue;
    if (name === 'categoryId' && !/^[1-9]\d*$/.test(value)) continue;
    if (name === 'status' && !Object.hasOwn(STATUS_LABELS, value)) continue;
    filters[name] = value;
  }
  return filters;
}

export const hasFilters = (filters) => Object.keys(filters).length > 0;

/** Ghi bộ lọc vào URL và đưa về trang 1. */
export function writeFilters(url, filters) {
  for (const name of NAMES) {
    if (filters[name]) url.searchParams.set(name, filters[name]); else url.searchParams.delete(name);
  }
  url.searchParams.delete('page');
  return url;
}
