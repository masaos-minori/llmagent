PRAGMA journal_mode=WAL;

-- Retention: state-aware purge per ADR-006 (scripts/eventbus/retention.py);
-- unbounded growth is not accepted design (ADR-008 Decision Detail #23).
CREATE TABLE IF NOT EXISTS events (
    seq                    INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id               TEXT    NOT NULL UNIQUE,
    topic                  TEXT    NOT NULL,
    payload                TEXT    NOT NULL,
    producer               TEXT    NOT NULL,
    published_at           TEXT    NOT NULL,
    redelivered_from       TEXT,
    dlq_at                 TEXT
);

CREATE INDEX IF NOT EXISTS idx_events_topic ON events(topic);
CREATE INDEX IF NOT EXISTS idx_events_seq   ON events(seq);
CREATE INDEX IF NOT EXISTS idx_events_dlq_at ON events(dlq_at);
CREATE INDEX IF NOT EXISTS idx_events_dlq_seq ON events(dlq_at, seq);
-- One redelivery descendant per original: enforced at the database level.
CREATE UNIQUE INDEX IF NOT EXISTS idx_events_redelivered_from ON events(redelivered_from) WHERE redelivered_from IS NOT NULL;

-- Per-consumer delivery state: tracks ACK state per (consumer_id, event_id)
-- Retention: state-aware purge per ADR-006 (scripts/eventbus/retention.py);
-- unbounded growth is not accepted design (ADR-008 Decision Detail #23).
CREATE TABLE IF NOT EXISTS consumer_delivery (
    consumer_id                    TEXT    NOT NULL,
    event_id                       TEXT    NOT NULL,
    acked                          INTEGER NOT NULL DEFAULT 0,
    consumer_delivery_failure_count INTEGER NOT NULL DEFAULT 0,
    consumer_last_nack_attempt     TEXT,
    PRIMARY KEY (consumer_id, event_id)
);

-- Index for efficient low-water-mark query in get_resume_position()
CREATE INDEX IF NOT EXISTS idx_consumer_delivery_consumer_ack
    ON consumer_delivery(consumer_id, acked);

-- Per-consumer offset: tracks last-committed sequence offset per consumer
CREATE TABLE IF NOT EXISTS consumer_offsets (
    consumer_id          TEXT    PRIMARY KEY,
    offset               INTEGER NOT NULL DEFAULT 0
);

-- DLQ promotion outbox (dlqbox001): durable record of the requests to generate
-- DLQ artifacts for events promoted into the DLQ. The worker consumes 'pending'
-- rows ordered by next_attempt_at;
-- 'done' rows are retained as the durable generation record for reconciliation.
-- Retention: state-aware purge per ADR-006 (scripts/eventbus/retention.py);
-- unbounded growth is not accepted design (ADR-008 Decision Detail #23).
CREATE TABLE IF NOT EXISTS dlq_outbox (
    event_id          TEXT    PRIMARY KEY REFERENCES events(event_id),
    requested_at      TEXT    NOT NULL,
    status            TEXT    NOT NULL DEFAULT 'pending'
                          CHECK (status IN ('pending', 'done', 'failed')),
    attempts          INTEGER NOT NULL DEFAULT 0,
    last_error        TEXT,
    next_attempt_at   TEXT,
    completed_at      TEXT
);

-- Index for the worker's pending scan: status filter ordered by next_attempt_at
CREATE INDEX IF NOT EXISTS idx_dlq_outbox_status
    ON dlq_outbox(status, next_attempt_at);

-- Retention participant registry (ADR-006 Decision Detail 18, AAL-042): one row per
-- consumer that has completed its first successful ACK. 'active' participants block
-- purge until they acknowledge an Event or are decommissioned.
CREATE TABLE IF NOT EXISTS retention_participants (
    consumer_id    TEXT    PRIMARY KEY,
    status         TEXT    NOT NULL CHECK (status IN ('active','decommissioned')),
    registered_at  TEXT    NOT NULL,
    updated_at     TEXT    NOT NULL
);

-- Retention maintenance state: single-row table holding the replay floor, the
-- legal-hold flag, and the last retention cycle result. Floor 0 means no purge has
-- ever run (no position is expired).
CREATE TABLE IF NOT EXISTS retention_state (
    id                     INTEGER PRIMARY KEY CHECK (id = 1),
    earliest_available_seq INTEGER NOT NULL DEFAULT 0,
    legal_hold             INTEGER NOT NULL DEFAULT 0,
    last_retention_result  TEXT,
    last_retention_at      TEXT
);


