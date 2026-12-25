## Goal
Modify the hard-filter and builder cases; add cross-repository, unscoped and branch-ranking cases.

## Scope
**Release unit**: scoping

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`tests/agent/memory/test_memory_retriever.py`
### Procedure
1. Modify the hard-filter and builder cases; add cross-repository, unscoped and branch-ranking cases.
### Method
Six cases pin the old filters.
### Details
- `REQ-003`: recall MUST filter by the identities; the branch MUST NOT filter. The branch boost applies only to a row of the same repository.
- `REQ-004`: rows with an empty repository MUST stay recallable in every repository while `memory_recall_unscoped` is true (the default) and MUST be excluded when it is false. No stored row is changed or deleted.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_retriever.py -q`.

## Completion criteria
- `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-130534 | 20261225-130534 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-130534 | 20261225-130534 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-130534 | 20261225-130534 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-130534 | 20261225-130534 |  |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100148_ltm008_memory-repository-scoping.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123437
- **Related target files**: `tests/agent/memory/test_memory_retriever.py`
