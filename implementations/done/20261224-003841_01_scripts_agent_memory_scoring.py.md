## Goal
- Modify: replace the Simplified Chinese word for failure in `_QUERY_INTENT_PATTERN` with the Japanese word.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/memory/scoring.py`, with its companion tests.

## Assumptions
- _QUERY_INTENT_PATTERN; extract.py Japanese evidence pattern (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/memory/scoring.py`
### Procedure
- Modify: replace the Simplified Chinese word for failure in `_QUERY_INTENT_PATTERN` with the Japanese word.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The query intent pattern matches the Japanese word for failure that `extract.py` uses, and no longer carries the Simplified Chinese form.

### Companion test files
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: Modify: add a scoring case where a Japanese failure query boosts an unresolved failure event.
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
- `score()` for an unresolved failure event is higher by the resolution boost when the query holds the Japanese word.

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
- **Source issue**: issues/done/20261223-235106_memory001_fix-japanese-failure-intent.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002324_memory001_fix-japanese-failure-intent.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003841
- **Related target files**: `scripts/agent/memory/scoring.py`, `tests/agent/memory/test_memory_retriever.py`
