"""tests/tools/test_docs_index.py
Tests for tools/_docs_index.py: the index table parse, the file and task matching, and
the references between documents (related, links, mentions, unresolved).
"""

from __future__ import annotations

from pathlib import Path

from tools import _docs_index as di
from tools import _docs_markdown as dm

INDEX = """---
title: Index
---
# Index

## Other table

| Task scope | Reference docs |
|---|---|
| Ignored row | `a/ignored.md` |

## Document References by Task

Load only what you need.

### Domain specs

| Task scope | Reference docs |
|---|---|
| Agent spec | `23_agent/agent_00.md` + `23_agent/agent_01.md` |
| Known issues | `00_gov/gov_03.md` (Part 1, Area: Agent) |
| Env setup | `90_dep/dep_01.md` + `rules/env.md` |
| Overview index | `00_index.md` (indexes `over_01_*-arch-*.md`) |
| No path here | free text only |

#### Implementation

| Task scope | Reference docs |
|---|---|
| crawler.py changes / API reference | `21_rag/rag_02.md` |
| web_crawler.py notes | `21_rag/rag_09.md` |
| ToolSpec / tool_spec.py | `rules/env.md` |

## After

| Task scope | Reference docs |
|---|---|
| Not in the section | `z/z.md` |
"""


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _index_root(tmp_path: Path) -> Path:
    _write(tmp_path, "docs/00_index.md", INDEX)
    return tmp_path


def test_the_rows_of_the_section_are_parsed_with_their_groups(tmp_path: Path) -> None:
    rows = di.load_index(_index_root(tmp_path))

    assert [row.scope for row in rows] == [
        "Agent spec",
        "Known issues",
        "Env setup",
        "Overview index",
        "crawler.py changes / API reference",
        "web_crawler.py notes",
        "ToolSpec / tool_spec.py",
    ]
    assert [row.group for row in rows] == ["Domain specs"] * 4 + ["Implementation"] * 3


def test_a_plus_joined_cell_lists_every_document(tmp_path: Path) -> None:
    rows = di.load_index(_index_root(tmp_path))

    assert rows[0].docs == ("23_agent/agent_00.md", "23_agent/agent_01.md")
    assert rows[0].others == ()
    assert rows[0].note == ""


def test_a_trailing_parenthetical_is_the_note_and_its_names_are_not_documents(
    tmp_path: Path,
) -> None:
    rows = di.load_index(_index_root(tmp_path))

    assert rows[1].note == "Part 1, Area: Agent"
    assert rows[3].docs == ("00_index.md",)
    assert rows[3].note == "indexes `over_01_*-arch-*.md`"


def test_a_path_outside_docs_goes_to_the_other_paths(tmp_path: Path) -> None:
    rows = di.load_index(_index_root(tmp_path))

    assert rows[2].docs == ("90_dep/dep_01.md",)
    assert rows[2].others == ("rules/env.md",)
    assert rows[6].docs == ()
    assert rows[6].others == ("rules/env.md",)


def test_a_missing_index_or_section_gives_no_rows(tmp_path: Path) -> None:
    assert di.load_index(tmp_path) == []
    _write(tmp_path, "docs/00_index.md", "# Index\n\n## Something else\n")
    assert di.load_index(tmp_path) == []


def test_a_file_matches_by_the_whole_word_base_name(tmp_path: Path) -> None:
    rows = di.load_index(_index_root(tmp_path))

    matched = di.match_file(rows, "scripts/rag/ingestion/crawler.py")

    assert [row.scope for row in matched] == ["crawler.py changes / API reference"]


def test_the_directory_of_the_path_is_ignored_and_an_unknown_file_matches_nothing(
    tmp_path: Path,
) -> None:
    rows = di.load_index(_index_root(tmp_path))

    assert di.match_file(rows, "elsewhere/tool_spec.py") == [rows[6]]
    assert di.match_file(rows, "scripts/unknown.py") == []
    assert di.match_file(rows, "") == []


def test_a_text_matches_the_task_scope_ignoring_case(tmp_path: Path) -> None:
    rows = di.load_index(_index_root(tmp_path))

    assert [row.scope for row in di.match_task(rows, "AGENT SPEC")] == ["Agent spec"]
    assert di.match_task(rows, "no such task") == []


def _docs(root: Path, specs: dict[str, str]) -> list[dm.Doc]:
    for rel, text in specs.items():
        _write(root, rel, text)
    return [dm.read_doc(root, path) for path in dm.discover_docs(root)]


def _front(*related: str) -> str:
    entries = "".join(f"  - {name}\n" for name in related)
    return f"---\ntitle: T\nrelated:\n{entries}---\n"


def test_related_entries_resolve_by_base_name_and_skip_the_document_itself(
    tmp_path: Path,
) -> None:
    docs = _docs(
        tmp_path,
        {
            "docs/a/one.md": _front("two.md", "one.md", "gone.md"),
            "docs/b/two.md": _front(),
        },
    )

    refs = di.build_references(docs)

    assert refs["docs/a/one.md"].related_out == ("docs/b/two.md",)
    assert refs["docs/a/one.md"].unresolved == ("gone.md",)
    assert refs["docs/b/two.md"].related_in == ("docs/a/one.md",)
    assert refs["docs/a/one.md"].related_in == ()


def test_links_resolve_against_the_linking_documents_directory(tmp_path: Path) -> None:
    docs = _docs(
        tmp_path,
        {
            "docs/a/one.md": _front()
            + "See [t](../b/two.md#part) and [s](three.md).\n",
            "docs/b/two.md": _front(),
            "docs/a/three.md": _front(),
        },
    )

    refs = di.build_references(docs)

    assert refs["docs/a/one.md"].links_out == ("docs/a/three.md", "docs/b/two.md")
    assert refs["docs/b/two.md"].links_in == ("docs/a/one.md",)


def test_external_links_and_non_document_targets_are_not_references(
    tmp_path: Path,
) -> None:
    docs = _docs(
        tmp_path,
        {
            "docs/a/one.md": _front()
            + "[web](https://example.com/x.md) [img](pic.png) [nodoc](missing.md)\n",
        },
    )

    refs = di.build_references(docs)

    assert refs["docs/a/one.md"].links_out == ()
    assert refs["docs/a/one.md"].unresolved == ("missing.md",)


def test_a_backticked_file_name_is_a_mention(tmp_path: Path) -> None:
    docs = _docs(
        tmp_path,
        {
            "docs/a/one.md": _front()
            + "Read `two.md` first; `absent.md` is not a document.\n",
            "docs/b/two.md": _front(),
        },
    )

    refs = di.build_references(docs)

    assert refs["docs/b/two.md"].mentions_in == ("docs/a/one.md",)
    assert refs["docs/a/one.md"].unresolved == ()


def test_the_three_kinds_stay_separate(tmp_path: Path) -> None:
    docs = _docs(
        tmp_path,
        {
            "docs/a/one.md": _front("two.md") + "[l](two.md) and `two.md`.\n",
            "docs/a/two.md": _front(),
        },
    )

    refs = di.build_references(docs)["docs/a/two.md"]

    assert (refs.related_in, refs.links_in, refs.mentions_in) == (
        ("docs/a/one.md",),
        ("docs/a/one.md",),
        ("docs/a/one.md",),
    )


def test_a_backticked_path_with_a_directory_is_a_mention(tmp_path: Path) -> None:
    docs = _docs(
        tmp_path,
        {
            "docs/a/one.md": _front()
            + "See `docs/b/two.md` and `rules/env.md` and `docs/x/absent.md`.\n",
            "docs/b/two.md": _front(),
        },
    )

    refs = di.build_references(docs)

    assert refs["docs/b/two.md"].mentions_in == ("docs/a/one.md",)
    assert refs["docs/a/one.md"].unresolved == ()
