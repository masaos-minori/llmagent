# Make append_plan_work_items.py accept the current Plan and procedure formats

## Priority
Medium

## Summary
`tools/append_plan_work_items.py` refuses every current Plan and procedure pass because it expects formats that the templates no longer produce; fix the parsers so the tool can be the preferred path in `plan-to-implementation-procedure` Step 4.

## Background
Evidence (`Explicit in code`, checked 2026-11-29 by running the tool on a scratch copy of the archived Plan `plans/done/20261128-172904_adrr003_adr013-invariant-coverage.md` with its documents `implementations/done/20261128-174125_0*.md`, `--dry-run`):
- `parse_target_rows` returns the raw `File Path` cell, with its backticks (`templates/plan.md` requires backticked paths), so `doc["target"] != row["path"]` for every row (`row 1: document targets docs/...`, `target is not a Plan row`).
- `DOC_RELEASE_UNIT_RE` requires `**Release unit**: ... (Phase N)`, but `templates/implementation-procedure.md` writes `N/A: not part of a release unit` or a unit name without a phase, so every document gets `no phase cites this row`.
- `PATH_RE` lists `scripts|tests|docs|config|registry|tools|templates`, so a row under `skills/`, `rules/`, `prompts/`, or `issues/` is never found in `Implementation steps`.
- A row covered by an earlier pass (`Already implemented`, `Partially implemented`) has no document in this pass and is reported as `rows with no document`.
After stripping the backticks by hand the run still reported the release-unit finding for all three documents.

## Problem
The tool cannot write the `Work Items Created` rows for a real Plan, so the workflow keeps using a hand edit or a one-off script.

## Reason for Change
`issues/20261127-120101_flowopt003_append-work-items-reference.md` makes the tool the preferred path in Step 4; that is only useful once the tool accepts the current formats.

## Implementation Intent
Strip backticks from the parsed `File Path`; take the phase from the `### Release units` declaration only when a document names a unit, and otherwise from the phases that cite the row; widen `PATH_RE` to any backticked repository path; decide how a row covered by an earlier pass is reported.

## Target Files or Areas
- `tools/append_plan_work_items.py`
- `tests/tools/test_append_plan_work_items.py`
- `tools/TOOL_DESCRIPTIONS.md`
- `skills/plan-to-implementation-procedure/workflow-edge.md` (its "Step 4: append_plan_work_items.py" section lists the three refusal causes as known defects and goes stale once they are fixed; added 2026-11-29 by the issue-to-plan verification)

## Required Changes
- Fix the three parsers above and add a test per case, using the real formats.
- Decide the earlier-pass row case (skip a row that an archived document already covers, or keep refusing) and state it in `tools/TOOL_DESCRIPTIONS.md`.
- Re-run the tool on the scratch copy described in Background and record that it exits 0.

## Constraints
- Keep the coverage rules; only the parsing and the earlier-pass case change.
- `tools/append_plan_work_items.py` is below the 24576 B module gate (`rules/tool-gates.md`); keep it so.

## Acceptance Criteria
- [ ] The scratch run in Background exits 0 and prints three rows.
- [ ] A row under `skills/` gets its phase.
- [ ] `tools/check_tool_descriptions_sync.py` passes.

## Testing Expectations
`uv run pytest tests/tools/test_append_plan_work_items.py`, the validation sequence of `rules/toolchain.md` for `tools/`.

## Documentation Impact
Yes. `tools/TOOL_DESCRIPTIONS.md` rows for the tool.

## Out of Scope
- `skills/plan-to-implementation-procedure/workflow.md` (covered by `issues/20261127-120101_flowopt003_append-work-items-reference.md`).

## Dependencies
N/A: none

## Unresolved Questions
- Decided in the Plan (2026-11-29): a row covered by an earlier document of the same Plan is skipped, mirroring Step 3c's `Already implemented`. (Was: `不明`, skipped or refused.)
- Verified 2026-11-29: `main` has cyclomatic complexity D (26), so the fixes split it into helpers; the test fixtures use unbackticked rows and `(Phase N)`, which hid the defects.

## AI Implementation Instruction
Keep the tool's verified checks; do not loosen a coverage rule to make a pass go through.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: N/A: raised while verifying `issues/20261127-120101_flowopt003_append-work-items-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261129-084626
- **Related target files**: `tools/append_plan_work_items.py`, `tests/tools/test_append_plan_work_items.py`, `tools/TOOL_DESCRIPTIONS.md`
