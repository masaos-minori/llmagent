## Goal
Name the generator in the Toolchain list without growing the file (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `check_skill_size.py --headroom` reports 33729 B against 33732 B (headroom 3 B, checked in Step 3a).
- The Toolchain list has one bullet per tool at lines 44-51.

## Design decisions
- Add a bullet for `tools/generate_procedures_from_spec.py` (Step 3c) and shorten other words of the same file by at least the added bytes.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Measure the size.
2. Add the bullet after the `generate_repeated_procedures.py` bullet.
3. Offset the bytes by tightening wording in a sentence of the same file; remove no rule or stop condition.
4. Re-measure and run the reference checkers.

### Method
- Net size at most 33732 bytes.

### Details
- No symbols.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The bullet exists and the file is at most 33732 bytes (`REQ-005`).

## Out of Scope
- Other skill files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Toolchain bullet and offset the bytes | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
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
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
