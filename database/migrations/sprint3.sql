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
