## Goal
- Modify: delete `_estimate_chars` and the then unused `tool_call_serialized_length` import.

## Scope
**Release unit**: change
- One target file: `scripts/shared/token_counter.py`, with its companion tests.

## Assumptions
- `rg _estimate_chars` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/token_counter.py`
### Procedure
- Modify: delete `_estimate_chars` and the then unused `tool_call_serialized_length` import.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `check_heartbeat`, its parser state and constructor argument, `accumulate_parse_errors`, `_estimate_chars`, and `_cap_result` are removed.

### Companion test files
- `tests/shared/test_token_counter.py`
  - Procedure: Modify: delete the `_estimate_chars` cases and unused imports.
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
- `rg 'check_heartbeat|accumulate_parse_errors|_estimate_chars|_cap_result' scripts tests` returns nothing and the reader still raises `HEARTBEAT_TIMEOUT`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-024307 | 20261224-024307 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Source issue**: issues/done/20261224-000307_shared003_remove-dead-llm-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003146_shared003_remove-dead-llm-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004553
- **Related target files**: `scripts/shared/token_counter.py`, `tests/shared/test_token_counter.py`
