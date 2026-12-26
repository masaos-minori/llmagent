## Goal
- Provide the significant terms of a text (REQ-004).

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
`scripts/agent/memory/statement_filter.py`
### Procedure
Add the function `significant_terms` (new) after `asserts`.
### Method
Pure function of a text and the evidence patterns to ignore; remove their matches first, then take ASCII words of 4 or more characters and katakana or kanji runs of 2 or more, lower-cased, without stop words.
### Details
Returns a frozenset of terms.

## Compatibility considerations
N/A: covered by the Plan Design section

## Security considerations
N/A: no security check changes

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_lifecycle.py`

## Completion criteria
- The function is used by the lifecycle match and its tests pass.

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261226-152532_memlife001_memory-state-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160142_memlife001_memory-state-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-172641
- **Related target files**: `scripts/agent/memory/statement_filter.py`
