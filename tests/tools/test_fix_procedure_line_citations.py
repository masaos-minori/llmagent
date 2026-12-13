"""tests/tools/test_fix_procedure_line_citations.py

Unit tests for tools/fix_procedure_line_citations.py over a synthetic procedure document:
one case per rule stated in the tool's docstring — the clean-document no-op, the dry-run
default, the `--apply` write, the tight-span re-cite, the `name()` needle, the
multi-identifier and absent-identifier switches to symbol-only form, the `--window` spread
rule, the missing-cited-file report, and the non-existent procedure path. The cited source
file is created under `tmp_path` and `ROOT_DIR` is pointed there.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.fix_procedure_line_citations as fixer

SOURCE = (
    "def alpha():\n"
    "    alpha marker\n"
    "\n"
    "def beta():\n"
    "\n"
    "gamma marker\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "\n"
    "gamma marker again\n"
)
CITED = "scripts/contract.py"


def _corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Write the cited source file, point ROOT_DIR at tmp_path, and return the fixture root."""
    monkeypatch.setattr(fixer, "ROOT_DIR", tmp_path)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "contract.py").write_text(SOURCE, encoding="utf-8")
    return tmp_path


def _doc(root: Path, line: str) -> Path:
    doc = root / "procedure.md"
    doc.write_text(line + "\n", encoding="utf-8")
    return doc


def test_clean_document_reports_nothing_and_exits_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- the file `{CITED}:1` is cited correctly")
    assert fixer.fix_document(doc, apply=False, window=12) == ([], [])
    assert fixer.main([str(doc)]) == 0
    assert "No citation corrections needed." in capsys.readouterr().out
    assert (
        doc.read_text(encoding="utf-8")
        == f"- the file `{CITED}:1` is cited correctly\n"
    )


def test_single_identifier_is_recited_to_its_tight_span(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:9` defines `alpha`")
    assert fixer.fix_document(doc, apply=False, window=12) == (
        [f"`{CITED}:9` -> `{CITED}:1-2` (doc line 1)"],
        [],
    )
    doc = _doc(root, f"- `{CITED}:9` defines `beta`")
    assert fixer.fix_document(doc, apply=False, window=12) == (
        [f"`{CITED}:9` -> `{CITED}:4` (doc line 1)"],
        [],
    )


def test_name_paren_citation_needle_drops_the_parentheses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:9` is `alpha()`")
    assert fixer.fix_document(doc, apply=False, window=12) == (
        [f"`{CITED}:9` -> `{CITED}:1-2` (doc line 1)"],
        [],
    )


def test_multi_identifier_line_switches_to_the_symbol_only_form(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:9` relates `alpha` and `beta`")
    assert fixer.fix_document(doc, apply=False, window=12) == (
        [f"`{CITED}:9` -> `{CITED}` (doc line 1)"],
        [],
    )


def test_identifier_absent_from_the_cited_file_switches_to_the_symbol_only_form(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:9` defines `delta`")
    assert fixer.fix_document(doc, apply=False, window=12) == (
        [f"`{CITED}:9` -> `{CITED}` (doc line 1)"],
        [],
    )


def test_window_rule_switches_a_wide_spread_to_the_symbol_only_form(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:1` cites `gamma`")
    assert fixer.fix_document(doc, apply=False, window=12) == (
        [f"`{CITED}:1` -> `{CITED}` (doc line 1)"],
        [],
    )
    # The default window is the characterized constant: the same document resolved through
    # the CLI without --window reports the same switch.
    assert fixer.main([str(doc)]) == 1
    assert (
        f"would change: `{CITED}:1` -> `{CITED}` (doc line 1)"
        in capsys.readouterr().out
    )
    # The same document is re-cited to the span when the window covers the spread, so the
    # switch is the window rule and not an accident of the fixture.
    assert fixer.fix_document(doc, apply=False, window=20) == (
        [f"`{CITED}:1` -> `{CITED}:6-20` (doc line 1)"],
        [],
    )
    assert fixer.fix_document(doc, apply=False, window=1) == (
        [f"`{CITED}:1` -> `{CITED}` (doc line 1)"],
        [],
    )


def test_dry_run_default_returns_one_and_leaves_the_document_unwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:9` defines `alpha`")
    assert fixer.main([str(doc)]) == 1
    printed = capsys.readouterr().out
    assert f"would change: `{CITED}:9` -> `{CITED}:1-2` (doc line 1)" in printed
    assert doc.read_text(encoding="utf-8") == f"- `{CITED}:9` defines `alpha`\n"


def test_apply_writes_the_corrected_document_with_a_trailing_newline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, f"- `{CITED}:9` defines `alpha`")
    assert fixer.main([str(doc), "--apply"]) == 1
    printed = capsys.readouterr().out
    assert f"applied: `{CITED}:9` -> `{CITED}:1-2` (doc line 1)" in printed
    written = doc.read_text(encoding="utf-8")
    assert written == f"- `{CITED}:1-2` defines `alpha`\n"
    assert written.endswith("\n")


def test_missing_cited_file_is_reported_and_never_rewritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(root, "- `scripts/missing.py:1` defines `alpha`")
    changes, reported = fixer.fix_document(doc, apply=False, window=12)
    assert changes == []
    assert reported == ["missing_file: scripts/missing.py (doc line 1)"]
    assert fixer.main([str(doc)]) == 1
    printed = capsys.readouterr().out
    assert "missing_file: scripts/missing.py (doc line 1)" in printed
    assert (
        doc.read_text(encoding="utf-8") == "- `scripts/missing.py:1` defines `alpha`\n"
    )


def test_nonexistent_procedure_path_exits_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    doc = tmp_path / "absent.md"
    assert fixer.main([str(doc)]) == 2
    assert f"environment_error: {doc} is not a file" in capsys.readouterr().err
