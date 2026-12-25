"""tests/tools/test_view_workitem.py
Tests for tools/view_workitem.py: `list` for every kind and directory, its filters, the
tolerance for older work items, `show` of a named section in text and JSON, the distinct
exit codes, and the guarantee that nothing is written.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import orjson
import pytest

from tools import view_workitem as vw

ISSUE = """# Fix the {name} contract

## Priority
{priority}

## Summary
Make {name} strict.

## Target Files or Areas
- scripts/{name}.py
- tests/test_{name}.py (new)
- Unknown

## Dependencies
- None.

## Unresolved Questions
N/A: none
"""

PLAN = """## Goal
- Make the {name} change.

## Priority
Medium

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason | Related Requirement | Evidence | Related Tests | Status |
|---|---|---|---|---|---|---|
| `scripts/{name}.py` | Modify | r | REQ-1 | e | `tests/test_{name}.py` | Verified |
| | | | | | | |

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | first | Completed | 20261101 | 20261101 | |
| 2 | second | Pending | — | — | |

## Traceability
- **Source issue**: {source}
- **Source plan**: N/A
"""

PROCEDURE = """## Goal
Change {name}.

## Implementation
### Target file
- `scripts/{name}.py`

### Companion test files
- `tests/test_{name}.py`

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | do it | Completed | 20261101 | 20261101 | |

## Traceability
- **Source issue**: N/A: none
- **Source plan**: `plans/20261102-110000_plan.md`
"""


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _write(
        tmp_path,
        "issues/20261101-100000_aaa001_alpha.md",
        ISSUE.format(name="alpha", priority="High"),
    )
    _write(
        tmp_path,
        "issues/20261105-100000_aaa002_beta.md",
        "Generated at: 20261105-100000\n\n" + ISSUE.format(name="beta", priority="Low"),
    )
    _write(tmp_path, "issues/done/20260801-100000_old001_legacy.md", "# Legacy issue\n")
    _write(
        tmp_path,
        "plans/20261102-110000_plan.md",
        PLAN.format(name="alpha", source="issues/20261101-100000_aaa001_alpha.md"),
    )
    _write(
        tmp_path,
        "plans/done/20261001-110000_plan.md",
        PLAN.format(
            name="gamma", source="issues/done/20260801-100000_old001_legacy.md"
        ),
    )
    _write(
        tmp_path,
        "implementations/20261103-120000_01_scripts_alpha.py.md",
        PROCEDURE.format(name="alpha"),
    )
    _write(tmp_path, "routing.md", "# routing\n")
    return tmp_path


def _lines(repo: Path, capsys: pytest.CaptureFixture[str], *args: str) -> list[str]:
    assert vw.main(["list", *args, "--root", str(repo)]) == vw.EXIT_OK
    return [line for line in capsys.readouterr().out.splitlines() if line]


def _paths(lines: list[str]) -> list[str]:
    return [line.split("  ")[0] for line in lines]


def test_list_defaults_to_open_items_of_every_kind(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = _paths(_lines(repo, capsys))
    assert "issues/20261101-100000_aaa001_alpha.md" in paths
    assert "plans/20261102-110000_plan.md" in paths
    assert "implementations/20261103-120000_01_scripts_alpha.py.md" in paths
    assert not any("/done/" in path for path in paths)


def test_list_dir_done_and_all(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    done = _paths(_lines(repo, capsys, "--dir", "done"))
    assert done == [
        "issues/done/20260801-100000_old001_legacy.md",
        "plans/done/20261001-110000_plan.md",
    ]
    assert len(_paths(_lines(repo, capsys, "--dir", "all"))) == 6


def test_list_kind_filter_is_repeatable(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kinds = _lines(repo, capsys, "--kind", "plan", "--kind", "issue")
    assert all("[plan/" in line or "[issue/" in line for line in kinds)
    assert not any("[implementation-procedure/" in line for line in kinds)


def test_list_prefix_and_since_filter_by_file_name(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _paths(_lines(repo, capsys, "--kind", "issue", "--prefix", "20261105")) == [
        "issues/20261105-100000_aaa002_beta.md"
    ]
    since = _paths(_lines(repo, capsys, "--dir", "all", "--since", "20261102"))
    assert since == [
        "implementations/20261103-120000_01_scripts_alpha.py.md",
        "issues/20261105-100000_aaa002_beta.md",
        "plans/20261102-110000_plan.md",
    ]


def test_list_target_filter_matches_issue_plan_and_procedure_targets(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = _paths(_lines(repo, capsys, "--target", "scripts/alpha.py"))
    assert paths == [
        "implementations/20261103-120000_01_scripts_alpha.py.md",
        "issues/20261101-100000_aaa001_alpha.md",
        "plans/20261102-110000_plan.md",
    ]


def test_list_source_issue_finds_the_plan_filed_from_an_issue(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = _paths(
        _lines(
            repo,
            capsys,
            "--kind",
            "plan",
            "--dir",
            "all",
            "--source-issue",
            "issues/done/20260801-100000_old001_legacy.md",
        )
    )
    assert paths == ["plans/done/20261001-110000_plan.md"]


def test_list_json_reports_every_field(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        vw.main(["list", "--kind", "plan", "--format", "json", "--root", str(repo)])
        == 0
    )
    (item,) = orjson.loads(capsys.readouterr().out)
    assert item == {
        "path": "plans/20261102-110000_plan.md",
        "kind": "plan",
        "directory": "open",
        "title": "Make the alpha change.",
        "priority": "Medium",
        "status": "Completed; Pending",
        "summary": "Make the alpha change.",
        "targets": ["scripts/alpha.py"],
        "source_issue": "issues/20261101-100000_aaa001_alpha.md",
        "source_plan": "",
        "freeze": "Frozen",
        "release_unit": "",
    }


def test_list_issue_fields_and_a_leading_generated_at_line(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        vw.main(["list", "--kind", "issue", "--format", "json", "--root", str(repo)])
        == 0
    )
    items = {Path(i["path"]).name: i for i in orjson.loads(capsys.readouterr().out)}
    beta = items["20261105-100000_aaa002_beta.md"]
    assert beta["title"] == "Fix the beta contract"
    assert beta["priority"] == "Low"
    assert beta["targets"] == ["scripts/beta.py", "tests/test_beta.py"]


def test_an_older_work_item_with_missing_fields_reports_empty_values(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        vw.main(["list", "--dir", "done", "--format", "json", "--root", str(repo)]) == 0
    )
    legacy = next(
        i for i in orjson.loads(capsys.readouterr().out) if "legacy" in i["path"]
    )
    assert legacy["title"] == "Legacy issue"
    assert (legacy["priority"], legacy["summary"], legacy["targets"]) == ("", "", [])


def test_procedure_targets_include_the_companion_tests(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        vw.main(
            [
                "list",
                "--kind",
                "implementation-procedure",
                "--format",
                "json",
                "--root",
                str(repo),
            ]
        )
        == 0
    )
    (item,) = orjson.loads(capsys.readouterr().out)
    assert item["targets"] == ["scripts/alpha.py", "tests/test_alpha.py"]
    assert item["status"] == "Completed"
    assert item["source_plan"] == "plans/20261102-110000_plan.md"
    assert item["source_issue"] == ""


def test_show_prints_a_section_body_case_insensitively(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = "issues/20261101-100000_aaa001_alpha.md"
    assert (
        vw.main(["show", path, "--section", "dependencies", "--root", str(repo)]) == 0
    )
    assert capsys.readouterr().out.strip() == "- None."


def test_show_falls_back_to_a_third_level_section(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = "implementations/20261103-120000_01_scripts_alpha.py.md"
    assert vw.main(["show", path, "--section", "Target file", "--root", str(repo)]) == 0
    assert "`scripts/alpha.py`" in capsys.readouterr().out


def test_show_json_adds_the_table_of_a_section(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = "plans/20261102-110000_plan.md"
    assert (
        vw.main(
            [
                "show",
                path,
                "--section",
                "Execution Status",
                "--format",
                "json",
                "--root",
                str(repo),
            ]
        )
        == 0
    )
    payload = orjson.loads(capsys.readouterr().out)
    assert payload["section"] == "## Execution Status"
    assert payload["kind"] == "plan"
    assert payload["table"]["header"][2] == "Status"
    assert [row[2] for row in payload["table"]["rows"]] == ["Completed", "Pending"]


def test_show_json_has_no_table_for_a_prose_section(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = "issues/20261101-100000_aaa001_alpha.md"
    assert (
        vw.main(
            [
                "show",
                path,
                "--section",
                "Summary",
                "--format",
                "json",
                "--root",
                str(repo),
            ]
        )
        == 0
    )
    assert orjson.loads(capsys.readouterr().out)["table"] is None


@pytest.mark.parametrize(
    ("args", "code"),
    [
        (["show", "issues/absent.md", "--section", "x"], vw.EXIT_MISSING),
        (
            ["show", "issues/20261101-100000_aaa001_alpha.md", "--section", "nope"],
            vw.EXIT_NO_SECTION,
        ),
        (["show", "routing.md", "--section", "x"], vw.EXIT_USAGE),
    ],
)
def test_distinct_exit_codes(repo: Path, args: list[str], code: int) -> None:
    assert vw.main([*args, "--root", str(repo)]) == code


def test_a_missing_root_is_reported_as_missing(tmp_path: Path) -> None:
    assert vw.main(["list", "--root", str(tmp_path / "absent")]) == vw.EXIT_MISSING


def _snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {
        path.relative_to(root).as_posix(): (
            path.stat().st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".cache" not in path.relative_to(root).parts
    }


def test_the_viewer_never_modifies_the_tree(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = _snapshot(repo)
    for args in (
        ["list", "--dir", "all"],
        ["list", "--format", "json", "--target", "alpha"],
        ["show", "plans/20261102-110000_plan.md", "--section", "Execution Status"],
        [
            "show",
            "plans/20261102-110000_plan.md",
            "--section",
            "Goal",
            "--format",
            "json",
        ],
    ):
        vw.main([*args, "--root", str(repo)])
    capsys.readouterr()
    assert _snapshot(repo) == before


def test_the_script_runs_directly(repo: Path) -> None:
    script = Path(vw.__file__)
    result = subprocess.run(
        [sys.executable, str(script), "list", "--dir", "all", "--root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "issues/20261101-100000_aaa001_alpha.md" in result.stdout


# --- list --grep ---------------------------------------------------------------------


def test_grep_keeps_matching_items_and_reports_the_matching_lines(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(repo, capsys, "--dir", "all", "--grep", "make the GAMMA")
    assert _paths(lines)[0] == "plans/done/20261001-110000_plan.md"
    assert len(lines) == 2
    assert lines[1].strip() == "L2: - Make the gamma change."


def test_grep_combines_with_the_other_filters(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(repo, capsys, "--dir", "all", "--kind", "issue", "--grep", "Change")
    assert _paths(lines) == []


def test_grep_reports_at_most_max_matches_lines(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(repo, capsys, "--kind", "plan", "--grep", "alpha")
    assert len(lines) == 1 + vw.MAX_MATCHES


def test_grep_json_adds_matches_only_when_grep_is_given(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert vw.main(["list", "--root", str(repo), "--format", "json"]) == vw.EXIT_OK
    assert all("matches" not in e for e in orjson.loads(capsys.readouterr().out))
    argv = ["list", "--root", str(repo), "--format", "json", "--grep", "Make beta"]
    assert vw.main(argv) == vw.EXIT_OK
    payload = orjson.loads(capsys.readouterr().out)
    assert [e["path"] for e in payload] == ["issues/20261105-100000_aaa002_beta.md"]
    assert payload[0]["matches"] == [{"line": 9, "text": "Make beta strict."}]


def test_grep_with_an_invalid_regex_is_a_usage_error(repo: Path) -> None:
    assert vw.main(["list", "--root", str(repo), "--grep", "("]) == vw.EXIT_USAGE


# --- trace ---------------------------------------------------------------------------


def _trace(repo: Path, capsys: pytest.CaptureFixture[str], path: str) -> list[str]:
    assert vw.main(["trace", path, "--root", str(repo)]) == vw.EXIT_OK
    return [line for line in capsys.readouterr().out.splitlines() if line]


def test_trace_from_an_issue_lists_plan_and_procedure_below_it(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _trace(repo, capsys, "issues/20261101-100000_aaa001_alpha.md")
    assert [line.strip().split("  ")[0] for line in lines] == [
        "issues/20261101-100000_aaa001_alpha.md",
        "plans/20261102-110000_plan.md",
        "implementations/20261103-120000_01_scripts_alpha.py.md",
    ]
    assert lines[0].endswith("<== target")
    assert [len(line) - len(line.lstrip()) for line in lines] == [0, 2, 4]


def test_trace_from_a_procedure_lists_its_plan_and_issue_above_it(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _trace(
        repo, capsys, "implementations/20261103-120000_01_scripts_alpha.py.md"
    )
    assert [line.strip().split("  ")[0] for line in lines] == [
        "issues/20261101-100000_aaa001_alpha.md",
        "plans/20261102-110000_plan.md",
        "implementations/20261103-120000_01_scripts_alpha.py.md",
    ]
    assert lines[2].endswith("<== target")


def test_trace_matches_by_file_name_across_open_and_done(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # The plan names `issues/done/...legacy.md`; the target is given without `done/`.
    lines = _trace(repo, capsys, "issues/20260801-100000_old001_legacy.md")
    assert [line.strip().split("  ")[0] for line in lines] == [
        "issues/done/20260801-100000_old001_legacy.md",
        "plans/done/20261001-110000_plan.md",
    ]


def test_trace_reports_an_unresolvable_parent_as_unknown(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(repo, "implementations/20261106-100000_01_orphan.md", "## Goal\nx\n")
    lines = _trace(repo, capsys, "implementations/20261106-100000_01_orphan.md")
    assert lines[0] == "(parent unknown: empty)"
    assert len(lines) == 2


def test_trace_json_nests_children_and_lists_ancestors(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["trace", "plans/20261102-110000_plan.md", "--format", "json"]
    assert vw.main([*argv, "--root", str(repo)]) == vw.EXIT_OK
    payload = orjson.loads(capsys.readouterr().out)
    assert payload["target"]["path"] == "plans/20261102-110000_plan.md"
    assert [a["path"] for a in payload["ancestors"]] == [
        "issues/20261101-100000_aaa001_alpha.md"
    ]
    assert [c["path"] for c in payload["descendants"]] == [
        "implementations/20261103-120000_01_scripts_alpha.py.md"
    ]
    assert payload["descendants"][0]["children"] == []
    assert payload["unresolved"] == ""


def test_trace_of_an_unknown_work_item_is_reported_as_missing(repo: Path) -> None:
    argv = ["trace", "plans/20990101-000000_none.md", "--root", str(repo)]
    assert vw.main(argv) == vw.EXIT_MISSING


def test_trace_does_not_loop_on_a_cyclic_reference(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(
        repo,
        "plans/20261107-100000_a.md",
        "## Goal\nx\n\n## Traceability\n- **Source issue**: plans/20261108-100000_b.md\n",
    )
    _write(
        repo,
        "plans/20261108-100000_b.md",
        "## Goal\nx\n\n## Traceability\n- **Source issue**: plans/20261107-100000_a.md\n",
    )
    assert _trace(repo, capsys, "plans/20261107-100000_a.md")


ORDER_PLAN = "plans/20261201-000000_order_plan.md"
ORDER_PLAN_TEXT = (
    "## Implementation steps\n"
    "1. **Phase 1: first**\n"
    "   - [ ] change one (`REQ-001`; `tools/one.py`)\n"
    "2. **Phase 2: second**\n"
    "   - [ ] change two (`REQ-002`; `tools/two.py`, `tools/three.py`)\n"
)


def _order_procedure(
    plan: str,
    target: str,
    *,
    status: str = "Pending",
    notes: str = "",
    unit: str | None = None,
) -> str:
    scope = f"## Scope\n**Release unit**: {unit}\n\n" if unit else ""
    return (
        f"## Goal\nChange {target}.\n\n{scope}"
        "## Execution Status\n\n"
        "### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        f"| 1 | do it | {status} | — | — | {notes} |\n\n"
        "## Traceability\n"
        f"- **Source plan**: {plan}\n"
        f"- **Related target files**: {target}\n"
    )


@pytest.fixture
def order_repo(repo: Path) -> Path:
    _write(repo, ORDER_PLAN, ORDER_PLAN_TEXT)
    procedures = {
        "20261201-000001_01_tools_one.py.md": ("tools/one.py", "", "unit-a"),
        "20261201-000001_02_tools_two.py.md": ("tools/two.py", "", "unit-a"),
        "20261201-000001_03_tools_three.py.md": (
            "tools/three.py",
            "Gated: plans/x.md phase all - why",
            None,
        ),
        "20261201-000001_04_tools_other.py.md": ("tools/other.py", "", None),
    }
    for name, (target, notes, unit) in procedures.items():
        _write(
            repo,
            f"implementations/{name}",
            _order_procedure(ORDER_PLAN, target, notes=notes, unit=unit),
        )
    _write(
        repo,
        "implementations/20261201-000001_05_foreign.md",
        _order_procedure("plans/other_plan.md", "tools/one.py"),
    )
    return repo


def _run(
    repo: Path, capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, str, str]:
    code = vw.main([*args, "--root", str(repo)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_list_status_keeps_a_substring_match_and_drops_issues(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(order_repo, capsys, "list", "--status", "Pending")

    assert code == 0
    paths = _paths(out.splitlines())
    assert "implementations/20261201-000001_01_tools_one.py.md" in paths
    assert "plans/20261102-110000_plan.md" in paths
    assert not any(path.startswith("issues/") for path in paths)
    assert "implementations/20261103-120000_01_scripts_alpha.py.md" not in paths


def test_list_status_combines_with_kind_and_dir(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(
        order_repo,
        "implementations/done/20260901-000000_01_tools_done.py.md",
        _order_procedure("plans/z.md", "tools/done.py", status="Completed"),
    )

    _, out, _ = _run(
        order_repo,
        capsys,
        "list",
        "--kind",
        "implementation-procedure",
        "--dir",
        "all",
        "--status",
        "Completed",
    )

    assert _paths(out.splitlines()) == [
        "implementations/20261103-120000_01_scripts_alpha.py.md",
        "implementations/done/20260901-000000_01_tools_done.py.md",
    ]


def test_list_priority_ignores_case_and_drops_procedures(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(order_repo, capsys, "list", "--priority", "high")

    assert _paths(out.splitlines()) == ["issues/20261101-100000_aaa001_alpha.md"]


def test_list_json_reports_the_release_unit_of_a_procedure(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(
        order_repo,
        capsys,
        "list",
        "--kind",
        "implementation-procedure",
        "--prefix",
        "20261201-000001_0",
        "--format",
        "json",
    )

    units = {
        item["path"].rsplit("_", 1)[-1]: item["release_unit"]
        for item in orjson.loads(out)
    }
    assert units["one.py.md"] == "unit-a"
    assert units["other.py.md"] == ""


def test_list_by_unit_groups_procedures_under_a_unit_line(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args = (
        "list",
        "--kind",
        "implementation-procedure",
        "--prefix",
        "20261201-000001_0",
    )

    _, plain, _ = _run(order_repo, capsys, *args)
    _, grouped, _ = _run(order_repo, capsys, *args, "--by-unit")

    assert "Unit:" not in plain
    lines = grouped.splitlines()
    index = lines.index(f"Unit: unit-a ({ORDER_PLAN})")
    assert lines[index + 1].startswith("  implementations/20261201-000001_01_")
    assert lines[index + 2].startswith("  implementations/20261201-000001_02_")
    assert any(line.startswith("implementations/20261201-000001_03_") for line in lines)


def test_show_execution_status_ends_with_the_release_unit_of_a_procedure(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with_unit = "implementations/20261201-000001_01_tools_one.py.md"
    without = "implementations/20261201-000001_04_tools_other.py.md"

    _, out, _ = _run(
        order_repo, capsys, "show", with_unit, "--section", "Execution Status"
    )
    _, plain, _ = _run(
        order_repo, capsys, "show", without, "--section", "Execution Status"
    )

    assert out.splitlines()[-1] == "Release unit: unit-a"
    assert "Release unit" not in plain


def test_order_lists_procedures_by_phase_with_gated_and_unmatched_markers(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = _run(order_repo, capsys, "order", ORDER_PLAN)

    assert code == 0
    assert out.splitlines() == [
        f"Plan: {ORDER_PLAN}",
        "  Phase 1",
        "    implementations/20261201-000001_01_tools_one.py.md [Pending]",
        "  Phase 2",
        "    implementations/20261201-000001_02_tools_two.py.md [Pending]",
        "    implementations/20261201-000001_03_tools_three.py.md [Pending] [gated]",
        "  Phase (unmatched)",
        "    implementations/20261201-000001_04_tools_other.py.md [Pending]",
    ]
    assert err.splitlines() == [
        "WARNING: no Plan step cites implementations/20261201-000001_04_tools_other.py.md"
    ]


def test_order_finds_an_archived_plan_by_its_open_path(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (order_repo / ORDER_PLAN).rename(order_repo / "plans/done" / Path(ORDER_PLAN).name)

    code, out, _ = _run(order_repo, capsys, "order", ORDER_PLAN)

    assert code == 0
    assert "  Phase 1" in out.splitlines()


def test_order_reports_a_plan_without_procedures(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    empty = "plans/20261201-000009_empty_plan.md"
    _write(repo, empty, ORDER_PLAN_TEXT)

    code, out, _ = _run(repo, capsys, "order", empty)

    assert code == 0
    assert out.strip() == f"No procedures found for plan {empty}"


def test_order_of_a_missing_plan_is_reported_as_missing(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = _run(repo, capsys, "order", "plans/absent.md")

    assert code == vw.EXIT_MISSING
    assert out == ""
    assert "plan not found" in err


def test_order_json_returns_the_phases_with_their_procedures(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(order_repo, capsys, "order", ORDER_PLAN, "--format", "json")

    payload = orjson.loads(out)
    assert payload["plan"] == ORDER_PLAN
    assert [phase["phase"] for phase in payload["phases"]] == [1, 2, "unmatched"]
    gated = [row for phase in payload["phases"] for row in phase["procedures"]]
    assert [row["gated"] for row in gated] == [False, False, True, False]


def test_show_several_paths_and_sections_prints_each_behind_a_header(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = "implementations/20261201-000001_01_tools_one.py.md"
    second = "implementations/20261201-000001_02_tools_two.py.md"

    code, out, _ = _run(
        order_repo,
        capsys,
        "show",
        first,
        second,
        "--section",
        "Goal",
        "--section",
        "Scope",
    )

    assert code == 0
    headers = [line for line in out.splitlines() if line.startswith("== ")]
    assert headers == [
        f"== {first} :: Goal",
        f"== {first} :: Scope",
        f"== {second} :: Goal",
        f"== {second} :: Scope",
    ]


def test_show_reports_a_missing_file_and_still_prints_the_others(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = "implementations/20261201-000001_01_tools_one.py.md"

    code, out, err = _run(
        order_repo,
        capsys,
        "show",
        first,
        "implementations/absent.md",
        "--section",
        "Goal",
    )

    assert code == vw.EXIT_MISSING
    assert "Change tools/one.py." in out
    assert "file not found: implementations/absent.md" in err


def test_show_a_missing_section_exits_with_the_section_code(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = "implementations/20261201-000001_01_tools_one.py.md"

    code, out, err = _run(
        order_repo, capsys, "show", first, "--section", "Goal", "--section", "Nope"
    )

    assert code == vw.EXIT_NO_SECTION
    assert "Change tools/one.py." in out
    assert "section not found: Nope" in err


def test_show_several_paths_in_json_is_a_list_and_one_path_is_an_object(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = "implementations/20261201-000001_01_tools_one.py.md"
    second = "implementations/20261201-000001_02_tools_two.py.md"

    _, many, _ = _run(
        order_repo,
        capsys,
        "show",
        first,
        second,
        "--section",
        "Goal",
        "--format",
        "json",
    )
    _, single, _ = _run(
        order_repo, capsys, "show", first, "--section", "Goal", "--format", "json"
    )

    assert [item["path"] for item in orjson.loads(many)] == [first, second]
    assert orjson.loads(single)["path"] == first


def test_show_with_one_path_and_one_section_has_no_header(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(
        order_repo,
        capsys,
        "show",
        "implementations/20261201-000001_01_tools_one.py.md",
        "--section",
        "Goal",
    )

    assert out == "Change tools/one.py.\n"


def test_the_new_commands_never_modify_the_tree(
    order_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = _snapshot(order_repo)
    for args in (
        ["order", ORDER_PLAN],
        ["order", ORDER_PLAN, "--format", "json"],
        ["list", "--status", "Pending", "--by-unit"],
        [
            "show",
            "implementations/20261201-000001_01_tools_one.py.md",
            "implementations/20261201-000001_02_tools_two.py.md",
            "--section",
            "Goal",
        ],
    ):
        vw.main([*args, "--root", str(order_repo)])
    capsys.readouterr()
    assert _snapshot(order_repo) == before


# --- index cache ------------------------------------------------------------------

ISSUE_PATH = "issues/20261101-100000_aaa001_alpha.md"
PLAN_PATH = "plans/20261102-110000_plan.md"
PROCEDURE_PATH = "implementations/20261103-120000_01_scripts_alpha.py.md"


def _cache_file(root: Path) -> Path:
    return root / ".cache" / "workitem_index.json"


def _list_all(
    root: Path, capsys: pytest.CaptureFixture[str], *extra: str
) -> list[dict]:
    _, out, _ = _run(root, capsys, "list", "--dir", "all", "--format", "json", *extra)
    return cast("list[dict[Any, Any]]", orjson.loads(out))


@pytest.fixture
def parsed_files(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The names of the files `read_item` parses, in call order."""
    calls: list[str] = []
    original = vw.read_item

    def counting(root: Path, path: Path, kind: str, directory: str) -> vw.Item:
        calls.append(path.name)
        return original(root, path, kind, directory)

    monkeypatch.setattr(vw, "read_item", counting)
    return calls


def test_cached_output_equals_uncached_output_for_list_and_trace(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cold = _list_all(repo, capsys)
    warm = _list_all(repo, capsys)
    off = _list_all(repo, capsys, "--no-cache")

    assert cold == warm == off
    for target in (ISSUE_PATH, PLAN_PATH, PROCEDURE_PATH):
        _, with_cache, _ = _run(repo, capsys, "trace", target)
        _, without, _ = _run(repo, capsys, "trace", target, "--no-cache")
        assert with_cache == without


def test_a_warm_call_parses_no_file(
    repo: Path, capsys: pytest.CaptureFixture[str], parsed_files: list[str]
) -> None:
    _list_all(repo, capsys)
    assert parsed_files
    parsed_files.clear()

    _list_all(repo, capsys)

    assert parsed_files == []


def test_a_changed_file_is_parsed_again_and_shows_its_new_facts(
    repo: Path, capsys: pytest.CaptureFixture[str], parsed_files: list[str]
) -> None:
    _list_all(repo, capsys)
    parsed_files.clear()
    _write(repo, ISSUE_PATH, ISSUE.format(name="alphax", priority="High"))

    items = _list_all(repo, capsys)

    assert parsed_files == ["20261101-100000_aaa001_alpha.md"]
    titles = {item["path"]: item["title"] for item in items}
    assert titles[ISSUE_PATH] == "Fix the alphax contract"


def test_an_added_removed_and_archived_file_follow_the_tree(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _list_all(repo, capsys)
    _write(
        repo,
        "issues/20261201-100000_new001_added.md",
        ISSUE.format(name="new", priority="Low"),
    )
    (repo / ISSUE_PATH).rename(repo / "issues/done/20261101-100000_aaa001_alpha.md")
    (repo / "issues/20261105-100000_aaa002_beta.md").unlink()

    paths = {item["path"] for item in _list_all(repo, capsys)}
    uncached = {item["path"] for item in _list_all(repo, capsys, "--no-cache")}

    assert paths == uncached
    assert "issues/20261201-100000_new001_added.md" in paths
    assert "issues/done/20261101-100000_aaa001_alpha.md" in paths
    assert ISSUE_PATH not in paths
    assert "issues/20261105-100000_aaa002_beta.md" not in paths


def test_a_call_over_one_directory_keeps_the_entries_of_the_other(
    repo: Path, capsys: pytest.CaptureFixture[str], parsed_files: list[str]
) -> None:
    _list_all(repo, capsys)
    _run(repo, capsys, "list")
    parsed_files.clear()

    _list_all(repo, capsys)

    assert parsed_files == []


def test_a_corrupt_cache_is_rebuilt_silently(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    expected = _list_all(repo, capsys, "--no-cache")
    _list_all(repo, capsys)
    _cache_file(repo).write_bytes(b"{not json")

    assert _list_all(repo, capsys) == expected

    assert orjson.loads(_cache_file(repo).read_bytes())["entries"]


def test_a_cache_of_another_schema_is_rebuilt(
    repo: Path, capsys: pytest.CaptureFixture[str], parsed_files: list[str]
) -> None:
    expected = _list_all(repo, capsys, "--no-cache")
    _list_all(repo, capsys)
    data = orjson.loads(_cache_file(repo).read_bytes())
    data["schema"] = "another-schema"
    _cache_file(repo).write_bytes(orjson.dumps(data))
    parsed_files.clear()

    assert _list_all(repo, capsys) == expected

    assert parsed_files


def _poison_title(root: Path) -> None:
    data = orjson.loads(_cache_file(root).read_bytes())
    data["entries"][ISSUE_PATH]["item"]["title"] = "POISON"
    _cache_file(root).write_bytes(orjson.dumps(data))


def test_no_cache_ignores_a_poisoned_entry_and_leaves_the_cache_alone(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _list_all(repo, capsys)
    _poison_title(repo)
    poisoned = _cache_file(repo).read_bytes()

    cached_titles = {item["path"]: item["title"] for item in _list_all(repo, capsys)}
    off_titles = {
        item["path"]: item["title"] for item in _list_all(repo, capsys, "--no-cache")
    }

    assert cached_titles[ISSUE_PATH] == "POISON"
    assert off_titles[ISSUE_PATH] == "Fix the alpha contract"
    assert _cache_file(repo).read_bytes() == poisoned


def test_no_cache_creates_no_cache_file(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _list_all(repo, capsys, "--no-cache")
    _run(repo, capsys, "trace", ISSUE_PATH, "--no-cache")

    assert not (repo / ".cache").exists()


def test_the_cache_file_is_the_only_file_a_call_adds(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {
        path.relative_to(repo).as_posix() for path in repo.rglob("*") if path.is_file()
    }

    _list_all(repo, capsys)
    _run(repo, capsys, "trace", PLAN_PATH)

    after = {
        path.relative_to(repo).as_posix() for path in repo.rglob("*") if path.is_file()
    }
    assert after - before == {".cache/workitem_index.json"}
    assert before - after == set()


ROWS_PLAN = "plans/20261201-000100_rows_plan.md"
ROWS_PLAN_TEXT = (
    "## Implementation steps\n"
    "1. **Phase 1: all**\n"
    "   - [ ] change (`REQ-001`; `tools/a.py`, `tools/b.py`, `tests/test_a.py`)\n\n"
    "## Implementation Target Files\n"
    "**Freeze status**: Frozen\n\n"
    "| File Path | Change Responsibility | Reason for Modification | Related Requirement | "
    "Repository Evidence | Related Tests | Validation Status |\n"
    "|---|---|---|---|---|---|---|\n"
    "| `tools/a.py` | x | y | `REQ-001` | e | `tests/test_a.py` | n |\n"
    "| `tests/test_a.py` | x | y | `REQ-001` | e | itself | n |\n"
    "| `tools/b.py` | x | y | `REQ-001` | e | N/A | n |\n"
    "| `tools/c.py` | x | y | `REQ-001` | e | N/A | n |\n"
)


def _rows_procedure(target: str, companions: str = "") -> str:
    related = f"`{target}`" + "".join(f", `{c}`" for c in companions.split(",") if c)
    return (
        f"## Goal\nChange {target}.\n\n"
        f"## Traceability\n- **Source plan**: {ROWS_PLAN}\n"
        f"- **Related target files**: {related}\n"
    )


@pytest.fixture
def rows_repo(repo: Path) -> Path:
    _write(repo, ROWS_PLAN, ROWS_PLAN_TEXT)
    _write(
        repo,
        "implementations/20261201-000101_01_tools_a.py.md",
        _rows_procedure("tools/a.py", "tests/test_a.py"),
    )
    _write(
        repo,
        "implementations/done/20261201-000101_03_tools_b.py.md",
        _rows_procedure("tools/b.py"),
    )
    return repo


def test_order_rows_maps_each_row_to_its_document(
    rows_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = _run(rows_repo, capsys, "order", ROWS_PLAN, "--rows")

    assert code == 0
    assert "row 1 tools/a.py -> implementations/20261201-000101_01_tools_a.py.md" in out
    assert "row 2 tests/test_a.py -> companion of row 1" in out
    assert "row 3 tools/b.py -> implementations/done/20261201-000101_03" in out
    assert "row 4 tools/c.py -> uncovered" in out


def test_order_work_list_reports_only_out_of_order_pairs(
    rows_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = "implementations/20261201-000101_01_tools_a.py.md"
    third = "implementations/done/20261201-000101_03_tools_b.py.md"

    code, ordered, _ = _run(
        rows_repo, capsys, "order", ROWS_PLAN, "--work-list", first, third
    )
    _, swapped, _ = _run(
        rows_repo, capsys, "order", ROWS_PLAN, "--work-list", third, first
    )

    assert code == 0
    assert "order:" not in ordered
    assert "order: 20261201-000101_03_tools_b.py.md is listed before" in swapped


def test_order_json_carries_rows_and_order_only_when_asked(
    rows_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, plain, _ = _run(rows_repo, capsys, "order", ROWS_PLAN, "--format", "json")
    _, wide, _ = _run(
        rows_repo, capsys, "order", ROWS_PLAN, "--rows", "--format", "json"
    )

    assert "rows" not in orjson.loads(plain)
    assert orjson.loads(wide)["rows"][1]["covered_by"] == "companion of row 1"


def test_order_default_output_ignores_archived_procedures(
    rows_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, _ = _run(rows_repo, capsys, "order", ROWS_PLAN)

    assert "done/" not in out
