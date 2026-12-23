## Goal
Each scoring factor has its own constant and the default window is the shared default (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/memory/scoring.py`.
- Out of scope: Weights and any numeric score.

## Assumptions
- The branch constant must be the sum `_CONTEXT_MATCH_BOOST + 0.05`: `0.1 + 0.05` is not bit-equal to the literal `0.15`, so scores stay bit-identical.

## Design decisions
- Name each scoring factor and take the default window from the shared default.

## Alternatives considered
N/A: naming change only.

## Implementation
### Target file
`scripts/agent/memory/scoring.py`

### Procedure
Add `_RECURRENCE_MAX_BOOST` (new) and `_BRANCH_MATCH_BOOST` (new), use the first as the recurrence cap, and replace `_RECENCY_DAYS` with the imported `MEMORY_RECENCY_DAYS`.

### Method
Edit the file.

### Details
- `_RECURRENCE_MAX_BOOST = 0.2` with a comment that it caps the recurrence factor; `_RECENCY_MAX_BOOST` keeps `0.2` and its comment says it bounds recency only.
- `_BRANCH_MATCH_BOOST = _CONTEXT_MATCH_BOOST + 0.05` (defined as the sum).
- `recurrence = min(event.recurrence * _RECURRENCE_BOOST, _RECURRENCE_MAX_BOOST)`; `context = _BRANCH_MATCH_BOOST` in the branch-match branch.
- Delete `_RECENCY_DAYS = 7.0`; add `from shared.memory_defaults import MEMORY_RECENCY_DAYS` and use it as the default of `recency_boost` and `score`.

## Compatibility considerations
Scores are bit-identical for existing inputs.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/scoring.py`: no issue.
- `rg -n "_RECENCY_DAYS = |\+ 0\.05" scripts/agent/memory/scoring.py`: only the constant definition.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: only the constant definition holds the addition and the scoring tests pass unchanged.

## Out of Scope
- Weights and any numeric score.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153807 | 20261223-153807 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153807 | 20261223-153807 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153807 | 20261223-153807 | Implemented; tests pass |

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
- **Source issue**: issues/20261223-003121_memref007_memory-scoring-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015152_memref007_memory-scoring-constants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-152538
- **Related target files**: `scripts/agent/memory/scoring.py`
