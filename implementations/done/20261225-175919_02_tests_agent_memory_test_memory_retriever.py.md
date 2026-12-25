## Goal
- Match the helper tests to the scope-only contract.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the source Plan.

## Design decisions
- Behavior-preserving change; see the source Plan.

## Alternatives considered
N/A: small row

## Implementation
### Target file
`tests/agent/memory/test_memory_retriever.py`

### Procedure
Update the two `_build_query_params` tests.

### Method
Expect repositories and optional session only.

### Details
No other test changes.

## Compatibility considerations
N/A: no external interface change

## Security considerations
N/A: no security control is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py` passes.

## Completion criteria
- The change above is applied and validation passes.

## Out of Scope
- Anything outside the named code location.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-180530 | 20261225-180530 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-180530 | 20261225-180530 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-164714_memfts001_give-hybridretriever-search-one.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-175717_memfts001_give-hybridretriever-search-one.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-175919
- **Related target files**: `tests/agent/memory/test_memory_retriever.py`
