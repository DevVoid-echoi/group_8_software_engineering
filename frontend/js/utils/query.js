/** Ghép query string, bỏ các tham số trống (spec 8.11: bỏ lọc thì không gửi tham số). */
export function withQuery(path, params = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    const text = value === undefined || value === null ? '' : String(value).trim();
    if (text) query.set(key, text);
  }
  const search = query.toString();
  return search ? `${path}?${search}` : path;
}
