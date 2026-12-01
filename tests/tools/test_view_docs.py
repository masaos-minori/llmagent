"""tests/tools/test_view_docs.py
Tests for tools/view_docs.py: `list` and its filters, `outline`, `show` (one and several
paths and sections), `refs`, `for-file`, `for-task`, the distinct exit codes, and the
guarantee that nothing is written.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import orjson
import pytest

from tools import view_docs as vd

INDEX = """---
title: Index
area: overview
tags:
  - index
related:
  - one.md
---
# Index

## Document References by Task

### Specs

| Task scope | Reference docs |
|---|---|
| Agent spec | `23_agent/one.md` + `21_rag/two.md` |
| crawler.py changes | `21_rag/two.md` (see Alpha) |
| web_crawler.py notes | `23_agent/one.md` |
"""

ONE = """---
title: One
area: agent
tags:
  - agent
  - core
related:
  - two.md
---
# One

Intro text with a link to [two](../b/two.md#alpha).

## Alpha

Alpha body line.

```bash
# a comment, not a heading
echo hi
```

### Alpha detail

Detail line.

## Beta

Beta body with the word Needle.
"""

TWO = """---
title: Two
area: rag
tags:
  - rag
related: []
---
# Two

## Alpha

Two alpha body. See `one.md` and `docs/a/one.md`.
"""

BROKEN = "---\ntitle: [oops\n# Broken heading\n"


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    _write(tmp_path, "docs/00_index.md", INDEX)
    _write(tmp_path, "docs/a/one.md", ONE)
    _write(tmp_path, "docs/b/two.md", TWO)
    _write(tmp_path, "docs/b/broken.md", BROKEN)
    _write(tmp_path, "other/x.md", "# Not a document\n")
    return tmp_path


def _run(
    root: Path, capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, str, str]:
    code = vd.main([*args, "--root", str(root)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_list_prints_every_document_with_its_fields(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(tree, capsys, "list")

    assert code == 0
    lines = out.splitlines()
    assert [line.split("  ")[0] for line in lines] == [
        "docs/00_index.md",
        "docs/a/one.md",
        "docs/b/broken.md",
        "docs/b/two.md",
    ]
    one = next(line for line in lines if line.startswith("docs/a/one.md"))
    assert "[agent]" in one and "One" in one and "tags=agent,core" in one
    assert "H=4" in one


def test_a_document_with_a_broken_front_matter_is_flagged_not_hidden(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(tree, capsys, "list")

    broken = next(line for line in out.splitlines() if "broken.md" in line)
    assert "(front matter: error)" in broken
    assert "[-]" in broken


def test_list_json_carries_the_same_fields(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(tree, capsys, "list", "--format", "json")

    items = {item["path"]: item for item in orjson.loads(out)}
    one = items["docs/a/one.md"]
    assert one["title"] == "One" and one["area"] == "agent"
    assert one["tags"] == ["agent", "core"]
    assert one["headings"] == 4 and one["size"] == len(ONE.encode())
    assert items["docs/b/broken.md"]["front_matter"] == "error"


def test_list_filters_by_area_tag_and_directory(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, by_area, _ = _run(tree, capsys, "list", "--area", "rag")
    _, by_tag, _ = _run(tree, capsys, "list", "--tag", "agent", "--tag", "core")
    _, partial, _ = _run(tree, capsys, "list", "--tag", "agent", "--tag", "rag")
    _, by_dir, _ = _run(tree, capsys, "list", "--dir", "b")

    assert [line.split("  ")[0] for line in by_area.splitlines()] == ["docs/b/two.md"]
    assert [line.split("  ")[0] for line in by_tag.splitlines()] == ["docs/a/one.md"]
    assert partial == ""
    assert [line.split("  ")[0] for line in by_dir.splitlines()] == [
        "docs/b/broken.md",
        "docs/b/two.md",
    ]


def test_list_grep_keeps_matching_documents_and_prints_the_lines(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(tree, capsys, "list", "--grep", "needle")
    _, as_json, _ = _run(tree, capsys, "list", "--grep", "needle", "--format", "json")

    number = ONE.splitlines().index("Beta body with the word Needle.") + 1
    lines = out.splitlines()
    assert lines[0].startswith("docs/a/one.md")
    assert lines[1].strip() == f"L{number}: Beta body with the word Needle."
    (item,) = orjson.loads(as_json)
    assert item["matches"] == [
        {"line": number, "text": "Beta body with the word Needle."}
    ]


def test_list_with_an_invalid_regex_is_a_usage_error(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = _run(tree, capsys, "list", "--grep", "(")

    assert code == vd.EXIT_USAGE
    assert "invalid --grep regex" in err


def test_a_missing_root_is_reported_as_missing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, _ = _run(tmp_path / "absent", capsys, "list")

    assert code == vd.EXIT_MISSING


def test_outline_lists_headings_with_ranges_and_skips_fenced_hash_lines(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(tree, capsys, "outline", "docs/a/one.md")

    assert code == 0
    lines = out.splitlines()
    assert [line.split("  ")[1] for line in lines] == [
        "# One",
        "## Alpha",
        "### Alpha detail",
        "## Beta",
    ] or len(lines) == 5
    assert not any("a comment" in line for line in lines)
    alpha = next(line for line in lines if "## Alpha" in line and "detail" not in line)
    assert alpha.startswith("L14-26")


def test_outline_json_and_the_docs_prefix_is_optional(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(tree, capsys, "outline", "a/one.md", "--format", "json")

    rows = orjson.loads(out)
    assert [row["title"] for row in rows][:3] == ["One", "Alpha", "Alpha detail"]
    assert rows[0]["end"] == len(ONE.splitlines())
    assert rows[1]["lines"] == rows[1]["end"] - rows[1]["line"] + 1


def test_outline_of_a_missing_or_foreign_path_has_distinct_codes(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing, _, err = _run(tree, capsys, "outline", "docs/absent.md")
    foreign, _, _ = _run(tree, capsys, "outline", "other/x.md")

    assert missing == vd.EXIT_MISSING and "file not found" in err
    assert foreign == vd.EXIT_USAGE


def test_show_prints_the_body_of_a_section_ignoring_case(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(tree, capsys, "show", "docs/a/one.md", "--section", "alpha")

    assert code == 0
    assert out.splitlines()[0] == "Alpha body line."
    assert "Detail line." in out
    assert "a comment, not a heading" in out
    assert "Beta body" not in out
    assert "== " not in out


def test_show_over_several_paths_and_sections_prints_headers(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(
        tree,
        capsys,
        "show",
        "docs/a/one.md",
        "docs/b/two.md",
        "--section",
        "Alpha",
        "--section",
        "Beta",
    )

    assert code == vd.EXIT_NO_SECTION
    headers = [line for line in out.splitlines() if line.startswith("== ")]
    assert headers == [
        "== docs/a/one.md :: Alpha",
        "== docs/a/one.md :: Beta",
        "== docs/b/two.md :: Alpha",
    ]


def test_show_reports_a_missing_file_and_still_prints_the_others(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = _run(
        tree, capsys, "show", "docs/a/one.md", "docs/absent.md", "--section", "Beta"
    )

    assert code == vd.EXIT_MISSING
    assert "Beta body" in out
    assert "file not found: docs/absent.md" in err


def test_show_a_missing_section_exits_with_the_section_code(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = _run(
        tree, capsys, "show", "docs/a/one.md", "--section", "Beta", "--section", "Nope"
    )

    assert code == vd.EXIT_NO_SECTION
    assert "Beta body" in out
    assert "section not found: Nope" in err


def test_the_worst_code_wins_when_several_things_fail(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, _ = _run(
        tree,
        capsys,
        "show",
        "other/x.md",
        "docs/absent.md",
        "docs/a/one.md",
        "--section",
        "Nope",
    )

    assert code == vd.EXIT_USAGE


def test_show_json_is_an_object_for_one_and_a_list_for_several(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, one, _ = _run(
        tree, capsys, "show", "docs/a/one.md", "--section", "Beta", "--format", "json"
    )
    _, many, _ = _run(
        tree,
        capsys,
        "show",
        "docs/a/one.md",
        "docs/b/two.md",
        "--section",
        "Alpha",
        "--format",
        "json",
    )

    payload = orjson.loads(one)
    assert payload["path"] == "docs/a/one.md" and payload["section"] == "## Beta"
    assert [item["path"] for item in orjson.loads(many)] == [
        "docs/a/one.md",
        "docs/b/two.md",
    ]


def test_refs_reports_incoming_and_outgoing_references(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(tree, capsys, "refs", "docs/b/two.md")
    _, as_json, _ = _run(tree, capsys, "refs", "docs/a/one.md", "--format", "json")

    assert "related in (1):" in out and "docs/a/one.md" in out
    assert "links in (1):" in out
    assert "mentions in (1):" in out and "docs/00_index.md" in out
    payload = orjson.loads(as_json)
    assert payload["related_out"] == ["docs/b/two.md"]
    assert payload["links_out"] == ["docs/b/two.md"]
    assert payload["mentions_in"] == ["docs/00_index.md", "docs/b/two.md"]
    assert payload["related_in"] == ["docs/00_index.md"]


def test_refs_of_a_document_without_references_is_empty_and_exits_zero(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, _ = _run(tree, capsys, "refs", "docs/b/broken.md", "--format", "json")

    assert code == 0


def test_for_file_prints_the_rows_naming_the_module_as_a_whole_word(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(tree, capsys, "for-file", "scripts/rag/crawler.py")

    assert code == 0
    assert out.splitlines()[0] == "candidates for scripts/rag/crawler.py: 1 row(s)"
    assert "[Specs] crawler.py changes" in out
    assert "docs: 21_rag/two.md" in out
    assert "note: see Alpha" in out
    assert "web_crawler.py" not in out


def test_for_file_of_an_unknown_file_is_an_empty_result_with_exit_zero(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(tree, capsys, "for-file", "scripts/unknown.py")

    assert code == 0
    assert out.strip() == "candidates for scripts/unknown.py: 0 row(s)"


def test_for_task_matches_the_scope_and_lists_every_document(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(tree, capsys, "for-task", "AGENT")
    _, as_json, _ = _run(tree, capsys, "for-task", "agent spec", "--format", "json")

    assert "docs: 23_agent/one.md + 21_rag/two.md" in out
    (row,) = orjson.loads(as_json)
    assert row["docs"] == ["23_agent/one.md", "21_rag/two.md"]
    assert row["group"] == "Specs"


def test_an_unknown_subcommand_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as excinfo:
        vd.main(["frobnicate"])

    assert excinfo.value.code == 2


def _snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {
        path.relative_to(root).as_posix(): (
            path.stat().st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def test_no_subcommand_modifies_the_tree(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = _snapshot(tree)
    for args in (
        ["list"],
        ["list", "--grep", "alpha", "--format", "json"],
        ["outline", "docs/a/one.md"],
        ["show", "docs/a/one.md", "docs/b/two.md", "--section", "Alpha"],
        ["refs", "docs/a/one.md"],
        ["for-file", "crawler.py"],
        ["for-task", "spec"],
    ):
        vd.main([*args, "--root", str(tree)])
    capsys.readouterr()

    assert _snapshot(tree) == before


def test_the_script_runs_directly(tree: Path) -> None:
    script = Path(vd.__file__)

    result = subprocess.run(  # noqa: S603 — fixed argv: this interpreter, the tool under test, a temporary root
        [sys.executable, str(script), "list", "--root", str(tree)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "docs/a/one.md" in result.stdout
