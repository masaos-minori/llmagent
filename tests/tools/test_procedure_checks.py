"""tests/tools/test_procedure_checks.py
Tests for tools/_procedure_checks.py (the single check table) and tools/check_procedures.py
(the one public command): clean, stale, structurally incomplete, the own-target note, Plan
selection, `--only`, `--quiet`, `--gates`, and the in-process versus subprocess equivalence
that lets the three checkers run in process.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools import _inprocess_checks as ic
from tools import _procedure_checks as pc
from tools import check_procedures as cp

STRUCTURE = "check_workitem_structure.py"
CITATIONS = "check_procedure_line_citations.py"
STALE = "detect_stale_references.py"
STALE_BODY = "Stale: 1 mismatch(es) detected.\n  - symbol_missing: Symbol 'x' not found"
NEW_TARGET_BODY = (
    "Stale: 1 mismatch(es) detected.\n"
    "  - new_target_exists: Target file declared new already exists: tools/made.py"
)
DOC = Path("implementations/20260101-000000_01_tools_made.py.md")


class FakeRunner:
    """A stand-in for `run_checker` that records calls and returns scripted results."""

    def __init__(self, results: dict[str, tuple[int, str, str]] | None = None) -> None:
        self.results = results or {}
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    def __call__(
        self, root: Path, tool: str, *args: str, cwd: Path | None = None
    ) -> tuple[int, str, str]:
        self.calls.append((tool, args))
        return self.results.get(tool, (0, "", ""))


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeRunner:
    runner = FakeRunner()
    monkeypatch.setattr(pc, "run_checker", runner)
    return runner


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temporary repository root for the public command."""
    (tmp_path / "implementations").mkdir()
    (tmp_path / "plans").mkdir()
    (tmp_path / DOC).write_text("## Goal\n", encoding="utf-8")
    monkeypatch.setattr(cp, "REPO_ROOT", tmp_path)
    return tmp_path


def test_the_table_names_the_three_checks_once() -> None:
    assert pc.CHECK_NAMES == ("structure", "citations", "stale")
    assert [tool for _, tool, _ in pc.CHECKS] == [STRUCTURE, CITATIONS, STALE]


def test_a_clean_document_passes_every_check(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cp.main([str(DOC)]) == 0
    out = capsys.readouterr().out
    for name in pc.CHECK_NAMES:
        assert f"{name}: pass" in out
    assert [tool for tool, _ in fake.calls] == [STRUCTURE, CITATIONS, STALE]
    assert fake.calls[0][1] == ("--file", str(DOC))


def test_a_stale_reference_exits_one_and_reports_the_finding(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.results[STALE] = (1, STALE_BODY, "")
    assert cp.main([str(DOC)]) == 1
    out = capsys.readouterr().out
    assert "stale: exit 1" in out
    assert "symbol_missing" in out
    assert "structure: pass" in out


def test_a_structurally_incomplete_document_exits_one(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.results[STRUCTURE] = (1, "missing-section: ## Goal", "")
    assert cp.main([str(DOC)]) == 1
    assert "structure: exit 1" in capsys.readouterr().out


def test_the_own_created_target_is_noted_but_still_counted(
    fake: FakeRunner, tmp_path: Path
) -> None:
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "made.py").write_text("", encoding="utf-8")
    (tmp_path / "implementations").mkdir()
    (tmp_path / DOC).write_text(
        "## Implementation\n### Target file\n`tools/made.py` (new)\n", encoding="utf-8"
    )
    fake.results[STALE] = (1, NEW_TARGET_BODY, "")
    results = pc.check_document(DOC, root=tmp_path)
    stale = results[-1]
    assert stale.code == 1
    assert "own created target" in stale.note


def test_a_new_target_finding_without_the_file_gets_no_note(
    fake: FakeRunner, tmp_path: Path
) -> None:
    (tmp_path / "implementations").mkdir()
    (tmp_path / DOC).write_text(
        "## Implementation\n### Target file\n`tools/made.py` (new)\n", encoding="utf-8"
    )
    fake.results[STALE] = (1, NEW_TARGET_BODY, "")
    assert pc.check_document(DOC, root=tmp_path)[-1].note == ""


def _plan_with_marker(root: Path, stamp: str | None) -> Path:
    plan = Path("plans/p.md")
    marker = f"<!-- timestamp: {stamp} -->\n" if stamp else ""
    (root / plan).write_text(f"## Goal\n{marker}", encoding="utf-8")
    return plan


def test_plan_selection_uses_the_marker_in_name_order_and_skips_done(
    tmp_path: Path,
) -> None:
    impl = tmp_path / "implementations"
    (impl / "done").mkdir(parents=True)
    (tmp_path / "plans").mkdir()
    for name in ("20260101-000000_02_b.md", "20260101-000000_01_a.md", "other_01.md"):
        (impl / name).write_text("x", encoding="utf-8")
    (impl / "done" / "20260101-000000_03_c.md").write_text("x", encoding="utf-8")
    plan = _plan_with_marker(tmp_path, "20260101-000000")
    picked = pc.select_documents(plan, root=tmp_path)
    assert [p.name for p in picked] == [
        "20260101-000000_01_a.md",
        "20260101-000000_02_b.md",
    ]


def test_plan_selection_by_pattern_needs_no_marker(tmp_path: Path) -> None:
    (tmp_path / "implementations").mkdir()
    (tmp_path / "plans").mkdir()
    (tmp_path / "implementations" / "zz_one.md").write_text("x", encoding="utf-8")
    plan = _plan_with_marker(tmp_path, None)
    assert [p.name for p in pc.select_documents(plan, "zz_*.md", tmp_path)] == [
        "zz_one.md"
    ]
    with pytest.raises(pc.SelectionError):
        pc.select_documents(plan, root=tmp_path)


def test_a_plan_without_a_marker_or_pattern_is_a_usage_error(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _plan_with_marker(repo, None)
    assert cp.main(["--plan", "plans/p.md"]) == 2
    assert "no pass timestamp marker" in capsys.readouterr().err


def test_the_plan_selector_checks_each_selected_document(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _plan_with_marker(repo, "20260101-000000")
    assert cp.main(["--plan", "plans/p.md", "--quiet"]) == 0
    assert f"clean: {DOC}" in capsys.readouterr().out


def test_an_empty_selection_is_reported_and_passes(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _plan_with_marker(repo, "29990101-000000")
    assert cp.main(["--plan", "plans/p.md"]) == 0
    assert "no open procedure documents" in capsys.readouterr().out


def test_only_runs_one_check(fake: FakeRunner, repo: Path) -> None:
    assert cp.main([str(DOC), "--only", "citations"]) == 0
    assert [tool for tool, _ in fake.calls] == [CITATIONS]


def test_quiet_hides_pass_lines_but_keeps_findings(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.results[STALE] = (1, STALE_BODY, "")
    assert cp.main([str(DOC), "--quiet"]) == 1
    out = capsys.readouterr().out
    assert "stale: exit 1" in out
    assert "pass" not in out
    assert "clean:" not in out


@pytest.mark.parametrize(
    "argv",
    [[], ["a.md", "--plan", "plans/p.md"], ["a.md", "--pattern", "x*.md"]],
)
def test_usage_errors_exit_two(argv: list[str], fake: FakeRunner, repo: Path) -> None:
    with pytest.raises(SystemExit) as raised:
        cp.main(argv)
    assert raised.value.code == 2


def test_a_missing_document_exits_two(
    fake: FakeRunner, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cp.main(["implementations/no_such.md"]) == 2
    assert "not a file" in capsys.readouterr().err


def test_gates_run_once_after_the_checks(
    fake: FakeRunner, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    order: list[str] = []
    fake_results = [(0, "gates ok", "")]

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        order.append(argv[-1])
        code, out, err = fake_results[0]
        return subprocess.CompletedProcess(argv, code, out, err)

    monkeypatch.setattr(cp.subprocess, "run", fake_run)
    assert cp.main([str(DOC), "--gates"]) == 0
    assert order == ["tools/run_validation_gates.py"]
    assert len(fake.calls) == 3


def test_a_failing_gate_run_counts_as_a_finding(
    fake: FakeRunner, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(argv, 1, "", "gate failed")

    monkeypatch.setattr(cp.subprocess, "run", fake_run)
    assert cp.main([str(DOC), "--gates"]) == 1


def _live_document() -> Path:
    root = ic.REPO_ROOT
    found = next((root / "implementations" / "done").glob("*.md"), None)
    if found is None:
        pytest.skip("no archived procedure document to check against")
    return found.relative_to(root)


def _live_plan() -> Path:
    root = ic.REPO_ROOT
    found = next((root / "plans" / "done").glob("*.md"), None)
    if found is None:
        pytest.skip("no archived plan document to check against")
    return found.relative_to(root)


def _live_issue() -> Path:
    root = ic.REPO_ROOT
    found = next((root / "issues" / "done").glob("*.md"), None)
    if found is None:
        pytest.skip("no archived issue document to check against")
    return found.relative_to(root)


def test_in_process_and_subprocess_agree_for_every_check(tmp_path: Path) -> None:
    """Three document classes per check give the same exit code and output either way.

    The structure checker classifies a document by its path inside the repository, so it is
    compared on archived repository documents (an uncaught crash would differ only in its
    traceback frames, which `tools/_inprocess_checks.py` documents); the citation and stale
    checkers are also compared on a temporary stale document and an incomplete one.
    """
    root = ic.REPO_ROOT
    stale = tmp_path / "stale.md"
    stale.write_text(
        "## Goal\nCites `tools/_inprocess_checks.py:33-36` and `no_such_name_here`.\n",
        encoding="utf-8",
    )
    incomplete = tmp_path / "incomplete.md"
    incomplete.write_text("## Goal\nonly this\n", encoding="utf-8")
    live = str(_live_document())
    docs = {
        "structure": [live, str(_live_plan()), str(_live_issue())],
        "citations": [live, str(stale), str(incomplete)],
        "stale": [live, str(stale), str(incomplete)],
    }
    for name, tool, args in pc.CHECKS:
        for doc in docs[name]:
            assert ic.run_checker(root, tool, *args, doc) == ic._subprocess(
                root, tool, (*args, doc), root
            )


def test_no_subprocess_is_started_for_the_in_process_checks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("a subprocess was started")

    monkeypatch.setattr(subprocess, "run", refuse)
    results = pc.check_document(_live_document())
    assert [r.name for r in results] == list(pc.CHECK_NAMES)
