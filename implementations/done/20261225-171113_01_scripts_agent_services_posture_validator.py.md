## Goal
Remove the unwired drift comparison (REQ-001) keeping validation unchanged (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The Plan evidence still matches the source.

## Design decisions
- Delete or simplify only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/services/posture_validator.py`
### Procedure
Delete `_last_fingerprints`, `_fingerprint_lock`, `compare_fingerprint`, `reset_fingerprint_state`, the `threading` import and the `REASON_FINGERPRINT_MISMATCH` import; drop the drift sentence from the module docstring.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/services/test_posture_validator.py`
  - Procedure: Delete `TestCompareFingerprint`, its imports, and the drift wording of the docstring.
  - Validation: Remaining tests pass.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
No production path called the removed code; the fingerprint shape rejection stays.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent/services/test_posture_validator.py` and `uv run mypy scripts/agent/services/posture_validator.py`.

## Completion criteria
No drift symbol remains and validation tests pass.

## Out of Scope
Wiring drift detection (new behavior); `SecurityPosture.fingerprint`, its shape check, `REASON_FINGERPRINT_MISMATCH` and its classification in `mcp_health`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-171148 | 20261225-171148 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-171148 | 20261225-171148 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`; AC-1, AC-2
- **Source issue**: issues/20261225-164421_posturefp001_remove-unwired-fingerprint-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-171106_posturefp001_remove-unwired-fingerprint-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-171113
- **Related target files**: `scripts/agent/services/posture_validator.py`, `tests/agent/services/test_posture_validator.py`
