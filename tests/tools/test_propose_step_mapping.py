"""tests/tools/test_propose_step_mapping.py
Tests for tools/propose_step_mapping.py: verdicts, the status choice, Plan Gap candidates,
the stable JSON shape, and the read-only guarantee.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import tools.propose_step_mapping as tool
from tools._workitem_markdown import acceptance_ids_for

PLAN_NAME = "20260101-000000_demo_plan.md"
CODE = "tools/demo.py"
TEST = "tests/tools/test_demo.py"
DOC = "docs/demo.md"
BASE = "tools/baseline.txt"
ORPHAN = "tests/tools/test_orphan.py"


def _plan(steps: str, *, orphan: bool = False, extra_row: str = "") -> str:
    rows = [
        f"| `{CODE}` | Create | r | `REQ-001` | e | `{TEST}` | Verified |",
        f"| `{TEST}` | Create | r | `REQ-002` | e | itself | Verified |",
        f"| `{DOC}` | Modify | r | `REQ-003` | e | N/A: docs | Verified |",
        f"| `{BASE}` | Modify | r | `REQ-004` | e | N/A: data | Verified |",
    ]
    if orphan:
        rows.append(
            f"| `{ORPHAN}` | Create | r | `REQ-005` | e | N/A: none | Verified |"
        )
    if extra_row:
        rows.append(extra_row)
    return (
        "# Plan\n\n## Implementation Target Files\n"
        "| File Path | Change | Reason | Req | Evidence | Related Tests | Status |\n"
        "|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
        "## Implementation steps\n" + steps + "\n### Release units\nN/A\n"
    )


STEPS = (
    f"1. **Phase 1**\n   - [ ] Create `{CODE}` with the reader (`REQ-001`; `{CODE}`)\n"
    f"2. **Phase 2**\n   - [ ] Create `{TEST}` with the checks (`REQ-002`; `{TEST}`)\n"
    f"3. **Phase 3**\n   - [ ] Add the section to `{DOC}` (`REQ-003`; `{DOC}`)\n"
    f"4. **Phase 4**\n   - [ ] Run the validation plan (`REQ-001`; `{CODE}`)\n"
    f"   - [ ] Confirm the output (`REQ-001`; `{CODE}`)\n"
    f"5. **Phase 5**\n   - [ ] Hand off to deploy after the commit (`REQ-004`; `{BASE}`)\n"
)


def _document(root: Path, folder: str, name: str, target: str) -> None:
    directory = (
        root / "implementations" / folder if folder else root / "implementations"
    )
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(
        "## Goal\nx\n\n## Traceability\n"
        f"- **Source plan**: plans/{PLAN_NAME}\n"
        f"- **Related target files**: `{target}`\n",
        encoding="utf-8",
    )


def _write(root: Path, text: str) -> Path:
    plan = root / "plans" / PLAN_NAME
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text(text, encoding="utf-8")
    return plan


def _by_step(proposal: tool.Proposal) -> dict[int, tool.StepProposal]:
    return {item.step: item for item in proposal.steps}


def test_code_step_is_mapped_in_progress_with_exact_command(tmp_path: Path) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    _document(tmp_path, "", "20260101-000001_01_tools_demo.py.md", CODE)
    step = _by_step(tool.propose(plan, tmp_path))[1]
    assert step.verdict == "mapped"
    assert step.cited == (CODE,)
    assert step.owners == (CODE,)
    assert step.status == "In Progress"
    assert step.command == (
        f"uv run python tools/manage_workitem_stage.py set-step-status plan {plan} "
        "--step 1 In Progress"
    )


def test_archived_procedure_gives_completed(tmp_path: Path) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    _document(tmp_path, "done", "20260101-000001_01_tools_demo.py.md", CODE)
    step = _by_step(tool.propose(plan, tmp_path))[1]
    assert step.status == "Completed"
    assert step.command is not None and step.command.endswith("--step 1 Completed")


def test_no_document_gives_no_command_and_says_so(tmp_path: Path) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    step = _by_step(tool.propose(plan, tmp_path))[3]
    assert step.verdict == "mapped"
    assert step.status is None and step.command is None
    assert f"no procedure document for {DOC}" in step.reason


def test_companion_step_maps_to_the_code_row_owner(tmp_path: Path) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    _document(tmp_path, "", "20260101-000001_01_tools_demo.py.md", CODE)
    step = _by_step(tool.propose(plan, tmp_path))[2]
    assert step.verdict == "mapped"
    assert step.cited == (TEST,)
    assert step.owners == (CODE,)
    assert step.status == "In Progress"


def test_check_only_and_deploy_steps_are_unmapped(tmp_path: Path) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    steps = _by_step(tool.propose(plan, tmp_path))
    for number in (4, 5):
        assert steps[number].verdict == "unmapped"
        assert steps[number].command is None
        assert "only runs checks" in steps[number].reason


def test_step_citing_nothing_is_unmapped(tmp_path: Path) -> None:
    text = _plan(STEPS + "6. **Phase 6**\n   - [ ] Wait for the review\n")
    plan = _write(tmp_path, text)
    step = _by_step(tool.propose(plan, tmp_path))[6]
    assert step.verdict == "unmapped"
    assert "cites no Implementation Target Files path" in step.reason


@pytest.mark.parametrize(
    "items",
    [
        [f"Run the generator to drop the entry from `{CODE}` (`{CODE}`)"],
        [f"Edit `{CODE}` (`{CODE}`)", f"Run the gate (`{CODE}`)"],
        [f"Regenerate the table in `{CODE}` (`{CODE}`)"],
    ],
)
def test_mixed_or_unrecognized_step_is_uncertain(
    tmp_path: Path, items: list[str]
) -> None:
    body = "".join(f"   - [ ] {item}\n" for item in items)
    plan = _write(tmp_path, _plan("1. **Phase 1**\n" + body))
    _document(tmp_path, "", "20260101-000001_01_tools_demo.py.md", CODE)
    step = _by_step(tool.propose(plan, tmp_path))[1]
    assert step.verdict == "uncertain"
    assert step.command is None
    assert "Step 4" in step.reason


def test_leading_in_clause_is_skipped_before_the_verb(tmp_path: Path) -> None:
    steps = f"1. **Phase 1**\n   - [ ] In `{CODE}`, add the reader (`{CODE}`)\n"
    plan = _write(tmp_path, _plan(steps))
    assert _by_step(tool.propose(plan, tmp_path))[1].verdict == "mapped"


def test_orphan_companion_step_is_uncertain(tmp_path: Path) -> None:
    steps = f"1. **Phase 1**\n   - [ ] Create `{ORPHAN}` (`{ORPHAN}`)\n"
    plan = _write(tmp_path, _plan(steps, orphan=True))
    step = _by_step(tool.propose(plan, tmp_path))[1]
    assert step.verdict == "uncertain"
    assert step.command is None
    assert ORPHAN in step.reason


def test_uncovered_row_is_a_gap_and_exit_is_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    proposal = tool.propose(plan, tmp_path)
    assert proposal.gaps == (BASE,)
    assert tool.main([str(plan), "--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert f"gap Plan Gap candidate: no Implementation step modifies {BASE}" in out


def test_fully_covered_plan_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    steps = (
        f"1. **Phase 1**\n   - [ ] Create `{CODE}` (`{CODE}`)\n"
        f"2. **Phase 2**\n   - [ ] Add the section to `{DOC}` (`{DOC}`)\n"
        f"3. **Phase 3**\n   - [ ] Set the size in `{BASE}` (`{BASE}`)\n"
    )
    plan = _write(tmp_path, _plan(steps))
    assert tool.main([str(plan), "--root", str(tmp_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert all(line.split(" ", 1)[0] in {"step", "gap", "summary"} for line in lines)
    assert lines[-1] == "summary mapped=3 unmapped=0 uncertain=0 gaps=0"


def test_json_has_documented_keys_and_is_stable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    tool.main([str(plan), "--root", str(tmp_path), "--format", "json"])
    first = capsys.readouterr().out
    tool.main([str(plan), "--root", str(tmp_path), "--format", "json"])
    second = capsys.readouterr().out
    assert first == second
    data = json.loads(first)
    assert set(data) == {"plan", "steps", "gaps"}
    for item in data["steps"]:
        assert set(item) == {
            "step",
            "verdict",
            "cited",
            "owners",
            "reason",
            "status",
            "command",
        }


def _tree_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        digest.update(str(path.relative_to(root)).encode())
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()


def test_run_writes_nothing(tmp_path: Path) -> None:
    plan = _write(tmp_path, _plan(STEPS))
    _document(tmp_path, "", "20260101-000001_01_tools_demo.py.md", CODE)
    before = _tree_hash(tmp_path)
    tool.main([str(plan), "--root", str(tmp_path)])
    assert _tree_hash(tmp_path) == before


def test_plan_without_steps_section_exits_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write(tmp_path, "# Plan\n\n## Background\nx\n")
    assert tool.main([str(plan), "--root", str(tmp_path)]) == 2
    assert "Implementation steps" in capsys.readouterr().err


def test_unreadable_plan_exits_two(tmp_path: Path) -> None:
    assert tool.main([str(tmp_path / "missing.md")]) == 2


def test_steps_and_cited_paths_equal_parse_plan_steps(tmp_path: Path) -> None:
    from tools._workitem_markdown import target_rows
    from tools.close_procedures_batch import parse_plan_steps

    text = _plan(STEPS)
    plan = _write(tmp_path, text)
    expected = parse_plan_steps(text, [row.path for row in target_rows(text)])
    got = tool.propose(plan, tmp_path).steps
    assert [(s.number, s.cited) for s in expected] == [(s.step, s.cited) for s in got]


GONE = "tools/gone.py"

TOOLRETIRE_ROWS = (
    "| `tools/one_shot.py` | Delete: one-shot closer | r | `REQ-001` | e | N/A: none | Verified |\n"
    "| `tools/writer.py` | Delete: marker writer | r | `REQ-002` | e | `tests/tools/test_writer.py` | Verified |\n"
    "| `tests/tools/test_writer.py` | Delete: the test of the writer | r | `REQ-002` | e | itself | Verified |\n"
    "| `tools/sync_checker.py` | Modify | r | `REQ-003` | e | N/A: none | Verified |\n"
    "| `tools/TOOL_DESCRIPTIONS.md` | Modify | r | `REQ-003` | e | N/A: docs | Verified |"
)

TOOLRETIRE_STEPS = (
    "1. **Phase 1**\n"
    "   - [ ] Present the table and record the confirmation (`REQ-001`;"
    " `tools/one_shot.py`)\n"
    "   - [ ] Re-run the search and `git rm` `tools/one_shot.py` and"
    " `tools/writer.py` (`REQ-001`; `tools/one_shot.py`, `tools/writer.py`)\n"
    "   - [ ] Remove the rows from `tools/TOOL_DESCRIPTIONS.md` in the same change"
    " (`REQ-001`; `tools/TOOL_DESCRIPTIONS.md`)\n"
    "2. **Phase 2**\n"
    "   - [ ] Ask the maintainer whether a wider pass is planned (`UNK-01`;"
    " `tools/writer.py`)\n"
    "   - [ ] `git rm` the script and its test (`REQ-002`; `tools/writer.py`,"
    " `tests/tools/test_writer.py`)\n"
    "3. **Phase 3**\n"
    "   - [ ] Replace the stale reason in `tools/sync_checker.py` (`REQ-003`;"
    " `tools/sync_checker.py`)\n"
    "   - [ ] Re-run the inventory and write the new counts into the lifecycle line"
    " (`REQ-003`; `tools/TOOL_DESCRIPTIONS.md`)\n"
    "   - [ ] Run the whole-word search and the gates (`REQ-003`;"
    " `tools/TOOL_DESCRIPTIONS.md`)\n"
)


def _delete_plan(steps: str) -> str:
    return (
        "# Plan\n\n## Implementation Target Files\n"
        "| File Path | Change | Reason | Req | Evidence | Related Tests | Status |\n"
        "|---|---|---|---|---|---|---|\n"
        f"| `{GONE}` | Delete | r | `REQ-006` | e | N/A: none | Verified |\n\n"
        "## Implementation steps\n" + steps + "\n### Release units\nN/A\n"
    )


def _toolretire_plan() -> str:
    return (
        "# Plan\n\n## Implementation Target Files\n"
        "| File Path | Change | Reason | Req | Evidence | Related Tests | Status |\n"
        "|---|---|---|---|---|---|---|\n" + TOOLRETIRE_ROWS + "\n\n"
        "## Implementation steps\n" + TOOLRETIRE_STEPS + "\n### Release units\nN/A\n"
    )


@pytest.mark.parametrize(
    ("item", "kind"),
    [
        (f"Retire `{GONE}` and its row", "modify"),
        ("Present the dispositions table", "check"),
        ("Ask the maintainer about the pass", "check"),
        (f"Re-run the search for `{GONE}`", "check"),
        (f"`git rm` remove `{GONE}`", "modify"),
    ],
)
def test_verb_and_tokenizer_decisions(item: str, kind: str) -> None:
    assert tool._item_kind(item) == kind


def test_delete_citation_maps_a_check_only_step_and_closes_the_gap(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    steps = (
        "1. **Phase 1**\n   - [ ] Run the search and confirm the hits"
        f" (`REQ-006`; `{GONE}`)\n"
    )
    plan = _write(tmp_path, _delete_plan(steps))
    steps_map = _by_step(tool.propose(plan, tmp_path))
    assert steps_map[1].verdict == "mapped"
    assert tool.main([str(plan), "--root", str(tmp_path)]) == 0
    assert "gap Plan Gap candidate" not in capsys.readouterr().out


def test_delete_row_cited_by_no_step_stays_a_gap(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write(
        tmp_path, _delete_plan("1. **Phase 1**\n   - [ ] Wait for the review\n")
    )
    assert tool.main([str(plan), "--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert f"gap Plan Gap candidate: no Implementation step modifies {GONE}" in out


def test_check_named_modify_row_stays_uncertain(tmp_path: Path) -> None:
    steps = (
        f"1. **Phase 1**\n   - [ ] Edit `{CODE}` (`{CODE}`)\n"
        f"   - [ ] Run the gate on `{DOC}` (`{DOC}`)\n"
    )
    plan = _write(tmp_path, _plan(steps))
    assert _by_step(tool.propose(plan, tmp_path))[1].verdict == "uncertain"


def test_check_only_step_never_maps_an_ordinary_row(tmp_path: Path) -> None:
    steps = (
        f"1. **Phase 1**\n   - [ ] Run the gate (`{CODE}`)\n"
        f"2. **Phase 2**\n   - [ ] Confirm the output (`{DOC}`)\n"
    )
    plan = _write(tmp_path, _plan(steps))
    assert _by_step(tool.propose(plan, tmp_path))[2].verdict == "unmapped"


def test_toolretire_shape_maps_every_step(tmp_path: Path) -> None:
    plan = _write(tmp_path, _toolretire_plan())
    proposal = tool.propose(plan, tmp_path)
    deleted = (
        "tools/one_shot.py",
        "tools/writer.py",
        "tests/tools/test_writer.py",
    )
    assert all(item.verdict == "mapped" for item in proposal.steps)
    assert not (set(deleted) & set(proposal.gaps))
    assert tool.main([str(plan), "--root", str(tmp_path)]) == 0


_PLAN_TEMPLATE = Path(__file__).resolve().parents[2] / "templates" / "plan.md"


@pytest.mark.parametrize(
    ("prefix", "verbs"),
    [
        ("- Accepted modify verbs:", tool.MODIFY_VERBS),
        ("- Accepted check verbs:", tool.CHECK_VERBS),
    ],
)
def test_template_lists_exactly_the_accepted_verbs(
    prefix: str, verbs: tuple[str, ...]
) -> None:
    lines = _PLAN_TEMPLATE.read_text(encoding="utf-8").splitlines()
    (line,) = [item for item in lines if item.startswith(prefix)]

    listed = {verb.strip() for verb in line.removeprefix(prefix).split(",")}

    assert listed == set(verbs)


def test_template_acceptance_example_is_read_as_a_criterion() -> None:
    lines = _PLAN_TEMPLATE.read_text(encoding="utf-8").splitlines()
    example = [item for item in lines if item.startswith("- `AC-1`")]

    assert acceptance_ids_for(example, "REQ-001") == ["AC-1"]


@pytest.mark.parametrize(
    ("item", "kind"),
    [
        ("Run the tests after the change is committed and pushed", "check"),
        ("Run the tests for the added files", "check"),
        ("Hand off the deploy after the change is pushed", "check"),
        ("Run the tests and update the index", "mixed"),
        ("Run the tests, then update the index", "mixed"),
        ("Run the tests to update the index", "mixed"),
        ("Confirm the result, also update the index", "mixed"),
        ("Confirm the result; remove the row", "mixed"),
        ("Confirm the result. Add the row", "mixed"),
    ],
)
def test_check_item_is_mixed_only_when_a_later_clause_edits(
    item: str, kind: str
) -> None:
    assert tool._item_kind(item) == kind
