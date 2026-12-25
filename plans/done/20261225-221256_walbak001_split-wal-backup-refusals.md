## Goal
- Move the four WAL backup refusal checks out of `_backup_step` into one method.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `_publish_backup`, `_checkpoint_step`, `_is_db_path_allowed`, the backup file name.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
- `_backup_step` is C(11): four refusal blocks nested in `try`/`with`/`if db_path`.

## Reason for Change
See the source Issue.

## Implementation Intent
`_backup_refusal(db_path, deadline, stop)` computes the resolved path and backup directory itself; `_backup_step` calls it inside the existing `try`, so exceptions are handled as before. All four refusals already have tests in the two related modules.

## Requirements
- `REQ-001`: One method returns the refusal `(label, text)` or `None` with the same check order, messages, levels and arguments; `_backup_step` returns early on an empty path and both are radon B or better.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/wal_checkpoint_manager.py` | Modify `_backup_step`; add `_backup_refusal`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/wal_checkpoint_manager.py` `_backup_step` radon C (11) (checked in Step 2) | `tests/agent/test_wal_checkpoint_manager.py`, `tests/agent/test_repl.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): One method returns the refusal `(label, text)` or `None` with the same check order, messages, levels and arguments; `_backup_step` returns early on an empty path and both are radon B or better. The existing refusal tests pass unchanged; `radon cc -s` shows B or better.

## Tests
- `REQ-001`: The existing refusal tests pass unchanged; `radon cc -s` shows B or better.

## Documentation Impact
N/A: internal decomposition.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/wal_checkpoint_manager.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- `_backup_refusal(db_path, deadline, stop)` computes the resolved path and backup directory itself; `_backup_step` calls it inside the existing `try`, so exceptions are handled as before. All four refusals already have tests in the two related modules.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/wal_checkpoint_manager.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/test_wal_checkpoint_manager.py tests/agent/test_repl.py -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: The `allowed_root` check moves and stops being first. → **Mitigation**: It stays the first statement of the new method; `tests/agent/test_repl.py` asserts the rejection.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-222007 |  |
| 2 | Phase 2 | Completed | 20261225-222013 | 20261225-222013 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-221341_01_scripts_agent_wal_checkpoint_manager.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210328_walbak001_split-wal-backup-refusals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-221256
- **Evidence revision**: 4c886ee7a2d5aae395f0e1d5813a2f67e7faf283
- **Related target files**: `scripts/agent/wal_checkpoint_manager.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/wal_checkpoint_manager.py` | 1 | AC-1 | `tests/agent/test_wal_checkpoint_manager.py`, `tests/agent/test_repl.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-221341 -->
