#!/usr/bin/env bash
# Kiểm tra nhanh một bản đang chạy: container trong CI hoặc web thật trên Render.
#
#   deploy/smoke-test.sh <địa chỉ gốc> [commit mong đợi]
#   vd. deploy/smoke-test.sh http://localhost:8000
#       deploy/smoke-test.sh https://cho-nhan.onrender.com 2e1dd45...
#
# Chỉ gửi request GET, không ghi gì vào database.
set -euo pipefail

BASE="${1:?Thiếu địa chỉ, vd. http://localhost:8000}"
BASE="${BASE%/}"
EXPECT_COMMIT="${2:-}"
FAILED=0

# check <tên> <đường dẫn> <chuỗi phải có trong nội dung trả về>
check() {
  local body
  if ! body="$(curl -fsS --max-time 30 "$BASE$2" 2>&1)"; then
    echo "LỖI  $1: không gọi được $2 ($body)"; FAILED=1; return
  fi
  if [[ "$body" != *"$3"* ]]; then
    echo "LỖI  $1: $2 không chứa \"$3\""; FAILED=1; return
  fi
  echo "ĐẠT  $1 ($2)"
}

check "Backend và database"           /api/health        '"database":"ok"'
check "Trang chủ"                     /                  '<html'
check "Trang đăng nhập"               /pages/login.html  '<html'
check "Frontend gọi API cùng origin"  /js/config.js      "API_BASE = '/api'"
check "API đọc dữ liệu (danh mục)"    /api/categories    '"data"'
check "Trang thử API"                 /docs              'swagger-ui'
if [ -n "$EXPECT_COMMIT" ]; then
  check "Đúng commit vừa push"        /api/version       "$EXPECT_COMMIT"
fi

exit "$FAILED"
