## Goal
Modify: expose the factor sum used by `score`.

## Scope
**Release unit**: relevance

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/scoring.py`
### Procedure
1. Modify: expose the factor sum used by `score`.
### Method
The merge needs the factors without the BM25 term.
### Details
- `REQ-003`: the merged score MUST be the rank-fusion score multiplied by one plus the event factors (resolution, recurrence, recency, repository and branch). The text-only score MUST stay unchanged.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_retriever.py -q`.

## Completion criteria
- `REQ-003` / `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-131811 | 20261225-131811 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-131811 | 20261225-131811 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-131811 | 20261225-131811 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-131811 | 20261225-131811 |  |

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
- **Source issue**: issues/20261224-211819_ltm007_memory-relevance-threshold.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100434_ltm007_memory-relevance-threshold.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123804
- **Related target files**: `scripts/agent/memory/scoring.py`
