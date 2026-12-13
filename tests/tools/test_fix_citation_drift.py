"""tests/tools/test_fix_citation_drift.py

Characterization tests for tools/fix_citation_drift.py, the rebase renumberer, over a
throwaway git repository built inside `tmp_path`: the citation outcomes the tool reports,
the `--accept-mapped` acceptance, the second-pass no-op, the clean-document no-op, and the
`main()` CLI surface. `ROOT` is pointed at the fixture root so the tool's git calls run
inside `tmp_path`; every assertion records behavior as it exists at HEAD, not desired behavior.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys

import pytest

import tools.fix_citation_drift as fixer

SOURCE_LINES = [f"line {number}" for number in range(1, 21)]
SOURCE_LINES[13] = "def helper_alpha():"
SOURCE = "\n".join(SOURCE_LINES) + "\n"

HEADER = "### Target file\n`scripts/cited.py`\n\n"
DOC = (
    HEADER
    + "- single form `scripts/cited.py:12`\n"
    + "- range form `scripts/cited.py:12-15`\n"
    + "- list form `scripts/cited.py:12,14,16`\n"
    + "- bare form `scripts/cited.py` line 12 stays put\n"
    + "- symbol form `helper_alpha` (14) `scripts/cited.py:14`\n"
)
DOC_SINGLE = HEADER + "- the claim `scripts/cited.py:12`\n"
DOC_RANGE = HEADER + "- the claim `scripts/cited.py:12-15`\n"
DOC_SYMBOL = HEADER + "- symbol claim `helper_alpha` `scripts/cited.py:12-15`\n"
DOC_LINE = 4


def _git(root: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, cwd=root
    ).stdout


def _head(root: pathlib.Path) -> str:
    return _git(root, "rev-parse", "HEAD").strip()


def _corpus(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> str:
    """Build the fixture repository, point ROOT at it, and return the base revision."""
    monkeypatch.setattr(fixer, "ROOT", tmp_path)
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "fixture@example.com")
    _git(tmp_path, "config", "user.name", "fixture")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "implementations").mkdir()
    (tmp_path / "scripts" / "cited.py").write_text(SOURCE, encoding="utf-8")
    (tmp_path / "implementations" / "fixture_doc.md").write_text(DOC, encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    return _head(tmp_path)


def _changed(base: str, head: str) -> set[str]:
    diff = subprocess.run(
        ["git", "diff", "--name-only", base, head],
        capture_output=True,
        text=True,
        cwd=fixer.ROOT,
    ).stdout
    return {line.strip() for line in diff.splitlines() if line.strip()}


def _process(
    doc: str, base: str, head: str, accept_mapped: bool = False
) -> tuple[int, list[tuple[int, str, str, str]], list[tuple[int, str, str]]]:
    return fixer.process_document(
        fixer.ROOT / "implementations" / "fixture_doc.md",
        doc,
        "scripts/cited.py",
        base,
        head,
        _changed(base, head),
        dry_run=True,
        accept_mapped=accept_mapped,
    )


def _rewrite_source(root: pathlib.Path, lines: list[str], message: str) -> None:
    (root / "scripts" / "cited.py").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    _git(root, "commit", "-q", "-am", message)


def _base_lines() -> list[str]:
    lines = [f"line {number}" for number in range(1, 21)]
    lines[13] = "def helper_alpha():"
    return lines


def _run_main(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    base: str,
    head: str,
    extra: list[str],
) -> int:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "fix_citation_drift.py",
            "--base",
            base,
            "--head",
            head,
            "--doc-rev",
            head,
            "--docs",
            "implementations/fixture_*.md",
            "--plan",
            "",
            *extra,
        ],
    )
    return fixer.main()


def test_unchanged_source_file_is_skipped_before_resolution(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    assert _changed(base, base) == set()
    dirty, manual, pending = _process(DOC_RANGE, base, base)
    assert (dirty, manual, pending) == (0, [], [])


def test_unchanged_block_keeps_its_number_and_rewrites_nothing(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[19] = "line 20 edited below the cited block"
    _rewrite_source(tmp_path, lines, "edit a line outside the cited block")
    head = _head(tmp_path)
    # The positional resolver has no `ok` status: a block whose content is identical is
    # reported as `moved` at the same number, so no rewrite is pending.
    start, status = fixer.resolve(base, head, "scripts/cited.py", 12, 15)
    assert (start, status) == (12, "moved")
    dirty, manual, pending = _process(DOC_RANGE, base, head)
    assert (dirty, manual, pending) == (0, [], [])
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_symbol_at_the_cited_line_reports_ok(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    start, status = fixer.resolve_name(
        base, base, "scripts/cited.py", "helper_alpha", 14
    )
    assert (start, status) == (14, "ok")


def test_moved_renumbers_every_citation_form(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines.insert(0, "inserted line")
    _rewrite_source(tmp_path, lines, "insert above the cited block")
    head = _head(tmp_path)
    dirty, manual, pending = _process(DOC, base, head)
    assert manual == []
    assert dirty == 6
    assert pending == [
        (4, "`scripts/cited.py:12`", "`scripts/cited.py:13`"),
        (5, "`scripts/cited.py:12-15`", "`scripts/cited.py:13-16`"),
        (6, "`scripts/cited.py:12,14,16`", "`scripts/cited.py:13,15,17`"),
        (7, "line 12", "line 13"),
        (8, "`scripts/cited.py:14`", "`scripts/cited.py:15`"),
        (8, "`helper_alpha` (14)", "`helper_alpha` (15)"),
    ]
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_removed_reports_the_citation_for_manual_rewriting(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[11:15] = []
    _rewrite_source(tmp_path, lines, "delete the cited block")
    head = _head(tmp_path)
    start, status = fixer.resolve(base, head, "scripts/cited.py", 12, 15)
    assert (start, status) == (None, "removed")
    dirty, manual, pending = _process(DOC_RANGE, base, head)
    assert (dirty, pending) == (0, [])
    assert len(manual) == 1
    number, path, token, description = manual[0]
    assert (number, path, token) == (DOC_LINE, "scripts/cited.py", "12-15")
    assert description.startswith("removed |")
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_ambiguous_reports_the_count_of_matching_positions(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[11] = "line 12 edited"
    lines += ["line 12", "line 12"]
    _rewrite_source(tmp_path, lines, "duplicate the cited line")
    head = _head(tmp_path)
    start, status = fixer.resolve(base, head, "scripts/cited.py", 12, 12)
    assert (start, status) == (None, "ambiguous(2)")
    dirty, manual, pending = _process(DOC_SINGLE, base, head)
    assert (dirty, pending) == (0, [])
    assert len(manual) == 1
    assert manual[0][3].startswith("ambiguous(2) |")


def test_mapped_is_reported_without_the_accept_mapped_flag(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[12] = "line 13 edited"
    _rewrite_source(tmp_path, lines, "edit the cited block in place")
    head = _head(tmp_path)
    start, status = fixer.resolve(base, head, "scripts/cited.py", 12, 15)
    assert (start, status) == (12, "mapped")
    dirty, manual, pending = _process(DOC_SYMBOL, base, head)
    assert (dirty, pending) == (0, [])
    assert len(manual) == 1
    assert manual[0][3].startswith("mapped |")
    assert not any(entry[3].startswith("mapped-symbol-accepted") for entry in manual)


def test_accept_mapped_records_the_note_and_renumbers_a_shifted_block(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[12] = "line 13 edited"
    lines.insert(0, "inserted line")
    _rewrite_source(tmp_path, lines, "shift and edit the cited block")
    head = _head(tmp_path)
    start, status = fixer.resolve(base, head, "scripts/cited.py", 12, 15)
    assert (start, status) == (13, "mapped")
    dirty, manual, pending = _process(DOC_SYMBOL, base, head, accept_mapped=True)
    assert manual == [
        (DOC_LINE, "scripts/cited.py", "12-15", "mapped-symbol-accepted: helper_alpha")
    ]
    assert dirty == 1
    assert pending == [
        (DOC_LINE, "`scripts/cited.py:12-15`", "`scripts/cited.py:13-16`")
    ]
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_second_pass_skips_an_already_rewritten_citation(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _corpus(tmp_path, monkeypatch)
    doc_path = tmp_path / "implementations" / "fixture_doc.md"
    pending = [(DOC_LINE, "`scripts/cited.py:12-15`", "`scripts/cited.py:13-16`")]
    assert fixer.apply_to_tree(doc_path, pending) == (1, [])
    # The pending token no longer exists in the working tree, so the second pass reports it
    # as skipped instead of shifting the number a second time.
    assert fixer.apply_to_tree(doc_path, pending) == (
        0,
        [(DOC_LINE, "`scripts/cited.py:12-15`")],
    )


def test_clean_document_no_op_exits_zero(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    assert _run_main(tmp_path, monkeypatch, base, base, []) == 0
    printed = capsys.readouterr().out
    assert "changes: 0" in printed
    assert "applied: 0" in printed
    assert "skipped (citation already rewritten in the working tree): 0" in printed
    assert "manual: 0" in printed
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_partially_deleted_list_renumbers_only_the_surviving_element(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[11:15] = []
    _rewrite_source(tmp_path, lines, "delete the cited block")
    head = _head(tmp_path)
    dirty, manual, pending = _process(DOC, base, head)
    # Each element of a comma-separated list is resolved on its own, so a list whose cited
    # block is deleted keeps the deleted elements as they were written while the surviving
    # element is renumbered onto the position the deleted block mapped to.
    assert dirty == 1
    assert len(manual) == 7
    assert all(entry[3].startswith("removed |") for entry in manual)
    assert pending == [
        (6, "`scripts/cited.py:12,14,16`", "`scripts/cited.py:12,14,12`")
    ]
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_dry_run_writes_nothing_and_a_manual_case_exits_one(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines[11:15] = []
    _rewrite_source(tmp_path, lines, "delete the cited block")
    head = _head(tmp_path)
    assert _run_main(tmp_path, monkeypatch, base, head, ["--dry-run"]) == 1
    printed = capsys.readouterr().out
    assert "changes: 1" in printed
    assert "applied: 0" in printed
    assert "manual: 7" in printed
    assert "removed" in printed
    assert (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    ) == DOC


def test_apply_writes_the_document_when_not_dry_running(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    base = _corpus(tmp_path, monkeypatch)
    lines = _base_lines()
    lines.insert(0, "inserted line")
    _rewrite_source(tmp_path, lines, "insert above the cited block")
    head = _head(tmp_path)
    assert _run_main(tmp_path, monkeypatch, base, head, []) == 0
    printed = capsys.readouterr().out
    assert "changes: 6" in printed
    assert "applied: 6" in printed
    written = (tmp_path / "implementations" / "fixture_doc.md").read_text(
        encoding="utf-8"
    )
    assert "`scripts/cited.py:13-16`" in written
    assert "`helper_alpha` (15)" in written
    assert "`scripts/cited.py:12-15`" not in written
