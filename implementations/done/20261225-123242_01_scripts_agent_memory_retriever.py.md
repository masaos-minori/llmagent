## Goal
Modify `VectorRetriever.knn_search`: one statement with the scope as an `event_id IN` pre-filter inside the `vec0` query, `k` clamped by a module constant, and the doubling loop and row count removed.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file and its companion tests.
- Out of scope: see Out of Scope.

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
1. Modify `VectorRetriever.knn_search`: one statement with the scope as an `event_id IN` pre-filter inside the `vec0` query, `k` clamped by a module constant, and the doubling loop and row count removed.
### Method
The doubling loop passes values above 4096.
### Details
- `REQ-001`: `knn_search` MUST NOT request more than 4096 neighbours, whatever `limit` or the vector count is.
- `REQ-002`: `knn_search` MUST return the nearest in-scope events (repository, branch, current-session exclusion) regardless of how many nearer out-of-scope vectors exist.
- `REQ-003`: when `limit` exceeds 4096 the result is truncated to 4096 and a warning MUST be logged.

### Companion test files
- `tests/agent/memory/test_memory_vec_session.py`
  - Procedure: Modify: add the above-3200-vectors case and the in-scope and exclusion cases; restate the docstring of the widening test.
  - Validation: `uv run pytest tests/agent/memory/test_memory_vec_session.py -q`
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: Modify: add extension-free cases that record the bound and the clamp warning.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_vec_session.py tests/agent/memory/test_memory_retriever.py -q`.

## Completion criteria
- `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124735 | 20261225-124735 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124735 | 20261225-124735 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124735 | 20261225-124735 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124735 | 20261225-124735 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261224-211813_ltm001_vector-knn-bound-limit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-094749_ltm001_vector-knn-bound-limit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123242
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py`
