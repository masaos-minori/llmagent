"""tools/_workitem_index_cache.py - Storage of the work item viewer's index cache.

The cache holds one entry per work item file, keyed by the file's relative path, so a
caller can skip parsing files whose modification time and size did not change. This
module only stores and loads opaque JSON entries under a schema string; it knows nothing
about work item kinds or the viewer's `Item`. Every failure degrades quietly: a cache
that is missing, unreadable, corrupt, malformed, or written for another schema loads as
empty, and a cache that cannot be written is skipped. `scan_items` applies the cache to
a scan of folders for any item type through three caller-supplied functions.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import orjson

from tools._atomic_write import atomic_write_text

Entries = dict[str, dict[str, Any]]

_SCHEMA_DIGEST_LENGTH = 16


def cache_file(root: Path) -> Path:
    """The cache file of the work item tree at `root` (the `.cache` directory is ignored)."""
    return root / ".cache" / "workitem_index.json"


def schema_key(field_names: Iterable[str], parser_files: Iterable[Path]) -> str:
    """A short digest of the item fields and the parser files' size and modification time.

    A changed field set or an edited parser file gives a different string, so a cache
    written before the change is rebuilt instead of served stale.
    """
    parts = list(field_names)
    for path in parser_files:
        try:
            stat_result = path.stat()
        except OSError:
            parts.append(f"{path.name}:absent")
        else:
            parts.append(f"{path.name}:{stat_result.st_size}:{stat_result.st_mtime_ns}")
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return digest[:_SCHEMA_DIGEST_LENGTH]


def _valid_entry(entry: object) -> bool:
    return (
        isinstance(entry, dict)
        and isinstance(entry.get("mtime_ns"), int)
        and isinstance(entry.get("size"), int)
        and isinstance(entry.get("item"), dict)
    )


def load_entries(path: Path, schema: str) -> Entries:
    """The cached entries for `schema`, or an empty result on any problem."""
    try:
        data = orjson.loads(path.read_bytes())
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("schema") != schema:
        return {}
    entries = data.get("entries")
    if not isinstance(entries, dict):
        return {}
    if not all(_valid_entry(entry) for entry in entries.values()):
        return {}
    return entries


def save_entries(path: Path, schema: str, entries: Entries) -> None:
    """Write the cache atomically; an unwritable location is not an error."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = orjson.dumps(
            {"schema": schema, "entries": entries}, option=orjson.OPT_SORT_KEYS
        )
        atomic_write_text(path, payload.decode("utf-8"))
    except OSError:
        return


def _matching(
    entry: dict[str, Any] | None, stat_result: os.stat_result
) -> dict[str, Any] | None:
    """The entry when it records this file's modification time and size, else `None`."""
    if (
        entry is not None
        and entry.get("mtime_ns") == stat_result.st_mtime_ns
        and entry.get("size") == stat_result.st_size
    ):
        return entry
    return None


def _resolve[T](
    path: Path,
    kind: str,
    directory: str,
    entry: dict[str, Any] | None,
    parse: Callable[[Path, str, str], T],
    dump: Callable[[T], dict[str, Any]],
    load: Callable[[dict[str, Any]], T | None],
) -> tuple[T, dict[str, Any], bool]:
    """The item of `path`, its entry, and whether the file had to be parsed."""
    stat_result = path.stat()
    matching = _matching(entry, stat_result)
    item = load(matching["item"]) if matching is not None else None
    if matching is not None and item is not None:
        return item, matching, False
    parsed = parse(path, kind, directory)
    stored = {
        "mtime_ns": stat_result.st_mtime_ns,
        "size": stat_result.st_size,
        "item": dump(parsed),
    }
    return parsed, stored, True


def _entries_to_save(
    cached: Entries, fresh: Entries, scanned: set[str], parsed_any: bool
) -> Entries | None:
    """The entries to write, or `None` when nothing was parsed and nothing vanished."""
    folder_of = {key: Path(key).parent.as_posix() for key in cached}
    vanished = any(folder_of[key] in scanned and key not in fresh for key in cached)
    if not (parsed_any or vanished):
        return None
    kept = {key: cached[key] for key in cached if folder_of[key] not in scanned}
    return {**kept, **fresh}


def scan_items[T](
    root: Path,
    folders: Iterable[tuple[Path, str, str]],
    cached: Entries,
    parse: Callable[[Path, str, str], T],
    dump: Callable[[T], dict[str, Any]],
    load: Callable[[dict[str, Any]], T | None],
) -> tuple[list[T], Entries | None]:
    """The items of every `*.md` file in `folders`, reusing entries of unchanged files.

    `folders` holds `(folder, kind, directory)`. A file is reused when its relative path,
    `mtime_ns`, and size equal its entry's and `load` accepts the stored item; otherwise
    `parse` reads it. The second result is the entries to save (entries of folders not
    scanned are kept), or `None` when nothing was parsed and nothing vanished.
    """
    fresh: Entries = {}
    scanned: set[str] = set()
    items: list[T] = []
    parsed_any = False
    for folder, kind, directory in folders:
        scanned.add(folder.relative_to(root).as_posix())
        for path in sorted(folder.glob("*.md")):
            key = path.relative_to(root).as_posix()
            item, entry, parsed = _resolve(
                path, kind, directory, cached.get(key), parse, dump, load
            )
            parsed_any = parsed_any or parsed
            fresh[key] = entry
            items.append(item)
    return items, _entries_to_save(cached, fresh, scanned, parsed_any)
