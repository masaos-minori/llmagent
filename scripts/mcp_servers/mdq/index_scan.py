#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/index_scan.py

Indexable-file discovery for the mdq indexer — which files under a directory the
indexer may read, decided from the service's configured include_globs / exclude_globs.

Split out of mcp_servers.mdq.indexer: the indexer owns connections, tallies and the
index/refresh flow; this module owns only glob matching and directory scanning, and
holds no database access.

Symlink behavior: Path.rglob does not traverse symlinked directories, so a directory
reached only through a symlink contributes no files. A symlinked file is discovered;
it is judged later by authorize_path() in the indexer, and deduplication here keys it
by its canonical (resolved) path.

Dependency direction: index_scan → none at runtime (MdqService is TYPE_CHECKING-only)
Import from here:  from mcp_servers.mdq.index_scan import is_excluded, is_included, iter_indexable_files
"""

from __future__ import annotations

import fnmatch
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp_servers.mdq.mdq_service import MdqService


def _matches_any_glob(rel_posix: str, patterns: list[str]) -> bool:
    """Return True if rel_posix matches any of patterns, at any path depth.

    pathlib.Path.match() was tried first and rejected: it right-aligns only
    as many path segments as the pattern has, so ".git/**" (2 segments) does
    not match ".git/objects/pack/file.pack" (4 segments) -- verified
    empirically against the mdq service's default exclude_globs value
    ([".git/**", "__pycache__/**"]) on a real directory tree before choosing
    this implementation.

    fnmatch against the full relative path handles root-anchored occurrences
    (e.g. ".git/objects/pack/file.pack" against ".git/**") but still misses
    nested occurrences that don't start at the path root (e.g.
    "src/__pycache__/nested/a.pyc" against "__pycache__/**"). To catch both,
    fnmatch is applied against every path suffix (the substring starting at
    each path component), not just the full path.

    fnmatchcase() is used rather than fnmatch() so the case-sensitive behavior
    is declared by the code instead of inherited from os.path.normcase().
    """
    parts = rel_posix.split("/")
    for i in range(len(parts)):
        suffix = "/".join(parts[i:])
        if any(fnmatch.fnmatchcase(suffix, pattern) for pattern in patterns):
            return True
    return False


def is_excluded(service: MdqService, path: Path) -> bool:
    """True when exclude_globs matches the canonical path below an allowed root.

    Judged from the allowed root and not from the scanned directory, so the answer does
    not depend on which path a request names.
    """
    resolved = path.resolve()
    for root in service.allowed_dirs:
        resolved_root = Path(root).resolve()
        if resolved.is_relative_to(resolved_root) and _matches_any_glob(
            resolved.relative_to(resolved_root).as_posix(), service.exclude_globs
        ):
            return True
    return False


def _matches_include_glob(service: MdqService, path: Path, pattern: str) -> bool:
    """True when pattern matches the canonical path below an allowed root, at any depth."""
    resolved = path.resolve()
    for root in service.allowed_dirs:
        resolved_root = Path(root).resolve()
        if resolved.is_relative_to(resolved_root) and PurePosixPath(
            resolved.relative_to(resolved_root).as_posix()
        ).full_match(f"**/{pattern}"):
            return True
    return False


def is_included(service: MdqService, path: Path) -> bool:
    """True when include_globs matches the canonical path below an allowed root."""
    return any(
        _matches_include_glob(service, path, pattern)
        for pattern in service.include_globs
    )


def _iter_include_matches(
    service: MdqService, directory: Path, pattern: str
) -> Iterator[Path]:
    """Yield the paths under directory that one include pattern selects.

    A pattern is matched below the scanned directory and from the allowed root, so a
    scan below a pattern's leading directories finds the same files as a root scan.
    Only a pattern that names a directory can differ between the two.
    """
    yield from directory.rglob(pattern)
    _, separator, name = pattern.rpartition("/")
    if separator and name:
        for f in directory.rglob(name):
            if _matches_include_glob(service, f, pattern):
                yield f


def iter_indexable_files(service: MdqService, directory: Path) -> list[Path]:
    """Return indexable files under directory per service.include_globs/exclude_globs.

    An exclude pattern applies to the name relative to `directory` and to the canonical
    path relative to the allowed roots (`is_excluded`).

    Replaces hardcoded rglob("*.md") call sites so indexing honors the
    configured include_globs / exclude_globs (config/mdq_mcp_server.toml).

    Deduplication is by canonical (resolved) path, so a symlinked duplicate
    collapses to one canonical entry — the same form index_write.py stores.
    """
    include_globs = service.include_globs
    exclude_globs = service.exclude_globs
    matched: dict[str, Path] = {}
    for pattern in include_globs:
        for f in _iter_include_matches(service, directory, pattern):
            if not f.is_file():
                continue
            rel_posix = f.relative_to(directory).as_posix()
            if _matches_any_glob(rel_posix, exclude_globs):
                continue
            resolved = f.resolve()
            if is_excluded(service, resolved):
                continue
            matched[resolved.as_posix()] = resolved
    return sorted(matched.values())
