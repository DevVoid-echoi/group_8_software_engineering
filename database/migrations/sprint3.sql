-- ============================================================================
-- MIGRATION SPRINT 2 -> SPRINT 3 (doc mục 8.27)
-- Dùng cho DB đang chạy Sprint 2 và có dữ liệu thật: chỉ THÊM, không xóa dữ liệu.
-- Chạy lại nhiều lần vẫn an toàn, kể cả DB đã chạy bản cũ của file này (chỉ có bảng notifications).
-- DB tạo mới từ init.sql thì không cần file này.
-- ============================================================================
BEGIN;

-- Khóa tài khoản
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'active',
    ADD COLUMN IF NOT EXISTS locked_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS lock_reason VARCHAR(500);
ALTER TABLE users
    DROP CONSTRAINT IF EXISTS chk_users_status,
    DROP CONSTRAINT IF EXISTS chk_users_locked_at,
    ADD CONSTRAINT chk_users_status CHECK (status IN ('active', 'locked')),
    ADD CONSTRAINT chk_users_locked_at CHECK ((status = 'locked') = (locked_at IS NOT NULL));

-- Admin ẩn bài (khác deleted_at: có lý do và hiện lại được)
ALTER TABLE posts
    ADD COLUMN IF NOT EXISTS hidden_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS hidden_reason VARCHAR(500),
    ADD COLUMN IF NOT EXISTS hidden_by INTEGER REFERENCES users(id) ON DELETE SET NULL;
ALTER TABLE posts
    DROP CONSTRAINT IF EXISTS chk_posts_hidden_reason,
    ADD CONSTRAINT chk_posts_hidden_reason CHECK (hidden_reason IS NULL OR hidden_at IS NOT NULL);

-- Bảng REVIEWS (Đánh giá sau lượt bàn giao)
-- Không lưu vai trò: reviewee là chủ bài thì là giver, ngược lại là receiver.
CREATE TABLE IF NOT EXISTS reviews (
    id SERIAL PRIMARY KEY,
    handover_id INTEGER NOT NULL REFERENCES handovers(id) ON DELETE RESTRICT,
    reviewer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    reviewee_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    rating SMALLINT NOT NULL
        CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5),
    comment VARCHAR(1000),
    -- Admin ẩn đánh giá: hidden_at NULL = đang hiển thị.
    hidden_at TIMESTAMPTZ,
    hidden_reason VARCHAR(500),
    hidden_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_reviews_handover_reviewer UNIQUE (handover_id, reviewer_id),
    CONSTRAINT chk_reviews_not_self CHECK (reviewer_id <> reviewee_id),
    CONSTRAINT chk_reviews_hidden_reason CHECK (hidden_reason IS NULL OR hidden_at IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS idx_reviews_reviewee_created ON reviews(reviewee_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_reviewer_created ON reviews(reviewer_id, created_at DESC);

-- Bảng NOTIFICATIONS (Thông báo)
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(30) NOT NULL CHECK (type IN (
        'request_received', 'request_cancelled', 'request_accepted', 'request_rejected',
        'handover_updated', 'handover_completed', 'handover_cancelled',
        'review_received', 'post_hidden', 'post_restored'
    )),
    message VARCHAR(500) NOT NULL,
    actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    post_id INTEGER REFERENCES posts(id) ON DELETE SET NULL,
    request_id INTEGER REFERENCES receive_requests(id) ON DELETE SET NULL,
    handover_id INTEGER REFERENCES handovers(id) ON DELETE SET NULL,
    review_id INTEGER,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_notifications_read_at CHECK (is_read = (read_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id) WHERE is_read = FALSE;

-- Bản cũ của file này tạo notifications.review_id chưa có khóa ngoại.
ALTER TABLE notifications
    DROP CONSTRAINT IF EXISTS fk_notifications_review,
    ADD CONSTRAINT fk_notifications_review FOREIGN KEY (review_id) REFERENCES reviews(id) ON DELETE SET NULL;

COMMIT;
