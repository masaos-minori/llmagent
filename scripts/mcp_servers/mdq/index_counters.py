#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/index_counters.py

Counters for the mdq indexer — the tally one run accumulates, the summary it returns, and
the two counting decisions the entry points read.

Split out of mcp_servers.mdq.indexer: the indexer owns connections, transactions and the
index/refresh flow; this module owns only counting, so it reads no database and writes
nothing.

Dependency direction: index_counters → none at runtime
Import from here:  from mcp_servers.mdq.index_counters import RefreshSummary, _PathTally, _PlannedTally, _PathTallyShape, _excluded_lines, _tally_file_outcome, _tally_path_level, _tally_path_level_from_status, _tally_planned_decision, _all_files_failed, _all_files_failed_error
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from typing import Protocol, TypedDict

from mcp_servers.mdq.mdq_models import FileOutcome, MdqServiceError


class RefreshSummary(TypedDict):
    """Summary of an incremental index refresh operation.

    The original keys keep the meaning they have today; the four file-level keys name the
    unit a directory actually produces, so the same run reports the same file counts in
    both refresh modes (REQ-003). unchanged_file_count is the part of skipped_file_count
    that a refresh found unchanged, which is completed work rather than a skip to report.
    """

    indexed_count: int
    skipped_count: int
    deleted_count: int
    failed_count: int
    discovered_file_count: int
    committed_file_count: int
    skipped_file_count: int
    failed_file_count: int
    unchanged_file_count: int
    elapsed_seconds: float
    excluded_paths: list[str]


@dataclasses.dataclass
class _PathTally:
    """Mutable counters for one index_paths() or refresh_paths() run.

    The first four counters keep the meaning the audit surface already reports (UNK-06);
    the four file-level counters count files, not paths. They update as each path is
    processed, so a failure partway through a directory keeps the counts already recorded.
    deleted is only ever incremented by refresh_paths(), as deleted_count.
    """

    indexed: int = 0
    skipped: int = 0
    failed: int = 0
    deleted: int = 0
    discovered_files: int = 0
    committed_files: int = 0
    skipped_files: int = 0
    failed_files: int = 0
    unchanged_files: int = 0
    excluded_paths: list[str] = dataclasses.field(default_factory=list)


class _PathTallyShape(Protocol):
    """The path-level counters the shared path validation reads from either tally shape.

    _PathTally and _PlannedTally both satisfy it, so _validated_indexable_path() counts a
    skipped or failed requested path the same way for an executed run and a decision-only run.
    """

    skipped: int
    failed: int
    excluded_paths: list[str]


@dataclasses.dataclass
class _PlannedTally:
    """Mutable counters for one decision-only (dry-run) run, the same tally shape as _PathTally.

    The planned fields name discovered files: add and update are the files the decision would
    write, skip and failure are the files it would not, and delete is the recorded entries whose
    files are gone. `warning` is an overlay count, so a file that would write with a parser
    warning is counted both under its label and here, which is how the executed DTO reports it.
    """

    path_count: int = 0
    skipped: int = 0
    failed: int = 0
    discovered_files: int = 0
    add_files: int = 0
    update_files: int = 0
    delete_files: int = 0
    skip_files: int = 0
    warning_files: int = 0
    failed_files: int = 0
    excluded_paths: list[str] = dataclasses.field(default_factory=list)


# Bounds the reply so a long path list does not flood it.
_EXCLUDED_SAMPLE_LIMIT = 10


def _excluded_lines(excluded_paths: Sequence[str]) -> list[str]:
    """The reply line naming the requested files that exclude_globs refused, if any."""
    if not excluded_paths:
        return []
    shown = ", ".join(excluded_paths[:_EXCLUDED_SAMPLE_LIMIT])
    hidden = len(excluded_paths) - _EXCLUDED_SAMPLE_LIMIT
    more = f" (+{hidden} more)" if hidden > 0 else ""
    return [f"  Excluded by exclude_globs, not indexed: {shown}{more}"]


def _tally_planned_decision(
    tally: _PlannedTally, label: str, warning_codes: Sequence[str]
) -> None:
    """Count one decision under the planned field its label names.

    `warning` is the overlay count, not a primary label: the file keeps the count its label
    names and is counted again here when the parser produced a warning record (REQ-004).
    """
    tally.discovered_files += 1
    match label:
        case "add":
            tally.add_files += 1
        case "update":
            tally.update_files += 1
        case "skip":
            tally.skip_files += 1
        case "failure":
            tally.failed_files += 1
    if warning_codes:
        tally.warning_files += 1


def _tally_file_outcome(tally: _PathTally, outcome: FileOutcome) -> None:
    """Count one file under the unit its status names (REQ-001).

    committed_files is the counter the outcome text and the all-failed decision read.
    unchanged_files is a sub-count of skipped_files: an unchanged file is a completed
    refresh, not a skip the outcome text reports as unfinished.
    """
    match outcome.status:
        case "indexed":
            tally.committed_files += 1
        case "failed":
            tally.failed_files += 1
        case "skipped_unchanged":
            tally.skipped_files += 1
            tally.unchanged_files += 1
        case _:
            tally.skipped_files += 1


def _tally_path_level(tally: _PathTally, outcomes: Sequence[FileOutcome]) -> None:
    """Roll one path's file outcomes up into the existing path-level counters.

    A directory counts once (UNK-06): indexed when any file committed, failed when every
    file failed, skipped when nothing committed.
    """
    if not outcomes:
        tally.skipped += 1
    elif all(outcome.status == "failed" for outcome in outcomes):
        tally.failed += 1
    elif any(outcome.status == "indexed" for outcome in outcomes):
        tally.indexed += 1
    else:
        tally.skipped += 1


def _tally_path_level_from_status(tally: _PathTally, outcome: FileOutcome) -> None:
    """Count one file under the path-level counter its status names.

    Both refresh modes already count files at this level and keep doing so (UNK-06); only
    index mode rolls a directory up into one path entry. A skipped or failed file is never
    counted as indexed here either, which is what a swallowed write failure used to do
    (REQ-001).
    """
    if outcome.status == "indexed":
        tally.indexed += 1
    elif outcome.status == "failed":
        tally.failed += 1
    else:
        tally.skipped += 1


def _all_files_failed(tally: _PathTally) -> bool:
    """True when the run recorded file failures and committed nothing (REQ-003).

    A run with no files at all — an empty directory, a nonexistent path — is a skip.
    """
    return tally.committed_files == 0 and tally.failed_files > 0


def _all_files_failed_error(tally: _PathTally) -> MdqServiceError:
    """Build the all-files-failed tool error from counts only, never from a path."""
    return MdqServiceError(
        f"Indexing failed: {tally.failed_files} of {tally.discovered_files} "
        "discovered files failed"
    )
