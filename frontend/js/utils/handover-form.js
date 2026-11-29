// Kiểm tra và tạo payload PATCH /api/handovers/:id (spec 8.15).

/** ISO 8601 → giá trị cho <input type="datetime-local"> theo giờ máy người dùng. */
export function toLocalInput(iso) {
  const date = new Date(iso);
  if (!iso || Number.isNaN(date.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Chỉ gửi trường thay đổi. Thời gian/địa điểm đã ghi thì không đặt lại về trống. */
export function handoverPatch(values, original, now = Date.now()) {
  const payload = {};
  const errors = {};

  if (!['direct', 'shipping'].includes(values.receiveMethod)) errors.receiveMethod = 'Vui lòng chọn cách trao nhận.';
  else if (values.receiveMethod !== original.receiveMethod) payload.receiveMethod = values.receiveMethod;

  if (values.meetingTime !== toLocalInput(original.meetingTime)) {
    const time = new Date(values.meetingTime);
    if (!values.meetingTime) errors.meetingTime = 'Không thể xóa thời gian đã ghi. Hãy chọn thời gian mới.';
    else if (Number.isNaN(time.getTime())) errors.meetingTime = 'Thời gian không hợp lệ.';
    else if (time.getTime() < now) errors.meetingTime = 'Thời gian không được ở trong quá khứ.';
    else payload.meetingTime = time.toISOString().replace('.000Z', 'Z');
  }

  const place = values.meetingLocation.trim();
  if (place !== (original.meetingLocation || '')) {
    if (!place) errors.meetingLocation = 'Địa điểm không được để trống.';
    else if (place.length > 255) errors.meetingLocation = 'Địa điểm tối đa 255 ký tự.';
    else payload.meetingLocation = place;
  }

  return { payload, errors };
}
