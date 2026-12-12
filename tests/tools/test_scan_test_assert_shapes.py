"""tests/tools/test_scan_test_assert_shapes.py
Unit tests for tools/scan_test_assert_shapes.py on a temporary test tree.

Requirement citation: `AGENTS.md` Global Rule 7 (the repeated assertion-shape scan of the
gitreview007 test-quality pass, `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md`
AC-2, extracted so the scan is re-runnable on any test tree).
"""

from __future__ import annotations

from pathlib import Path

import tools.scan_test_assert_shapes as shapes

CONDITIONAL = """import pytest

def test_only_when_state_matches():
    if state:
        assert state == "ready"
"""

DISJUNCTIVE = """import pytest

def test_accepts_either_shape():
    assert code == "denied" or code == "unauthorized"
"""

RAISES_ONLY = """import pytest

def test_refuses_unexpected_argument():
    with pytest.raises(ValidationError):
        model.model_validate({"dry_run": True})
"""

HELPER_ASSERT = """from tests.helpers import reported_codes

def test_records_the_code():
    reported_codes(record)
"""

NO_ASSERT = """def test_records_the_change():
    result = service.run()
    print(result)
"""

HELPERS = {"reported_codes"}


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_reports_conditional_and_disjunctive_pins(tmp_path: Path) -> None:
    conditional = _write(tmp_path, "tests/x/test_conditional.py", CONDITIONAL)
    disjunctive = _write(tmp_path, "tests/x/test_disjunctive.py", DISJUNCTIVE)
    findings = shapes.scan_file(conditional, HELPERS) + shapes.scan_file(
        disjunctive, HELPERS
    )
    assert len(findings) == 2
    assert "test_only_when_state_matches" in findings[0]
    assert "cond_if=[4]" in findings[0]
    assert "disj=[4]" in findings[1]


def test_raises_only_test_is_an_assertion(tmp_path: Path) -> None:
    path = _write(tmp_path, "tests/x/test_raises.py", RAISES_ONLY)
    assert shapes.scan_file(path, HELPERS) == []


def test_body_without_an_assertion_is_reported(tmp_path: Path) -> None:
    path = _write(tmp_path, "tests/x/test_no_assert.py", NO_ASSERT)
    findings = shapes.scan_file(path, HELPERS)
    assert len(findings) == 1
    assert "no_assert=True" in findings[0]


def test_helper_names_are_arguments_not_assumptions(tmp_path: Path) -> None:
    path = _write(tmp_path, "tests/x/test_helper.py", HELPER_ASSERT)
    # Without the helper name the body has no visible assertion; with it the call is the assertion.
    assert "no_assert=True" in shapes.scan_file(path, set())[0]
    assert shapes.scan_file(path, HELPERS) == []


def test_directory_walk_reports_and_exit_codes(tmp_path: Path) -> None:
    _write(tmp_path, "tests/x/test_clean.py", RAISES_ONLY)
    _write(tmp_path, "tests/x/test_shape.py", DISJUNCTIVE)
    assert shapes.main([str(tmp_path)]) == 1
    assert shapes.main([str(tmp_path), "--helper", "reported_codes"]) == 1
    assert shapes.main([str(tmp_path / "tests" / "x" / "test_clean.py")]) == 0


def test_unreadable_path_is_a_usage_error(tmp_path: Path) -> None:
    assert shapes.main([str(tmp_path / "missing.py")]) == 2
