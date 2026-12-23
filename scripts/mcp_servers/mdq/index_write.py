#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/index_write.py

Write-side SQL for the mdq indexer — one document's rows, replaced atomically.

Mirrors the delete helper in indexer.py: both are statement executors that never begin or commit a
transaction. Chunk ID generation and the token estimate that fill the chunk columns
live here too. The caller (mcp_servers.mdq.indexer) owns the connection and the
transaction (REQ-001): it opens the transaction, commits after the postcondition
check, rolls back on a sqlite3.Error, and closes the connection.

Dependency direction: index_write → models
Import from here:  from mcp_servers.mdq.index_write import write_document_chunks
"""

from __future__ import annotations

import hashlib
import sqlite3
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp_servers.mdq.mdq_models import ParsedSection
    from mcp_servers.mdq.mdq_service import MdqService


def generate_chunk_id(
    normalized_path: str, heading_path: str, ordinal: int, content_hash: str
) -> str:
    """Generate a stable chunk ID from normalized path, heading path, ordinal, and content hash.

    Stable across re-indexing of unchanged content. Uses | as delimiter to reduce
    collision risk with paths containing colons.
    normalized_path should be Path(path).resolve().as_posix().
    """
    return hashlib.sha256(
        f"{normalized_path}|{heading_path}|{ordinal}|{content_hash}".encode()
    ).hexdigest()


def compute_source_content_hash(path: Path) -> str:
    """Hash the source bytes as they are on disk (REQ-002).

    The refresh decision compares against this same definition, so the writer and the reader cannot
    drift apart.
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


def doc_id_for_path(path: Path) -> str:
    """Hash the path string as stored in `documents.doc_id` (REQ-001).

    Single definition of the doc_id rule (the sha256 of the stored path string):
    the writer, the postcondition reader, and the delete helper all derive from
    this function, so a rule change is a one-function edit. This is a hash
    definition, not a write.
    """
    return hashlib.sha256(str(path).encode()).hexdigest()


def _estimate_token_count(text: str) -> int:
    """Approximate token count via a chars-per-token-~4 heuristic.

    This is not an exact tokenizer count -- no live tokenizer endpoint is available
    inside mcp_servers/mdq without adding a new network dependency. Consistent in
    spirit with shared/token_estimation.py's own ratio-based approach, but without
    its chat-category/network dependencies.
    """
    return max(1, len(text) // 4)


def write_document_chunks(
    conn: sqlite3.Connection,
    service: MdqService,
    path: Path,
    sections: list[ParsedSection],
    tags_json: str,
) -> None:
    """Replace one document's rows inside the caller's transaction (REQ-001).

    This function executes statements only: it never begins or commits a transaction.
    The caller owns the connection and the transaction, commits after the postcondition
    check, and rolls back on a sqlite3.Error.
    """
    doc_id = doc_id_for_path(path)
    now = path.stat().st_mtime_ns
    indexed_at = time.time()
    normalized_path = path.resolve().as_posix()
    path_mtime_fingerprint = hashlib.sha256((str(path) + str(now)).encode()).hexdigest()
    # REQ-001: the source hash is the hash of the source bytes, so it is independent of
    # truncation and of the path/mtime fingerprint stored beside it.
    source_content_hash = compute_source_content_hash(path)

    # Delete old chunks and upsert document inside the caller's transaction
    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
    conn.execute(
        "INSERT OR REPLACE INTO documents (doc_id, source_path, mtime_ns, size_bytes, path_mtime_fingerprint, source_content_hash, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            doc_id,
            str(path),
            now,
            path.stat().st_size,
            path_mtime_fingerprint,
            source_content_hash,
            indexed_at,
        ),
    )

    for section in sections:
        original_content = section["content"]
        if len(original_content) > service.max_chunk_chars:
            section["content"] = original_content[: service.max_chunk_chars]
        stored_content = section["content"]
        # REQ-002: the section hash is the hash of the pre-truncation text, so it differs
        # from the stored hash exactly when truncation happened.
        section_content_hash = hashlib.sha256(original_content.encode()).hexdigest()
        content_hash = hashlib.sha256(stored_content.encode()).hexdigest()
        normalized_content = " ".join(stored_content.split())
        original_char_count = len(original_content)
        char_count = len(stored_content)
        is_truncated = 1 if char_count < original_char_count else 0
        token_count = _estimate_token_count(stored_content)
        chunk_id = generate_chunk_id(
            normalized_path,
            section.get("heading_path", ""),
            section.get("ordinal", 0),
            content_hash,
        )

        # Insert chunk with new schema
        conn.execute(
            "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, heading_path, heading_level, ordinal, content, normalized_content, start_line, end_line, char_count, original_char_count, is_truncated, token_count, section_content_hash, content_hash, tags_json, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                chunk_id,
                doc_id,
                str(path),
                section["heading"],
                section.get("heading_path", ""),
                section.get("heading_level", 0),
                section.get("ordinal", 0),
                stored_content,
                normalized_content,
                section["start_line"],
                section["end_line"],
                char_count,
                original_char_count,
                is_truncated,
                token_count,
                section_content_hash,
                content_hash,
                tags_json,
                indexed_at,
            ),
        )
