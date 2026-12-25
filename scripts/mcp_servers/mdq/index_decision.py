#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/index_decision.py

Per-file decision for the mdq indexer — what one file would do, decided from the recorded
`index_state` and the file as it is on disk, plus the decision-only run a dry call uses.

Split out of mcp_servers.mdq.indexer: the indexer owns connections, tallies and the
transaction that applies a decision; this module owns the decision and the decision-only run,
and writes nothing. The execution path calls `decide_file()` and then mutates; a preview call
calls `decide_file()` only, so the planned counts are the same decision execution makes rather
than a second counting implementation (REQ-004). The preview path opens no write transaction
and never reaches a writer.

Action labels: `add` (absent from `index_state`), `update` (present with a changed mtime),
`skip` (the recorded mtime, size and hash match), `delete` (a recorded file is no longer
discovered), `failure` (a per-file failure). `warning` is the overlay the label vocabulary
also names: a file that would write with a parser warning is counted both as its label and as
a warning, because the closed status set counts it as the write or skip its status names.

Planned counts name discovered files; the path-level counters keep the unit the shared tally
uses, so a requested path that produced no file is counted at the path level only. The
in-memory state copy advances for a planned write so a path listed twice in one request is
counted once, as execution counts it after its first commit; nothing is written.

Dependency direction: index_decision → models, auth, parser, index_state, index_scan,
index_counters, and `compute_source_content_hash()` from index_write (a hash definition, not a
write). It calls no writer and opens no transaction.
Import from here:  from mcp_servers.mdq.index_decision import DECISION_LABELS, WRITE_LABELS, FileDecision, decide_file, plan_stale_keys, compute_dirs_to_scan, planned_lines, planned_result, preview_index_paths, preview_refresh_paths, _outcome_path, _validated_indexable_path
"""

from __future__ import annotations

import logging
import os
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from mcp_servers.audit import path_identifier
from mcp_servers.mdq.auth import authorize_path
from mcp_servers.mdq.index_counters import (
    _excluded_lines,
    _PathTallyShape,
    _PlannedTally,
    _tally_planned_decision,
)
from mcp_servers.mdq.index_scan import (
    is_excluded,
    is_included,
    iter_indexable_files,
)
from mcp_servers.mdq.index_state import (
    index_state_key_for_path,
    is_stale_index_key,
    load_index_state,
    stored_document_snapshot,
)
from mcp_servers.mdq.index_write import compute_source_content_hash
from mcp_servers.mdq.mdq_models import (
    FileOutcome,
    IndexPathsRequest,
    MdqAuthorizationError,
    ParsedSection,
    ParseMarkdownRequest,
    RefreshIndexRequest,
    outcome_text,
)
from mcp_servers.mdq.mdq_models_audit import PlannedOutcomeMetadata
from mcp_servers.mdq.parser import parse_markdown

if TYPE_CHECKING:
    from mcp_servers.mdq.mdq_service import MdqService

logger = logging.getLogger(__name__)

DECISION_LABELS: frozenset[str] = frozenset(
    {"add", "update", "skip", "delete", "warning", "failure"}
)

# The labels that mean "this file would be written", so the writer runs only for them.
WRITE_LABELS: frozenset[str] = frozenset({"add", "update"})

_NON_MARKDOWN_PATH_WARNING = "Skipping non-Markdown path: %s"

# A bounded sample, so a large path list does not expand the approval prompt past the display
# layer's 300-character ceiling (scripts/agent/tool_result_formatter.py).
REPRESENTATIVE_PATH_LIMIT = 10


@dataclass(frozen=True, slots=True)
class FileDecision:
    """What one file's decision says, and the parse result a writer would reuse.

    `label` is the action, `outcome` is the DTO shape the same decision reports in execution,
    and `sections` and `tags` carry the parse result so the execution path does not read the
    file a second time. `state_key` and `state_value` are the pair the writer would record.
    """

    label: str
    outcome: FileOutcome
    path: Path
    state_key: str | None = None
    state_value: str | None = None
    sections: list[ParsedSection] | None = None
    tags: list[str] = field(default_factory=list)


def _outcome_path(service: MdqService, path: Path) -> str:
    """Root-relative identifier for a DTO, so no absolute path enters an outcome record."""
    return path_identifier(str(path), service.allowed_dirs)


def _is_indexable_path(path: Path) -> bool:
    """True when the indexer can read this path: a Markdown file or a directory."""
    return (path.is_file() and path.suffix == ".md") or path.is_dir()


def _validated_indexable_path(
    service: MdqService, path_str: str, tally: _PathTallyShape
) -> Path | None:
    """Return the canonical path to process, or None when it is tallied as skipped.

    Every spelling of one file is resolved here, so the writer stores one `source_path`
    and one state key for it.

    Shared by the executed run and the decision-only run so the same input is counted the same
    way. A path outside allowed_dirs raises instead of being skipped: that is an authorization
    failure, not an indexable-path failure.
    """
    p = Path(path_str)
    # Authorization precedes the existence test, so the answer for a path outside the
    # allowed roots does not reveal whether it exists.
    if not authorize_path(p, service.allowed_dirs):
        raise MdqAuthorizationError(
            f"Access denied: {path_str} is outside allowed directories"
        )
    if not p.exists():
        logger.warning("Path does not exist: %s", path_str)
        tally.skipped += 1
        return None
    if not _is_indexable_path(p):
        logger.warning(_NON_MARKDOWN_PATH_WARNING, path_str)
        tally.skipped += 1
        return None
    resolved = p.resolve()
    if resolved.is_file() and is_excluded(service, resolved):
        logger.warning("Skipping path excluded by exclude_globs: %s", path_str)
        tally.skipped += 1
        tally.excluded_paths.append(_outcome_path(service, resolved))
        return None
    if resolved.is_file() and not is_included(service, resolved):
        logger.warning("Skipping path not matched by include_globs: %s", path_str)
        tally.skipped += 1
        return None
    return resolved


def _is_unchanged(
    conn: sqlite3.Connection,
    path: Path,
    recorded_mtime: str | None,
    current_stat: os.stat_result,
) -> bool:
    """Whether the file matches what the writer stored for the path.

    The three factors are the recorded mtime, the size from the current stat, and the
    hash of the current bytes.
    """
    stored = stored_document_snapshot(conn, path)
    return (
        stored is not None
        and recorded_mtime == str(current_stat.st_mtime_ns)
        and stored[0] == current_stat.st_size
        and stored[1] == compute_source_content_hash(path)
    )


async def decide_file(
    service: MdqService,
    conn: sqlite3.Connection,
    path: Path,
    *,
    current_state: dict[str, str] | None = None,
    state_key: str | None = None,
    state_value: str | None = None,
    record_state: bool = False,
) -> FileDecision:
    """Decide what one file would do, reading only the recorded state and the file itself.

    The skip comparison is the recorded mtime, the size on disk, and the source hash — the same
    three factors the refresh decision uses (REQ-003). `current_state` is None when the caller
    has no recorded-state view, which is what forced mode and a single-file call use. This
    function opens no transaction and calls no writer, so the preview path and the execution
    path read the same decision (REQ-004).
    """
    logger.info("Deciding file: %s", path)

    if not authorize_path(path, service.allowed_dirs):
        # The identifier is what an unauthorized path looks like in an outcome, so the refusal
        # text carries no absolute path either.
        raise MdqAuthorizationError(
            f"Access denied: {_outcome_path(service, path)} is outside allowed directories"
        )

    outcome_path = _outcome_path(service, path)

    try:
        current_stat = path.stat()
    except FileNotFoundError:
        logger.error("File disappeared before it could be read: %s", path)
        return FileDecision(
            label="failure",
            outcome=FileOutcome(
                path=outcome_path, status="failed", reason_code="file_disappeared"
            ),
            path=path,
        )

    current_mtime = str(current_stat.st_mtime_ns)
    if record_state:
        # Forced mode records the same canonical pair incremental mode uses, so a forced run
        # followed by an incremental run reports no change (REQ-004).
        state_key = index_state_key_for_path(path)
        state_value = current_mtime
    else:
        state_key = index_state_key_for_path(path)
        # A caller that passes no pair is recording the canonical mtime pair for this file, so
        # the value is never None when the writer inserts the state row.
        if state_value is None:
            state_value = current_mtime
        if current_state is not None:
            if _is_unchanged(conn, path, current_state.get(state_key), current_stat):
                return FileDecision(
                    label="skip",
                    outcome=FileOutcome(
                        path=outcome_path,
                        status="skipped_unchanged",
                        reason_code="unchanged",
                    ),
                    path=path,
                    state_key=state_key,
                    state_value=current_mtime,
                )
            state_value = current_mtime

    # The gate measures bytes on disk; character counts are a separate measure the DTO carries,
    # so a multi-byte file is not gated by its decoded length (REQ-004).
    if current_stat.st_size > service.max_file_bytes:
        logger.warning(
            "Skipping %s: file size %d bytes exceeds max_file_bytes=%d",
            path,
            current_stat.st_size,
            service.max_file_bytes,
        )
        return FileDecision(
            label="skip",
            outcome=FileOutcome(
                path=outcome_path, status="skipped_size_limit", reason_code="size_limit"
            ),
            path=path,
            state_key=state_key,
            state_value=state_value,
        )

    try:
        sections, tags, frontmatter_warning = await parse_markdown(
            service, ParseMarkdownRequest(path=str(path))
        )
    except FileNotFoundError as e:
        logger.error("Failed to parse %s: %s", path, e)
        return FileDecision(
            label="failure",
            outcome=FileOutcome(
                path=outcome_path, status="failed", reason_code="file_disappeared"
            ),
            path=path,
            state_key=state_key,
            state_value=state_value,
        )

    if not sections:
        logger.info("No sections found in %s", path)
        return FileDecision(
            label="skip",
            outcome=FileOutcome(
                path=outcome_path,
                status="skipped_no_content",
                reason_code="no_content",
                **frontmatter_warning,
            ),
            path=path,
            state_key=state_key,
            state_value=state_value,
            sections=[],
            tags=tags,
        )

    present = current_state is not None and state_key in current_state
    return FileDecision(
        label="update" if present else "add",
        outcome=FileOutcome(path=outcome_path, status="indexed", **frontmatter_warning),
        path=path,
        state_key=state_key,
        state_value=state_value,
        sections=sections,
        tags=tags,
    )


def plan_stale_keys(
    current_state: dict[str, str], discovered_files: set[str], dir_path: Path
) -> list[str]:
    """The recorded keys under dir_path whose files are no longer discovered.

    The caller supplies the discovered set so the scan stays with the module that owns it. This
    is the set the execution branch deletes from and the decision-only branch only counts.
    """
    return [
        key
        for key in current_state
        if is_stale_index_key(key, discovered_files, dir_path)
    ]


def compute_dirs_to_scan(paths: list[str]) -> set[Path]:
    """Determine which directories to scan for deletion detection."""
    dirs_to_scan: set[Path] = set()
    for path_str in paths:
        p = Path(path_str).resolve()
        if p.is_dir():
            dirs_to_scan.add(p)
        elif p.is_file():
            dirs_to_scan.add(p.parent)
    return dirs_to_scan


def _representative_paths(service: MdqService, paths: Sequence[str]) -> list[str]:
    """The bounded sample of requested paths the display layer can show without the full dump.

    Root-relative identifiers, the same form an outcome record carries, so no absolute path
    enters the metadata.
    """
    return [_outcome_path(service, Path(p)) for p in paths[:REPRESENTATIVE_PATH_LIMIT]]


def planned_lines(
    service: MdqService, tally: _PlannedTally, paths: Sequence[str], sample: list[str]
) -> list[str]:
    """Render one decision-only run as status lines, naming each count as planned.

    The header is the same outcome text the executed run derives from its counters, so the
    display vocabulary is not extended; the lines below it say the numbers are what the run
    planned, not what it wrote. Planned work is what the run would write or delete, so a refresh
    that planned only deletions still reads as completed work, as the executed refresh counts it.
    `sample` is the bounded representative paths the display layer can show without the full
    argument dump.
    """
    header = outcome_text(
        committed_files=tally.add_files + tally.update_files + tally.delete_files,
        discovered_files=tally.discovered_files,
        skipped_files=tally.skip_files,
        failed_files=tally.failed_files,
        skipped_paths=0,
        failed_paths=0,
    )
    return [
        header,
        "  Planned counts, not executed:",
        *_excluded_lines(tally.excluded_paths),
        f"  Planned paths: {tally.path_count}",
        f"  Planned add: {tally.add_files}",
        f"  Planned update: {tally.update_files}",
        f"  Planned delete: {tally.delete_files}",
        f"  Planned skip: {tally.skip_files}",
        f"  Planned warning: {tally.warning_files}",
        f"  Planned failure: {tally.failed_files}",
        f"  Files discovered: {tally.discovered_files}",
        f"  Representative paths: {', '.join(sample) if sample else 'none'}",
    ]


def planned_result(
    service: MdqService, tally: _PlannedTally, paths: Sequence[str]
) -> tuple[str, PlannedOutcomeMetadata]:
    """The text and metadata one decision-only run reports, from the same tally.

    The planned counters are the file-level counters the model names (discovered files); the
    path-level counters exist on the tally but have no field in the model, so a requested path
    that produced no file is not reported in the metadata record.
    """
    sample = _representative_paths(service, paths)
    metadata: PlannedOutcomeMetadata = {
        "planned_path_count": tally.path_count,
        "planned_discovered_count": tally.discovered_files,
        "planned_add_count": tally.add_files,
        "planned_update_count": tally.update_files,
        "planned_delete_count": tally.delete_files,
        "planned_skip_count": tally.skip_files,
        "planned_warning_count": tally.warning_files,
        "planned_failed_count": tally.failed_files,
        "representative_paths": sample,
    }
    return "\n".join(planned_lines(service, tally, paths, sample)), metadata


async def _plan_one_path(
    service: MdqService,
    conn: sqlite3.Connection,
    current_state: dict[str, str],
    path_str: str,
    *,
    force: bool,
    tally: _PlannedTally,
) -> None:
    """Run the decision for one requested path and count what it planned.

    The in-memory state copy advances for a planned write, so a path listed twice in one request
    counts once — the same decision execution makes after its first commit. Nothing is written.
    """
    p = _validated_indexable_path(service, path_str, tally)
    if p is None:
        return
    try:
        files = [p] if p.is_file() else iter_indexable_files(service, p)
        for file_path in files:
            decision = await decide_file(
                service,
                conn,
                file_path,
                current_state=current_state,
                record_state=force,
            )
            _tally_planned_decision(
                tally, decision.label, decision.outcome.warning_codes
            )
            if decision.label in WRITE_LABELS and decision.state_key is not None:
                current_state[decision.state_key] = str(decision.state_value)
    except MdqAuthorizationError:
        # A denial stops the run before any decision output, as it does in execution.
        raise
    except Exception as e:  # noqa: BLE001 — one path's decision failure must not abort the rest of the preview, as in execution
        logger.error("Failed to plan %s: %s", path_str, e)
        tally.failed += 1


def _plan_deletions(
    service: MdqService,
    current_state: dict[str, str],
    dirs_to_scan: set[Path],
    tally: _PlannedTally,
) -> None:
    """Count the recorded entries whose files are gone, deleting nothing.

    Each directory is planned independently, so one directory's scan failure does not stop the
    others — the same per-directory boundary execution keeps.
    """
    for dir_path in dirs_to_scan:
        try:
            discovered = {str(f) for f in iter_indexable_files(service, dir_path)}
            tally.delete_files += len(
                plan_stale_keys(current_state, discovered, dir_path)
            )
        except Exception as e:  # noqa: BLE001 — one directory's deletion scan failure must not abort the rest of the preview
            logger.error("Failed to scan for deleted files in %s: %s", dir_path, e)
            tally.failed += 1


async def preview_index_paths(
    service: MdqService, req: IndexPathsRequest
) -> tuple[str, PlannedOutcomeMetadata]:
    """Plan one index run: discovery, authorization, and the decision for every file, no write."""
    logger.info("Planning paths: %s", req.paths)
    tally = _PlannedTally(path_count=len(req.paths))
    conn = service._get_db_connection()
    try:
        current_state = load_index_state(conn)
        for path_str in req.paths:
            await _plan_one_path(
                service, conn, current_state, path_str, force=False, tally=tally
            )
        return planned_result(service, tally, req.paths)
    finally:
        conn.close()


async def preview_refresh_paths(
    service: MdqService, req: RefreshIndexRequest
) -> tuple[str, PlannedOutcomeMetadata]:
    """Plan one refresh run: the decision per discovered file plus the planned deletions."""
    logger.info("Planning refresh: %s", req.paths)
    tally = _PlannedTally(path_count=len(req.paths))
    conn = service._get_db_connection()
    try:
        current_state = load_index_state(conn)
        for path_str in req.paths:
            await _plan_one_path(
                service, conn, current_state, path_str, force=req.force, tally=tally
            )
        _plan_deletions(service, current_state, compute_dirs_to_scan(req.paths), tally)
        return planned_result(service, tally, req.paths)
    finally:
        conn.close()
