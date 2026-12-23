## Goal
- Modify: remove the `db` parameter and branches from the three write functions.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/memory/write_ops.py`, with its companion tests.

## Assumptions
- ingestion.py calls pass db_config only (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`
### Procedure
- Modify: remove the `db` parameter and branches from the three write functions.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `save_event`, `write_relation`, and `increment_recurrence` have no `db` parameter, and the default path's transaction and critical-capacity refusal are unchanged.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: Modify: delete `test_refusal_applies_to_the_caller_supplied_connection`.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- None of the three signatures carries `db`, and the existing refusal and write tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015124 | 20261224-015124 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015124 | 20261224-015124 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015124 | 20261224-015124 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235108_memory003_remove-unused-write-connection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002337_memory003_remove-unused-write-connection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003909
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_layer.py`
