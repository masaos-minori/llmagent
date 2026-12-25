## Goal
- Make one stream's audit deletion transaction reviewable on its own.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Retention policy, legal holds, purge event content.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
One function of over 80 lines mixes cutoff and hold setup, row loading, the transaction with the stop rule and batch bound, failure accounting, and purge-event emission.

## Reason for Change
See the source Issue.

## Implementation Intent
Extract the per-stream loop body into `_purge_stream`, which takes the remaining batch allowance and returns deleted and blocked counts.

## Requirements
- `REQ-001`: SQL order, `BEGIN IMMEDIATE` scope, first-protected-row stop, run-wide batch bound, `batches_run`, failure counter and `RetentionError` are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Extract `_purge_stream`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/audit_store/retention.py` `run_purge` (checked in Step 2) | `tests/audit_store/test_retention.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): SQL order, `BEGIN IMMEDIATE` scope, first-protected-row stop, run-wide batch bound, `batches_run`, failure counter and `RetentionError` are unchanged. `uv run pytest tests/audit_store -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/audit_store -q`.

## Documentation Impact
N/A: internal cleanup.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- `run_purge` keeps the loop, results and events.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/audit_store/retention.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/audit_store -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Allowance differs from the shared counter. → **Mitigation**: allowance = batch_rows - total; checked after the protected-row test as before.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-224900 | 20261225-224900 |  |
| 2 | Phase 2 | Completed | 20261225-224900 | 20261225-224900 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-224805_01_scripts_audit_store_retention.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210916_purgesplit001_split-the-per-stream.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-223855
- **Evidence revision**: 0000000000000000000000000000000000000000
- **Related target files**: `scripts/audit_store/retention.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/retention.py` | 1 | AC-1 | `tests/audit_store/test_retention.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-224805 -->
