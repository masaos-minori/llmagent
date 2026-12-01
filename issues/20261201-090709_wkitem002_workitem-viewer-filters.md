# Extend the work item viewer with status filters and multi-file section show

## Priority
Medium

## Summary
Extend `tools/view_workitem.py` so it can answer every question that `tools/manage_workitem_stage.py list` and `show` answer today, and so that one call can read the same section from several work items. This makes `view_workitem.py` the single read-only entry point for work items.

## Background
Two read-only entry points overlap. `view_workitem.py` covers issues, plans, and procedures, open and archived, with `list`, `trace`, and `show --section`. `manage_workitem_stage.py` also has `list` and `show`, limited to plans and procedures, with these behaviors that the viewer lacks (Explicit in code):
- `list --status` filters by a substring of a work item's status and groups the output by status.
- `list` groups procedures that declare a release unit under a `Unit:` line, per Plan.
- `list --plan PLAN --order` lists the procedures of one Plan in Plan phase order and marks gated procedures (a `Gated:` Notes prefix) and procedures that no Plan step cites.
- `show KIND PATH` prints the `### Execution Status` table of one file and a `Release unit:` line.

The viewer's `show` takes one path and one section. The viewer's `trace` text output already shows each node's status label, so a separate lineage-with-status mode is not needed (Explicit in code); its JSON output carries `status` and `freeze` per node.

## Problem
A reader who wants "all open procedures that are Pending" or "the Execution Status of these five procedures" must use a different tool, with different path handling and output shape, than the one used for searching issues and plans, or must call `show` once per file.

## Reason for Change
Consolidating onto one read path (see the Dependencies issue that retires the `manage_workitem_stage.py` read commands) is only possible once the viewer covers what those commands provide. Nothing is time-critical.

## Implementation Intent
- Add to `view_workitem.py list`: `--status` (substring match on the existing status summary, same matching rule as today's `manage_workitem_stage.py list --status`) and `--priority`.
- Add a Plan-order listing for one Plan's procedures with the gated and uncited markers, preserving the semantics of `list --plan --order` in `manage_workitem_stage.py`. Reuse the existing phase-mapping logic by moving it to a shared helper module rather than duplicating it; the helper must not import from `manage_workitem_stage.py` so the later retirement stays possible.
- Add release-unit information to the viewer's output for procedures that declare one (a field in `list` JSON and a grouping or label in text), and make `show` of the Execution Status section print the release unit line when present.
- Allow `show` to take several paths and several `--section` names in one call, with text output separated per path and section, and JSON output as a list.
- Keep existing `list`, `trace`, and `show` output unchanged for existing flags and exit codes; new fields are additive.

## Target Files or Areas
- `tools/view_workitem.py`
- `tools/_workitem_status_table.py`, `tools/_workitem_fields.py` (release unit and status helpers, if the logic is shared)
- `tools/manage_workitem_stage.py` (only to extract shared phase-order helpers; the commands themselves are retired by the sibling issue)
- `tests/tools/test_view_workitem.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Implement `list --status`, `list --priority`, plan-order listing, release-unit output, and multi-path multi-section `show` as described under Implementation Intent.
- Extract the phase-order logic used by `list --plan --order` into a shared helper, with `manage_workitem_stage.py` importing it from there until it is retired.
- Add tests for each new behavior, including a Plan with procedures in several phases, a gated procedure, a procedure no phase cites, a procedure with a release unit, and `show` over several files where one lacks the section.
- Define and test the exit code of multi-path `show` when some files or sections are missing (extend the existing exit codes 1 and 3 without changing their single-file meaning).
- Update the `view_workitem.py` rows of `tools/TOOL_DESCRIPTIONS.md`.

## Constraints
- `view_workitem.py` stays read-only and never runs `git`.
- Existing outputs for existing flags stay byte-identical (other tools and skills read them).
- Status matching must reproduce `manage_workitem_stage.py list --status` results on the live tree for the same input; the status text sources differ (`status_summary` versus the stage tool's own reader), so equivalence must be checked, not assumed.
- The phase-order helper must keep the current behavior for a Plan found under `plans/done/`.

## Acceptance Criteria
- For each of `Pending`, `In Progress`, `Completed`, the set of procedures and plans returned by `view_workitem.py list --kind ... --status X` equals the set returned by `manage_workitem_stage.py list --kind ... --status X` on the live tree, or each difference is explained and recorded in the implementing change.
- The Plan-order listing for a Plan on the live tree matches `manage_workitem_stage.py list --plan P --order` in membership, phase grouping, and gated and uncited markers.
- `show` over several paths and sections returns every requested section in one call.
- Existing `view_workitem.py` tests pass unchanged.
- `uv run python tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit, and the affected tests pass.

## Testing Expectations
- Unit tests for each new flag and behavior in `tests/tools/test_view_workitem.py`, plus a test for the extracted phase-order helper.
- A manual smoke run on the live tree comparing the viewer against `manage_workitem_stage.py list` and `show` as in Acceptance Criteria.
- mypy over `tools`, and the module size check for `tools/` (split into a helper module if `view_workitem.py` would exceed its baseline).

## Documentation Impact
Update the `view_workitem.py` rows of `tools/TOOL_DESCRIPTIONS.md` (new flags, plan-order listing, multi-section `show`). The routing and skill references are updated in the sibling issue that retires the old commands.

## Out of Scope
- Removing or deprecating `manage_workitem_stage.py list` / `show` (handled by the sibling issue).
- The index cache (handled by the sibling issue).
- Any change to `close-*`, `set-status`, `set-step-status`, `detect-stale`, or `detect-unexecuted-archive`.
- A dashboard command or any new lineage view.

## Dependencies
- Blocks: issues/20261201-090710_wkitem003_retire-stage-list-show.md. That issue retires the `manage_workitem_stage.py` read commands and must land after this one.
- Related, not blocking: issues/20261201-090708_wkitem001_workitem-index-cache.md (cache on the same read path). If it lands first, new `Item` fields from this issue require a cache schema version bump.

## Unresolved Questions
- 不明: whether every consumer of `manage_workitem_stage.py list` output can switch to the viewer's output shape; the retirement issue must confirm callers.
- 不明: the exact grouping format wanted for release units in the viewer's text output. Assumption: mirror today's `Unit:` grouping label.
- Assumption: `--priority` is useful for issues and plans only; procedures have no Priority section. Confirm.

## AI Implementation Instruction
- Keep changes additive to `view_workitem.py` and the shared helper; do not change existing flag behavior or output.
- Do not edit `close-*`, status-writing, or detection commands in `manage_workitem_stage.py`.
- Do not copy the phase-order logic; move it once to a shared module and import it.
- If viewer and stage-tool results differ on the live tree in a way you cannot explain, stop and report instead of changing either rule to force a match.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-090709
- **Related target files**: `tools/view_workitem.py`, `tools/_workitem_status_table.py`, `tools/_workitem_fields.py`, `tools/manage_workitem_stage.py`, `tests/tools/test_view_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`
