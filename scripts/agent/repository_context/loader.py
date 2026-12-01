#!/usr/bin/env python3
"""scripts/agent/repository_context/loader.py — Repository Context loader.

Candidate build, whole-candidate validation, and the atomic swap (REQ-002). The stages
run in the order fixed by Decision D3: configuration validation, path resolution,
file-type and encoding, limits, secret detection. A candidate is validated as a unit and
returned only when every source passes; a failed candidate raises before any live state
is touched, so no partial activation is possible.

Consumers import these entry points through the package public API (`__init__.py`). The
store lives outside the package: `swap` returns the new reference and the caller assigns
it, which is what keeps this package from importing the services layer (Decision D1).

No selection, framing, or persistence here, and no write, SQLite, JSONL, FTS, or vector
access (Decision D3, data ownership).
"""

from __future__ import annotations

import hashlib
import logging
import stat
from pathlib import Path

from agent.config_dataclasses import (
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
)
from agent.repository_context.models import (
    RepositoryContextSnapshot,
    SnapshotSection,
    SnapshotSourceEntry,
)
from agent.secrets_masker import detects_secrets

logger = logging.getLogger(__name__)

_SUPPORTED_SUFFIXES = (".md", ".txt")
_HEADING_LEVELS = range(1, 7)


class RepositoryContextError(Exception):
    """One failure type for the package, naming the configured key and the stage.

    Row 13's reload step converts it to the reload validation error; the package must not
    import the services layer (Decision D1), so it defines its own type. A message names
    the entry index, never the configured value, which can carry paths or tokens (REQ-011).
    """


def _entry_key(index: int) -> str:
    """Return the configured key path for one entry."""
    return f"config key repository_context_sources.entry[{index}]"


def _validate_entry_shape(entry: RepositoryContextSourceConfig, key: str) -> None:
    """Stage 1, configuration validation: entry shape only, not authority membership.

    Authority membership is enforced by the validator that owns the approved set (row 2);
    an entry reaching here has already passed it.
    """
    if not isinstance(entry.path, str) or not entry.path:
        raise RepositoryContextError(f"{key} path must not be empty")
    if entry.max_chars < 0:
        raise RepositoryContextError(f"{key} max_chars must not be negative")


def _resolve_source_path(
    entry: RepositoryContextSourceConfig, root: Path, key: str
) -> tuple[Path, Path]:
    """Stage 2, path resolution: absolute paths and root escape reject the candidate.

    Returns the configured path under the root and its resolved form; the confinement
    predicate follows `shared/resource_scope.py` (`is_relative_to`).
    """
    path = Path(entry.path)
    if path.is_absolute():
        raise RepositoryContextError(
            f"{key} path must be relative to the repository root"
        )
    raw = root / path
    resolved = raw.resolve()
    if resolved != root and not resolved.is_relative_to(root):
        raise RepositoryContextError(f"{key} resolves outside the repository root")
    return raw, resolved


def _read_and_decode(raw: Path, key: str) -> str:
    """Stage 3, file type and encoding: reject before opening, then strict UTF-8 decode.

    Symlinks and special files reject here so a symlink that stays inside the root is
    still rejected fail-closed; a decode error rejects the whole candidate rather than
    replacing characters.
    """
    if raw.suffix not in _SUPPORTED_SUFFIXES:
        raise RepositoryContextError(f"{key} path has an unsupported file type")
    mode = raw.lstat().st_mode
    if stat.S_ISLNK(mode):
        raise RepositoryContextError(f"{key} path is a symlink")
    if not stat.S_ISREG(mode):
        raise RepositoryContextError(f"{key} path is a special file")
    try:
        return raw.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise RepositoryContextError(f"{key} is not valid UTF-8") from exc


def _check_limits(
    loaded: list[tuple[int, RepositoryContextSourceConfig, str]],
    config: RepositoryContextConfig,
) -> None:
    """Stage 4, limits: per-entry first, then the counts only the whole candidate can show.

    A zero limit means not configured (row 2 decision), so it does not reject.
    """
    for index, entry, content in loaded:
        if entry.max_chars and len(content) > entry.max_chars:
            raise RepositoryContextError(
                f"{_entry_key(index)} max_chars limit exceeded for the source entry"
            )
    max_files = config.repository_context_max_files
    if max_files and len(loaded) > max_files:
        raise RepositoryContextError(
            "config key repository_context_max_files limit exceeded for the candidate"
        )
    total = sum(len(content) for _, _, content in loaded)
    if (
        config.repository_context_max_total_chars
        and total > config.repository_context_max_total_chars
    ):
        raise RepositoryContextError(
            "config key repository_context_max_total_chars limit exceeded for the candidate"
        )


def _check_secrets(
    loaded: list[tuple[int, RepositoryContextSourceConfig, str]],
) -> None:
    """Stage 5, secret detection: any hit rejects the whole candidate.

    The failure names the configured key, never the content (REQ-011), so a secret value
    is never reported.
    """
    for index, _, content in loaded:
        if detects_secrets(content):
            raise RepositoryContextError(
                f"{_entry_key(index)} source rejected by secret detection"
            )


def _content_hash(content: str) -> str:
    """Return the SHA-256 hex digest of the content, as recorded per source (REQ-002)."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _split_sections(content: str, suffix: str) -> list[tuple[str, str]]:
    """Split one source into (heading, body) sections: Markdown by heading, text by paragraph.

    The loader is the upstream splitter the selector ranks against (row 11 assumption); a
    plain-text paragraph has no heading to carry. Sections with no body are dropped. The
    caller has already checked the suffix in the file-type stage.
    """
    sections: list[tuple[str, str]] = []
    if suffix == ".md":
        heading = ""
        body: list[str] = []
        for line in content.splitlines():
            level = _heading_level(line)
            if level:
                if body:
                    sections.append((heading, "\n".join(body)))
                heading = line.lstrip("#").strip()
                body = []
            else:
                body.append(line)
        if body:
            sections.append((heading, "\n".join(body)))
        return sections
    for paragraph in content.split("\n\n"):
        if paragraph.strip():
            sections.append(("", paragraph))
    return sections


def _heading_level(line: str) -> int:
    """Return the Markdown heading level (1 to 6) for a heading line, else 0."""
    stripped = line.lstrip("#")
    level = len(line) - len(stripped)
    if (
        1 <= level <= max(_HEADING_LEVELS)
        and line[level : level + 1] == " "
        and stripped
    ):
        return level
    return 0


def build_candidate(
    config: RepositoryContextConfig, root: Path
) -> RepositoryContextSnapshot:
    """Run the fixed stage order over every source and return a validated candidate.

    A missing required source is fatal; a missing optional source logs a warning naming
    the configured key and is skipped. The candidate is returned only when every source
    passes, so a failure never reaches the active snapshot (Decision D3).
    """
    root_resolved = root.resolve()
    loaded: list[tuple[int, RepositoryContextSourceConfig, str]] = []
    for index, entry in enumerate(config.repository_context_sources):
        key = _entry_key(index)
        _validate_entry_shape(entry, key)
        raw, _ = _resolve_source_path(entry, root_resolved, key)
        if not raw.exists():
            if entry.required:
                raise RepositoryContextError(f"{key} names a missing required source")
            logger.warning("%s names a missing optional source; skipped", key)
            continue
        loaded.append((index, entry, _read_and_decode(raw, key)))

    _check_limits(loaded, config)
    _check_secrets(loaded)

    sources: list[SnapshotSourceEntry] = []
    sections: list[SnapshotSection] = []
    for index, entry, content in loaded:
        key = _entry_key(index)
        source_hash = _content_hash(content)
        sources.append(
            SnapshotSourceEntry(
                path=entry.path,
                authority=entry.authority,
                content=content,
                content_hash=source_hash,
            )
        )
        raw = Path(entry.path)
        for heading, body in _split_sections(content, raw.suffix):
            sections.append(
                SnapshotSection(
                    path=entry.path,
                    heading=heading,
                    authority=entry.authority,
                    content=body,
                    content_hash=_content_hash(body),
                )
            )

    return RepositoryContextSnapshot(
        sources=tuple(sources),
        sections=tuple(sections),
        source_count=len(sources),
        aggregate_size=sum(len(content) for _, _, content in loaded),
    )


def swap(
    current: RepositoryContextSnapshot | None, candidate: RepositoryContextSnapshot
) -> RepositoryContextSnapshot:
    """Return the candidate as the new active snapshot (the atomic swap entry point).

    The store lives outside the package, so this returns the new reference for the caller
    to assign (row 10) and keeps no state itself. It is called only after
    `build_candidate` returned, meaning every source passed; the caller keeps `current`
    for an in-progress turn, and a rollback keeps the previous snapshot.
    """
    if not isinstance(candidate, RepositoryContextSnapshot):
        raise RepositoryContextError("candidate must be a RepositoryContextSnapshot")
    return candidate
