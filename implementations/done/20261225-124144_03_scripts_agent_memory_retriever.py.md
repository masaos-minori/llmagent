## Goal
Modify both search statements: exclude superseded rows.

## Scope
**Release unit**: lifecycle

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`
### Procedure
1. Modify both search statements: exclude superseded rows.
### Method
Retrieval ignores relations.
### Details
- `REQ-003`: a row that is the target of a `duplicate_of` relation from a row of the same type MUST NOT be returned by retrieval. It stays stored.

### Companion test files
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: Modify: add superseded-exclusion cases for text, vector and hybrid search.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py -q`
- `tests/agent/memory/test_regression_memory_branch.py`
  - Procedure: Modify the test schema: add the relations table.
  - Validation: `uv run pytest tests/agent/memory/test_regression_memory_branch.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_retriever.py tests/agent/memory/test_regression_memory_branch.py -q`.

## Completion criteria
- `REQ-003` / `AC-2` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-132858 | 20261225-132858 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-132858 | 20261225-132858 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-132858 | 20261225-132858 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-132858 | 20261225-132858 |  |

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
- **Source issue**: issues/20261224-211818_ltm006_memory-update-and-forgetting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100716_ltm006_memory-update-and-forgetting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-124144
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py`
