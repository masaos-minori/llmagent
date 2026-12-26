## Goal
- Cover the matching rule (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- The target file only.

## Assumptions
- Phase 1 and the documentation of implemented behavior do not depend on the ADR approval.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/memory/test_memory_lifecycle.py`
### Procedure
Add tests and update the ones that rely on the sole-open-failure rule.
### Method
Temporary session database, as the existing tests use.
### Details
Replace `test_the_fix_resolves_the_only_open_failure`; cover equal content, one shared term, no shared term, two candidates, a Japanese term, and one history with a failure and its resolution.

## Compatibility considerations
N/A: covered by the Plan Design section

## Security considerations
N/A: no security check changes

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_lifecycle.py`

## Completion criteria
- All tests pass.

## Out of Scope
- Retention scheduling, the importance threshold, a writer for the `verified` state.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-172909 | 20261226-172909 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261226-172909 | 20261226-172909 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-172909 | 20261226-172909 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-172909 | 20261226-172909 |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261226-152532_memlife001_memory-state-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160142_memlife001_memory-state-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-172641
- **Related target files**: `tests/agent/memory/test_memory_lifecycle.py`
