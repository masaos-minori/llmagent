"""tests/tools/test_baseline_notes.py
Unit tests for tools/_baseline_notes.py: header, per-entry notes, trailer, malformed lines.
"""

from __future__ import annotations

from pathlib import Path

from tools._baseline_notes import split_notes, write_with_notes


def _key(stripped: str) -> str | None:
    relpath, separator, _ = stripped.partition("\t")
    return relpath if separator and relpath else None


TEXT = "# head\n\na\t1\n# why b\nb\t2\n# tail\n"


def test_split_notes_separates_header_entry_notes_and_trailer() -> None:
    header, notes, trailer = split_notes(TEXT, _key)
    assert header == ["# head", ""]
    assert notes == {"b": ["# why b"]}
    assert trailer == ["# tail"]


def test_split_notes_without_entries_is_all_trailer() -> None:
    header, notes, trailer = split_notes("# only\n", _key)
    assert (header, notes, trailer) == ([], {}, ["# only"])


def test_split_notes_skips_a_malformed_line() -> None:
    header, notes, trailer = split_notes("# h\nbad line\na\t1\n", _key)
    assert header == ["# h"]
    assert notes == {}
    assert trailer == []


def test_write_with_notes_keeps_notes_and_follows_the_given_order(
    tmp_path: Path,
) -> None:
    path = tmp_path / "b.txt"
    path.write_text(TEXT, encoding="utf-8")
    write_with_notes(path, [("b", "b\t9"), ("a", "a\t8")], _key)
    assert path.read_text(encoding="utf-8") == (
        "# head\n\n# why b\nb\t9\na\t8\n# tail\n"
    )


def test_write_with_notes_creates_a_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "new.txt"
    write_with_notes(path, [("a", "a\t1")], _key)
    assert path.read_text(encoding="utf-8") == "a\t1\n"


def test_write_with_notes_writes_an_empty_file_for_no_entries(tmp_path: Path) -> None:
    path = tmp_path / "empty.txt"
    write_with_notes(path, [], _key)
    assert path.read_text(encoding="utf-8") == ""
