-- ============================================================================
-- MIGRATION SPRINT 3: LUẬT ĐÁNH GIÁ TRONG DB (Feature 12, doc 8.22)
-- Chạy SAU migrations/sprint3.sql (cần có bảng reviews). Chỉ thêm hàm và trigger, không đổi dữ liệu.
-- Chạy lại nhiều lần vẫn an toàn. DB tạo mới từ init.sql đã có sẵn trigger này.
-- ============================================================================
BEGIN;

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

COMMIT;
