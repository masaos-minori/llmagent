## Goal
- The workflow retry kinds and terminal task statuses are declared once in `workflow/models.py`, and the failed-attempt write in the stage runner is one helper.

## Priority
Low

## Scope
- **In-Scope**: The two vocabularies, their three consumers, the `RetryPolicy` docstring and a failed-attempt helper in `workflow_engine.py`.
- **Out-of-Scope**: Retry policy semantics; accepted definition values; recorded error kinds; the adapter's outward `"llm_failure"` fallback for a turn-level `error_kind`.
- **Dependencies**: N/A: none beyond the ordering below.
  - **Depends on**: plans/20261223-021614_wfref006_split-state-store-recovery.md | phase all | it moves the terminal-status constant to `recovery_ops.py`
  - **Depends on**: plans/20261223-012555_wfref003_replay-control-turn-scope.md | phase all | it edits `workflow_engine.py`

## Background
- Kinds are constants in `workflow_engine.py`, a set and an error-text literal in `workflow_loader.py`, and prose in `models.RetryPolicy`.
- `_TERMINAL_TASK_STATUSES` duplicates a subset of `models.TASK_STATUSES` under a keep-in-sync comment.
- `models.py` already owns the status vocabularies.

## Problem
- Adding a kind or status needs coordinated edits with no check.
- `_run_stage` has four `finish_attempt(..., "failed", ...)` calls that differ only in message, kind and detail.

## Reason for Change
Coordinated edits without a check invite drift.

## Implementation Intent
Declare the vocabularies in `models.py`, import them, and give the failed write one helper.

## Requirements
- `REQ-001`: `models.py` declares the three retry-kind constants, `RETRY_KINDS` in the order `exception`, `timeout`, `llm_failure`, and `TERMINAL_TASK_STATUSES`; no other module declares these vocabularies.
- `REQ-002`: The loader accepts the same values and its rejection text is unchanged.
- `REQ-003`: `WorkflowEngine` writes failed attempts through one helper with unchanged message, kind, detail and re-raise behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/models.py` | Modify: add the constants and point the `RetryPolicy` docstring at `RETRY_KINDS`. | Single declaration. | REQ-001 / AC-1 | `TASK_STATUSES` block; `retry_on kinds: exception | timeout | llm_failure.` (checked in Step 3). | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Modify: import the kinds, delete the local constants and add `_record_failed_attempt` for the four failed writes. | Duplicate declarations and branches. | REQ-001, REQ-003 / AC-1, AC-3 | `_ERROR_KIND_TIMEOUT` and four `finish_attempt` calls in `_run_stage` (checked in Step 3). | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/agent/workflow/workflow_loader.py` | Modify: use `RETRY_KINDS` for the check and join it for the rejection text. | Duplicate set and literal. | REQ-001, REQ-002 / AC-1, AC-2 | `_RETRY_KINDS = frozenset(` and `"(allowed: exception, timeout, llm_failure)"` (checked in Step 3). | `tests/agent/workflow/test_workflow_loader.py` | Verified |
| `scripts/agent/workflow/recovery_ops.py` | Modify the new module of the wfref006 Plan: import `TERMINAL_TASK_STATUSES` and delete the local tuple and its comment. | Duplicate declaration. | REQ-001 / AC-1 | `_TERMINAL_TASK_STATUSES = ("completed", "failed", "halted")` in `state_store.py` today (checked in Step 3). | `tests/agent/workflow/test_state_store.py` | Verified |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Modify: assert the retry-kind tuple and that terminal statuses are a subset of `TASK_STATUSES`. | Replaces the keep-in-sync comment with a check. | REQ-001, REQ-002 / AC-4 | The module already pins `TASK_STATUSES` (checked in Step 3). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/state_store.py` | Current home of the terminal tuple before wfref006. | REQ-001 |
| `config/workflows/default.json` | Accepted values must stay valid. | REQ-002 |
| `scripts/agent/workflow_engine_adapter.py` | Its `llm_failure` fallback is outward and unchanged. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n '_ERROR_KIND_|_RETRY_KINDS|_TERMINAL_TASK_STATUSES' scripts/agent` returns nothing.
- `AC-2` (REQ-002): The loader tests pass and `python -m agent.workflow.validate config/workflows/default.json` reports OK.
- `AC-3` (REQ-003): The workflow engine tests pass unchanged and `_run_stage` has one `"failed"` write site.
- `AC-4` (REQ-001): The vocabulary tests pass.

## Tests
- `REQ-001`: vocabulary assertions.
- `REQ-002`, `REQ-003`: existing loader and engine tests; no behavior change.

## Documentation Impact
N/A: no document cites the private names.

## Assumptions
- The adapter's `"llm_failure"` literal is a fallback of the outward `error_kind`, not a declaration of the vocabulary.
- The wfref003 and wfref006 Plans land first; the overlaps are sequencing dependencies.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/models.py` | Modify | Low | 3 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Low | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_loader.py` | Modify | Low | 1 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/recovery_ops.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
Path B. Decision: public names `RETRY_KIND_TIMEOUT`, `RETRY_KIND_EXCEPTION`, `RETRY_KIND_LLM_FAILURE`, `RETRY_KINDS` and `TERMINAL_TASK_STATUSES` (tuples, because SQL placeholders and the error text need order) in `models.py`, which has no internal imports, so no cycle. The helper is `async def _record_failed_attempt(attempt_id, *, error_msg, error_kind, error_detail)` wrapping `run_store_call(self._store.finish_attempt, ...)`; each branch keeps its own `raise`. Consumer scan: the private names are used only in their modules and no test references them. Persisted values are unchanged. Fallout check: files shrink or grow by a few lines; constants are not listed in the API manifest.

## Implementation steps
1. **Phase 1: Declare and import the vocabularies**
   - [ ] Add the constants in `scripts/agent/workflow/models.py` (REQ-001)
   - [ ] Use them in `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow/workflow_loader.py` and `scripts/agent/workflow/recovery_ops.py` (REQ-001, REQ-002)
2. **Phase 2: Extract the failed-attempt helper**
   - [ ] Add the helper and use it in `scripts/agent/workflow/workflow_engine.py` (REQ-003)
3. **Phase 3: Test, verify and hand off deploy**
   - [ ] Add the assertions in `tests/agent/workflow/test_workflow_status_vocabulary.py` (REQ-001)
   - [ ] Run `ruff`, `mypy`, `lint-imports`, the workflow tests, the validate command, the section 7 coverage check and `tools/run_validation_gates.py` (REQ-002, REQ-003)
   - [ ] Hand off the deploy of the changed `scripts/agent/workflow/` files to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Workflow tests | Unit | `uv run pytest tests/agent/workflow -q` | All pass | Pass (255 passed) |
| Shipped definition | CLI | `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json` | OK | OK |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n '_ERROR_KIND_\|_RETRY_KINDS\|_TERMINAL_TASK_STATUSES' scripts/agent` | No match after the change | 17 matching lines before the change (fails as expected) |

## Risks
- **Risk**: Error text order changes → **Mitigation**: Join the ordered tuple; the loader test pins the message.
- **Risk**: A branch loses its distinct kind → **Mitigation**: Pass the kind explicitly per call; engine tests cover the kinds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Vocabularies | Pending | — | — | |
| 2 | Helper | Pending | — | — | |
| 3 | Tests, gates, deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003114_wfref007_single-workflow-vocabularies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021705
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/workflow/models.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow/workflow_loader.py`, `scripts/agent/workflow/recovery_ops.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: move vocabularies | `scripts/agent/workflow/models.py` | 1 | AC-1 | vocabulary tests | Explicit in issue |
| REQ-001 | Required Changes: move vocabularies | `scripts/agent/workflow/workflow_engine.py` | 1, 2 | AC-1, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-003 | Required Changes: failed-attempt helper | `scripts/agent/workflow/workflow_engine.py` | 1, 2 | AC-1, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: move vocabularies | `scripts/agent/workflow/workflow_loader.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_loader.py` | Explicit in issue |
| REQ-002 | Constraints: accepted values | `scripts/agent/workflow/workflow_loader.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_loader.py` | Explicit in issue |
| REQ-001 | Required Changes: move vocabularies | `scripts/agent/workflow/recovery_ops.py` | 1 | AC-1 | `tests/agent/workflow/test_state_store.py` | Explicit in issue |
| REQ-001 | Required Changes: move vocabularies | `tests/agent/workflow/test_workflow_status_vocabulary.py` | 3 | AC-4 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Explicit in issue |
| REQ-002 | Constraints: accepted values | `tests/agent/workflow/test_workflow_status_vocabulary.py` | 3 | AC-4 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Explicit in issue |
