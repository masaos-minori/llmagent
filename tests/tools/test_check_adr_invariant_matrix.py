"""tests/tools/test_check_adr_invariant_matrix.py
Tests for tools/check_adr_invariant_matrix.py.

Each scenario builds an in-memory Matrix table (as a list of lines) and calls
check_invariant_matrix_test_paths() directly, matching
tests/tools/test_check_known_deviation_sync.py's direct-function-call pattern.
Live `docs/10_adr/adr_01_index.md` validation (AC-1) is exercised separately by running
the tool against the real repository, not duplicated here as a unit test.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.check_adr_invariant_matrix as checker
from tools.check_adr_invariant_matrix import (
    check_adr_body_evidence_cells,
    check_body_index_agreement,
    check_invariant_matrix_test_paths,
)

_HEADER = "| INV | ADR | Invariant | Type | Timing | Gate | Verification Status |"
_SEPARATOR = "|-----|-----|-----------|------|--------|------|---------------------|"


def _matrix(*rows: str) -> list[str]:
    return [
        "## ADR Invariant Verification Matrix",
        "",
        _HEADER,
        _SEPARATOR,
        *rows,
        "",
        "## Next Section",
        "unrelated content",
    ]


class TestResolvableTestPath:
    def test_existing_test_path_produces_no_issue(self) -> None:
        lines = _matrix(
            "| INV-001 | ADR-001 | x | Unit Test | CI | Blocking | "
            "Confirmed (`tests/agent/test_startup.py::TestStartupOrchestratorSetupPrompt`, passing) |"
        )
        assert check_invariant_matrix_test_paths(lines) == []


class TestUnresolvableTestPath:
    def test_missing_file_produces_error(self) -> None:
        lines = _matrix(
            "| INV-999 | ADR-999 | x | Unit Test | CI | Blocking | "
            "Confirmed (`tests/nonexistent/test_fake.py::test_fake_thing`) |"
        )
        issues = check_invariant_matrix_test_paths(lines)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert "tests/nonexistent/test_fake.py::test_fake_thing" in issues[0].message


class TestCodeReferenceCellIsNotATestPath:
    """A cell like INV-003's `config_loader.py` `restrict_to()` has no `::`
    separator and must not be misread as a pytest node id."""

    def test_code_reference_without_double_colon_is_skipped(self) -> None:
        lines = _matrix(
            "| INV-003 | ADR-002 | x | Unit Test | CI | Blocking | "
            "Confirmed in code (`config_loader.py` `restrict_to()`); no test yet |"
        )
        assert check_invariant_matrix_test_paths(lines) == []


class TestNoTestYetRow:
    def test_row_with_no_backtick_path_is_skipped(self) -> None:
        lines = _matrix(
            "| INV-009 | ADR-009 | x | Integration Test | CI | Blocking | Not verified |"
        )
        assert check_invariant_matrix_test_paths(lines) == []


class TestMultipleRows:
    def test_only_the_broken_row_is_flagged(self) -> None:
        lines = _matrix(
            "| INV-001 | ADR-001 | x | Unit Test | CI | Blocking | "
            "Confirmed (`tests/agent/test_startup.py::TestStartupOrchestratorSetupPrompt`) |",
            "| INV-999 | ADR-999 | x | Unit Test | CI | Blocking | "
            "Confirmed (`tests/nonexistent/test_fake.py::test_fake_thing`) |",
        )
        issues = check_invariant_matrix_test_paths(lines)
        assert len(issues) == 1
        assert (
            "INV-999" not in issues[0].message
        )  # message cites the path, not the INV id
        assert "tests/nonexistent" in issues[0].message


class TestMissingMatrixHeading:
    def test_no_heading_returns_no_issues(self) -> None:
        lines = ["## Some Other Section", "content with no matrix table"]
        assert check_invariant_matrix_test_paths(lines) == []


# ---------------------------------------------------------------------------
# Rules that read the ADR bodies (ERROR severity)
# ---------------------------------------------------------------------------

_BODY_HEADER = "| Test | Verifies | Type | Blocking | Implementation |"
_BODY_SEPARATOR = "|---|---|---|---|---|"
_INDEX_HEADER = "| Invariant | Statement | Type | Timing | Gate | Verification Status |"
_INDEX_SEPARATOR = "|---|---|---|---|---|---|"


def _body(*rows: str, header: str = _BODY_HEADER) -> list[str]:
    """Build an ADR body with an `### Automated Tests` table from `rows`."""
    return [
        "## Verification",
        "",
        "### Automated Tests",
        "",
        header,
        _BODY_SEPARATOR,
        *rows,
        "",
        "### Startup Validation",
        "- unrelated content",
    ]


def _row(inv: str, implementation: str) -> str:
    return f"| a test | {inv} | Unit | Yes | {implementation} |"


def _index(*rows: str) -> list[str]:
    """Build an index matrix with the real six-column header from `rows`."""
    return [
        "## ADR Invariant Verification Matrix",
        "",
        _INDEX_HEADER,
        _INDEX_SEPARATOR,
        *rows,
        "",
        "## Next Section",
    ]


def _index_row(invariant: str, status: str) -> str:
    return f"| {invariant} | statement | Unit Test | CI | Blocking | {status} |"


class TestBodyEmptyCellWithoutMarker:
    @pytest.mark.parametrize("cell", ["-", "", "\u2014"])
    def test_empty_implementation_cell_is_reported(self, cell: str) -> None:
        issues = check_adr_body_evidence_cells("adr_x.md", _body(_row("INV-03", cell)))
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_x.md"
        assert "INV-03" in issues[0].message

    def test_line_number_points_at_the_row(self) -> None:
        issues = check_adr_body_evidence_cells("adr_x.md", _body(_row("INV-01", "-")))
        assert issues[0].line_no == 7  # heading, blank, header, separator, first row

    def test_two_invariants_in_one_row_are_both_named(self) -> None:
        issues = check_adr_body_evidence_cells(
            "adr_x.md", _body(_row("INV-01 and INV-02", "-"))
        )
        assert "INV-01" in issues[0].message
        assert "INV-02" in issues[0].message


class TestBodyEmptyCellWithMarker:
    def test_not_verified_marker_is_an_explicit_status(self) -> None:
        lines = _body(_row("INV-03", "Not verified (no automated test exists)"))
        assert check_adr_body_evidence_cells("adr_x.md", lines) == []

    def test_cited_test_is_an_explicit_status(self) -> None:
        lines = _body(_row("INV-01", "`tests/agent/test_startup.py::test_a`"))
        assert check_adr_body_evidence_cells("adr_x.md", lines) == []


class TestBodyIndexAgreement:
    def test_equal_file_sets_produce_no_issue(self) -> None:
        index = _index(
            _index_row("ADR-001 INV-01", "Confirmed (`tests/agent/test_a.py::test_x`)")
        )
        bodies = {"001": _body(_row("INV-01", "`tests/agent/test_a.py::test_x`"))}
        assert check_body_index_agreement(index, bodies) == []

    def test_bare_file_and_node_id_count_as_the_same_file(self) -> None:
        index = _index(_index_row("ADR-001 INV-01", "Confirmed (`tests/a/test_a.py`)"))
        bodies = {"001": _body(_row("INV-01", "`tests/a/test_a.py::TestX::test_y`"))}
        assert check_body_index_agreement(index, bodies) == []

    def test_rows_naming_two_adrs_are_split(self) -> None:
        index = _index(
            _index_row(
                "ADR-002 INV-01, INV-02 and ADR-004 INV-07, INV-10",
                "Confirmed (`tests/a/test_a.py::t`)",
            )
        )
        bodies = {
            "002": _body(_row("INV-01", "`tests/a/test_a.py::t`")),
            "004": _body(_row("INV-07", "`tests/a/test_a.py::t`")),
        }
        assert check_body_index_agreement(index, bodies) == []


class TestBodyIndexContainment:
    def test_body_subset_of_index_is_accepted(self) -> None:
        index = _index(
            _index_row(
                "ADR-001 INV-01",
                "Confirmed (`tests/a/test_a.py::test_x`, `tests/b/test_b.py::extra`)",
            )
        )
        bodies = {"001": _body(_row("INV-01", "`tests/a/test_a.py::test_x`"))}
        assert check_body_index_agreement(index, bodies) == []

    def test_extra_index_citation_on_a_shared_row_is_accepted(self) -> None:
        index = _index(
            _index_row(
                "ADR-001 INV-01, INV-09",
                "Confirmed (`tests/a/test_a.py::x`, `tests/b/test_b.py::y`)",
            )
        )
        bodies = {
            "001": _body(
                _row("INV-01", "`tests/a/test_a.py::x`"),
                _row("INV-09", "`tests/b/test_b.py::y`"),
            )
        }
        assert check_body_index_agreement(index, bodies) == []

    def test_body_files_not_covered_by_index_is_reported(self) -> None:
        index = _index(
            _index_row("ADR-001 INV-01", "Confirmed (`tests/a/test_a.py::test_x`)")
        )
        bodies = {"001": _body(_row("INV-01", "`tests/b/test_b.py::test_y`"))}
        issues = check_body_index_agreement(index, bodies)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert issues[0].line_no == 5
        assert "ADR-001 INV-01" in issues[0].message

    def test_body_with_union_over_several_rows_is_compared_as_a_union(self) -> None:
        index = _index(
            _index_row(
                "ADR-001 INV-01",
                "Confirmed (`tests/a/test_a.py::x`, `tests/b/test_b.py::y`)",
            )
        )
        bodies = {
            "001": _body(
                _row("INV-01", "`tests/a/test_a.py::x`"),
                _row("INV-01", "`tests/b/test_b.py::y`"),
            )
        }
        assert check_body_index_agreement(index, bodies) == []

    def test_only_the_uncovered_adr_of_a_multi_adr_row_is_reported(self) -> None:
        index = _index(
            _index_row(
                "ADR-002 INV-01 and ADR-004 INV-07",
                "Confirmed (`tests/a/test_a.py::t`)",
            )
        )
        bodies = {
            "002": _body(_row("INV-01", "`tests/a/test_a.py::t`")),
            "004": _body(_row("INV-07", "`tests/z/test_z.py::t`")),
        }
        issues = check_body_index_agreement(index, bodies)
        assert [("ADR-004 INV-07" in i.message) for i in issues] == [True]

    def test_no_finding_when_the_body_cites_no_test_file(self) -> None:
        index = _index(
            _index_row("ADR-001 INV-01", "Confirmed (`tests/a/test_a.py::t`)")
        )
        bodies = {"001": _body(_row("INV-01", "Not verified (no test)"))}
        assert check_body_index_agreement(index, bodies) == []

    def test_source_file_references_are_not_test_evidence(self) -> None:
        index = _index(_index_row("ADR-001 INV-01", "`scripts/agent/orchestrator.py`"))
        bodies = {"001": _body(_row("INV-01", "`tests/a/test_a.py::t`"))}
        assert check_body_index_agreement(index, bodies) == []


class TestIndexOnlyEvidence:
    def test_index_citation_with_no_body_row_is_reported(self) -> None:
        index = _index(
            _index_row("ADR-001 INV-01", "Confirmed (`tests/a/test_a.py::t`)")
        )
        bodies = {"001": _body(_row("INV-02", "`tests/a/test_a.py::t`"))}
        issues = checker.check_index_only_evidence(index, bodies)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert issues[0].line_no == 5
        assert "ADR-001 INV-01" in issues[0].message

    def test_body_row_without_cited_files_is_reported(self) -> None:
        index = _index(
            _index_row("ADR-001 INV-01", "Confirmed (`tests/a/test_a.py::t`)")
        )
        bodies = {"001": _body(_row("INV-01", "Not verified (no test)"))}
        issues = checker.check_index_only_evidence(index, bodies)
        assert len(issues) == 1
        assert "ADR-001 INV-01" in issues[0].message

    def test_body_citation_is_accepted_even_without_containment(self) -> None:
        index = _index(
            _index_row("ADR-001 INV-01", "Confirmed (`tests/a/test_a.py::t`)")
        )
        bodies = {"001": _body(_row("INV-01", "`tests/b/test_b.py::t`"))}
        assert checker.check_index_only_evidence(index, bodies) == []

    def test_extra_index_citation_on_a_shared_row_is_accepted(self) -> None:
        index = _index(
            _index_row(
                "ADR-001 INV-01, INV-09",
                "Confirmed (`tests/a/test_a.py::x`, `tests/b/test_b.py::y`)",
            )
        )
        bodies = {
            "001": _body(
                _row("INV-01", "`tests/a/test_a.py::x`"),
                _row("INV-09", "`tests/b/test_b.py::y`"),
            )
        }
        assert checker.check_index_only_evidence(index, bodies) == []

    def test_index_row_without_cited_files_is_out_of_scope(self) -> None:
        index = _index(
            _index_row(
                "ADR-001 INV-01", "Manual — Cadence: x. Expected evidence: y. Owner: o"
            )
        )
        bodies = {"001": _body(_row("INV-01", "Not verified"))}
        assert checker.check_index_only_evidence(index, bodies) == []

    def test_adr_without_a_body_is_skipped(self) -> None:
        index = _index(
            _index_row("ADR-009 INV-01", "Confirmed (`tests/a/test_a.py::t`)")
        )
        assert checker.check_index_only_evidence(index, {}) == []


class TestBodyTableBoundaries:
    def test_first_and_last_rows_are_both_parsed(self) -> None:
        lines = _body(
            _row("INV-01", "-"),
            _row("INV-02", "`tests/a/test_a.py::t`"),
            _row("INV-03", "-"),
        )
        issues = check_adr_body_evidence_cells("adr_x.md", lines)
        assert sorted("INV-01" in i.message for i in issues) == [False, True]
        assert {i.line_no for i in issues} == {7, 9}

    def test_missing_implementation_column_is_reported(self) -> None:
        header = "| Test | Verifies | Type | Blocking |"
        lines = _body("| a test | INV-01 | Unit | Yes |", header=header)
        issues = checker.check_adr_body_table_columns("adr_x.md", lines)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_x.md"
        assert issues[0].line_no == 5  # heading, blank, header row
        assert "Implementation" in issues[0].message

    def test_missing_verifies_column_is_reported(self) -> None:
        header = "| Test | Type | Blocking | Implementation |"
        lines = _body("| a test | Unit | Yes | `tests/a/test_a.py::t` |", header=header)
        issues = checker.check_adr_body_table_columns("adr_x.md", lines)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "Verifies" in issues[0].message

    def test_table_with_both_columns_is_clean(self) -> None:
        lines = _body(_row("INV-01", "Not verified"))
        assert checker.check_adr_body_table_columns("adr_x.md", lines) == []

    def test_unreadable_table_still_yields_no_row_findings(self) -> None:
        header = "| Test | Verifies | Type | Blocking |"
        lines = _body("| a test | INV-01 | Unit | Yes |", header=header)
        assert check_adr_body_evidence_cells("adr_x.md", lines) == []

    def test_missing_table_returns_no_issue(self) -> None:
        assert (
            check_adr_body_evidence_cells("adr_x.md", ["## Verification", "text"]) == []
        )

    def test_missing_table_reports_no_column_issue(self) -> None:
        assert (
            checker.check_adr_body_table_columns(
                "adr_x.md", ["## Verification", "text"]
            )
            == []
        )

    def test_row_with_wrong_cell_count_is_skipped(self) -> None:
        lines = _body("| a test | INV-01 | Unit |")
        assert check_adr_body_evidence_cells("adr_x.md", lines) == []


class TestExistingRuleUnchanged:
    def test_missing_cited_path_is_still_an_error(self) -> None:
        lines = _matrix(
            "| INV-999 | ADR-999 | x | Unit Test | CI | Blocking | "
            "Confirmed (`tests/nonexistent/test_fake.py::test_fake_thing`) |"
        )
        issues = check_invariant_matrix_test_paths(lines)
        assert [i.severity for i in issues] == ["ERROR"]


class TestCollectIssues:
    """collect_issues() against a minimal repository built under tmp_path."""

    _INDEX = """\
## ADR List

| ID | Title | Status | Group | File |
|----|-------|--------|-------|------|
| ADR-001 | First | Accepted | g | `10_adr/adr_a.md` |
| ADR-002 | Second | Accepted | g | `10_adr/adr_missing.md` |

## ADR Invariant Verification Matrix

| Invariant | Statement | Type | Timing | Gate | Verification Status |
|---|---|---|---|---|---|
| ADR-001 INV-01 | s | Unit Test | CI | Blocking | Confirmed (`tests/a/test_a.py::t`) |
| ADR-003 INV-01 | s | Unit Test | CI | Blocking | Not verified |

## Next Section
"""

    def _repo(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        adr_dir = tmp_path / "docs" / "10_adr"
        adr_dir.mkdir(parents=True)
        (adr_dir / "adr_01_index.md").write_text(self._INDEX, encoding="utf-8")
        body = "\n".join(_body(_row("INV-01", "-"), _row("INV-02", "Not verified (x)")))
        (adr_dir / "adr_a.md").write_text(body, encoding="utf-8")
        cited = tmp_path / "tests" / "a" / "test_a.py"
        cited.parent.mkdir(parents=True)
        # the cited file and node must exist for the index path and node checks
        cited.write_text("def t() -> None:\n    pass\n", encoding="utf-8")
        monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(checker, "ADR_INDEX", adr_dir / "adr_01_index.md")

    def test_all_body_rules_report_errors(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._repo(tmp_path, monkeypatch)
        issues = checker.collect_issues()
        assert {i.severity for i in issues} == {"ERROR"}
        messages = " | ".join(i.message for i in issues)
        assert "INV-01: Implementation cell is empty" in messages
        assert "ADR-002 file cannot be read" in messages
        assert "ADR-003 is named in the matrix but not in the ADR List" in messages

    def test_exit_code_is_nonzero_for_body_findings(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        self._repo(tmp_path, monkeypatch)
        assert checker.main(["--format", "json"]) == 1
        assert '"severity": "ERROR"' in capsys.readouterr().out

    def test_body_citation_with_missing_node_is_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._repo(tmp_path, monkeypatch)
        adr = tmp_path / "docs" / "10_adr" / "adr_a.md"
        adr.write_text(
            "\n".join(_body(_row("INV-01", "`tests/a/test_a.py::gone`"))),
            encoding="utf-8",
        )
        messages = [i.message for i in checker.collect_issues()]
        assert any("cited node 'gone' not found" in m for m in messages)

    def test_ci_runner_regex_import_still_works(self) -> None:
        from tools.check_adr_invariant_matrix import _TEST_PATH_RE

        match = _TEST_PATH_RE.search("`tests/a/test_a.py::TestX::test_y[1]`")
        assert match is not None
        assert match.groups() == ("tests/a/test_a.py", "TestX::test_y[1]")

    def test_missing_index_is_still_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(checker, "ADR_INDEX", tmp_path / "absent.md")
        issues = checker.collect_issues()
        assert [i.severity for i in issues] == ["ERROR"]


# ---------------------------------------------------------------------------
# Node validation (index and ADR body citations)
# ---------------------------------------------------------------------------

_NODE_MODULE = """\
class TestThing:
    def test_method(self) -> None:
        pass


def test_function() -> None:
    pass


async def test_async_function() -> None:
    pass
"""


@pytest.fixture
def cited_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A throwaway repository root with one cited test module."""
    module = tmp_path / "tests" / "a" / "test_a.py"
    module.parent.mkdir(parents=True)
    module.write_text(_NODE_MODULE, encoding="utf-8")
    monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
    return tmp_path


def _cited(node: str) -> list[str]:
    return _matrix(
        f"| INV-001 | ADR-001 | x | Unit Test | CI | Blocking | "
        f"Confirmed (`tests/a/test_a.py::{node}`) |"
    )


class TestNodeValidation:
    def test_missing_node_in_existing_file_is_an_error(self, cited_repo: Path) -> None:
        issues = check_invariant_matrix_test_paths(_cited("test_gone"))
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert "test_gone" in issues[0].message

    @pytest.mark.parametrize(
        "node",
        [
            "test_function",
            "test_async_function",
            "TestThing",
            "TestThing::test_method",
        ],
    )
    def test_class_qualified_node_is_accepted(
        self, cited_repo: Path, node: str
    ) -> None:
        assert check_invariant_matrix_test_paths(_cited(node)) == []

    def test_wrong_class_for_a_method_is_still_found_by_name(
        self, cited_repo: Path
    ) -> None:
        """A segment is matched by name against the file's classes and functions."""
        assert check_invariant_matrix_test_paths(_cited("TestOther::test_method")) != []

    def test_parameterized_id_suffix_is_stripped(self, cited_repo: Path) -> None:
        assert check_invariant_matrix_test_paths(_cited("test_function[a-b]")) == []

    def test_call_parentheses_suffix_is_stripped(self, cited_repo: Path) -> None:
        assert check_invariant_matrix_test_paths(_cited("test_function()")) == []

    def test_unparseable_file_is_an_error(self, cited_repo: Path) -> None:
        (cited_repo / "tests" / "a" / "test_a.py").write_text("def (:\n")
        issues = check_invariant_matrix_test_paths(_cited("test_function"))
        assert len(issues) == 1
        assert "cannot parse" in issues[0].message

    def test_edited_file_is_re_read(self, cited_repo: Path) -> None:
        assert check_invariant_matrix_test_paths(_cited("test_new")) != []
        module = cited_repo / "tests" / "a" / "test_a.py"
        module.write_text(_NODE_MODULE + "\n\ndef test_new() -> None:\n    pass\n")
        assert check_invariant_matrix_test_paths(_cited("test_new")) == []


class TestBodyCitations:
    def test_body_citation_with_missing_node_is_an_error(
        self, cited_repo: Path
    ) -> None:
        lines = ["intro", "See `tests/a/test_a.py::test_gone` for the proof."]
        issues = checker.check_adr_body_citations("adr_x.md", lines)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_x.md"
        assert issues[0].line_no == 2

    def test_path_less_body_citation_is_an_error(self, cited_repo: Path) -> None:
        lines = ["Covered by `test_a.py::TestThing`."]
        issues = checker.check_adr_body_citations("adr_x.md", lines)
        assert len(issues) == 1
        assert "file not found: test_a.py" in issues[0].message

    def test_resolved_body_citation_is_clean(self, cited_repo: Path) -> None:
        lines = ["Covered by `tests/a/test_a.py::TestThing::test_method`."]
        assert checker.check_adr_body_citations("adr_x.md", lines) == []

    def test_text_without_a_node_citation_is_ignored(self, cited_repo: Path) -> None:
        lines = ["See `tests/a/test_a.py` and `scripts/x.py` and `fetch_tools()`."]
        assert checker.check_adr_body_citations("adr_x.md", lines) == []


# ---------------------------------------------------------------------------
# Static skip-family marker detection (REQ-002)
# ---------------------------------------------------------------------------

_MARKED_MODULE = """\
import pytest


@pytest.mark.skip(reason="needs an optional capability")
def test_skipped() -> None:
    pass


@pytest.mark.skipif(True, reason="environment gate")
def test_skipif() -> None:
    pass


@pytest.mark.xfail(reason="known gap")
def test_xfail() -> None:
    pass


@pytest.mark.parametrize("x", [1])
def test_parametrized(x: int) -> None:
    pass


@pytest.mark.skip
class TestSkippedClass:
    def test_method(self) -> None:
        pass
"""


@pytest.fixture
def marked_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A throwaway repository root with one module carrying skip-family markers."""
    module = tmp_path / "tests" / "a" / "test_a.py"
    module.parent.mkdir(parents=True)
    module.write_text(_MARKED_MODULE, encoding="utf-8")
    monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
    return tmp_path


class TestSkippedCitation:
    def test_skipped_citation_reports_error(self, marked_repo: Path) -> None:
        issues = check_invariant_matrix_test_paths(_cited("test_skipped"))
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "skip" in issues[0].message
        assert "Exception: <id>" in issues[0].message

    def test_skipif_citation_reports_error(self, marked_repo: Path) -> None:
        issues = check_invariant_matrix_test_paths(_cited("test_skipif"))
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "skipif" in issues[0].message

    def test_xfail_citation_reports_error(self, marked_repo: Path) -> None:
        issues = check_invariant_matrix_test_paths(_cited("test_xfail"))
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "xfail" in issues[0].message

    def test_class_level_marker_marks_cited_method(self, marked_repo: Path) -> None:
        issues = check_invariant_matrix_test_paths(
            _cited("TestSkippedClass::test_method")
        )
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "skip" in issues[0].message

    def test_unmarked_citation_in_marked_file_is_clean(self, marked_repo: Path) -> None:
        assert check_invariant_matrix_test_paths(_cited("test_parametrized")) == []

    def test_module_pytestmark_skipif_marks_every_node(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        module = tmp_path / "tests" / "a" / "test_a.py"
        module.parent.mkdir(parents=True)
        module.write_text(
            "import pytest\n\n"
            "pytestmark = pytest.mark.skipif(True, reason='env gate')\n\n"
            "def test_function() -> None:\n    pass\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
        issues = check_invariant_matrix_test_paths(_cited("test_function"))
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "pytestmark" in issues[0].message

    def test_non_skip_pytestmark_is_accepted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Pins the match to skip/skipif/xfail only: a `usefixtures` pytestmark
        (as in tests/mcp_servers/shell/test_shell_server_auth.py) is not skip-family."""
        module = tmp_path / "tests" / "a" / "test_a.py"
        module.parent.mkdir(parents=True)
        module.write_text(
            "import pytest\n\n"
            'pytestmark = pytest.mark.usefixtures("firejail_on_path")\n\n'
            "def test_function() -> None:\n    pass\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
        assert check_invariant_matrix_test_paths(_cited("test_function")) == []

    def test_exception_marker_suppresses_skip_error(self, marked_repo: Path) -> None:
        lines = _matrix(
            "| INV-001 | ADR-001 | x | Unit Test | CI | Blocking | "
            "Confirmed (`tests/a/test_a.py::test_skipped`; Exception: EXC-001) |"
        )
        assert check_invariant_matrix_test_paths(lines) == []

    @pytest.mark.parametrize(
        "reference",
        ["Exception:", "Exception: !bad", "Exceptions: EXC-001"],
    )
    def test_malformed_exception_reference_is_reported(
        self, marked_repo: Path, reference: str
    ) -> None:
        lines = _matrix(
            "| INV-001 | ADR-001 | x | Unit Test | CI | Blocking | "
            f"Confirmed (`tests/a/test_a.py::test_skipped`; {reference}) |"
        )
        issues = check_invariant_matrix_test_paths(lines)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"


# ---------------------------------------------------------------------------
# Cadence / expected-evidence rules (REQ-004)
# ---------------------------------------------------------------------------


def _status_row(status: str) -> str:
    return f"| ADR-001 INV-01 | s | Manual Review | CI | Non-Blocking | {status} |"


class TestManualPartialCadence:
    def test_missing_cadence_reports_errors(self) -> None:
        lines = _matrix(
            _status_row("Manual — procedure: code review. Owner: Repository owner")
        )
        issues = checker.check_manual_partial_fields(lines)
        assert [i.severity for i in issues] == ["ERROR", "ERROR"]
        assert {i.line_no for i in issues} == {5}
        assert any("Cadence:" in i.message for i in issues)
        assert any("Expected evidence:" in i.message for i in issues)

    def test_cadence_present_ok(self) -> None:
        lines = _matrix(
            _status_row(
                "Manual — procedure: code review. Cadence: each release review. "
                "Expected evidence: a review record. Owner: Repository owner"
            )
        )
        assert checker.check_manual_partial_fields(lines) == []

    def test_partial_row_missing_expected_evidence_reports_once(self) -> None:
        lines = _matrix(
            _status_row(
                "Partial — scope: x. Cadence: each deployment review. Owner: Owner"
            )
        )
        issues = checker.check_manual_partial_fields(lines)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "Expected evidence:" in issues[0].message

    def test_confirmed_row_needs_no_cadence(self) -> None:
        lines = _matrix(_status_row("Confirmed (`tests/a/test_a.py::t`)"))
        assert checker.check_manual_partial_fields(lines) == []


# ---------------------------------------------------------------------------
# Not verified plus Blocking rule (REQ-009)
# ---------------------------------------------------------------------------


class TestNotVerifiedBlocking:
    def test_index_not_verified_with_blocking_gate_is_reported(self) -> None:
        index = _index(_index_row("ADR-001 INV-01", "Not verified"))
        issues = checker.check_not_verified_blocking(index, {}, {})
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert issues[0].line_no == 5
        assert "ADR-001 INV-01" in issues[0].message

    def test_index_non_blocking_gate_is_accepted(self) -> None:
        index = _index(
            "| ADR-001 INV-01 | s | Unit Test | CI | Non-Blocking | Not verified |"
        )
        assert checker.check_not_verified_blocking(index, {}, {}) == []

    def test_index_exception_reference_suppresses_the_error(self) -> None:
        index = _index(
            "| ADR-001 INV-01 | s | Unit Test | CI | Blocking | "
            "Not verified (Exception: EXC-001) |"
        )
        assert checker.check_not_verified_blocking(index, {}, {}) == []

    def test_body_not_verified_with_blocking_yes_is_reported(self) -> None:
        bodies = {"001": _body(_row("INV-01", "Not verified"))}
        adr_files = {"001": "docs/10_adr/adr_x.md"}
        issues = checker.check_not_verified_blocking([], bodies, adr_files)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_x.md"
        assert issues[0].line_no == 7
        assert "INV-01" in issues[0].message

    def test_body_not_verified_with_blocking_no_is_accepted(self) -> None:
        body = _body("| a test | INV-01 | Unit | No | Not verified |")
        issues = checker.check_not_verified_blocking(
            [], {"001": body}, {"001": "docs/10_adr/adr_x.md"}
        )
        assert issues == []

    def test_body_cited_row_is_out_of_scope(self) -> None:
        body = _body(_row("INV-01", "`tests/a/test_a.py::t`"))
        issues = checker.check_not_verified_blocking(
            [], {"001": body}, {"001": "docs/10_adr/adr_x.md"}
        )
        assert issues == []


# ---------------------------------------------------------------------------
# Exception reference grammar (shared with the CI runner, row 03)
# ---------------------------------------------------------------------------


class TestExceptionGrammar:
    @pytest.mark.parametrize(
        "cell",
        [
            "Confirmed (Exception: EXC-001)",
            "Exception: a.b_c-d1",
        ],
    )
    def test_valid_references_match(self, cell: str) -> None:
        assert checker._EXCEPTION_RE.search(cell) is not None

    @pytest.mark.parametrize("cell", ["Exception:", "Exception: !x"])
    def test_invalid_references_do_not_match(self, cell: str) -> None:
        assert checker._EXCEPTION_RE.search(cell) is None


# ---------------------------------------------------------------------------
# adrval001: escaped-pipe cell split (AC-1) and malformed-row / matrix-shape
# findings (AC-2). Fixtures are red until the row-02 parser and row-03 checker
# land (release unit matrix-gaps).
# ---------------------------------------------------------------------------


def _matrix_section_with_prose(*rows: str) -> list[str]:
    """Index-style matrix section shaped like docs/10_adr/adr_01_index.md:
    prose between the heading and the table, and a differently-shaped h3
    sibling table after it (the Pipeline Mapping Summary stand-in). The
    sibling table must never be scanned for matrix-row malformations."""
    return [
        "## ADR Invariant Verification Matrix",
        "",
        "Introductory prose before the matrix table.",
        "",
        _INDEX_HEADER,
        _INDEX_SEPARATOR,
        *rows,
        "",
        "### Pipeline Mapping Summary",
        "",
        "| Pipeline Stage | Invariants Covered |",
        "|---|---|",
        "| CI (pull request), confirmed | ADR-001 INV-01 |",
        "",
        "## Next Section",
    ]


class TestEscapedPipeSplitAc1:
    def test_escaped_pipe_keeps_one_cell_ac1(self) -> None:
        from tools._adr_matrix_core import _split_row

        assert _split_row(r"| a \| b | c |") == [r"a \| b", "c"]

    def test_ordinary_pipe_still_splits_ac1(self) -> None:
        from tools._adr_matrix_core import _split_row

        assert _split_row("| a | b | c |") == ["a", "b", "c"]


class TestMalformedTableRowsAc2:
    """malformed_table_rows() surfaces rows whose cell count differs from the
    header; tools/check_adr_invariant_matrix.py turns them into findings."""

    def _index_malformed(self, *rows: str) -> list[tuple[int, int, int]]:
        from tools._adr_matrix_core import (
            _MATRIX_HEADING,
            _SECTION_HEADING_RE,
            malformed_table_rows,
        )

        return malformed_table_rows(
            _matrix_section_with_prose(*rows),
            _MATRIX_HEADING,
            boundary=_SECTION_HEADING_RE,
        )

    def test_short_index_row_returned_with_counts_ac2(self) -> None:
        found = self._index_malformed(
            "| ADR-001 INV-01 | s | Unit Test | CI | Blocking | Not verified |",
            "| ADR-001 INV-02 | s | Unit Test | CI |",
        )
        assert found == [(8, 4, 6)]

    def test_long_index_row_returned_with_counts_ac2(self) -> None:
        found = self._index_malformed(
            "| ADR-001 INV-01 | s | Unit Test | CI | Blocking | Not verified | x |",
        )
        assert found == [(7, 7, 6)]

    def test_escaped_pipe_never_counts_as_a_split_ac2(self) -> None:
        found = self._index_malformed(
            r"| ADR-001 INV-01 | a \| b | Unit Test | CI | Blocking | Not verified |",
        )
        assert found == []

    def test_valid_rows_and_sibling_tables_are_not_reported_ac2(self) -> None:
        found = self._index_malformed(
            "| ADR-001 INV-01 | s | Unit Test | CI | Blocking | Not verified |",
        )
        assert found == []

    def test_body_rows_returned_and_valid_neighbours_ignored_ac2(self) -> None:
        from tools._adr_matrix_core import (
            _AUTOMATED_TESTS_HEADING,
            malformed_table_rows,
        )

        lines = _body(
            _row("INV-01", "`tests/a/test_a.py::t`"),
            "| a test | INV-02 | Unit |",
            r"| a \| test | INV-03 | Unit | Yes | `tests/a/test_a.py::t2` |",
        )
        assert malformed_table_rows(lines, _AUTOMATED_TESTS_HEADING) == [(8, 3, 5)]

    def test_table_without_rows_returns_nothing_ac2(self) -> None:
        from tools._adr_matrix_core import _MATRIX_HEADING, malformed_table_rows

        assert malformed_table_rows(["## Verification", "text"], _MATRIX_HEADING) == []


class TestCollectIssuesMatrixShapeAc2:
    """collect_issues() reports each malformed matrix row and a missing or
    empty index matrix (file and line named), keeping clean matrices silent."""

    _VALID_ROW = (
        "| ADR-001 INV-01 | s | Unit Test | CI | Blocking | "
        "Confirmed (`tests/a/test_a.py::t`) |"
    )
    # Same matrix with a status that cites no test file: keeps the reverse
    # evidence rule quiet in fixtures whose body table records no evidence.
    _CODE_REF_ROW = (
        "| ADR-001 INV-01 | s | Unit Test | CI | Blocking | "
        "Confirmed in code (`config_loader.py` `restrict_to()`) |"
    )
    _BASE_INDEX = f"""\
## ADR List

| ID | Title | Status | Group | File |
|----|-------|--------|-------|------|
| ADR-001 | First | Accepted | g | `10_adr/adr_a.md` |

## ADR Invariant Verification Matrix

{_INDEX_HEADER}
{_INDEX_SEPARATOR}
{_VALID_ROW}

## Next Section
"""

    _CODE_REF_INDEX = _BASE_INDEX.replace(_VALID_ROW, _CODE_REF_ROW)

    def _index_with(self, extra_row: str) -> str:
        return self._BASE_INDEX.replace(
            self._VALID_ROW, f"{self._VALID_ROW}\n{extra_row}"
        )

    def _line_of(self, index_text: str, row: str) -> int:
        return index_text.splitlines().index(row) + 1

    def _repo(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        index_text: str,
        body_rows: tuple[str, ...] | None = None,
        body_header: str = _BODY_HEADER,
    ) -> None:
        adr_dir = tmp_path / "docs" / "10_adr"
        adr_dir.mkdir(parents=True)
        (adr_dir / "adr_01_index.md").write_text(index_text, encoding="utf-8")
        rows = body_rows or (
            "| a test | INV-01 | Unit | Yes | `tests/a/test_a.py::t` |",
        )
        (adr_dir / "adr_a.md").write_text(
            "\n".join(_body(*rows, header=body_header)), encoding="utf-8"
        )
        cited = tmp_path / "tests" / "a" / "test_a.py"
        cited.parent.mkdir(parents=True)
        cited.write_text("def t() -> None:\n    pass\n", encoding="utf-8")
        monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(checker, "ADR_INDEX", adr_dir / "adr_01_index.md")

    def test_clean_index_matrix_stays_silent_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._repo(tmp_path, monkeypatch, self._BASE_INDEX)
        assert checker.collect_issues() == []

    def test_short_index_row_reported_with_counts_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        short = "| ADR-001 INV-02 | s | Unit Test | CI |"
        index_text = self._index_with(short)
        self._repo(tmp_path, monkeypatch, index_text)
        issues = checker.collect_issues()
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert issues[0].line_no == self._line_of(index_text, short)
        assert "has 4 cells" in issues[0].message
        assert "header has 6" in issues[0].message
        assert f"line {self._line_of(index_text, short)}" in issues[0].message

    def test_long_index_row_reported_with_counts_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        long = "| ADR-001 INV-02 | s | Unit Test | CI | Blocking | Not verified | x |"
        index_text = self._index_with(long)
        self._repo(tmp_path, monkeypatch, index_text)
        issues = checker.collect_issues()
        assert len(issues) == 1
        assert issues[0].file == "adr_01_index.md"
        assert issues[0].line_no == self._line_of(index_text, long)
        assert "has 7 cells" in issues[0].message
        assert "header has 6" in issues[0].message

    def test_short_body_row_reported_at_its_line_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._repo(
            tmp_path,
            monkeypatch,
            self._BASE_INDEX,
            body_rows=(
                "| a test | INV-01 | Unit | Yes | `tests/a/test_a.py::t` |",
                "| a test | INV-02 | Unit |",
            ),
        )
        issues = checker.collect_issues()
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_a.md"
        assert issues[0].line_no == 8
        assert "has 3 cells" in issues[0].message
        assert "header has 5" in issues[0].message

    def test_missing_header_column_reports_row_and_header_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._repo(
            tmp_path,
            monkeypatch,
            self._CODE_REF_INDEX,
            body_rows=(
                "| a test | INV-02 | Unit | Yes |",
                "| a test | INV-01 | Unit | Yes | `tests/a/test_a.py::t` |",
            ),
            body_header="| Test | Verifies | Type | Blocking |",
        )
        issues = checker.collect_issues()
        assert len(issues) == 2
        by_line = {i.line_no: i for i in issues}
        assert by_line[5].file == "adr_a.md"
        assert "Implementation" in by_line[5].message  # the existing header rule
        assert by_line[8].file == "adr_a.md"
        assert "has 5 cells" in by_line[8].message
        assert "header has 4" in by_line[8].message

    def test_index_matrix_without_table_is_reported_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        index_text = """\
## ADR List

| ID | Title | Status | Group | File |
|----|-------|--------|-------|------|
| ADR-001 | First | Accepted | g | `10_adr/adr_a.md` |

## ADR Invariant Verification Matrix

## Next Section
"""
        self._repo(tmp_path, monkeypatch, index_text)
        issues = checker.collect_issues()
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_01_index.md"
        assert "invariant matrix" in issues[0].message
        assert "data rows" in issues[0].message

    def test_index_matrix_with_header_only_is_reported_ac2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        index_text = f"""\
## ADR List

| ID | Title | Status | Group | File |
|----|-------|--------|-------|------|
| ADR-001 | First | Accepted | g | `10_adr/adr_a.md` |

## ADR Invariant Verification Matrix

{_INDEX_HEADER}
{_INDEX_SEPARATOR}

## Next Section
"""
        self._repo(tmp_path, monkeypatch, index_text)
        issues = checker.collect_issues()
        assert len(issues) == 1
        assert issues[0].file == "adr_01_index.md"
        assert "invariant matrix" in issues[0].message
        assert "data rows" in issues[0].message
