## Goal
- Stale attempt recovery has no branch for a lease that the schema forbids to be missing.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- The attempts table declares `owner_id` and `lease_expires_at` NOT NULL, so the branch for a missing lease cannot run.

## Problem
Leftover compatibility code from before the lease columns were required.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Parse the lease unconditionally, type it as a string, and remove the lease-less wording.

## Requirements
- `REQ-001`: Classification always parses `lease_expires_at`, typed `str`, with unchanged stale, live, and unparseable results.
- `REQ-002`: No lease-less wording remains in the workflow sources or recovery tests.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/recovery_ops.py` | Modify: remove the missing-lease branch, type `lease_expires_at` as `str`, and drop the lease-less docstring text. | The column is NOT NULL. | REQ-001, REQ-002; AC-1, AC-2 | _classify_running_attempts; schema_sql attempts.lease_expires_at NOT NULL (checked in Step 2) | `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_state_store.py` | Verified |
| `scripts/agent/workflow/state_store.py` | Modify: remove the lease-less sentences from the `recover_stale_attempts` docstring. | Leftover wording. | REQ-002; AC-2 | recover_stale_attempts docstring (checked in Step 2) | `tests/agent/workflow/test_state_store.py` | Verified |
| `scripts/agent/workflow/models.py` | Modify: remove the lease-less parenthesis from the `AttemptRecord` docstring. | Leftover wording. | REQ-002; AC-2 | AttemptRecord docstring (checked in Step 2) | `tests/agent/workflow/test_workflow_models.py` | Verified |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Modify: make the seed lease and owner required and remove the legacy no-lease comments and docstrings. | The optional seed cannot be inserted. | REQ-002; AC-2 | _seed_attempt defaults None (checked in Step 2) | `tests/agent/workflow/test_stale_recovery_lease.py` | Verified |
| `tests/agent/workflow/test_state_store.py` | Modify: make the seed helpers' owner and lease parameters required. | The optional seed cannot be inserted. | REQ-002; AC-2 | _seed_attempt and _seed_running_attempt_on defaults (checked in Step 2) | `tests/agent/workflow/test_state_store.py` | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify: make the seed helper's owner and lease required and remove the lease-less comment. | Same. | REQ-002; AC-2 | _insert_task_and_attempt; TestStaleRecoveryConcurrency comment (checked in Step 2) | `tests/agent/workflow/test_workflow_state_store.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | Declares the NOT NULL columns | REQ-001 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Lease-expiry invariant stays | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Recovery tests pass with the same counts.
- `AC-2` (`REQ-002`): `rg -ni -e lease-less -e no-lease scripts/agent/workflow tests/agent/workflow` finds nothing.

## Tests
- `tests/agent/workflow/test_stale_recovery_lease.py`
- `tests/agent/workflow/test_state_store.py`
- `tests/agent/workflow/test_workflow_state_store.py`

## Documentation Impact
None: `agent_03_03` stays accurate.

## Assumptions
- The workflow schema fingerprint gate runs before recovery.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/recovery_ops.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/state_store.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/models.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_state_store.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low | N/A | N/A | rsynced |

## Design
The compare-and-swap UPDATE is unchanged; only classification loses the unreachable else branch.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002; `scripts/agent/workflow/recovery_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/models.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_state_store.py tests/agent/workflow/test_workflow_state_store.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A hand-edited database holds a NULL lease → **Mitigation**: The fingerprint gate refuses a database without the NOT NULL shape

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015621 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004007_01_scripts_agent_workflow_recovery_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004007_02_scripts_agent_workflow_state_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004007_03_scripts_agent_workflow_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004007_05_tests_agent_workflow_test_state_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004007_06_tests_agent_workflow_test_workflow_state_store.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235210_workflow001_remove-leaseless-recovery-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002403
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/workflow/recovery_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/models.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/workflow/recovery_ops.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow/recovery_ops.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow/state_store.py` | 1 | AC-2 | `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow/models.py` | 1 | AC-2 | `tests/agent/workflow/test_workflow_models.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/workflow/test_stale_recovery_lease.py` | 1 | AC-2 | `tests/agent/workflow/test_stale_recovery_lease.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/workflow/test_state_store.py` | 1 | AC-2 | `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004007 -->
