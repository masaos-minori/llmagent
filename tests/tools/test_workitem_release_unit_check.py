"""tests/tools/test_workitem_release_unit_check.py
Companion for tools/_workitem_release_unit_check.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the `### Release units` declaration validator: entry grammar (name, phases,
reason), phase membership against the top-level Implementation steps numbers, the
block's required position inside `## Implementation steps`, the empty-block error,
and the `N/A` acceptance with its land-together contradiction check.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._workitem_release_unit_check as helper

pytestmark = pytest.mark.contract

_STEPS = "## Implementation steps\n\n1. first step\n2. second step\n"


def _plan(tmp_path: Path, tail: str) -> Path:
    doc = tmp_path / "plan.md"
    doc.write_text(f"## Goal\n\n- goal\n\n{_STEPS}{tail}## Next\n", encoding="utf-8")
    return doc


def _details(findings: list[dict[str, str]]) -> list[str]:
    return [f["detail"] for f in findings]


class TestNoDeclaration:
    def test_plan_without_the_block_is_unaffected(self, tmp_path: Path) -> None:
        assert helper.find_release_unit_findings(_plan(tmp_path, ""), tmp_path) == []

    def test_block_outside_implementation_steps_is_reported(
        self, tmp_path: Path
    ) -> None:
        doc = tmp_path / "plan.md"
        doc.write_text(
            f"## Goal\n\n### Release units\n\n"
            f"**Unit**: alpha | **Phases**: 1 | **Reason**: r\n\n{_STEPS}",
            encoding="utf-8",
        )
        findings = helper.find_release_unit_findings(doc, tmp_path)
        assert _details(findings) == [
            "release unit declaration: `### Release units` is outside "
            "`## Implementation steps`"
        ]


class TestValidDeclaration:
    def test_well_formed_entry_reports_nothing(self, tmp_path: Path) -> None:
        tail = (
            "\n### Release units\n\n"
            "**Unit**: alpha | **Phases**: 1, 2 | **Reason**: ships together\n"
        )
        assert helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path) == []

    def test_na_line_is_accepted(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\nN/A: not part of a release unit\n"
        assert helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path) == []

    def test_na_saying_phases_land_together_is_a_contradiction(
        self, tmp_path: Path
    ) -> None:
        tail = "\n### Release units\n\nN/A: the phases land together\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert "land together" in _details(findings)[0]


class TestEntryGrammar:
    def test_free_text_entry_is_reported(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\nship phases 1 and 2 together\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert (
            "expected `**Unit**: {name} | **Phases**: {N, N}" in _details(findings)[0]
        )

    def test_empty_name_is_reported(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\n**Unit**:  | **Phases**: 1 | **Reason**: r\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert _details(findings) == ["release unit declaration: missing unit name"]

    def test_empty_reason_is_reported(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\n**Unit**: alpha | **Phases**: 1 | **Reason**:\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert _details(findings) == ["release unit declaration: missing reason"]

    def test_non_numeric_phases_are_reported(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\n**Unit**: alpha | **Phases**: 1, x | **Reason**: r\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert "missing or non-numeric member phases" in _details(findings)[0]

    def test_phase_outside_the_step_numbers_is_reported(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\n**Unit**: alpha | **Phases**: 1, 5 | **Reason**: r\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert "phase(s) [5] are not top-level steps" in _details(findings)[0]

    def test_malformed_and_valid_entries_mix(self, tmp_path: Path) -> None:
        tail = (
            "\n### Release units\n\n"
            "**Unit**: alpha | **Phases**: 1 | **Reason**: r\n"
            "junk line\n"
        )
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert len(findings) == 1
        assert "junk line" in _details(findings)[0]

    def test_empty_block_is_reported(self, tmp_path: Path) -> None:
        tail = "\n### Release units\n\n"
        findings = helper.find_release_unit_findings(_plan(tmp_path, tail), tmp_path)
        assert _details(findings) == [
            "release unit declaration: block is empty (use `N/A: no release unit`)"
        ]
