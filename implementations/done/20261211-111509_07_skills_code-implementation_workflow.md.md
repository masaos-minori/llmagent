## Goal
Name the batch close tools in Step 7 without growing the file (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `check_skill_size.py --headroom` reports 41462 B against 41471 B (headroom 9 B, checked in Step 3a).
- `skills/code-implementation/workflow-edge.md` Batch mode describes `build_batch_close_records.py` and `set_step_status_batch.py`.

## Design decisions
- One clause in Step 7's "Plan Execution Status update" or the Toolchain table naming the two tools for a batch close; offset the bytes elsewhere in the same file.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
1. Measure the size.
2. Add the clause.
3. Offset the bytes by tightening wording; remove no rule or stop condition.
4. Re-measure and run the reference checkers.

### Method
- Net size at most 41471 bytes.

### Details
- No symbols.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The tools are named and the file is at most 41471 bytes (`REQ-005`).

## Out of Scope
- Other skill files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the clause and offset the bytes | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
| 2 | Measure the size and run the validation gates | Completed | 20261211-125521 | 20261211-125521 |  |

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
- **Related target files**: `skills/code-implementation/workflow.md`
