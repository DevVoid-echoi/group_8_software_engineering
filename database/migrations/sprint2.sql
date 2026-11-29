-- ============================================================================
-- MIGRATION SPRINT 1 -> SPRINT 2
-- Dùng cho DB đã chạy schema Sprint 1 và đang có dữ liệu thật: chỉ THÊM, không xóa.
-- Chạy lại nhiều lần vẫn an toàn. DB tạo mới từ init.sql thì không cần file này.
-- ============================================================================
BEGIN;

-- Bài từng có yêu cầu thì xóa = ẩn (doc mục 8.17). NULL = đang hiển thị.
ALTER TABLE posts ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;

-- ============================================================================
-- SPRINT 2: YÊU CẦU NHẬN ĐỒ VÀ BÀN GIAO (doc mục 8.18)
-- Các ràng buộc dưới đây giữ đúng luật nghiệp vụ ngay trong DB, kể cả khi
-- hai request tới cùng lúc (backend vẫn kiểm tra trước để trả lỗi rõ ràng).
-- ============================================================================

-- 6. Bảng RECEIVE_REQUESTS (Yêu cầu nhận đồ)
CREATE TABLE IF NOT EXISTS receive_requests (
    id SERIAL PRIMARY KEY,
    -- RESTRICT: bài hoặc người dùng đã có yêu cầu thì không xóa cứng được, để giữ lịch sử.
    post_id INTEGER NOT NULL
        REFERENCES posts(id) ON DELETE RESTRICT,
    requester_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE RESTRICT,
    message VARCHAR(1000),
    receive_method VARCHAR(20) NOT NULL
        CONSTRAINT chk_requests_receive_method CHECK (receive_method IN ('direct', 'shipping')),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CONSTRAINT chk_requests_status CHECK (status IN ('pending', 'accepted', 'rejected', 'cancelled')),
    rejection_reason VARCHAR(1000),
    cancelled_by VARCHAR(20)
        CONSTRAINT chk_requests_cancelled_by CHECK (cancelled_by IN ('requester', 'owner')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- cancelled_by chỉ có giá trị khi đã hủy; lý do từ chối chỉ có khi bị từ chối.
    CONSTRAINT chk_requests_cancelled_by_status CHECK ((status = 'cancelled') = (cancelled_by IS NOT NULL)),
    CONSTRAINT chk_requests_reason_status CHECK (rejection_reason IS NULL OR status = 'rejected'),
    -- Để handovers tham chiếu cặp (id, post_id): post_id ở hai bảng luôn khớp nhau.
    CONSTRAINT uq_requests_id_post UNIQUE (id, post_id)
);

-- Mỗi người chỉ có 1 yêu cầu còn hiệu lực (pending/accepted/rejected) cho mỗi bài.
-- Yêu cầu đã hủy (cancelled) không tính, nên được gửi lại.
CREATE UNIQUE INDEX IF NOT EXISTS uq_requests_active_per_requester
    ON receive_requests(post_id, requester_id) WHERE status IN ('pending', 'accepted', 'rejected');
-- Mỗi bài tối đa 1 yêu cầu được chấp nhận.
CREATE UNIQUE INDEX IF NOT EXISTS uq_requests_one_accepted_per_post
    ON receive_requests(post_id) WHERE status = 'accepted';
CREATE INDEX IF NOT EXISTS idx_requests_post_created ON receive_requests(post_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_requests_requester_created ON receive_requests(requester_id, created_at DESC);

-- 7. Bảng HANDOVERS (Lượt bàn giao)
-- giver = posts.owner_id, receiver = receive_requests.requester_id: không lưu trùng.
CREATE TABLE IF NOT EXISTS handovers (
    id SERIAL PRIMARY KEY,
    request_id INTEGER NOT NULL UNIQUE,  -- mỗi yêu cầu tạo tối đa 1 lượt bàn giao
    post_id INTEGER NOT NULL
        REFERENCES posts(id) ON DELETE RESTRICT,
    receive_method VARCHAR(20) NOT NULL
        CONSTRAINT chk_handovers_receive_method CHECK (receive_method IN ('direct', 'shipping')),
    meeting_time TIMESTAMPTZ,
    meeting_location VARCHAR(255)
        CONSTRAINT chk_handovers_location_not_empty CHECK (meeting_location IS NULL OR char_length(trim(meeting_location)) > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CONSTRAINT chk_handovers_status CHECK (status IN ('pending', 'completed', 'cancelled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    CONSTRAINT fk_handovers_request_post FOREIGN KEY (request_id, post_id)
        REFERENCES receive_requests(id, post_id) ON DELETE RESTRICT,
    CONSTRAINT chk_handovers_completed_at CHECK ((status = 'completed') = (completed_at IS NOT NULL))
);

-- Mỗi bài tối đa 1 lượt bàn giao đang thực hiện hoặc đã hoàn thành (lượt đã hủy không tính).
CREATE UNIQUE INDEX IF NOT EXISTS uq_handovers_active_per_post
    ON handovers(post_id) WHERE status IN ('pending', 'completed');

-- 8. TRIGGER cập nhật updated_at cho 2 bảng mới (dùng lại hàm ở mục 5)
DROP TRIGGER IF EXISTS trg_requests_updated_at ON receive_requests;
CREATE TRIGGER trg_requests_updated_at
BEFORE UPDATE ON receive_requests
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS trg_handovers_updated_at ON handovers;
CREATE TRIGGER trg_handovers_updated_at
BEFORE UPDATE ON handovers
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- 9. DỌN DỮ LIỆU SPRINT 1
-- Sprint 1 cho đổi status bằng tay. Từ Sprint 2, bài 'reserved' phải có người được chọn
-- (yêu cầu accepted + lượt bàn giao), nếu không chủ bài sẽ kẹt: không sửa trạng thái,
-- không xóa được. Nên mở lại các bài 'reserved' chưa có người được chọn.
-- Bài 'given' cũ giữ nguyên làm lịch sử (theo luật mới cũng không xóa được).
UPDATE posts SET status = 'available'
WHERE status = 'reserved'
  AND NOT EXISTS (SELECT 1 FROM receive_requests r WHERE r.post_id = posts.id AND r.status = 'accepted');

COMMIT;
