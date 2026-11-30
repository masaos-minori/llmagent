# Add the work item staleness and evidence-freshness checks to the validation gates

## Priority
Low

## Summary
Extend the validation gate runner so that the implementation procedure staleness check and the Plan evidence-freshness check run from the existing gate mechanism, instead of adding a new work item check entry point. The maintainer decided this direction on 2026-11-30.

## Background
Implemented on 2026-11-30 (see the acceptance criteria for what differs from the first plan); the bullets below describe the state before the change. Filed from the tool investigation requested in `memo-issue-order.md` (2026-11-30); the original proposal (a new per-kind check entry point) was replaced by this issue after a decision on 2026-11-30. Verified against current master:
- Confirmed (`Explicit in code`): `tools/_validation_gate_defs.py` already selects these work item checks from the changed files in fast mode: `check_workitem_structure` (issues, plans, procedures), `check_workitem_traceability`, and `check_plan_target_overlaps` (plans). The same checks run as pre-commit hooks (`workitem-structure`, `workitem-traceability`, `check-plan-target-overlaps`, `archived-procedure-status`).
- Confirmed (`Explicit in code`): `audit_plan_target_paths` is in the gate table but only as a manual planning-time gate: it has no file patterns and takes a `<plan>` runtime placeholder, so the runner never selects it automatically.
- Confirmed (`Explicit in code`): `tools/detect_stale_references.py` (named `stale_detector.py` until the 2026-11-30 rename, see `issues/done/20261130-101303_toolname001_rename-four-tools.md`) and `tools/check_evidence_freshness.py` have no gate and no pre-commit hook. `detect_stale_references.py` takes exactly one procedure path, and `check_evidence_freshness.py` takes a `check` or `record` subcommand and one document.
- Confirmed (`Explicit in code`): the runner's `__CHANGED_FILES__` token expands to every matched changed file inside a single command; there is no per-file invocation mode.
- Confirmed (`Explicit in docs`): the staleness check is called by hand from the code-implementation and plan-to-implementation-procedure skills, and the evidence-freshness check from the code-implementation, issue-to-plan, and plan-to-implementation-procedure skills.
- Confirmed (`Explicit in docs`): `finalize_procedures.py` (Plan-level coverage plus the per-procedure checks) is called by hand from plan-to-implementation-procedure; `check_plan_citations.py`, `verify_procedure_citations.py`, and `check_procedure_pass.py` are referenced by no skill.

## Problem
Two checks that skills ask the operator to run by hand are not part of the gate mechanism, so they run only when a workflow step remembers them, while the structure, traceability, and overlap checks already run automatically on the diff.

## Reason for Change
Putting them on the existing gate path gives early, uniform feedback without adding a tool, and keeps one place (the gate table, with its drift check) that lists the automated checks. This is a convenience and consistency improvement with no observed defect, so it is Low priority and should follow the shared parser work.

## Implementation Intent
Add gate entries for the staleness check on changed procedures and for the evidence-freshness check on changed Plans, reusing the existing gate and drift conventions. Do not change either checker's rules. Because the runner expands `__CHANGED_FILES__` into one command and `detect_stale_references.py` accepts a single path, choose the smaller of two options when implementing: let the checker accept several paths, or add a per-file expansion to the runner; record the choice and its reason. Keep `finalize_procedures.py` as the Plan-level manual check.

## Target Files or Areas
- tools/_validation_gate_defs.py, tools/run_validation_gates.py
- tools/detect_stale_references.py (only if it must accept several paths), tools/check_evidence_freshness.py (only if its exit semantics need a documented gate mode)
- rules/tool-gates.md (the "When to run which tool" rows), tools/TOOL_DESCRIPTIONS.md
- tests/tools/test_run_validation_gates.py, tests/tools/test_detect_stale_references.py, tests/tools/test_check_evidence_freshness.py
- skills/code-implementation/workflow.md, skills/plan-to-implementation-procedure/workflow.md, skills/issue-to-plan/workflow.md (steps that call the two checks by hand)

## Required Changes
- Add a gate for the procedure staleness check selected by changed `implementations/*.md` files in fast mode (done), and a gate for the Plan evidence-freshness check (done as a manual gate, not selected by changed `plans/*.md` files; see Unresolved Questions).
- Resolve the single-path versus multi-path mismatch (checker change or runner expansion) with the smallest change (done: the runner expands an `__EACH_CHANGED_FILE__` token into one command per matched file; the checker is unchanged, which matters because `detect_stale_references.py` sits at its size baseline).
- Define, and document, what a gate failure means for the evidence-freshness check, which reports staleness rather than a defect (done: exit 1 means files to re-verify; the gate is manual).
- Update `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, and the skill steps that call the two checks by hand, without lengthening them.

## Constraints
- Do not change what either checker reports; only add the gate wiring.
- The gate table, the drift check, and the tool-gates documentation stay consistent (`uv run python tools/run_validation_gates.py drift`).
- Fast mode must stay fast; if a check is too slow for the default run, place it in the full mode instead and record the measurement.

## Acceptance Criteria
- [x] Changing an `implementations/*.md` file selects the staleness gate (an archived `implementations/done/` file does not). Changed from the plan: changing a `plans/*.md` file does not select the evidence-freshness gate, which is a manual gate with a `<plan>` placeholder and no path patterns, because every open Plan reports changed files (see Unresolved Questions); a test pins that it is never selected.
- [x] A failing staleness check makes the gate fail and names the stale file (`exit code 1: implementations/...md`); the runner never shows a checker's own output, so the message itself comes from rerunning the checker on that file. The gate runner's drift check passes (53 checkers mapped, two more than before).
- [x] The tool-gates rows (two added to `rules/tool-gates.md`), the tool descriptions, and the skill steps agree with the gate table. The skill steps are unchanged: they call the checks by hand as a precondition before execution, which stays valid because the gate runs only on a changed procedure.
- [x] The measured run time is recorded: the staleness gate takes about 0.5 s for one changed procedure and about 15 s if all 47 open procedures changed (one process per file); the whole fast run for a typical small change stays at about 4 s. The runner stops at the first failing file.

## Testing Expectations
- Gate selection tests for each new gate (selected and not selected), and a failing-check test.
- Run `uv run python tools/run_validation_gates.py drift`, `tests/tools/test_run_validation_gates.py`, mypy, ruff, the module-size gate, `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/check_skill_size.py` after skill edits.

## Documentation Impact
`rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, and the three pipeline skill workflows change.

## Out of Scope
- A new per-kind check entry point (rejected on 2026-11-30).
- Gating `finalize_procedures.py`, `check_plan_citations.py`, `verify_procedure_citations.py`, or `check_procedure_pass.py`.
- Changing any checker's rules.

## Dependencies
- Should follow issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md; independent of issues/done/20261130-094856_wiio002_workitem-view-tool.md.
- `tools/_validation_gate_defs.py` and `tools/run_validation_gates.py` are shared by other work; no open issue or in-flight plan targets them (checked on 2026-11-30).

## Unresolved Questions
- Resolved 2026-11-30 (follow-up): adding the gates left `run_validation_gates.py` and `_validation_gate_defs.py` about 70 B under the tools size limit, so two cohesive parts were moved out: the checker-id derivation and the changed-file tokens to `_validation_gate_ids.py`, and the drift check to `_validation_gate_drift.py` (the runner re-exports the names its tests use). The modules are now about 16.8 KB and 21.8 KB.
- Resolved 2026-11-30: the staleness check is fast enough for the default fast mode (about 0.3 to 0.5 s per procedure); one of the 47 open procedures is stale today (`implementations/20261128-095153_02_scripts_mcp_servers_mdq_mdq_tools.py.md`), so the gate will flag it when that file changes.
- Resolved 2026-11-30: exit 1 of `check_evidence_freshness.py` is a re-verify signal, not a defect. Measured: all 5 open Plans exit 1 (14 to 27 cited files each changed since the recorded revision), so a gate selected by a changed Plan would fail every Plan edit, including a status-only update. It is therefore a manual gate (a row in `rules/tool-gates.md` and `run_validation_gates.py` with `<plan>` and no patterns, reported as `Not available` when run automatically).
- Resolved 2026-11-30: a Plan with no recorded revision is exit 2 (verify in full), not a gate result, because the gate is manual; only 54 of the 3205 archived Plans record a revision, so an automatic gate would have failed almost all of them.

## AI Implementation Instruction
Add only the gate wiring and the smallest fix for the single-path mismatch. Do not change the checkers' rules. Measure the run time before choosing the mode, and report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-094858
- **Related target files**: `tools/_validation_gate_defs.py`, `tools/run_validation_gates.py`, `tools/detect_stale_references.py`, `tools/check_evidence_freshness.py`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`
