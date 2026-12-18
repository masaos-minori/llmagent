## Goal
- `REQ-007` (tool rows): add the index row and the detail row for `finish_plan_procedures.py`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one row in the tool index table (near `finalize_procedures.py` and `close_procedures_batch.py`) and one in the detail table. Other rows belong to sibling Plans.

## Assumptions
- Compatible with the wfimp005, wfimp007, and wfimp008 Plans, which add or edit other rows. `tools/check_tool_descriptions_sync.py` requires a row per `tools/*.py` and parity between the two tables.

## Design decisions
- Mirror the neighboring work-item rows.

## Alternatives considered
- N/A: documentation only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Index row `finish_plan_procedures.py` (Work item): runs for one Plan, in order, the acceptance check (`finalize_procedures.py`), the Work Items Created append (`append_plan_work_items.py`, once per `--prefix`), the step status updates (`manage_workitem_stage.py set-step-status`, from `--in-progress` and `--completed` or from `--proposal`), and the archive (`close-plan`); stops at the first non-zero result and lists later stages as `not run`; `--dry-run` runs the check and the append in dry run and prints the rest; exit 0, 1 (a stage failed or `--proposal` refused), 2 (invalid arguments).
2. Detail row: arguments, the validation done before any stage (Plan exists, a prefix, steps are Execution Status rows, no duplicates, `--proposal` excludes explicit lists), `--proposal` refusing on an uncertain step, a gap, or a mapped step without status, the stage idempotency, and `uv run python tools/finish_plan_procedures.py plans/{plan}.md --prefix {prefix} [--proposal | --in-progress N,M --completed N,M] [--dry-run] [--root DIR]`; use: `plan-to-implementation-procedure` Step 4.

### Method
- Locate neighbors with `rg -n "finalize_procedures.py|close_procedures_batch.py" tools/TOOL_DESCRIPTIONS.md`; copy the column layout; run `uv run python tools/check_tool_descriptions_sync.py`.

### Details
- Do not edit other rows.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py` after `git add -N` of the new files.

## Completion criteria
- `AC-8` of the Plan: both rows exist and the sync checker passes.

## Out of Scope
- Rows of other tools; the tool itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the index row and the detail row | Completed | 20261218-124426 | 20261218-124426 | Cleared 20261218: owner ordered wfimp005 before wfimp006 in memo3; tools/propose_step_mapping.py now exists Files: tools/TOOL_DESCRIPTIONS.md, tools/check_tool_descriptions_sync.py (verb finish added: out-of-plan fallout, owner approved) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 | Cleared 20261218: owner ordered wfimp005 before wfimp006 in memo3; tools/propose_step_mapping.py now exists |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261217-195117_wfimp006_single-finish-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114913_wfimp006_single-finish-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120651
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
