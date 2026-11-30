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
        if path.is_file()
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
