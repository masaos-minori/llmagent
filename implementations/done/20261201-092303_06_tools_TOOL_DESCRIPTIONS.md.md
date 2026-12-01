## Goal
Update `tools/TOOL_DESCRIPTIONS.md` so it describes the new viewer behavior and the new helper module, and keep `check_tool_descriptions_sync.py` passing (`REQ-008`: tool documentation matches `tools/`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `view_workitem.py` row of the tool index, the `view_workitem.py` row of the Work Items detail table, and one new `Shared base` row for `_workitem_plan_order.py`.
- Written after seq 01 and seq 04, so the text describes behavior that exists.

## Assumptions
- The three places are the two existing `view_workitem.py` rows (index and detail table) and the `Shared base` rows that already list `_workitem_fields.py` and `_workitem_trace.py` (checked in Step 3a). Locate each by tool name, not by line number.
- `check_tool_descriptions_sync.py` cross-checks `tools/*.py` against the backticked `*.py` names in this file, so the new module name must appear.
- Overlap judgment carried from the Plan (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the Frozen Plans adrr011 (the `check_adr_structure.py` row) and adrr012 (the two `check_adr_preservation.py` rows). The designs are compatible: this procedure edits different rows. If either Plan landed first, re-read the file before editing; never rely on remembered line numbers.

## Design decisions
- Describe behavior and contracts (flags, outputs, exit codes), not implementation detail, per `skills/DESIGN.md` Avoid implementation-reference duplication.

## Alternatives considered
N/A: documentation rows required by the sync checker.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Extend the `view_workitem.py` index row: add `--status`, `--priority`, and `--by-unit` to `list`; add the `order PLAN` subcommand; add that `show` accepts several paths and several `--section` options; state the multi-show exit rule (1 if any file is missing, else 3 if any section is missing); mention the `release_unit` JSON key; keep the existing usage line complete and current.
2. Extend the `view_workitem.py` detail-table row: add that `order` reads the Plan's `## Implementation steps` and the procedures under `implementations/`, and that `release_unit` is read from the procedure's `**Release unit**` line.
3. Add a `Shared base` row for `_workitem_plan_order.py`: the pure Plan phase-order helpers (`plan_phase_map`, `phase_of_targets`, the `plans/` and `plans/done/` lookup, the gated check, `order_procedures`) shared by `manage_workitem_stage.py` and `view_workitem.py`.

### Method
- Place the new row next to the other `_workitem_*.py` `Shared base` rows.
- Keep the table column structure of each row unchanged.

### Details
- Run `uv run python tools/check_tool_descriptions_sync.py` after the edit and fix any drift it reports.
- The `manage_workitem_stage.py` rows are not edited here (the sibling retirement issue does that).

## Compatibility considerations
N/A: documentation only; `tools/find_tool.py` reads these rows, so the new keywords become searchable.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.
- `uv run python tools/find_tool.py view_workitem` and `uv run python tools/find_tool.py plan order` print the updated and new rows.
- `uv run python tools/run_validation_gates.py` over the diff.

## Completion criteria
- The three rows describe the behavior implemented by seq 01 and seq 04, with no flag missing.
- `check_tool_descriptions_sync.py` reports no drift.

## Out of Scope
- Editing the `manage_workitem_stage.py` rows or any row of another tool.
- Updating routing or skill references (sibling retirement issue).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-094404 | 20261201-095156 | Files: tools/TOOL_DESCRIPTIONS.md Stale check clean; two view_workitem rows updated, Shared base row added |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261201-095156 | 20261201-095156 | check_tool_descriptions_sync pass, find_tool lists the rows, run_validation_gates: no failure from this file; docs-only checkers replace tests |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-008` (tool documentation matches `tools/`)
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-091248_wkitem002_workitem-viewer-filters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-092303
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
