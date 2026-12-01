"""tests/tools/test_docs_markdown.py
Tests for tools/_docs_markdown.py: document discovery, the three Front Matter statuses,
the fence-aware heading scan, section ranges, inline links, and `read_doc`.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from tools import _docs_markdown as dm


def test_discover_docs_returns_the_markdown_files_sorted(tmp_path: Path) -> None:
    for name in ("docs/b/x.md", "docs/a/y.md", "docs/a/z.txt", "other/w.md"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")

    found = dm.discover_docs(tmp_path)

    assert [path.relative_to(tmp_path).as_posix() for path in found] == [
        "docs/a/y.md",
        "docs/b/x.md",
    ]


def test_discover_docs_without_a_docs_directory_is_empty(tmp_path: Path) -> None:
    assert dm.discover_docs(tmp_path) == []


def test_a_valid_front_matter_block_gives_the_mapping_and_the_body_start() -> None:
    lines = ["---", "title: T", "tags:", "  - a", "---", "# Body"]

    status, front, body = dm.split_front_matter(lines)

    assert status == dm.STATUS_OK
    assert front == {"title": "T", "tags": ["a"]}
    assert body == 5


def test_a_document_without_a_block_has_status_none() -> None:
    assert dm.split_front_matter(["# Title", "text"]) == (dm.STATUS_NONE, {}, 0)
    assert dm.split_front_matter([]) == (dm.STATUS_NONE, {}, 0)


def test_an_empty_block_is_an_empty_mapping() -> None:
    assert dm.split_front_matter(["---", "---", "text"]) == (dm.STATUS_OK, {}, 2)


@pytest.mark.parametrize(
    "lines",
    [
        ["---", "title: T", "text"],
        ["---", "title: [unclosed", "---", "text"],
        ["---", "- a", "- b", "---", "text"],
        ["---", "just a string", "---", "text"],
    ],
    ids=["unclosed", "invalid-yaml", "list", "scalar"],
)
def test_an_unusable_block_has_status_error(lines: list[str]) -> None:
    assert dm.split_front_matter(lines) == (dm.STATUS_ERROR, {}, 0)


def test_find_headings_reports_levels_titles_and_lines() -> None:
    lines = [
        "# One",
        "text",
        "## Two",
        "### Three",
        "#### Four",
        "##### Five",
        "###### Six",
    ]

    headings = dm.find_headings(lines)

    assert [(h.level, h.title, h.line) for h in headings] == [
        (1, "One", 1),
        (2, "Two", 3),
        (3, "Three", 4),
        (4, "Four", 5),
        (5, "Five", 6),
        (6, "Six", 7),
    ]


@pytest.mark.parametrize("fence", ["```", "~~~"], ids=["backtick", "tilde"])
def test_a_hash_line_inside_a_fence_is_not_a_heading(fence: str) -> None:
    lines = [
        "## Real",
        fence + "bash",
        "# comment",
        "## also a comment",
        fence,
        "## After",
    ]

    assert [h.title for h in dm.find_headings(lines)] == ["Real", "After"]


def test_a_tilde_fence_is_not_closed_by_a_backtick_line() -> None:
    lines = ["~~~", "```", "# still inside", "~~~", "# Out"]

    assert [h.title for h in dm.find_headings(lines)] == ["Out"]


def test_an_indented_fence_in_a_list_is_recognized() -> None:
    lines = ["- item", "  ```", "  # inside", "  ```", "## After"]

    assert [h.title for h in dm.find_headings(lines)] == ["After"]


def test_a_hash_run_without_a_space_is_not_a_heading() -> None:
    assert dm.find_headings(["#nospace", "####### seven", "## ok"])[0].title == "ok"


def test_find_headings_starts_at_the_given_index() -> None:
    lines = ["# Skipped", "## Kept"]

    assert [h.title for h in dm.find_headings(lines, 1)] == ["Kept"]


def _sections() -> tuple[list[str], list[dm.Heading]]:
    lines = [
        "# Top",
        "a",
        "## Alpha",
        "b",
        "### Deep",
        "c",
        "## Beta",
        "d",
        "## alpha",
        "e",
    ]
    return lines, dm.find_headings(lines)


def test_a_section_runs_to_the_next_heading_of_the_same_or_a_higher_level() -> None:
    lines, headings = _sections()

    assert dm.section_range(headings, len(lines), "Alpha") == (2, 6)
    assert dm.section_range(headings, len(lines), "Top") == (0, len(lines))


def test_the_last_section_runs_to_the_end_of_the_file() -> None:
    lines, headings = _sections()

    assert dm.section_range(headings, len(lines), "Beta") == (6, 8)
    assert dm.section_range(headings, len(lines), "Deep") == (4, 6)


def test_the_name_matches_ignoring_case_and_leading_marks_and_the_first_wins() -> None:
    lines, headings = _sections()

    assert dm.section_range(headings, len(lines), "ALPHA") == (2, 6)
    assert dm.section_range(headings, len(lines), "## Alpha") == (2, 6)


def test_an_absent_section_gives_none() -> None:
    lines, headings = _sections()

    assert dm.section_range(headings, len(lines), "Missing") is None


def test_find_links_splits_the_anchor_and_marks_external_links() -> None:
    lines = [
        "See [a](other.md), [b](other.md#part) and [c](#local).",
        "Also [d](https://example.com/x) and [e](mailto:a@b.c).",
    ]

    links = dm.find_links(lines)

    assert [(link.line, link.path, link.anchor, link.external) for link in links] == [
        (1, "other.md", "", False),
        (1, "other.md", "part", False),
        (1, "", "local", False),
        (2, "https://example.com/x", "", True),
        (2, "mailto:a@b.c", "", True),
    ]


def test_a_link_inside_a_fence_is_ignored() -> None:
    lines = ["```", "[x](skipped.md)", "```", "[y](kept.md)"]

    assert [link.path for link in dm.find_links(lines)] == ["kept.md"]


def test_a_link_title_is_not_part_of_the_path() -> None:
    assert dm.find_links(['[x](other.md "a title")'])[0].path == "other.md"


def test_read_doc_builds_every_field(tmp_path: Path) -> None:
    path = tmp_path / "docs" / "a" / "x.md"
    path.parent.mkdir(parents=True)
    path.write_text("---\ntitle: X\n---\n# One\n## Two\n", encoding="utf-8")

    doc = dm.read_doc(tmp_path, path)

    assert doc.rel == "docs/a/x.md"
    assert doc.front == {"title": "X"}
    assert doc.front_status == dm.STATUS_OK
    assert doc.body_start == 3
    assert [(h.title, h.line) for h in doc.headings] == [("One", 4), ("Two", 5)]
    assert doc.lines[0] == "---"


def test_read_doc_tolerates_a_document_with_a_broken_block(tmp_path: Path) -> None:
    path = tmp_path / "docs" / "broken.md"
    path.parent.mkdir(parents=True)
    path.write_text("---\ntitle: [oops\n# Heading\n", encoding="utf-8")

    doc = dm.read_doc(tmp_path, path)

    assert doc.front_status == dm.STATUS_ERROR
    assert [h.title for h in doc.headings] == ["Heading"]


def test_doc_file_is_frozen_and_its_lines_default_to_a_fresh_list() -> None:
    first = dm.DocFile(path=Path("a.md"), rel_path="a.md")
    second = dm.DocFile(path=Path("b.md"), rel_path="b.md")

    field_name = "rel_path"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(first, field_name, "other.md")
    assert first.lines == [] and first.lines is not second.lines


def test_discover_md_files_returns_sorted_recursive_records(tmp_path: Path) -> None:
    for rel, text in {
        "b/two.md": "x\ny\n",
        "a/one.md": "only\n",
        "a/deep/three.md": "",
        "a/note.txt": "skip",
    }.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    found = dm.discover_md_files(tmp_path)

    assert [doc.rel_path for doc in found] == [
        "a/deep/three.md",
        "a/one.md",
        "b/two.md",
    ]
    assert [doc.lines for doc in found] == [[], ["only"], ["x", "y"]]
    assert found[1].path == tmp_path / "a" / "one.md"


def test_discover_md_files_keeps_only_names_with_the_prefix_at_any_depth(
    tmp_path: Path,
) -> None:
    for rel in ("a/01_x.md", "a/02_y.md", "01_top.md", "b/c/01_deep.md"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("t", encoding="utf-8")

    found = dm.discover_md_files(tmp_path, prefix="01_")

    assert [doc.rel_path for doc in found] == [
        "01_top.md",
        "a/01_x.md",
        "b/c/01_deep.md",
    ]


def test_discover_md_files_reads_strict_utf8(tmp_path: Path) -> None:
    (tmp_path / "bad.md").write_bytes(b"ok \xff broken")

    with pytest.raises(UnicodeDecodeError):
        dm.discover_md_files(tmp_path)


def test_discover_md_files_ignores_a_directory_named_like_a_document(
    tmp_path: Path,
) -> None:
    (tmp_path / "dir.md").mkdir()
    (tmp_path / "real.md").write_text("r", encoding="utf-8")

    assert [doc.rel_path for doc in dm.discover_md_files(tmp_path)] == ["real.md"]


def test_discover_md_files_of_a_directory_without_matches_is_empty(
    tmp_path: Path,
) -> None:
    assert dm.discover_md_files(tmp_path) == []
