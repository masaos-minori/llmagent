## Goal
- Cancel-safe writes and compensation (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- One file plus listed companions.

## Assumptions
- Plan claims verified against current source.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: fixed by the Plan.

## Implementation
### Target file
`scripts/agent/turn_persistence.py`
### Procedure
Run `TurnPersistence.save`, `save_phase_grouped`, `_compensate` worker threads to completion (wait loop); count a finished write as committed; re-raise the cancellation afterwards.
### Method
Edit in place.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/test_turn_persistence.py`
  - Procedure: Cancel during first, grouped, final writes and compensation.
  - Validation: `uv run pytest tests/agent/test_turn_persistence.py`

## Compatibility considerations
N/A: no public contract change beyond the Plan.

## Security considerations
N/A: covered by the Plan's Design.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- targeted pytest of the mirrored test modules, ruff, mypy.

## Completion criteria
- The Procedure is applied and the validation passes.

## Out of Scope
- Anything outside the Plan's Scope.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-180940 | 20261226-180940 | implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261226-180940 | 20261226-180940 | implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-180940 | 20261226-180940 | implemented and validated |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-180940 | 20261226-180940 | implemented and validated |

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
- **Source issue**: issues/20261226-152538_sessturn001_interrupted-turn-records.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160316_sessturn001_interrupted-turn-records.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-180617
- **Related target files**: `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py`
