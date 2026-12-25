#!/usr/bin/env python3
"""scripts/db/schema_sql.py

SQL DDL templates for rag.sqlite, session.sqlite, and workflow.sqlite schema creation.

Templates use DIMS placeholder that must be replaced with the actual embedding
dimension count before execution (done by build_rag_schema_sql(dims) /
build_session_schema_sql(dims), both defined below in this module).

Functions:
  build_rag_schema_sql(dims) — return DDL for rag.sqlite with given dimension
  build_session_schema_sql(dims, vector_enabled) — return DDL for session.sqlite with
    given dimension; vector_enabled=False omits the Episodic Vector table
  build_workflow_schema_sql() — return DDL for workflow.sqlite (metadata DB)
"""

import logging

from shared.episodic_values import (
    EVENT_TYPE_VALUES,
    RELATION_TYPE_VALUES,
    RESOLUTION_STATE_DEFAULT,
    RESOLUTION_STATE_VALUES,
)
from shared.vector_validation import get_embedding_dims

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
# (conversation history and episodic memory) is not re-derivable from an
# external source, so ADR-020 DD-09 requires the operator to export
# conversations with /session export before archiving and recreating the file.
# Episodic vocabularies come from shared/episodic_values (tests/db pins equality):
# the template carries the placeholder tokens EVENT_TYPES, RESOLUTION_STATES,
# RELATION_TYPES, and STATE_DEFAULT, substituted in build_session_schema_sql below.
# The comment stays outside the template string so the built DDL bytes are unchanged
# by the composition.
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
    CREATE INDEX IF NOT EXISTS idx_messages_session
        ON messages(session_id, message_id);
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
    -- Canonical Episodic shape (amem003 REQ-001).
    CREATE TABLE IF NOT EXISTS episodic_events (
        event_id         TEXT PRIMARY KEY,
        event_type       TEXT NOT NULL CHECK (event_type IN (EVENT_TYPES)),
        resolution_state TEXT NOT NULL DEFAULT STATE_DEFAULT CHECK (resolution_state IN (RESOLUTION_STATES)),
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
        relation_type    TEXT NOT NULL CHECK (relation_type IN (RELATION_TYPES)),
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
"""

# Episodic Vector table of session.sqlite; present only in the vector-enabled mode
# (ADR-008 DD-09, DD-24). It is appended to the session template so the enabled DDL
# stays byte-identical to the single-template form.
_SESSION_VECTOR_DDL: str = """\
    CREATE VIRTUAL TABLE IF NOT EXISTS episodic_events_vec USING vec0(
        event_id TEXT PRIMARY KEY,
        -- distance_metric is a column-level option, not a separate constructor arg (no comma)
        embedding float[DIMS] distance_metric=L2
    );
"""


def build_rag_schema_sql(dims: int) -> str:
    """Return DDL for rag.sqlite with the given embedding dimension."""
    return _RAG_SCHEMA_TEMPLATE.replace("DIMS", str(dims))


def _quoted_values(values: tuple[str, ...]) -> str:
    """Render a vocabulary tuple as the DDL IN-list form: 'a', 'b'."""
    return ", ".join(f"'{v}'" for v in values)


def build_session_schema_sql(dims: int, *, vector_enabled: bool = True) -> str:
    """Return DDL for session.sqlite with the given embedding dimension.

    `vector_enabled` selects the schema mode (`DbConfig.session_vector_enabled`): True
    includes the Episodic Vector table (the default, identical to the historical DDL),
    False omits it. FTS, canonical events and relations exist in both modes.
    """
    template = _SESSION_SCHEMA_TEMPLATE
    if vector_enabled:
        template += _SESSION_VECTOR_DDL
    return (
        template.replace("DIMS", str(dims))
        .replace("EVENT_TYPES", _quoted_values(EVENT_TYPE_VALUES))
        .replace("RESOLUTION_STATES", _quoted_values(RESOLUTION_STATE_VALUES))
        .replace("RELATION_TYPES", _quoted_values(RELATION_TYPE_VALUES))
        .replace("STATE_DEFAULT", _quoted_values((RESOLUTION_STATE_DEFAULT,)))
    )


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


def canonical_ddl(domain: str, *, vector_enabled: bool = True) -> str:
    """Return the canonical DDL of `rag`, `session` or `workflow`.

    `vector_enabled` is the session vector schema mode; it affects `session` only.
    Any other domain raises ValueError.
    """
    if domain == "rag":
        return build_rag_schema_sql(get_embedding_dims())
    if domain == "session":
        return build_session_schema_sql(
            get_embedding_dims(), vector_enabled=vector_enabled
        )
    if domain == "workflow":
        return build_workflow_schema_sql()
    raise ValueError(f"no canonical DDL for domain {domain!r}")
