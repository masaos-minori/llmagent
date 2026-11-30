# Add a read-only work item viewer for issues, plans, and procedures

## Priority
Medium

## Summary
Add a new read-only tool, `tools/workitem_view.py`, that lists work items of any kind (including issues) and prints a chosen section of one work item, so a workflow step can read only what it needs instead of the whole file or ad hoc `rg` output.

## Background
Filed from the tool investigation requested in `memo-issue-order.md` (2026-11-30). Verified against current master:
- Confirmed (`Explicit in code`): `manage_workitem_stage.py` `list` and `show` accept only the kinds `implementation-procedure` and `plan`, and `show` prints only the `### Execution Status` table; issues cannot be listed or shown.
- Confirmed (`Explicit in code`): no existing tool extracts an arbitrary section of a work item; `compute_plan_dependency_order.py` (named `plan_dependency_order.py` until the 2026-11-30 rename, see `issues/done/20261130-101303_toolname001_rename-four-tools.md`), `check_plan_target_rows.py`, and `fill_affected_areas.py` each read one fixed part of a Plan.
- Confirmed (`Explicit in docs`): the issue-creator Phase 4 sibling check (Tier 1) and issue-to-plan duplicate detection use plain `rg` and `ls` over `issues/`, `plans/`, and `issues/done/`.
- Confirmed (`Explicit in data`): work item files can be long (the largest archived Plan has about a thousand lines, with a median of about 140 for plans and about 100 for procedures), and the `issues/done/` directory holds well over a thousand files.
- `manage_workitem_stage.py` is baseline-gated and already above the tools size limit, so new code cannot be added there without growing its baseline.
- Confirmed (`Explicit in data`, probe run on 2026-11-30): the template's standard headings are nearly universal in recent issues (347 of the 350 archived since 2026-11-01 have `Priority`, `Target Files or Areas`, `Dependencies`, and `Unresolved Questions`, and all 31 open issues do), but older archived issues are far less regular: of the 416 archived before 2026-09, `Priority` is present in 341, `Target Files or Areas` in 289, and `Dependencies` in only 78. A few recent issues also start with a `Generated at:` line before the title.
- Confirmed (`Explicit in data`): a Plan's `Freeze status` is a line, not a `## ` heading (0 of the 376 archived Plans since 2026-11-01 have such a heading), so it must be read by line pattern; `tools/check_plan_target_overlaps.py` already reads it that way.

## Problem
Reading a work item for one fact (its Priority, its Dependencies, its target files, or one table) requires reading the whole file, and finding related issues requires hand-written searches. There is no single read-only entry point that works for every work item kind.

## Reason for Change
Repeated whole-file reads and ad hoc searches cost context and time in every workflow phase, and the sibling check is a hand-run procedure. A read-only viewer is low risk and benefits all three pipeline skills. Not time-critical.

## Implementation Intent
Create a new, small read-only tool outside `manage_workitem_stage.py` (new module by decision), built on the shared parser from issues/20261130-094855_wiio001_shared-workitem-markdown-parser.md. It lists work items by kind (issue, plan, implementation-procedure), directory (open or `done/`), and basic fields, and prints a named section of one file in plain text or JSON. It never writes any file. `manage_workitem_stage.py list` and `show` stay as they are unless a later change delegates to the viewer.

## Target Files or Areas
- tools/workitem_view.py (new)
- tests/tools/test_workitem_view.py (new)
- tools/TOOL_DESCRIPTIONS.md
- skills/issue-creator/workflow.md (Phase 4 sibling check), skills/issue-to-plan/workflow.md (duplicate detection and plan reading): reference the viewer where it replaces a hand-run search

## Required Changes
- Implement `list` for issues, plans, and procedures: path, title, Priority (issues), status, and the fields needed for a sibling check (Target Files or Areas, Dependencies), filterable by directory, timestamp prefix, and a target path. A field that an older work item lacks is reported as empty, never as an error, and the title is the first `# ` line within the leading lines (a leading `Generated at:` line is skipped).
- Implement `show` of one named section (for example `Dependencies`, `Target Files or Areas`, `Implementation Target Files`, `Execution Status`) for any kind, in text or JSON.
- Report a missing section or file as a distinct, non-zero result.
- Document the tool and update the skill steps that currently use hand-run searches to use it.

## Constraints
- Read-only: it writes no file and runs no `git` mutation.
- Reuse the shared parser from issues/20261130-094855_wiio001_shared-workitem-markdown-parser.md; do not add another table parser.
- Keep the output stable and machine-readable (JSON) so other tools can consume it.
- Keep the tool within the tools module size limit.

## Acceptance Criteria
- [ ] `list` works for issues, plans, and procedures, in open and `done/` directories.
- [ ] `show --section` prints the requested section for every kind and reports a missing section distinctly.
- [ ] A JSON output mode exists and is covered by tests.
- [ ] The tool never modifies a file (proven by a test).
- [ ] The issue-creator sibling check and issue-to-plan duplicate detection reference the viewer.

## Testing Expectations
- Unit tests over fixture work items for each kind, including a missing section and an empty directory.
- A read-only test that compares the working tree before and after a run.
- Run mypy, ruff, the module-size gate, and `uv run python tools/check_tool_descriptions_sync.py`; run `uv run python tools/check_skill_size.py` if skill files change.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` must describe the viewer. The issue-creator and issue-to-plan skill workflows change a small number of steps to use it; do not lengthen them.

## Out of Scope
- Changing `manage_workitem_stage.py` `list` and `show`.
- Any write, archive, or status change.
- Replacing `compute_plan_dependency_order.py` or other specialized read-only tools.

## Dependencies
- Depends on issues/20261130-094855_wiio001_shared-workitem-markdown-parser.md for the shared parser; implement after it.
- Independent of issues/20261130-094857_wiio003_workitem-status-close-consolidation.md and issues/20261130-094858_wiio004_workitem-gate-coverage.md.
- No open issue or in-flight plan covers a viewer (checked on 2026-11-30).

## Unresolved Questions
- `不明`: the exact output fields and JSON schema of `list`; the implementer proposes them in the first change (fields common to all kinds: path, kind, directory, title; issues add priority, target files, and dependencies; plans and procedures add status), because no consumer exists yet.
- Decided as the working default (2026-11-30, no objection needed): the skills name the viewer as the first step and keep the `rg` command as the fallback.

## AI Implementation Instruction
Keep the tool read-only and small, reuse the shared parser, and do not edit `manage_workitem_stage.py`. Stop and report if issues/20261130-094855_wiio001_shared-workitem-markdown-parser.md is not yet available rather than adding a private parser. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-094856
- **Related target files**: `tools/workitem_view.py`, `tests/tools/test_workitem_view.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/issue-creator/workflow.md`, `skills/issue-to-plan/workflow.md`
