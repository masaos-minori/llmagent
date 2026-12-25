## Goal
Modify the duplicate index and neighbour search: repository only.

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
`scripts/agent/memory/ingestion.py`
### Procedure
1. Modify the duplicate index and neighbour search: repository only.
### Method
Both filter by branch.
### Details
- `REQ-005`: duplicate detection at ingestion (exact and near) MUST cover all branches of the primary identity and MUST NOT match rows without a repository.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: Modify the two ingestion scope cases; add the cross-branch duplicate case.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_layer.py -q`.

## Completion criteria
- `REQ-005` / `AC-5` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-130524 | 20261225-130524 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-130524 | 20261225-130524 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-130524 | 20261225-130524 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-130524 | 20261225-130524 |  |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100148_ltm008_memory-repository-scoping.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123437
- **Related target files**: `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`
