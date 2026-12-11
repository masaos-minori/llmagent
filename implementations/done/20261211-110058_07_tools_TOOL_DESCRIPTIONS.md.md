## Goal
Update the rows of `manage_workitem_stage.py` and `finalize_procedures.py` so they describe the new behavior (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Each tool has one row in the table (`rg "^| `manage_workitem_stage.py`"`); edit the two rows only.
- Compatible overlap with the gitrename001, planfin001, and procspec001 procedures: they edit other rows; re-read the file before editing.

## Design decisions
- One added clause per row, in the existing style.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the `manage_workitem_stage.py` row, state that `close-plan` refuses while the Work Items Created table holds only the placeholder row and a procedure names the Plan, with `--force --reason` as the override.
2. In the `finalize_procedures.py` row, state that it also runs the release-unit check through `append_plan_work_items.py --dry-run` for non-archived procedures.

### Method
- Edit in place; keep each row on one line.

### Details
- No symbols. Keep the claims to what seq 04 and seq 06 implement.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both rows describe the new behavior and the sync check passes (`REQ-004`).

## Out of Scope
- Other rows of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the two rows | Completed | 20261211-113801 | 20261211-113801 | Files: tools/TOOL_DESCRIPTIONS.md Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Run the sync check and the validation gates | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261211-104218_toolwf001_close-plan-work-items.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105248_toolwf001_close-plan-work-items.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110058
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
