#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/indexer.py

Indexing logic for Markdown files — writes to SQLite documents/chunks tables.

The per-file decision lives in mcp_servers.mdq.index_decision: this module applies the decision
it is given and commits it, so a dry-run call can run the same decision without ever reaching a
writer here. The decision, path validation, and the deletion set are read from that module;
this one owns the connection, the tallies, and the transaction.

Dependency direction: indexer → index_decision, index_counters, index_scan,
index_state (index_state_key_for_path, path_from_index_state_key), index_write (doc_id_for_path), models, parser's caller contracts only
Import from here:  from mcp_servers.mdq.indexer import index_paths, refresh_paths
"""

from __future__ import annotations

import contextlib
import logging
import sqlite3
import time
from collections.abc import Awaitable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from shared.json_utils import dumps as _json_dumps

from mcp_servers.mdq.index_counters import (
    RefreshSummary,
    _all_files_failed,
    _all_files_failed_error,
    _excluded_lines,
    _PathTally,
    _tally_file_outcome,
    _tally_path_level,
    _tally_path_level_from_status,
)
from mcp_servers.mdq.index_decision import (
    WRITE_LABELS,
    FileDecision,
    _outcome_path,
    _validated_indexable_path,
    compute_dirs_to_scan,
    decide_file,
    plan_stale_keys,
)
from mcp_servers.mdq.index_scan import iter_indexable_files
from mcp_servers.mdq.index_state import (
    index_state_key_for_path,
    load_index_state,
    path_from_index_state_key,
)
from mcp_servers.mdq.index_write import doc_id_for_path, write_document_chunks
from mcp_servers.mdq.mdq_models import (
    FileOutcome,
    IndexPathsRequest,
    RefreshIndexRequest,
    outcome_text,
)
from mcp_servers.mdq.mdq_models_audit import IndexPathsMetadata

if TYPE_CHECKING:
    from mcp_servers.mdq.mdq_service import MdqService

__all__ = [
    "RefreshSummary",
    "delete_file_from_index",
    "index_paths",
    "refresh_paths",
]

logger = logging.getLogger(__name__)


def _rollback_quietly(conn: sqlite3.Connection) -> None:
    """Roll back an open transaction, ignoring a second failure."""
    with contextlib.suppress(sqlite3.Error):
        conn.execute("ROLLBACK")


def delete_file_from_index(
    service: MdqService, conn: sqlite3.Connection, path: Path
) -> None:
    """Remove a file's chunks and index_state records from the database."""
    doc_id = doc_id_for_path(path)
    # chunks_ad trigger fires automatically on DELETE — no manual FTS cleanup needed
    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
    conn.execute(
        "DELETE FROM index_state WHERE key = ?",
        (index_state_key_for_path(path),),
    )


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


def _write_decided_file(
    service: MdqService, conn: sqlite3.Connection, decision: FileDecision
) -> FileOutcome:
    """Commit one decision's write inside the transaction the caller owns (REQ-001).

    Runs only for the labels that mean "write this file", and reuses the parse result the
    decision already produced, so the file is read once. A failed postcondition check rolls back
    and reports failure, so state is never recorded for a partial write (REQ-006).
    """
    outcome_path = _outcome_path(service, decision.path)
    doc_id = doc_id_for_path(decision.path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        write_document_chunks(
            conn,
            service,
            decision.path,
            decision.sections or [],
            _json_dumps(decision.tags),
        )
        if decision.state_key is not None and decision.state_value is not None:
            conn.execute(
                "INSERT OR REPLACE INTO index_state (key, value) VALUES (?, ?)",
                (decision.state_key, decision.state_value),
            )
        if not _postconditions_ok(conn, doc_id, decision.state_key):
            _rollback_quietly(conn)
            logger.error("Postconditions not met for %s", decision.path)
            return FileOutcome(
                path=outcome_path, status="failed", reason_code="write_failure"
            )
        conn.commit()
    except sqlite3.Error as e:
        _rollback_quietly(conn)
        logger.error("Failed to write chunks for %s: %s", decision.path, e)
        return FileOutcome(
            path=outcome_path, status="failed", reason_code="write_failure"
        )

    return decision.outcome


async def _index_single_file(
    service: MdqService,
    path: Path,
    *,
    state_key: str | None = None,
    state_value: str | None = None,
    record_state: bool = False,
    decision: FileDecision | None = None,
) -> FileOutcome:
    """Index one Markdown file and report what actually happened to it.

    The DTO is the only signal the callers tally from, so every branch returns one instead
    of returning `None` and letting the caller read "no exception" as success (REQ-001).

    `decision` is the decision the caller already ran; when it has none, this call runs the
    decision itself, so a single-file call still re-authorizes and re-stats the file and reports
    one that disappeared or left the authorized roots between the scan and the read (REQ-005).
    Only the labels that mean "write this file" reach the transaction.

    This is the transaction owner for one file operation (REQ-001): the write it starts here
    begins the transaction, runs the statements, checks postconditions, and commits only when
    they hold. `state_key` and `state_value` are the pair the caller decided on: incremental mode
    compares the mtime it read before the call. `record_state` derives the same canonical pair
    from the decision's own stat, which is what forced mode uses (REQ-004).
    """
    conn = service._get_db_connection()
    try:
        chosen = decision or await decide_file(
            service,
            conn,
            path,
            state_key=state_key,
            state_value=state_value,
            record_state=record_state,
        )
        if chosen.label not in WRITE_LABELS:
            return chosen.outcome
        return _write_decided_file(service, conn, chosen)
    finally:
        conn.close()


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
    header = outcome_text(
        committed_files=tally.committed_files,
        discovered_files=tally.discovered_files,
        skipped_files=tally.skipped_files,
        failed_files=tally.failed_files,
        skipped_paths=tally.skipped,
        failed_paths=tally.failed,
    )
    return (
        "\n".join([header, *_excluded_lines(tally.excluded_paths)]),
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
        for path_str_key in plan_stale_keys(current_state, current_md_files, dir_path):
            file_path = path_from_index_state_key(path_str_key)
            if file_path is None:
                # Unreachable: plan_stale_keys only yields keys that passed
                # is_stale_index_key's prefix guard.
                continue
            # File was deleted — remove from index
            delete_file_from_index(service, conn, Path(file_path))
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
    """Decide one file, then write only when the decision says to.

    The decision is the shared one in `scripts/mcp_servers/mdq/index_decision.py`: the skip
    comparison is the recorded mtime, the size from the current stat, and the hash of the current
    bytes, so a same-mtime content change and a timestamp rollback both re-index (REQ-003). A skip
    or a per-file failure returns the decision's outcome and never reaches the writer.

    The index_state row and the in-memory copy move forward only on the `indexed` status,
    so a skipped or failed file keeps the mtime the index already recorded and the next run
    reads the file again (REQ-002). Both copies are updated only after a successful
    re-index, so a path listed twice in one request is indexed once and skipped the second
    time. The decision reads the file's current state after the scan that listed the file, so a
    file that disappeared in between is reported as a failed file instead of indexed (REQ-005).
    """
    decision = await decide_file(service, conn, file_path, current_state=current_state)
    if decision.label not in WRITE_LABELS:
        return decision.outcome

    outcome = await _index_single_file(service, file_path, decision=decision)
    if outcome.status != "indexed":
        return outcome

    # The state row commits in the same transaction as the document and chunk rows, after
    # the postcondition check, so the in-memory copy advances only for a committed file
    # (REQ-002).
    if decision.state_key is not None:
        current_state[decision.state_key] = str(decision.state_value)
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
        dirs_to_scan = compute_dirs_to_scan(req.paths)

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
            "excluded_paths": tally.excluded_paths,
        }
    finally:
        conn.close()
