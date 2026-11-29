#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/indexer.py

Indexing logic for Markdown files — writes to SQLite documents/chunks tables.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import time
from collections.abc import Awaitable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from shared.json_utils import dumps as _json_dumps

from mcp_servers.audit import path_identifier
from mcp_servers.mdq.auth import authorize_path
from mcp_servers.mdq.index_counters import (
    RefreshSummary,
    _all_files_failed,
    _all_files_failed_error,
    _PathTally,
    _tally_file_outcome,
    _tally_path_level,
    _tally_path_level_from_status,
)
from mcp_servers.mdq.index_delete import delete_file_from_index
from mcp_servers.mdq.index_scan import iter_indexable_files
from mcp_servers.mdq.index_state import (
    is_stale_index_key,
    load_index_state,
    stored_document_snapshot,
)
from mcp_servers.mdq.index_write import (
    compute_source_content_hash,
    write_document_chunks,
)
from mcp_servers.mdq.mdq_models import (
    FileOutcome,
    IndexPathsMetadata,
    IndexPathsRequest,
    MdqAuthorizationError,
    ParseMarkdownRequest,
    RefreshIndexRequest,
    outcome_text,
)
from mcp_servers.mdq.parser import parse_markdown

if TYPE_CHECKING:
    from mcp_servers.mdq.mdq_service import MdqService

logger = logging.getLogger(__name__)

# One wording for "this requested path is not something the indexer can read", shared by
# index_paths() and both refresh modes so the same input reports the same way.
_NON_MARKDOWN_PATH_WARNING = "Skipping non-Markdown path: %s"


def _outcome_path(service: MdqService, path: Path) -> str:
    """Root-relative identifier for a DTO, so no absolute path enters an outcome record."""
    return path_identifier(str(path), service.allowed_dirs)


def _rollback_quietly(conn: sqlite3.Connection) -> None:
    """Roll back an open transaction, ignoring a second failure."""
    try:
        conn.execute("ROLLBACK")
    except sqlite3.Error:
        pass


def _row_count(conn: sqlite3.Connection, sql: str, params: tuple[object, ...]) -> int:
    """One COUNT(*) read inside the open transaction."""
    return int(conn.execute(sql, params).fetchone()[0])


def _postconditions_ok(
    conn: sqlite3.Connection, doc_id: str, state_key: str | None
) -> bool:
    """Row counts for the document, its chunks, the FTS5 rows, and the state row.

    The counts are read inside the open transaction before the commit, so a write that did
    not produce every row it claims is reported as a failure instead of committing partial
    rows (REQ-006).
    """
    if (
        _row_count(conn, "SELECT COUNT(*) FROM documents WHERE doc_id = ?", (doc_id,))
        != 1
    ):
        return False
    chunks = _row_count(conn, "SELECT COUNT(*) FROM chunks WHERE doc_id = ?", (doc_id,))
    if chunks == 0:
        return False
    fts_rows = _row_count(
        conn,
        "SELECT COUNT(*) FROM chunks_fts f JOIN chunks c ON c.rowid = f.rowid WHERE c.doc_id = ?",
        (doc_id,),
    )
    if fts_rows != chunks:
        return False
    if state_key is None:
        return True
    return (
        _row_count(conn, "SELECT COUNT(*) FROM index_state WHERE key = ?", (state_key,))
        == 1
    )


async def _index_single_file(
    service: MdqService,
    path: Path,
    *,
    state_key: str | None = None,
    state_value: str | None = None,
    record_state: bool = False,
) -> FileOutcome:
    """Index one Markdown file and report what actually happened to it.

    The DTO is the only signal the callers tally from, so every branch returns one instead
    of returning `None` and letting the caller read "no exception" as success (REQ-001).

    The path is re-authorized and re-statted here rather than trusting the earlier scan
    decision: a file that disappeared or left the authorized roots between the scan and the
    read is reported as a file outcome instead of being indexed (REQ-005).

    This is the transaction owner for one file operation (REQ-001): it begins the
    transaction, runs `write_document_chunks()` and the state insert as statements, checks
    postconditions, and commits only when they hold. A failed postcondition check rolls
    back and reports failure, so state is never recorded for a partial write (REQ-006).

    `state_key` and `state_value` are the pair the caller decided on: incremental mode
    compares the mtime it read before the call. `record_state` derives the same canonical
    pair from this call's own stat, which is what forced mode uses (REQ-004).
    """
    logger.info("Indexing file: %s", path)

    if not authorize_path(path, service.allowed_dirs):
        # The identifier is what an unauthorized path looks like in an outcome, so the
        # refusal text carries no absolute path either.
        raise MdqAuthorizationError(
            f"Access denied: {_outcome_path(service, path)} is outside allowed directories"
        )

    outcome_path = _outcome_path(service, path)

    try:
        current_stat = path.stat()
    except FileNotFoundError:
        logger.error("File disappeared before it could be read: %s", path)
        return FileOutcome(
            path=outcome_path, status="failed", reason_code="file_disappeared"
        )

    file_size = current_stat.st_size
    if record_state:
        # Forced mode records the same canonical pair incremental mode uses, so a forced
        # run followed by an incremental run reports no change (REQ-004).
        state_key = f"mtime:{path}"
        state_value = str(current_stat.st_mtime_ns)

    # The gate measures bytes on disk; character counts are a separate measure the DTO
    # carries, so a multi-byte file is not gated by its decoded length (REQ-004).
    if file_size > service.max_file_bytes:
        logger.warning(
            "Skipping %s: file size %d bytes exceeds max_file_bytes=%d",
            path,
            file_size,
            service.max_file_bytes,
        )
        return FileOutcome(
            path=outcome_path, status="skipped_size_limit", reason_code="size_limit"
        )

    try:
        sections, tags, frontmatter_warning = await parse_markdown(
            service, ParseMarkdownRequest(path=str(path))
        )
    except FileNotFoundError as e:
        logger.error("Failed to parse %s: %s", path, e)
        return FileOutcome(
            path=outcome_path, status="failed", reason_code="file_disappeared"
        )

    if not sections:
        logger.info("No sections found in %s", path)
        return FileOutcome(
            path=outcome_path,
            status="skipped_no_content",
            reason_code="no_content",
            **frontmatter_warning,
        )

    tags_json = _json_dumps(tags)
    doc_id = hashlib.sha256(str(path).encode()).hexdigest()

    conn = service._get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        write_document_chunks(conn, service, path, sections, tags_json)
        if state_key is not None:
            conn.execute(
                "INSERT OR REPLACE INTO index_state (key, value) VALUES (?, ?)",
                (state_key, state_value),
            )
        if not _postconditions_ok(conn, doc_id, state_key):
            _rollback_quietly(conn)
            logger.error("Postconditions not met for %s", path)
            return FileOutcome(
                path=outcome_path, status="failed", reason_code="write_failure"
            )
        conn.commit()
    except sqlite3.Error as e:
        _rollback_quietly(conn)
        logger.error("Failed to write chunks for %s: %s", path, e)
        return FileOutcome(
            path=outcome_path, status="failed", reason_code="write_failure"
        )
    finally:
        conn.close()

    return FileOutcome(path=outcome_path, status="indexed", **frontmatter_warning)


async def _index_single_file_path(
    service: MdqService,
    path: Path,
    tally: _PathTally,
    *,
    state_key: str | None = None,
    state_value: str | None = None,
    record_state: bool = False,
) -> list[FileOutcome]:
    """Index one file and tally it as a discovered file before the call is awaited.

    Counting the file before the call is what keeps a file whose call raises counted as a
    failed file instead of dropping out of the counts (AC-1). The state pair is passed to
    the transaction owner so the state row and the row writes commit together (REQ-002).
    """
    tally.discovered_files += 1
    try:
        outcome = await _index_single_file(
            service,
            path,
            state_key=state_key,
            state_value=state_value,
            record_state=record_state,
        )
    except Exception:
        # The call-side failure is recorded here so the caller that logs the path-level
        # failure does not have to know how many files were already visited.
        tally.failed_files += 1
        raise
    _tally_file_outcome(tally, outcome)
    return [outcome]


async def _index_directory(
    service: MdqService,
    path: Path,
    tally: _PathTally,
    *,
    record_state: bool = False,
) -> list[FileOutcome]:
    """Recursively index all indexable files under a directory, one DTO per file.

    Every discovered file is reported, including the ones that were skipped or failed, so
    a directory is counted as the files it produced rather than as one indexed path
    (REQ-003). A file whose call raises aborts the rest of this directory, which is the
    behavior the refresh-mode characterization pins.

    `record_state` is what forced mode uses to keep the canonical key for each file it
    indexes (REQ-004), derived from this call's own stat.
    """
    outcomes: list[FileOutcome] = []
    for child in iter_indexable_files(service, path):
        outcomes.extend(
            await _index_single_file_path(
                service, child, tally, record_state=record_state
            )
        )
    return outcomes


async def _tally_indexing(
    coro: Awaitable[Sequence[FileOutcome]], path_str: str, tally: _PathTally
) -> None:
    """Await one requested path's indexing call and roll its outcomes up per path.

    The file-level counters are tallied where each file is processed, so a call that raises
    partway through a directory keeps the counts of the files it already visited and
    records one failed path here.
    """
    try:
        outcomes = await coro
    except Exception as e:  # noqa: BLE001 — a single path's indexing failure must not abort the batch; record it and continue
        logger.error("Failed to index %s: %s", path_str, e)
        tally.failed += 1
        return
    _tally_path_level(tally, outcomes)


def _is_indexable_path(path: Path) -> bool:
    """True when the indexer can read this path: a Markdown file or a directory."""
    return (path.is_file() and path.suffix == ".md") or path.is_dir()


def _validated_indexable_path(
    service: MdqService, path_str: str, tally: _PathTally
) -> Path | None:
    """Return the path to process, or None when it is tallied as skipped.

    Shared by index_paths() and both refresh modes so the same input is counted the
    same way. A path outside allowed_dirs raises instead of being skipped: that is an
    authorization failure, not an indexable-path failure.
    """
    p = Path(path_str)
    if not p.exists():
        logger.warning("Path does not exist: %s", path_str)
        tally.skipped += 1
        return None
    if not authorize_path(p, service.allowed_dirs):
        raise MdqAuthorizationError(
            f"Access denied: {path_str} is outside allowed directories"
        )
    if not _is_indexable_path(p):
        logger.warning(_NON_MARKDOWN_PATH_WARNING, path_str)
        tally.skipped += 1
        return None
    return p


async def _index_one_path(
    service: MdqService, path_str: str, tally: _PathTally
) -> None:
    """Validate and index one requested path, tallying what it produced."""
    p = _validated_indexable_path(service, path_str, tally)
    if p is None:
        return
    coro = (
        _index_single_file_path(service, p, tally)
        if p.is_file()
        else _index_directory(service, p, tally)
    )
    await _tally_indexing(coro, path_str, tally)


async def index_paths(
    service: MdqService, req: IndexPathsRequest
) -> tuple[str, IndexPathsMetadata]:
    """Index a set of paths into the in-process SQLite DB.

    A run in which every file failed reports the tool error rather than a text the caller
    would read as a completed run (REQ-003).
    """
    logger.info("Indexing paths: %s", req.paths)
    t0 = time.perf_counter()
    tally = _PathTally()
    for path_str in req.paths:
        await _index_one_path(service, path_str, tally)
    if _all_files_failed(tally):
        raise _all_files_failed_error(tally)
    duration_ms = (time.perf_counter() - t0) * 1000
    return (
        outcome_text(
            committed_files=tally.committed_files,
            discovered_files=tally.discovered_files,
            skipped_files=tally.skipped_files,
            failed_files=tally.failed_files,
            skipped_paths=tally.skipped,
            failed_paths=tally.failed,
        ),
        IndexPathsMetadata(
            input_path_count=len(req.paths),
            indexed_count=tally.indexed,
            skipped_count=tally.skipped,
            failed_count=tally.failed,
            discovered_file_count=tally.discovered_files,
            committed_file_count=tally.committed_files,
            skipped_file_count=tally.skipped_files,
            failed_file_count=tally.failed_files,
            duration_ms=duration_ms,
        ),
    )


def _compute_dirs_to_scan(paths: list[str]) -> set[Path]:
    """Determine which directories to scan for deletion detection."""
    dirs_to_scan: set[Path] = set()
    for path_str in paths:
        p = Path(path_str)
        if p.is_dir():
            dirs_to_scan.add(p)
        elif p.is_file():
            dirs_to_scan.add(p.parent)
    return dirs_to_scan


def _delete_stale_entries(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    dir_path: Path,
    tally: _PathTally,
) -> None:
    """Delete index entries for files under dir_path that are no longer on disk.

    tally.deleted counts what was removed. A failure partway through the directory keeps
    what it already removed and records one tally.failed, so a caller can tell "nothing
    was deleted" apart from "the scan did not run". Keeping that behavior means this caller
    commits each file's delete: `delete_file_from_index()` executes statements only (REQ-001).
    """
    try:
        current_md_files = {str(f) for f in iter_indexable_files(service, dir_path)}
        for path_str_key in list(current_state):
            if not is_stale_index_key(path_str_key, current_md_files, dir_path):
                continue
            # File was deleted — remove from index
            delete_file_from_index(service, conn, Path(path_str_key[6:]))
            conn.commit()
            tally.deleted += 1
    except Exception as e:  # noqa: BLE001 — a single directory's deletion scan failure must not abort the rest of the refresh
        logger.error("Failed to scan for deleted files in %s: %s", dir_path, e)
        tally.failed += 1


def _detect_deleted_files(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    dirs_to_scan: set[Path],
    tally: _PathTally,
) -> None:
    """Detect files removed from the filesystem and delete their index entries.

    Each directory is scanned independently, so one directory's failure does not stop the
    others.
    """
    for dir_path in dirs_to_scan:
        _delete_stale_entries(service, conn, current_state, dir_path, tally)


async def _reindex_forced(
    service: MdqService, path: Path, path_str: str, tally: _PathTally
) -> list[FileOutcome]:
    """Force mode: re-index one path regardless of index_state.

    Callers gate on _validated_indexable_path(), so path is a Markdown file or a
    directory here. Both modes report files as the unit: the returned list is one entry
    per file the path produced, with its status (REQ-003).

    Forced refresh records `index_state` for each file it indexes (REQ-004), using the same
    canonical key and value form as incremental mode, so a forced run followed by an
    incremental run reports no change.
    """
    if path.is_file():
        return await _index_single_file_path(service, path, tally, record_state=True)
    outcomes = await _index_directory(service, path, tally, record_state=True)
    if not outcomes:
        logger.info("No indexable files found in directory: %s", path_str)
    return outcomes


async def _reindex_forced_path(
    service: MdqService, path: Path, path_str: str, tally: _PathTally
) -> None:
    """Force mode for one requested path."""
    try:
        outcomes = await _reindex_forced(service, path, path_str, tally)
    except Exception as e:  # noqa: BLE001 — a single path's forced re-index failure must not abort the batch; record it and continue
        logger.error("Failed to index %s: %s", path_str, e)
        tally.failed += 1
        return
    for outcome in outcomes:
        _tally_path_level_from_status(tally, outcome)


async def _refresh_changed_file(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    file_path: Path,
) -> FileOutcome:
    """Re-index one file and advance index_state only when the write committed.

    The skip decision compares the recorded mtime with the current mtime, size, and source hash, so
    a same-mtime content change and a timestamp rollback both re-index (REQ-003).

    The index_state row and the in-memory copy move forward only on the `indexed` status,
    so a skipped or failed file keeps the mtime the index already recorded and the next run
    reads the file again (REQ-002). Both copies are updated only after a successful
    re-index, so a path listed twice in one request is indexed once and skipped the second
    time. The mtime is read here, after the scan that listed the file, so a file that
    disappeared in between is reported as a failed file instead of indexed (REQ-005).
    """
    outcome_path = _outcome_path(service, file_path)
    state_key = f"mtime:{str(file_path)}"
    try:
        current_stat = file_path.stat()
    except FileNotFoundError:
        logger.error("File disappeared before it could be refreshed: %s", file_path)
        return FileOutcome(
            path=outcome_path, status="failed", reason_code="file_disappeared"
        )

    current_mtime = str(current_stat.st_mtime_ns)
    stored = stored_document_snapshot(conn, file_path)
    # The three factors are the recorded mtime, the size from the current stat, and the hash of the
    # current bytes, compared with the row the writer stored for the same path.
    if (
        stored is not None
        and current_state.get(state_key) == current_mtime
        and stored[0] == current_stat.st_size
        and stored[1] == compute_source_content_hash(file_path)
    ):
        return FileOutcome(
            path=outcome_path, status="skipped_unchanged", reason_code="unchanged"
        )

    outcome = await _index_single_file(
        service, file_path, state_key=state_key, state_value=current_mtime
    )
    if outcome.status != "indexed":
        return outcome

    # The state row commits in the same transaction as the document and chunk rows, after
    # the postcondition check, so the in-memory copy advances only for a committed file
    # (REQ-002).
    current_state[state_key] = current_mtime
    return outcome


async def _refresh_file_path(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    path: Path,
    path_str: str,
    tally: _PathTally,
) -> None:
    """Incremental mode for one Markdown file."""
    tally.discovered_files += 1
    try:
        outcome = await _refresh_changed_file(service, conn, current_state, path)
    except Exception as e:  # noqa: BLE001 — a single file's incremental refresh failure must not abort the batch; record it and continue
        logger.error("Failed to refresh %s: %s", path_str, e)
        tally.failed += 1
        tally.failed_files += 1
        return
    _tally_file_outcome(tally, outcome)
    _tally_path_level_from_status(tally, outcome)


async def _refresh_directory_path(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    path: Path,
    path_str: str,
    tally: _PathTally,
) -> None:
    """Incremental mode for one directory: every indexable file under it.

    The try/except wraps the whole loop, so a failure on one file stops the remaining
    files in this directory while keeping the counts already recorded for them.
    """
    try:
        for md_file in iter_indexable_files(service, path):
            tally.discovered_files += 1
            try:
                outcome = await _refresh_changed_file(
                    service, conn, current_state, md_file
                )
            except Exception:
                # The file that raised is one failed file; the path-level failure is
                # recorded by the handler below.
                tally.failed_files += 1
                raise
            _tally_file_outcome(tally, outcome)
            _tally_path_level_from_status(tally, outcome)
    except Exception as e:  # noqa: BLE001 — a single directory's incremental refresh failure must not abort the batch; record it and continue
        logger.error("Failed to refresh directory %s: %s", path_str, e)
        tally.failed += 1


async def _refresh_one_path(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    path_str: str,
    *,
    force: bool,
    tally: _PathTally,
) -> None:
    """Validate and refresh one requested path.

    A path that does not exist, or that is neither a Markdown file nor a directory, is
    counted as skipped in both modes, the same way index_paths() counts it: both modes
    go through _validated_indexable_path().
    """
    p = _validated_indexable_path(service, path_str, tally)
    if p is None:
        return
    if force:
        await _reindex_forced_path(service, p, path_str, tally)
    elif p.is_file():
        await _refresh_file_path(service, conn, current_state, p, path_str, tally)
    else:
        await _refresh_directory_path(service, conn, current_state, p, path_str, tally)


async def refresh_paths(
    service: MdqService, req: RefreshIndexRequest
) -> RefreshSummary:
    """Incrementally refresh the index for a set of paths.

    Returns structured summary with the path-level counters, the file-level counters, and
    elapsed_seconds. A run in which every file failed reports the tool error rather than a
    summary the caller would read as a completed run (REQ-003).
    """
    start = time.time()
    tally = _PathTally()

    conn = service._get_db_connection()
    try:
        # Load current index_state records for tracking
        current_state = load_index_state(conn)

        # Determine which directories to scan for deletion detection
        dirs_to_scan = _compute_dirs_to_scan(req.paths)

        # Index or skip each requested path
        for path_str in req.paths:
            await _refresh_one_path(
                service, conn, current_state, path_str, force=req.force, tally=tally
            )

        # Detect deleted files within scanned directories
        _detect_deleted_files(service, conn, current_state, dirs_to_scan, tally)

        if _all_files_failed(tally):
            raise _all_files_failed_error(tally)

        elapsed = time.time() - start
        return {
            "indexed_count": tally.indexed,
            "skipped_count": tally.skipped,
            "deleted_count": tally.deleted,
            "failed_count": tally.failed,
            "discovered_file_count": tally.discovered_files,
            "committed_file_count": tally.committed_files,
            "skipped_file_count": tally.skipped_files,
            "failed_file_count": tally.failed_files,
            "unchanged_file_count": tally.unchanged_files,
            "elapsed_seconds": round(elapsed, 3),
        }
    finally:
        conn.close()
