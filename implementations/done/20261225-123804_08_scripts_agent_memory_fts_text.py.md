## Goal
Modify the query-term function of this new module (created by the ltm002 Plan): remove English and Japanese stop words.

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
`scripts/agent/memory/fts_text.py` (new)
### Procedure
1. Modify the query-term function of this new module (created by the ltm002 Plan): remove English and Japanese stop words.
### Method
Common words match unrelated rows.
### Details
- `REQ-002`: a text query MUST contain only content words: English and Japanese stop words are removed; a query left without words returns no text hit.

### Companion test files
- `tests/agent/memory/test_fts_text.py` (new)
  - Procedure: Modify this new test module (created by the ltm002 Plan): add stop-word cases.
  - Validation: `uv run pytest tests/agent/memory/test_fts_text.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_fts_text.py -q`.

## Completion criteria
- `REQ-002` / `AC-2` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-131806 | 20261225-131806 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-131806 | 20261225-131806 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-131806 | 20261225-131806 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-131806 | 20261225-131806 |  |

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
- **Source issue**: issues/20261224-211819_ltm007_memory-relevance-threshold.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100434_ltm007_memory-relevance-threshold.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123804
- **Related target files**: `scripts/agent/memory/fts_text.py`, `tests/agent/memory/test_fts_text.py`
