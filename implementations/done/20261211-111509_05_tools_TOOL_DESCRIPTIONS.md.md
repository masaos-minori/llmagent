## Goal
Add the generator's row and update the `finalize_procedures.py` row (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `check_tool_descriptions_sync.py` requires a row per tool; edit only these two rows.
- Compatible overlap with the toolwf001, gitrename001, and planfin001 procedures: they edit other rows; re-read the file before editing.

## Design decisions
- The new row follows the neighbouring batch tools' wording and category (`Work item generation`).

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. `tools/TOOL_DESCRIPTIONS.md` keeps two tables per tool (the Index, `| File | Category | Description |`, and the Work Items table, `| File | Target | Description |`); edit both. Add a row for `generate_procedures_from_spec.py` after `generate_issue_batch.py` in the Index (Category `Work item generation`) and after `generate_repeated_procedures.py` in the Work Items table (Target: a spec file and a Plan, new files under `implementations/`), describing the spec format, whole-spec validation, the Plan's pass timestamp, the filled Traceability fields, `--dry-run`, and the post-write checks.
2. In the `finalize_procedures.py` row of each table, add that ambiguous symbols print the exact `mark_procedure_new_symbols.py` command.

### Method
- Edit in place; keep each row on one line.

### Details
- No symbols; claims must match seq 02 and 04.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The new row exists, the other row is updated, and the sync check passes (`REQ-005`).

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new row and update the `finalize_procedures.py` row | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
| 2 | Run the sync check and the validation gates | Completed | 20261211-125521 | 20261211-125521 |  |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261211-104224_procspec001_spec-driven-procedures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105649_procspec001_spec-driven-procedures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111509
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
