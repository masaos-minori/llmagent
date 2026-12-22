#!/usr/bin/env python3
"""scripts/rag/ingestion/file_routing.py

Isolate chunk destination routing from ingester.py into FileRouter class.

Chunk files are routed based on success/failure:
- Successful chunks → rag-src/registered/
- Failed chunks → rag-src/failed/ next to their .error.json
- The .error.json sidecar is written for failed chunks when the destination is writable;
  a write failure is reported through the RoutingResult and the journal
- Every move attempt returns one RoutingResult and appends one line to the append-only
  rag-src/journal.jsonl, so a retried run never re-attempts a completed move
"""

import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

import orjson
from shared.logger import Logger

from rag.enums import IngestionFailureReason
from rag.exceptions import ChunkFormatError
from rag.ingestion.pipeline_utils import (
    ARTIFACT_TYPE_CHUNK,
    ENVELOPE_SCHEMA_VERSION,
    FailedEntry,
    map_failure_class,
    read_chunk_json,
)
from rag.models_data import ChunkDocument

logger = Logger(__name__, "/opt/llm/logs/ingest.log")

# Non-enum production reasons accepted without a WARNING. Populated by
# scripts/rag/ingestion/ingester.py (see ingest_url_group's partial-failure drain).
_KNOWN_NON_ENUM_REASONS = frozenset({"embedding_partial_failure"})


def _is_known_reason(reason: str) -> bool:
    """Return True when reason is a known IngestionFailureReason or known non-enum reason."""
    try:
        IngestionFailureReason(reason)
        return True
    except ValueError:
        return reason in _KNOWN_NON_ENUM_REASONS


class RoutingStatus(StrEnum):
    """Outcome of one routing move attempt."""

    MOVED = "moved"
    FAILED = "failed"
    SKIPPED_CONFLICT = "skipped_conflict"
    DB_COMMITTED_ROUTING_PENDING = "db_committed_routing_pending"


@dataclass(frozen=True)
class RoutingResult:
    """One per-file routing attempt: source, destination, status, failure reason, sidecar outcome, failure detail."""

    source: Path
    destination: Path
    status: RoutingStatus
    failure_reason: str | None = None
    sidecar_error: str | None = None
    detail: str | None = None


_RUN_START = datetime.now(UTC)


def _run_id() -> str:
    """Return the journal run id: process id plus run start time."""
    return f"{os.getpid()}-{_RUN_START.isoformat()}"


def _journal_entry(result: RoutingResult) -> dict[str, object]:
    """Build one journal line from a routing result."""
    entry: dict[str, object] = {
        "run_id": _run_id(),
        "timestamp": datetime.now(UTC).isoformat(),
        "source": str(result.source),
        "destination": str(result.destination),
        "status": str(result.status),
        "failure_reason": result.failure_reason,
    }
    if result.sidecar_error is not None:
        entry["sidecar_error"] = result.sidecar_error
    if result.detail is not None:
        entry["detail"] = result.detail
    return entry


def append_journal_entry(journal_path: Path, entry: dict[str, object]) -> bool:
    """Append one JSONL line to the routing journal; the journal is append-only.

    Returns True when the entry was written and False when the append failed:
    a journal write failure is logged and does not stop routing, so the move attempt itself is
    still reported to the caller.
    """
    try:
        with journal_path.open("ab") as handle:
            handle.write(orjson.dumps(entry) + b"\n")
    except OSError as e:
        logger.warning(
            "Failed to append routing journal entry for %s: %s",
            entry.get("source"),
            e,
            extra={"stage_name": "ingester"},
        )
        return False
    return True


class FileRouter:
    """Routes chunk files based on ingestion success/failure."""

    def __init__(
        self,
        registered_dir: Path,
        chunk_dir: Path,
        read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json,
    ) -> None:
        """Initialize with directory paths for routing destinations.

        ``read_chunk`` defaults to the strict module reader; the ingestion run
        injects the shared ChunkReadCache instead.
        """
        self._registered_dir = registered_dir
        self._chunk_dir = chunk_dir
        self._read_chunk = read_chunk
        self._moved_cache: set[str] | None = None

    def begin_run(self) -> None:
        """Drop the per-run moved-set cache so the next route() re-reads the journal."""
        self._moved_cache = None

    def route(
        self, successful_paths: list[Path], failed_paths: list[FailedEntry]
    ) -> list[RoutingResult]:
        """Route chunk files based on success/failure: successful→registered/, failed→failed/ with a .error.json sidecar attempted for each failed file, its outcome reported in the result's sidecar_error field; one RoutingResult is returned per attempted file.

        A file whose journal entry is already recorded as moved is not re-attempted, so a
        retried run finishes routing without duplicate work. An existing destination name is
        kept, the attempt is recorded as skipped_conflict, and the incoming file stays where
        it is.
        """
        self._registered_dir.mkdir(parents=True, exist_ok=True)
        failed_dir = self._chunk_dir.parent / "failed"
        failed_dir.mkdir(parents=True, exist_ok=True)
        journal_path = self._journal_path()
        if self._moved_cache is None:
            self._moved_cache = self._journal_moved_sources(journal_path)
        already_moved = self._moved_cache

        results: list[RoutingResult] = []
        for path in successful_paths:
            dest = self._registered_dir / path.name
            if str(path) in already_moved:
                results.append(RoutingResult(path, dest, RoutingStatus.MOVED, None))
                continue
            if dest.exists():
                results.append(
                    self._record_attempt(
                        journal_path,
                        RoutingResult(path, dest, RoutingStatus.SKIPPED_CONFLICT, None),
                    )
                )
                continue
            try:
                shutil.move(str(path), str(dest))
            except OSError as e:
                chunk_url = ""
                try:
                    chunk_data = self._read_chunk(path)
                    chunk_url = chunk_data.url
                except ChunkFormatError:
                    pass
                logger.error(
                    "move failed %s → %s: %s",
                    path,
                    dest,
                    e,
                    extra={
                        "url": chunk_url,
                        "source_type": "file",
                        "stage_name": "ingester",
                    },
                )
                results.append(
                    self._record_attempt(
                        journal_path,
                        RoutingResult(
                            path,
                            dest,
                            RoutingStatus.DB_COMMITTED_ROUTING_PENDING,
                            map_failure_class(e).value,
                            detail=str(e),
                        ),
                    )
                )
                continue
            results.append(
                self._record_attempt(
                    journal_path, RoutingResult(path, dest, RoutingStatus.MOVED, None)
                )
            )

        for path, reason, detail in failed_paths:
            dest = failed_dir / path.name
            if str(path) in already_moved:
                results.append(
                    RoutingResult(
                        path, dest, RoutingStatus.MOVED, reason, detail=detail
                    )
                )
                continue

            error_metadata = self.build_error_metadata(path, reason, detail)
            sidecar_error = self._write_error_sidecar(path, failed_dir, error_metadata)

            if not _is_known_reason(reason):
                logger.warning("Unknown ingest failure reason %s for %s", reason, path)

            if dest.exists():
                results.append(
                    self._record_attempt(
                        journal_path,
                        RoutingResult(
                            path,
                            dest,
                            RoutingStatus.SKIPPED_CONFLICT,
                            reason,
                            sidecar_error,
                            detail=detail,
                        ),
                    )
                )
                continue
            try:
                shutil.move(str(path), str(dest))
            except OSError as e:
                logger.warning(
                    "Failed to move failed chunk %s → %s: %s",
                    path,
                    dest,
                    e,
                    extra={"stage_name": "ingester"},
                )
                results.append(
                    self._record_attempt(
                        journal_path,
                        RoutingResult(
                            path,
                            dest,
                            RoutingStatus.FAILED,
                            reason,
                            sidecar_error,
                            detail=detail,
                        ),
                    )
                )
                continue
            results.append(
                self._record_attempt(
                    journal_path,
                    RoutingResult(
                        path,
                        dest,
                        RoutingStatus.MOVED,
                        reason,
                        sidecar_error,
                        detail=detail,
                    ),
                )
            )

        return results

    def _journal_path(self) -> Path:
        """Return the append-only routing journal path under rag-src/, next to failed/."""
        return self._chunk_dir.parent / "journal.jsonl"

    def _journal_moved_sources(self, journal_path: Path) -> set[str]:
        """Return the sources the journal already records as moved (skip them on retry).

        Unparsable lines are counted and reported with exactly one WARNING for the load;
        parsing continues with the remaining lines. A missing or unreadable journal keeps
        returning the empty set without a new warning.
        """
        try:
            lines = journal_path.read_bytes().splitlines()
        except OSError:
            return set()
        moved: set[str] = set()
        damaged = 0
        for line in lines:
            try:
                entry = orjson.loads(line)
            except orjson.JSONDecodeError:
                damaged += 1
                continue
            if entry.get("status") == str(RoutingStatus.MOVED):
                moved.add(str(entry.get("source", "")))
        if damaged:
            logger.warning(
                "Routing journal %s has %d unparsable line(s); the moved set was built from the rest",
                journal_path,
                damaged,
            )
        return moved

    def _record_attempt(
        self, journal_path: Path, result: RoutingResult
    ) -> RoutingResult:
        """Append one journal line for the attempt and return its result.

        A successful ``moved`` append extends the per-run moved-set cache; a failed
        append records nothing, so the source is not skipped on the next call.
        """
        if append_journal_entry(journal_path, _journal_entry(result)):
            if result.status is RoutingStatus.MOVED and self._moved_cache is not None:
                self._moved_cache.add(str(result.source))
        return result

    def _write_error_sidecar(
        self, path: Path, failed_dir: Path, metadata: dict[str, object]
    ) -> str | None:
        """Write the .error.json sidecar for a failed chunk; return the failure text or None.

        The WARNING on OSError is logged, not raised: the routing move continues
        and the caller reports the returned text in the routing result.
        """
        error_path = failed_dir / f"{path.stem}.error.json"
        try:
            error_path.write_bytes(orjson.dumps(metadata))
        except OSError as e:
            logger.warning(
                "Failed to write .error.json metadata for %s: %s",
                path,
                e,
                extra={"stage_name": "ingester"},
            )
            return str(e)
        return None

    def build_error_metadata(
        self, path: Path, failure_reason: str, detail: str | None = None
    ) -> dict[str, object]:
        """Build the .error.json sidecar dictionary for a failed chunk; a sidecar is always returned.

        The method performs no write; _write_error_sidecar owns the filesystem step.
        Both branches carry the envelope keys ``schema_version`` (from
        ``ENVELOPE_SCHEMA_VERSION``) and ``artifact_type`` (``chunk``) plus the
        ``rag_ingester`` creator, and the ``failure_reason`` and ``detail`` keys
        (``detail`` is null when the failure carries no exception text).
        Payload-derived keys (url, chunk_index,
        source_file) are present only when the payload can be parsed; an
        unreadable payload yields the envelope plus an ``error`` note instead.
        ``chunk_index`` is an integer when present.
        """
        try:
            chunk_data = self._read_chunk(path)
        except ChunkFormatError:
            logger.warning(
                "chunk payload unreadable for %s: generic error sidecar (reason=%s)",
                path,
                failure_reason,
                extra={"source_type": "file", "stage_name": "ingester"},
            )
            return {
                "schema_version": ENVELOPE_SCHEMA_VERSION,
                "artifact_type": ARTIFACT_TYPE_CHUNK,
                "created_by": "rag_ingester",
                "failure_reason": failure_reason,
                "detail": detail,
                "timestamp": datetime.now(UTC).isoformat(),
                "error": "chunk payload unreadable; no metadata fields extracted",
            }

        metadata: dict[str, object] = {
            "schema_version": ENVELOPE_SCHEMA_VERSION,
            "artifact_type": ARTIFACT_TYPE_CHUNK,
            "created_by": "rag_ingester",
            "failure_reason": failure_reason,
            "detail": detail,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        metadata["url"] = chunk_data.url
        metadata["chunk_index"] = chunk_data.chunk_index

        source_file = chunk_data.source_file
        if source_file:
            metadata["source_file"] = source_file

        return metadata
