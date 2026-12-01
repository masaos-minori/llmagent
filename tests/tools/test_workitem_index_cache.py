"""tests/tools/test_workitem_index_cache.py
Tests for tools/_workitem_index_cache.py: the cache file location, the round trip of
entries, the empty result for a missing, corrupt, malformed, or other-schema file, the
silent skip of an unwritable location, the atomic write, and the schema string.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import orjson
import pytest

from tools import _workitem_index_cache as index_cache

SCHEMA = "schema-a"

ENTRIES: index_cache.Entries = {
    "issues/a.md": {"mtime_ns": 10, "size": 5, "item": {"title": "A"}},
    "issues/done/b.md": {"mtime_ns": 20, "size": 7, "item": {"title": "B"}},
}


def _valid_payload() -> dict[str, Any]:
    return {"schema": SCHEMA, "entries": {k: dict(v) for k, v in ENTRIES.items()}}


def test_cache_file_is_under_the_ignored_cache_directory(tmp_path: Path) -> None:
    assert index_cache.cache_file(tmp_path) == (
        tmp_path / ".cache" / "workitem_index.json"
    )


def test_a_saved_cache_loads_back_equal(tmp_path: Path) -> None:
    path = index_cache.cache_file(tmp_path)

    index_cache.save_entries(path, SCHEMA, ENTRIES)

    assert index_cache.load_entries(path, SCHEMA) == ENTRIES
    written = orjson.loads(path.read_bytes())
    assert set(written) == {"schema", "entries"}
    assert written["schema"] == SCHEMA


def test_a_missing_file_loads_as_empty(tmp_path: Path) -> None:
    assert index_cache.load_entries(tmp_path / "absent.json", SCHEMA) == {}


def test_entries_saved_under_another_schema_load_as_empty(tmp_path: Path) -> None:
    path = index_cache.cache_file(tmp_path)
    index_cache.save_entries(path, SCHEMA, ENTRIES)

    assert index_cache.load_entries(path, "schema-b") == {}


def _without(payload: dict[str, Any], key: str) -> dict[str, Any]:
    return {k: v for k, v in payload.items() if k != key}


def _entry_without(field: str) -> dict[str, Any]:
    payload = _valid_payload()
    del payload["entries"]["issues/a.md"][field]
    return payload


def _entry_with(field: str, value: object) -> dict[str, Any]:
    payload = _valid_payload()
    payload["entries"]["issues/a.md"][field] = value
    return payload


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"{not json",
        b"[]",
        b'"text"',
        orjson.dumps(_without(_valid_payload(), "entries")),
        orjson.dumps({"schema": SCHEMA, "entries": []}),
        orjson.dumps(_entry_without("mtime_ns")),
        orjson.dumps(_entry_without("size")),
        orjson.dumps(_entry_without("item")),
        orjson.dumps(_entry_with("size", "5")),
        orjson.dumps(_entry_with("item", [1])),
    ],
    ids=[
        "empty",
        "invalid-json",
        "list",
        "string",
        "no-entries",
        "entries-not-a-dict",
        "entry-without-mtime",
        "entry-without-size",
        "entry-without-item",
        "size-wrong-type",
        "item-wrong-type",
    ],
)
def test_a_malformed_cache_loads_as_empty(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "cache.json"
    path.write_bytes(content)

    assert index_cache.load_entries(path, SCHEMA) == {}


def test_saving_to_an_unwritable_location_is_silent(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("a file where a directory is needed", encoding="utf-8")
    path = blocker / ".cache" / "workitem_index.json"

    index_cache.save_entries(path, SCHEMA, ENTRIES)

    assert not path.exists()
    assert blocker.read_text(encoding="utf-8") == "a file where a directory is needed"


def test_saving_leaves_no_temporary_file(tmp_path: Path) -> None:
    path = index_cache.cache_file(tmp_path)

    index_cache.save_entries(path, SCHEMA, ENTRIES)
    index_cache.save_entries(path, SCHEMA, {})

    assert [each.name for each in path.parent.iterdir()] == ["workitem_index.json"]
    assert index_cache.load_entries(path, SCHEMA) == {}


def _parser_files(tmp_path: Path) -> list[Path]:
    files = [tmp_path / "one.py", tmp_path / "two.py"]
    for each in files:
        each.write_text("x = 1\n", encoding="utf-8")
    return files


def test_the_schema_key_is_stable_for_the_same_inputs(tmp_path: Path) -> None:
    files = _parser_files(tmp_path)

    assert index_cache.schema_key(["a", "b"], files) == index_cache.schema_key(
        ["a", "b"], files
    )


def test_the_schema_key_changes_with_a_field_name(tmp_path: Path) -> None:
    files = _parser_files(tmp_path)

    assert index_cache.schema_key(["a", "b"], files) != index_cache.schema_key(
        ["a", "c"], files
    )


def test_the_schema_key_changes_with_a_parser_file_size(tmp_path: Path) -> None:
    files = _parser_files(tmp_path)
    before = index_cache.schema_key(["a"], files)

    files[0].write_text("x = 1\ny = 2\n", encoding="utf-8")

    assert index_cache.schema_key(["a"], files) != before


def test_the_schema_key_changes_with_a_parser_file_modification_time(
    tmp_path: Path,
) -> None:
    files = _parser_files(tmp_path)
    before = index_cache.schema_key(["a"], files)
    stat_result = files[1].stat()

    os.utime(files[1], ns=(stat_result.st_atime_ns, stat_result.st_mtime_ns + 10**9))

    assert index_cache.schema_key(["a"], files) != before


def test_the_schema_key_changes_when_a_parser_file_is_missing(
    tmp_path: Path,
) -> None:
    files = _parser_files(tmp_path)
    before = index_cache.schema_key(["a"], files)

    files[1].unlink()

    assert index_cache.schema_key(["a"], files) != before


# --- scan_items -------------------------------------------------------------------


def _tree(tmp_path: Path) -> Path:
    for name, text in {
        "issues/a.md": "alpha",
        "issues/b.md": "beta",
        "issues/done/c.md": "gamma",
    }.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


class _Scanner:
    """Runs `scan_items` over a tree and counts the files that were parsed."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.parsed: list[str] = []

    def _parse(self, path: Path, kind: str, directory: str) -> dict[str, Any]:
        self.parsed.append(path.relative_to(self.root).as_posix())
        return {"path": self.parsed[-1], "kind": kind, "directory": directory}

    def scan(
        self, cached: index_cache.Entries, folders: list[str]
    ) -> tuple[list[dict[str, Any]], index_cache.Entries | None]:
        self.parsed.clear()
        spec = [(self.root / folder, "issue", folder) for folder in folders]
        return index_cache.scan_items(
            self.root,
            spec,
            cached,
            self._parse,
            lambda item: dict(item),
            lambda raw: dict(raw) if "path" in raw else None,
        )


def test_a_first_scan_parses_every_file_and_returns_entries_to_save(
    tmp_path: Path,
) -> None:
    scanner = _Scanner(_tree(tmp_path))

    items, updated = scanner.scan({}, ["issues", "issues/done"])

    assert sorted(scanner.parsed) == ["issues/a.md", "issues/b.md", "issues/done/c.md"]
    assert [item["path"] for item in items] == scanner.parsed
    assert updated is not None
    assert set(updated) == set(scanner.parsed)
    assert updated["issues/a.md"]["size"] == len("alpha")


def test_an_unchanged_tree_parses_nothing_and_saves_nothing(tmp_path: Path) -> None:
    scanner = _Scanner(_tree(tmp_path))
    first_items, entries = scanner.scan({}, ["issues", "issues/done"])
    assert entries is not None

    items, updated = scanner.scan(entries, ["issues", "issues/done"])

    assert scanner.parsed == []
    assert items == first_items
    assert updated is None


def test_a_changed_file_is_parsed_again_and_nothing_else(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    scanner = _Scanner(root)
    _, entries = scanner.scan({}, ["issues", "issues/done"])
    assert entries is not None
    (root / "issues" / "a.md").write_text("alpha, longer now", encoding="utf-8")

    _, updated = scanner.scan(entries, ["issues", "issues/done"])

    assert scanner.parsed == ["issues/a.md"]
    assert updated is not None
    assert updated["issues/a.md"]["size"] == len("alpha, longer now")


def test_an_added_file_is_parsed(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    scanner = _Scanner(root)
    _, entries = scanner.scan({}, ["issues", "issues/done"])
    assert entries is not None
    (root / "issues" / "d.md").write_text("delta", encoding="utf-8")

    items, updated = scanner.scan(entries, ["issues", "issues/done"])

    assert scanner.parsed == ["issues/d.md"]
    assert "issues/d.md" in [item["path"] for item in items]
    assert updated is not None and "issues/d.md" in updated


def test_a_removed_or_archived_file_leaves_the_entries(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    scanner = _Scanner(root)
    _, entries = scanner.scan({}, ["issues", "issues/done"])
    assert entries is not None
    (root / "issues" / "a.md").rename(root / "issues" / "done" / "a.md")
    (root / "issues" / "b.md").unlink()

    items, updated = scanner.scan(entries, ["issues", "issues/done"])

    assert scanner.parsed == ["issues/done/a.md"]
    assert updated is not None
    assert set(updated) == {"issues/done/a.md", "issues/done/c.md"}
    assert sorted(item["path"] for item in items) == sorted(updated)


def test_a_scan_of_one_folder_keeps_the_entries_of_the_other(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    scanner = _Scanner(root)
    _, entries = scanner.scan({}, ["issues", "issues/done"])
    assert entries is not None
    (root / "issues" / "d.md").write_text("delta", encoding="utf-8")

    _, updated = scanner.scan(entries, ["issues"])

    assert scanner.parsed == ["issues/d.md"]
    assert updated is not None
    assert "issues/done/c.md" in updated


def test_an_entry_the_loader_rejects_is_parsed_again(tmp_path: Path) -> None:
    scanner = _Scanner(_tree(tmp_path))
    _, entries = scanner.scan({}, ["issues"])
    assert entries is not None
    entries["issues/a.md"]["item"] = {"unexpected": True}

    _, updated = scanner.scan(entries, ["issues"])

    assert scanner.parsed == ["issues/a.md"]
    assert updated is not None


def test_a_missing_folder_scans_as_empty_and_drops_its_entries(
    tmp_path: Path,
) -> None:
    root = _tree(tmp_path)
    scanner = _Scanner(root)
    _, entries = scanner.scan({}, ["issues", "issues/done"])
    assert entries is not None
    (root / "issues" / "done" / "c.md").unlink()
    (root / "issues" / "done").rmdir()

    items, updated = scanner.scan(entries, ["issues", "issues/done"])

    assert scanner.parsed == []
    assert [item["path"] for item in items] == ["issues/a.md", "issues/b.md"]
    assert updated is not None and "issues/done/c.md" not in updated
