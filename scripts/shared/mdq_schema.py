"""scripts/shared/mdq_schema.py — Canonical mdq DDL text and its schema identity.

The canonical DDL statements of the mdq store live here so the mdq schema entry
point (`mcp_servers.mdq.db_schema`) and the execution-snapshot builder
(`shared.execution_snapshot`) read the same source: the `shared-is-leaf` contract
forbids `shared` importing `mcp_servers`, so the text cannot stay in the mdq layer
(plan mdqmcp006 amendment, 2026-11-28). The shared-layer placement follows the same
shape as `shared/mcp_dedup_schema.py`, which owns its store's canonical DDL and
fingerprint there.

The module is a leaf: it holds statement text and the identity value, opens no
connection, performs no config discovery, and never executes DDL. Creation stays
`create_production_tables()` in the mdq layer, so this module is not a second
writer. Normalization is the shared fingerprint module's `normalize_ddl`, so the
identity hash and the stored-shape comparison use the same normalization.
"""

from __future__ import annotations

import hashlib

from shared.schema_fingerprint import normalize_ddl

_DOCUMENTS_DDL = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    source_path TEXT NOT NULL,
    mtime_ns INTEGER NOT NULL,
    size_bytes INTEGER NOT NULL,
    path_mtime_fingerprint TEXT NOT NULL,
    source_content_hash TEXT NOT NULL,
    indexed_at REAL NOT NULL
)
"""

_CHUNKS_DDL = """
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    source_path TEXT NOT NULL,
    heading TEXT NOT NULL,
    heading_path TEXT NOT NULL DEFAULT '',
    heading_level INTEGER NOT NULL DEFAULT 0,
    ordinal INTEGER NOT NULL DEFAULT 0,
    content TEXT NOT NULL,
    normalized_content TEXT NOT NULL DEFAULT '',
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    char_count INTEGER NOT NULL DEFAULT 0,
    original_char_count INTEGER NOT NULL DEFAULT 0,
    is_truncated INTEGER NOT NULL DEFAULT 0,
    token_count INTEGER,
    section_content_hash TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    tags_json TEXT,
    indexed_at REAL NOT NULL
)
"""

_CHUNKS_FTS_DDL = """
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    normalized_content,
    source_path,
    heading,
    heading_path,
    content_hash,
    content
)
"""

# FTS sync — triggers use rowid (chunks.rowid = implicit rowid of TEXT PK table).
_FTS_SYNC_TRIGGERS_DDL = (
    """
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks
BEGIN
    INSERT INTO chunks_fts(rowid, normalized_content, source_path, heading, heading_path, content_hash, content)
    VALUES (new.rowid, new.normalized_content, new.source_path, new.heading, new.heading_path, new.content_hash, new.content);
END
""",
    """
CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks
BEGIN
    DELETE FROM chunks_fts WHERE rowid = old.rowid;
END
""",
    """
CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks
BEGIN
    DELETE FROM chunks_fts WHERE rowid = old.rowid;
    INSERT INTO chunks_fts(rowid, normalized_content, source_path, heading, heading_path, content_hash, content)
    VALUES (new.rowid, new.normalized_content, new.source_path, new.heading, new.heading_path, new.content_hash, new.content);
END
""",
)

_INDEX_STATE_DDL = """
CREATE TABLE IF NOT EXISTS index_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
)
"""

# Single source of the mdq shape: executed on create by the mdq layer and passed to
# the fingerprint validator on open (the two can never drift apart).
MDQ_CREATE_STATEMENTS: tuple[str, ...] = (
    _DOCUMENTS_DDL,
    _CHUNKS_DDL,
    _CHUNKS_FTS_DDL,
    *_FTS_SYNC_TRIGGERS_DDL,
    _INDEX_STATE_DDL,
)

MDQ_CANONICAL_DDL = ";\n".join(MDQ_CREATE_STATEMENTS) + ";"

# The identity is the normalized canonical text, so formatting, comments, and line
# breaks do not change it; it changes only when the canonical shape changes (AC-2).
mdq_schema_id = hashlib.sha256(
    normalize_ddl(MDQ_CANONICAL_DDL).encode("utf-8")
).hexdigest()
