## Goal
- Persist the selected events in source order (REQ-003).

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
`scripts/agent/memory/extract.py`
### Procedure
Modify `extract_memories`; export `EVIDENCE_PATTERNS` (new) for the matching rule.
### Method
Sort candidate indexes by importance, cut to the per-session limit, then restore index order.
### Details
Within one message the declared type order of `_EVIDENCE_GROUPS` is kept.

### Companion test files
- `tests/agent/memory/test_memory_extract.py`
  - Procedure: add source-order and selection tests.
  - Validation: `uv run pytest tests/agent/memory/test_memory_extract.py`

## Compatibility considerations
N/A: covered by the Plan Design section

## Security considerations
N/A: no security check changes

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_extract.py`

## Completion criteria
- A failure precedes its resolution also when the resolution has the higher importance.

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
- **Related target files**: `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_extract.py`
