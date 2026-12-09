"""tests/tools/test_check_procedure_line_citations.py

Unit tests for tools/check_procedure_line_citations.py over a synthetic procedure document:
the `name()` citation form, the non-quiet output, and a citation whose cited range is a blank
line. The cited source file is created under `tmp_path` and `ROOT_DIR` is pointed there.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.check_procedure_line_citations as checker

SOURCE = (
    "def build_input_schema(model: type[BaseModel]) -> dict[str, Any]:\n"
    "second line\n"
    "\n"
    "fourth line\n"
)


def _corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Write the cited source file, point ROOT_DIR at tmp_path, and return the document directory."""
    monkeypatch.setattr(checker, "ROOT_DIR", tmp_path)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "contract.py").write_text(SOURCE, encoding="utf-8")
    return tmp_path


def _doc(root: Path, line: str) -> Path:
    doc = root / "procedure.md"
    doc.write_text(f"{line}\n", encoding="utf-8")
    return doc


def test_a_parenthesized_symbol_citation_matches_the_line_that_defines_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(
        root, "- `build_input_schema()` (`scripts/contract.py:1`) keeps its contract"
    )
    assert checker.check_document(doc, quiet=True) == []


def test_a_parenthesized_symbol_citation_still_reports_drift_when_the_range_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(
        root, "- `build_input_schema()` (`scripts/contract.py:4`) is the cited range"
    )
    assert checker.check_document(doc, quiet=True) == [
        "drift: scripts/contract.py:4-4 `build_input_schema()` found at line 1 (doc line 1)"
    ]


def test_non_quiet_mode_prints_the_citing_line_and_the_cited_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(
        root, "- `build_input_schema()` (`scripts/contract.py:1`) keeps its contract"
    )
    assert checker.check_document(doc, quiet=False) == []
    printout = capsys.readouterr().out.splitlines()
    assert printout == [
        "doc line 1: - `build_input_schema()` (`scripts/contract.py:1`) keeps its contract",
        "scripts/contract.py:1-1 -> def build_input_schema(model: type[BaseModel]) -> dict[str, Any]:",
    ]


def test_a_citation_to_a_blank_line_is_a_finding_and_does_not_raise(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _corpus(tmp_path, monkeypatch)
    doc = _doc(
        root, "- `build_input_schema()` (`scripts/contract.py:3`) is a blank line"
    )
    assert checker.check_document(doc, quiet=False) == [
        "drift: scripts/contract.py:3-3 `build_input_schema()` found at line 1 (doc line 1)"
    ]
    assert capsys.readouterr().out.splitlines() == [
        "doc line 1: - `build_input_schema()` (`scripts/contract.py:3`) is a blank line",
        "scripts/contract.py:3-3 -> ",
    ]
