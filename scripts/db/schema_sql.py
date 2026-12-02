#!/usr/bin/env python3
"""scripts/db/schema_sql.py

SQL DDL templates for rag.sqlite, session.sqlite, and workflow.sqlite schema creation.

Templates use DIMS placeholder that must be replaced with the actual embedding
dimension count before execution (done by build_rag_schema_sql(dims) /
build_session_schema_sql(dims), both defined below in this module).

Functions:
  build_rag_schema_sql(dims) — return DDL for rag.sqlite with given dimension
  build_session_schema_sql(dims) — return DDL for session.sqlite with given dimension
  build_workflow_schema_sql() — return DDL for workflow.sqlite (metadata DB)
"""

import logging

logger = logging.getLogger(__name__)

_RAG_SCHEMA_TEMPLATE: str = """
    CREATE TABLE IF NOT EXISTS documents (
        doc_id             INTEGER PRIMARY KEY AUTOINCREMENT,
        url                TEXT    NOT NULL UNIQUE,
        title              TEXT,
        lang               TEXT    NOT NULL CHECK (lang IN ('ja', 'en')),
        fetched_at         TEXT    NOT NULL,
        etag               TEXT,
        last_modified      TEXT,
        chunking_strategy  TEXT    NOT NULL DEFAULT 'text'
    );
   CREATE TABLE IF NOT EXISTS chunks (
        chunk_id           INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id             INTEGER NOT NULL
                           REFERENCES documents(doc_id) ON DELETE CASCADE,
        chunk_index        INTEGER NOT NULL,
        content            TEXT    NOT NULL,
        normalized_content TEXT,
        chunk_type         TEXT    NOT NULL DEFAULT 'text',
        source_file        TEXT    NOT NULL DEFAULT '',
        UNIQUE (doc_id, chunk_index),
        CHECK (chunk_index >= 0),
        CHECK (chunk_type IN ('text', 'code')),
        CHECK (length(content) > 0)
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS chunks_vec USING vec0(
        chunk_id  INTEGER PRIMARY KEY,
        -- distance_metric is a column-level option, not a separate constructor arg (no comma)
        embedding float[DIMS] distance_metric=L2
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
        content,
        content       = 'chunks',
        content_rowid = 'chunk_id',
        tokenize      = 'unicode61'
    );
    CREATE TRIGGER IF NOT EXISTS chunks_ai
    AFTER INSERT ON chunks BEGIN
        INSERT INTO chunks_fts (rowid, content)
        VALUES (new.chunk_id, COALESCE(new.normalized_content, new.content));
    END;
    CREATE TRIGGER IF NOT EXISTS chunks_ad
    AFTER DELETE ON chunks BEGIN
        INSERT INTO chunks_fts (chunks_fts, rowid, content)
        VALUES ('delete', old.chunk_id, COALESCE(old.normalized_content, old.content));
    END;
    CREATE TRIGGER IF NOT EXISTS chunks_au
    AFTER UPDATE ON chunks BEGIN
        INSERT INTO chunks_fts (chunks_fts, rowid, content)
        VALUES ('delete', old.chunk_id, COALESCE(old.normalized_content, old.content));
        INSERT INTO chunks_fts (rowid, content)
        VALUES (new.chunk_id, COALESCE(new.normalized_content, new.content));
    END;
    CREATE TRIGGER IF NOT EXISTS chunks_vec_ad
    AFTER DELETE ON chunks BEGIN
        DELETE FROM chunks_vec WHERE chunk_id = old.chunk_id;
    END;
"""

# session.sqlite uses create-only DDL (CREATE TABLE IF NOT EXISTS). Its data
# (conversation history, semantic/episodic memory) is not re-derivable from an
# external source, so ADR-008 Decision Detail #22 requires the operator to export
# conversations with /session export before archiving and recreating the file;
# memory is recovered from the JSONL archive with /memory rebuild.
_SESSION_SCHEMA_TEMPLATE: str = """
    CREATE TABLE IF NOT EXISTS sessions (
        session_id              INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at              TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        title                   TEXT,
        undo_floor_message_id   INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS messages (
        message_id  INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id  INTEGER NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
        role        TEXT    NOT NULL,
        content     TEXT    NOT NULL,
        tool_calls  TEXT,
        tool_call_id TEXT,
        created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    CREATE TABLE IF NOT EXISTS memories (
        memory_id   TEXT PRIMARY KEY,
        memory_type TEXT NOT NULL CHECK(memory_type IN ('semantic','episodic')),
        source_type TEXT NOT NULL DEFAULT 'conversation',
        -- Provenance only. This value may refer to a session that has been deleted.
        -- It does not establish ownership and has no foreign-key constraint.
        session_id  INTEGER,
        turn_id     TEXT,
        project     TEXT NOT NULL DEFAULT '',
        repo        TEXT NOT NULL DEFAULT '',
        branch      TEXT NOT NULL DEFAULT '',
        content     TEXT NOT NULL,
        summary     TEXT NOT NULL DEFAULT '',
        tags        TEXT NOT NULL DEFAULT '[]',
        importance  REAL NOT NULL DEFAULT 0.5,
        pinned      INTEGER NOT NULL DEFAULT 0,
        created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
        memory_id UNINDEXED,
        content,
        summary,
        tags
    );
    CREATE TABLE IF NOT EXISTS memory_links (
        src_id  TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
        dst_id  TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
        PRIMARY KEY (src_id, dst_id)
    );
    CREATE TABLE IF NOT EXISTS session_diagnostics (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id   INTEGER REFERENCES sessions(session_id) ON DELETE CASCADE,
        kind         TEXT    NOT NULL,
        content      TEXT    NOT NULL,
        workflow_id  TEXT,
        task_id      TEXT,
        storage_format TEXT NOT NULL DEFAULT 'plaintext',
        created_at   TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    CREATE INDEX IF NOT EXISTS idx_session_diagnostics_session
        ON session_diagnostics(session_id);
    CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec USING vec0(
        memory_id TEXT PRIMARY KEY,
        -- distance_metric is a column-level option, not a separate constructor arg (no comma)
        embedding float[DIMS] distance_metric=L2
    );
    -- Canonical Episodic shape (amem003 REQ-001). Additive: the legacy statements above
    -- stay declared until the amem008 cutover, so the fence enumeration still resolves.
    CREATE TABLE IF NOT EXISTS episodic_events (
        event_id         TEXT PRIMARY KEY,
        event_type       TEXT NOT NULL CHECK (event_type IN ('failure', 'resolution', 'review_finding', 'investigation_result', 'work_result', 'decision_history')),
        resolution_state TEXT NOT NULL DEFAULT 'unresolved' CHECK (resolution_state IN ('unresolved', 'resolved', 'verified')),
        repository       TEXT NOT NULL DEFAULT '',
        branch           TEXT NOT NULL DEFAULT '',
        session_id       INTEGER,
        turn_id          TEXT,
        tool_call_id     TEXT,
        content          TEXT NOT NULL,
        summary          TEXT NOT NULL DEFAULT '',
        entities         TEXT NOT NULL DEFAULT '[]',
        recurrence       INTEGER NOT NULL DEFAULT 1 CHECK (recurrence >= 1),
        importance       REAL NOT NULL DEFAULT 0.5 CHECK (importance >= 0.0 AND importance <= 1.0),
        event_time       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    CREATE TABLE IF NOT EXISTS episodic_relations (
        source_event_id  TEXT NOT NULL REFERENCES episodic_events(event_id) ON DELETE CASCADE,
        target_event_id  TEXT NOT NULL REFERENCES episodic_events(event_id) ON DELETE CASCADE,
        relation_type    TEXT NOT NULL CHECK (relation_type IN ('duplicate_of', 'resolution_of', 'evidence_of')),
        created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        PRIMARY KEY (source_event_id, target_event_id)
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS episodic_events_fts USING fts5(
        event_id UNINDEXED,
        content,
        summary,
        entities,
        tokenize      = 'unicode61'
    );
    CREATE INDEX IF NOT EXISTS idx_episodic_events_type
        ON episodic_events(event_type);
    CREATE INDEX IF NOT EXISTS idx_episodic_events_repository
        ON episodic_events(repository);
    CREATE INDEX IF NOT EXISTS idx_episodic_events_branch
        ON episodic_events(branch);
    CREATE INDEX IF NOT EXISTS idx_episodic_events_event_time
        ON episodic_events(event_time);
    CREATE INDEX IF NOT EXISTS idx_episodic_events_session
        ON episodic_events(session_id);
    CREATE INDEX IF NOT EXISTS idx_episodic_events_turn
        ON episodic_events(turn_id);
    CREATE INDEX IF NOT EXISTS idx_episodic_events_tool_call
        ON episodic_events(tool_call_id);
    CREATE VIRTUAL TABLE IF NOT EXISTS episodic_events_vec USING vec0(
        event_id TEXT PRIMARY KEY,
        -- distance_metric is a column-level option, not a separate constructor arg (no comma)
        embedding float[DIMS] distance_metric=L2
    );
"""


def build_rag_schema_sql(dims: int) -> str:
    """Return DDL for rag.sqlite with the given embedding dimension."""
    return _RAG_SCHEMA_TEMPLATE.replace("DIMS", str(dims))


def build_session_schema_sql(dims: int) -> str:
    """Return DDL for session.sqlite with the given embedding dimension."""
    return _SESSION_SCHEMA_TEMPLATE.replace("DIMS", str(dims))


_WORKFLOW_SCHEMA: str = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS tasks (
    task_id          TEXT PRIMARY KEY,
    session_id       TEXT,
    workflow_id      TEXT,
    turn_number      INTEGER,
    workflow_version TEXT NOT NULL,
    -- status vocabulary mirrors agent/workflow/models.py TASK_STATUSES (tests/db pins equality)
    status           TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed', 'halted')),
    task_nonce       TEXT UNIQUE NOT NULL,
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS attempts (
    attempt_id   TEXT PRIMARY KEY,
    task_id      TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    stage_id     TEXT NOT NULL,
    -- status vocabulary mirrors agent/workflow/models.py ATTEMPT_STATUSES (tests/db pins equality)
    status       TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed')),
    started_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    ended_at     TEXT,
    error_msg    TEXT,
    error_kind   TEXT,
    error_detail TEXT,
    owner_id         TEXT NOT NULL CHECK (length(owner_id) > 0),
    lease_expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS processed_events (
    event_id    TEXT PRIMARY KEY,
    task_id     TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    stage_id    TEXT NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    workflow_id TEXT
);

CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id    TEXT PRIMARY KEY,
    task_id        TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    stage_id       TEXT NOT NULL,
    uri            TEXT NOT NULL,
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    workflow_id    TEXT,
    attempt_number INTEGER
);

-- Tool-call lifecycle table (toolexec001). Keyed on the opaque uuid7 logical
-- call id (the idempotency_key column is the only one of its name in the
-- workflow database; wftaskapi001 renamed the task-side column to task_nonce).
-- The state column carries the dispatch-intent vocabulary mirrored in
-- agent.workflow.models.TOOL_CALL_STATES.
-- This file is its single canonical definition; fresh-created databases are
-- the only databases the workflow layer accepts. args_hash is the field
-- replay-directive reconstruction reads from an interrupted row.
CREATE TABLE IF NOT EXISTS tool_call_state (
    idempotency_key TEXT PRIMARY KEY,
    task_id         TEXT NOT NULL,
    tool            TEXT NOT NULL,
    state           TEXT NOT NULL CHECK (state IN ('pending', 'dispatch_starting', 'dispatched', 'response_received', 'completed', 'failed', 'interrupted', 'outcome_unknown', 'reconciliation_required')),
    retry_class     TEXT NOT NULL,
    args_hash       TEXT NOT NULL,
    created_at      REAL NOT NULL,
    updated_at      REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tool_call_state_task_state
    ON tool_call_state(task_id, state);
"""


def build_workflow_schema_sql() -> str:
    """Return DDL for workflow.sqlite (metadata DB)."""
    return _WORKFLOW_SCHEMA
