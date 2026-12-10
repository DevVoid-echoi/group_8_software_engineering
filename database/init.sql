-- ============================================================================
-- THIẾT KẾ CƠ SỞ DỮ LIỆU POSTGRESQL (SCHEMA) - SPRINT 1 + 2 + 3
-- Hệ thống: Chia sẻ / Trao tặng đồ cũ
-- ============================================================================

-- Xóa bảng cũ nếu cần chạy lại từ đầu
DROP TABLE IF EXISTS notifications CASCADE;
DROP TABLE IF EXISTS reviews CASCADE;
DROP TABLE IF EXISTS handovers CASCADE;
DROP TABLE IF EXISTS receive_requests CASCADE;
DROP TABLE IF EXISTS posts CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- 1. Bảng USERS (Người dùng & Admin)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL
        CONSTRAINT chk_users_full_name_length CHECK (char_length(trim(full_name)) BETWEEN 2 AND 100),
    email VARCHAR(255) NOT NULL UNIQUE
        CONSTRAINT chk_users_email_format CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'),
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(10)
        CONSTRAINT chk_users_phone_format CHECK (phone IS NULL OR phone ~ '^[0-9]{10}$'),
    address TEXT,
    role VARCHAR(20) NOT NULL DEFAULT 'user'
        CONSTRAINT chk_users_role CHECK (role IN ('user', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Sprint 3: admin khóa tài khoản.
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CONSTRAINT chk_users_status CHECK (status IN ('active', 'locked')),
    locked_at TIMESTAMPTZ,
    lock_reason VARCHAR(500),
    CONSTRAINT chk_users_locked_at CHECK ((status = 'locked') = (locked_at IS NOT NULL))
);

-- 2. Bảng CATEGORIES (Danh mục đồ)
CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
        CONSTRAINT chk_categories_name_not_empty CHECK (char_length(trim(name)) > 0)
);

-- 3. Bảng POSTS (Bài đăng)
CREATE TABLE posts (
    id SERIAL PRIMARY KEY,
    owner_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL
        REFERENCES categories(id) ON DELETE RESTRICT,
    title VARCHAR(150) NOT NULL
        CONSTRAINT chk_posts_title_length CHECK (char_length(trim(title)) BETWEEN 5 AND 150),
    description VARCHAR(2000) NOT NULL
        CONSTRAINT chk_posts_desc_length CHECK (char_length(trim(description)) BETWEEN 1 AND 2000),
    item_condition VARCHAR(20) NOT NULL
        CONSTRAINT chk_posts_item_condition CHECK (item_condition IN ('new', 'like_new', 'used')),
    location VARCHAR(255) NOT NULL
        CONSTRAINT chk_posts_location_not_empty CHECK (char_length(trim(location)) > 0),
    image_url TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'available'
        CONSTRAINT chk_posts_status CHECK (status IN ('available', 'reserved', 'given')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Sprint 2: bài từng có yêu cầu thì xóa = ẩn (ghi thời điểm), NULL = đang hiển thị.
    deleted_at TIMESTAMPTZ,
    -- Sprint 3: admin ẩn bài, có lý do và hiện lại được. NULL = không bị ẩn.
    hidden_at TIMESTAMPTZ,
    hidden_reason VARCHAR(500),
    hidden_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT chk_posts_hidden_reason CHECK (hidden_reason IS NULL OR hidden_at IS NOT NULL)
);

-- 4. INDEX tối ưu hiệu năng truy vấn cho API (GET /api/posts)
CREATE INDEX idx_posts_owner_id ON posts(owner_id);
CREATE INDEX idx_posts_category_id ON posts(category_id);
CREATE INDEX idx_posts_status ON posts(status);
CREATE INDEX idx_posts_created_at_desc ON posts(created_at DESC);

-- 5. TRIGGER tự động cập nhật cột updated_at khi PATCH bài đăng
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_posts_updated_at
BEFORE UPDATE ON posts
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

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

-- ============================================================================
-- SPRINT 3: ĐÁNH GIÁ VÀ THÔNG BÁO (doc mục 8.27)
-- ============================================================================

-- 9. Bảng REVIEWS (Đánh giá sau lượt bàn giao)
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

-- 9b. TRIGGER giữ luật đánh giá ngay trong DB (doc 8.22). Backend vẫn kiểm tra trước để trả lỗi rõ ràng;
-- trigger chặn lần cuối, kể cả khi ai đó ghi thẳng vào bảng (SQL Editor, script, code mới quên kiểm tra).
-- Khi thêm:  lượt bàn giao phải 'completed' hoặc 'cancelled', và reviewer/reviewee phải đúng là
--            người cho (posts.owner_id) và người nhận (receive_requests.requester_id) của lượt đó, đánh giá chéo nhau.
-- Khi sửa:   đánh giá đã gửi không đổi được nội dung; chỉ admin ẩn/hiện (hidden_at, hidden_reason, hidden_by).
-- Lỗi dùng mã 23514 (check_violation), giống lỗi của ràng buộc CHECK.
CREATE OR REPLACE FUNCTION check_review_rules()
RETURNS TRIGGER AS $$
DECLARE
    h_status VARCHAR(20);
    giver INTEGER;
    receiver INTEGER;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        IF (NEW.handover_id, NEW.reviewer_id, NEW.reviewee_id, NEW.rating, NEW.comment, NEW.created_at)
           IS DISTINCT FROM (OLD.handover_id, OLD.reviewer_id, OLD.reviewee_id, OLD.rating, OLD.comment, OLD.created_at) THEN
            RAISE EXCEPTION 'Đánh giá đã gửi không sửa được' USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END IF;

    SELECT h.status, p.owner_id, r.requester_id INTO h_status, giver, receiver
    FROM handovers h
    JOIN posts p ON p.id = h.post_id
    JOIN receive_requests r ON r.id = h.request_id
    WHERE h.id = NEW.handover_id;

    IF h_status IS NULL THEN
        RETURN NEW;  -- không có lượt bàn giao: để khóa ngoại reviews_handover_id_fkey báo lỗi
    END IF;
    IF h_status NOT IN ('completed', 'cancelled') THEN
        RAISE EXCEPTION 'Chỉ đánh giá được khi bàn giao đã hoàn thành hoặc đã hủy' USING ERRCODE = 'check_violation';
    END IF;
    IF NOT ((NEW.reviewer_id = giver AND NEW.reviewee_id = receiver)
            OR (NEW.reviewer_id = receiver AND NEW.reviewee_id = giver)) THEN
        RAISE EXCEPTION 'Chỉ người cho và người nhận của lượt bàn giao được đánh giá nhau' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_reviews_rules ON reviews;
CREATE TRIGGER trg_reviews_rules
BEFORE INSERT OR UPDATE ON reviews
FOR EACH ROW
EXECUTE FUNCTION check_review_rules();

-- 10. Bảng NOTIFICATIONS (Thông báo)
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
    review_id INTEGER
        CONSTRAINT fk_notifications_review REFERENCES reviews(id) ON DELETE SET NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_notifications_read_at CHECK (is_read = (read_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id) WHERE is_read = FALSE;

-- ============================================================================
-- SPRINT 1: DỮ LIỆU KHỞI TẠO (SEED DATA)
-- Chỉ chứa danh mục. Tài khoản và bài đăng mẫu được tạo bằng script của backend
-- (backend/scripts/seed_demo.py) để mật khẩu được băm thật, mỗi tài khoản một salt riêng.
-- ============================================================================

-- Danh mục đồ
INSERT INTO categories (name)
VALUES
    ('Sách vở'),
    ('Quần áo'),
    ('Đồ gia dụng'),
    ('Đồ điện tử'),
    ('Đồ dùng học tập');
