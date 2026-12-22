## Goal
- Remove the duck-typed `getattr(exc, "partial_text", "")` derivation from the `except BaseException` branch of `Orchestrator._execute_turn`, and make the test that pins the audit `partial_completion` signal use the exception/result shapes production actually delivers.

## Priority
Medium

## Scope
- **In-Scope**: one derivation site change in `scripts/agent/orchestrator.py`; one test rewrite in `tests/agent/test_orchestrator.py`.
- **Out-of-Scope**: the adapter's stage-failure taxonomy itself; compensation semantics; audit record field names and values; the shutdown-window mechanics (covered by the replrev002 plan).
- **Dependencies**: `rules/coding.md` type-coercion policy is the constraint that makes the `getattr` form non-compliant; no open Plan or Issue dependency.

## Background
`scripts/agent/orchestrator.py` `_execute_turn` derives `had_partial_text` from the adapter tuple on the success path (`:203`) and sets it `False` in the `ConversationPersistenceError` branch (`:211`); only the `except BaseException` branch derives it from the exception itself via `bool(getattr(exc, "partial_text", ""))` (`:218`) (confirmed in Step 2). Production LLM failures cannot reach that branch as partial-text-bearing exceptions: `scripts/agent/llm_turn_runner.py` catches `LLMTransportError` from the stream at `:132-135` and converts it to a fail `TurnResult` via `_handle_llm_error`, which carries `exception=e` (`:433`), and `scripts/agent/workflow_engine_adapter.py` turns the failure into the typed tuple it returns (`:188-194` consumes its own `WorkflowStageFailure`; `:415-418` sets `is_partial` from the carried exception). A grep over `scripts/` shows `partial_text` is an attribute of `LLMTransportError` only (`scripts/shared/llm_exceptions.py:27`), so no production-reachable exception escaping the adapter can carry it; the Step 2 trace of the adapter re-raise paths for non-`llm_failure` kinds found none (the Issue's Needs confirmation item, resolved during planning). `tests/agent/test_orchestrator.py` exercises the derivation only by replacing the engine run with an `AsyncMock` that raises a raw `LLMTransportError` (`test_committed_partial_text_reports_both_signals`, `:1687-1712`), a shape the production runner prevents.

## Problem
Two derivations of the same audit signal exist with different reachability: the typed tuple for the reachable path and a duck-typed `getattr` for an exception shape production cannot produce. A test pins audit behavior for that unreachable shape, so auditors reading `partial_completion` cannot tell whether it reflects production behavior or a test-only construction. The `getattr` form also conflicts with the `rules/coding.md` type-coercion policy.

## Reason for Change
Audit-signal honesty: a signal computed by duck-typing on an unreachable exception is drift, not coverage, and the typed adapter tuple already provides the same signal for the reachable path, pinned by an existing test.

## Implementation Intent
Verification found no reachable partial-text-bearing exception, so the plan takes the deletion route the Issue allows rather than a narrow typed `except`. After the change the `except BaseException` branch records `had_partial_text = False`; the rewritten test asserts the production-reachable escape shape (an escaping exception with no partial text, compensation recorded) and the typed-path partial signal stays pinned by the existing runner-shaped test.

## Requirements
- `REQ-001`: In the `except BaseException` branch of `_execute_turn`, `had_partial_text` is recorded as `False`; no duck-typed `getattr` derivation remains in `scripts/agent/orchestrator.py`.
- `REQ-002`: Orchestrator tests assert the `partial_completion` audit behavior using production shapes: the typed adapter tuple path (existing test) and an escaping exception shape the engine can actually deliver; no test raises a raw `LLMTransportError` at the orchestrator boundary through a mocked engine.
- `REQ-003`: Audit record field names and values are unchanged; compensation behavior (`boundary.rollback_partial_turn()`, `was_compensated`) and the `ConversationPersistenceError` branch semantics are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify: record `had_partial_text = False` in the `except BaseException` branch instead of the `getattr` derivation | REQ-001; the branch at `:218` derives from an exception shape production cannot deliver | REQ-001; REQ-003 | `scripts/agent/orchestrator.py` `_execute_turn` `:214-220`: `error_kind` from the class name stays, `:218` is the only duck-typed derivation; reachability traced in Step 2 (`scripts/agent/llm_turn_runner.py:132-135`) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: rewrite `test_committed_partial_text_reports_both_signals` to the production-reachable escape shape (a `CancelledError` escaping after a committed write: `error_kind` `CancelledError`, `partial_completion` false, `was_compensated` true) | REQ-002; the test at `:1687-1712` pins the `getattr` derivation by raising a raw `LLMTransportError` through a mocked engine run | REQ-002; REQ-003 | `tests/agent/test_orchestrator.py` `test_committed_partial_text_reports_both_signals` `:1687-1712`; the typed-path pin `test_turn_end_event_has_partial_completion_true_on_partial_error` `:1287-1303` runs through the real runner catch and stays as is (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Behavior reference: the typed tuple and the `WorkflowStageFailure` handling (`:188-194`, `:415-418`) define the production shape the replacement test must match; not modified | REQ-002 |
| `scripts/agent/llm_turn_runner.py` | Behavior reference: the `LLMTransportError` catch at `:132-135` is what makes the orchestrator-side derivation unreachable in production; not modified | REQ-001; REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg` for `partial_text` under `scripts/agent/orchestrator.py` shows no duck-typed `getattr` derivation.
- AC-2 (REQ-002): Orchestrator tests exercise the adapter-shaped partial-text path and still assert `partial_completion` in the audit record.
- AC-3 (REQ-003): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.
- AC-4 (REQ-002): Targeted pytest on `tests/agent/test_orchestrator.py` passes, including the existing typed-path and compensation tests.

## Tests
- REQ-002: targeted pytest on `tests/agent/test_orchestrator.py` (the rewritten test plus the existing audit-bracket and compensation tests); no full-suite run.
- REQ-002: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.
- Pins checked in Step 3: the rewrite changes the signal source, not the audit fields; `was_compensated` pins (`:1682` in the neighboring `test_non_persistence_exception_after_commit_records_is_partial`) stay green.

## Documentation Impact
N/A: no documentation change is required. The audit page describes the `turn_end` fields without stating that `partial_completion` is derived from the exception (`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md:69`), so it stays accurate; the monitoring page names the diagnostic-store producer, which is unchanged (`agent_10_05 :114`).

## Assumptions
- Step 3a finding: rewriting the test to an escaping `RuntimeError` after a commit would duplicate `test_non_persistence_exception_after_commit_records_is_partial` (`tests/agent/test_orchestrator.py:1655-1685`), which already pins `partial_completion` false with `was_compensated` true. The rewrite therefore uses a `CancelledError` escaping after a committed write (turn cancellation, the case production can deliver): the existing `CancelledError` test at `:1614` runs without a committed boundary, so the compensated-cancel combination is not pinned today.
- Step 3a finding: the docs claim nothing about how `partial_completion` is derived (`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md:69` names only the field), so no documentation row is needed. Cancellation (`CancelledError`) already yields `False` today because it carries no `partial_text`; recording the constant `False` keeps every production outcome unchanged, and reporting partial streamed text of a cancelled turn would be a new behavior outside this Plan.
- No production-reachable exception escaping the adapter carries partial text (verified in Step 2 by tracing the runner catch, the adapter's consumption of its own `WorkflowStageFailure`, and the `partial_text` attribute inventory); therefore the deletion route, not a narrow typed `except`, is the correct reading of the Issue's Acceptance Criteria.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The Issue's `Needs confirmation` item: whether any non-LLM production failure can still reach the `except BaseException` branch with partial text | None remains — resolved during planning by tracing the adapter re-raise paths (`workflow_engine_adapter.py:180-197` consumes stage/timeout/halt failures; the runner catches transport errors at `llm_turn_runner.py:132-135`; only `LLMTransportError` carries `partial_text`) | Resolved; recorded for provenance | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify | Low | 5 | High (96% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A: the change removes one expression from one branch; the orchestrator's public contract (audit fields, exception re-raise) is unchanged, so the 10 importers of `agent.orchestrator` are not affected.
- The deleted derivation has no surviving owner on the exception path because production cannot deliver a partial-text-bearing exception there; the typed tuple at `:203` remains the single derivation for the reachable path.
- Test shape after the rewrite: an escaping exception from the engine run that production can actually deliver (the existing `RuntimeError` escape shape used at `:1655`), asserting `partial_completion == "false"` and `was_compensated == "true"` independently; the typed-path true-case stays pinned by the existing runner-shaped test.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Record `had_partial_text = False` in the `except BaseException` branch of `Orchestrator._execute_turn` (REQ-001; `scripts/agent/orchestrator.py`).
2. **Phase 2: Tests**
   - [ ] Rewrite `test_committed_partial_text_reports_both_signals` to the production-reachable escape shape (`CancelledError` after a committed write); keep the typed-path audit assertion pinned by the existing test (REQ-002; `tests/agent/test_orchestrator.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on `tests/agent/test_orchestrator.py` and the fast validation gates for the changed files, including the mypy form named by AC-3 (REQ-002; REQ-003; `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/orchestrator.py` | Unit | `uv run pytest tests/agent/test_orchestrator.py` | Rewritten test passes; existing audit-bracket and compensation tests stay green |
| `tests/agent/test_orchestrator.py` | Unit (self) | `uv run python tools/run_validation_gates.py` | ruff clean; mypy reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: deleting the derivation changes audit behavior for a future exception that does carry partial text → **Mitigation**: none exists in production reachability today; if such a shape is introduced later, the typed adapter tuple or a narrow typed `except` must carry the signal, which AC-1's rg check will surface as drift in this file.
- **Risk**: the rewritten test overlaps with the neighboring compensation pin (`test_non_persistence_exception_after_commit_records_is_partial`, `:1655`) → **Mitigation**: the rewrite keeps the independence assertion (signals from different producers) rather than duplicating the neighboring case's exact shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record had_partial_text = False in the BaseException branch | Completed | — | 20261222-150321 |  |
| 2 | Rewrite the getattr-pinning test to the production shape | Completed | — | 20261222-150321 |  |
| 3 | Deploy hand-off and targeted verification | Pending | — | — | Verification half done at batch end: full suite ran twice on the rebased upstream tree - 20268 passed / 1 skipped / 0 failed on the second run, 2 load-flaky cancellation tests in tests/agent/test_orchestrator.py on the first (green alone and file-level). Deploy hand-off remains the owner's decision. Batch context: only the replrev003 procedure close is committed from the memo3 batch; this member's code and test changes landed upstream in ff583880a, and this batch's flowrev001 variant was dropped in favor of the landed single-worker store_offload design (9ab9323f4). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-102007_01_scripts_agent_orchestrator.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010540_replrev003_partial-text-derivation-split.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-100427
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; derivation verified at `scripts/agent/orchestrator.py:218`, reachability traced in Step 2 | `scripts/agent/orchestrator.py` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes + Acceptance Criteria; test-only shape verified at `tests/agent/test_orchestrator.py:1687-1712` | `tests/agent/test_orchestrator.py` | Phase 2 | AC-2, AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Constraints | `scripts/agent/orchestrator.py` | Phase 1 | AC-3 | Validation plan row 2 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-102007 -->
