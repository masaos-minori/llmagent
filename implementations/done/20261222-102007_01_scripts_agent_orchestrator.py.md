## Goal
Remove the duck-typed `getattr(exc, "partial_text", "")` derivation from the `except BaseException` branch of `Orchestrator._execute_turn` (`REQ-001`: no duck-typed derivation), and pin the production-reachable escape shapes in the orchestrator tests (`REQ-002`: production-shaped tests).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- No production-reachable exception that escapes the workflow adapter carries partial text: the runner consumes `LLMTransportError` at `scripts/agent/llm_turn_runner.py:132` and the adapter returns the flag through its typed tuple (Plan UNK-01, resolved).
- `CancelledError` already yields `False` today; recording the constant keeps every production outcome unchanged (Plan Assumptions).

## Design decisions
- In the `except BaseException` branch, record `had_partial_text = False` with a one-line comment that partial text reaches the audit only through the adapter's typed `returned_is_partial`.
- Leave `error_kind = exc.__class__.__name__` and the `boundary.rollback_partial_turn()` handling as they are.

## Alternatives considered
N/A: the Plan fixes the approach (record the constant `False`); deriving the flag from the boundary state would add behavior outside the Plan.

## Implementation
### Target file
`scripts/agent/orchestrator.py`

### Procedure
- Replace `had_partial_text = bool(getattr(exc, "partial_text", ""))` at `scripts/agent/orchestrator.py:218` with `had_partial_text = False` and the comment.

### Method
- Edit that one line inside `Orchestrator._execute_turn`; `was_compensated = bool(compensated)` on the next line is unchanged.

### Details
- After the edit `rg "getattr\(exc" scripts/agent/orchestrator.py` must report nothing.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: remove the old test test_committed_partial_text_reports_both_signals (it raised a raw `LLMTransportError` through the engine, a shape production does not produce) and add `test_cancelled_turn_after_commit_reports_compensation_without_partial_text` (new): the same fixture (boundary whose `rollback_partial_turn` returns `True`, `engine.run` replaced by an `AsyncMock`) but the side effect raises `asyncio.CancelledError()`; expect `pytest.raises(asyncio.CancelledError)` and one `turn_end` event with `error_kind` `CancelledError`, `partial_completion` `"false"`, `was_compensated` `"true"`. Do not raise a raw `LLMTransportError` through the engine.
  - Validation: `uv run pytest tests/agent/test_orchestrator.py -q`; `test_turn_end_event_has_partial_completion_true_on_partial_error` and `test_non_persistence_exception_after_commit_records_is_partial` stay unchanged and green.

## Compatibility considerations
N/A: every production outcome of the `except BaseException` branch is unchanged, because a non-LLM exception carries no `partial_text` and `LLMTransportError` is consumed by the runner before it escapes (Plan Assumptions).

## Security considerations
N/A: no input, path, or trust boundary is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py -q`
- `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (AC-3) and the fast gates of `rules/toolchain.md`; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- No `getattr` derivation of `partial_text` remains in `orchestrator.py`.
- The audit `partial_completion` signal is pinned only through shapes production delivers: the typed adapter path and escaping exceptions.

## Out of Scope
- The adapter's stage-failure taxonomy, compensation semantics, audit field names and values, reporting partial streamed text of a cancelled turn (new behavior).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record `had_partial_text = False` in the `except BaseException` branch | Completed | 20261222-151725 | 20261222-151725 | getattr derivation replaced with the False constant plus a comment naming the adapter's typed returned_is_partial as the only partial-text path; rg 'getattr(exc' reports nothing in scripts/agent/orchestrator.py. Reconciliation: the same constant landed upstream in ff583880a before this close, so the committed member is this close only. |
| 2 | Rewrite the pinning test to the `CancelledError` escape shape | Completed | 20261222-151725 | 20261222-151725 | Old getattr-pinning test removed, CancelledError-shape test added; test_turn_end_event_has_partial_completion_true_on_partial_error and test_non_persistence_exception_after_commit_records_is_partial unchanged; 149 passed. The same test landed upstream in ff583880a in the same shape. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-151725 | 20261222-151725 | ruff format+check Pass, mypy Success, fast gates Pass, diff-cover 100% of the changed line. Full suite ran twice on the rebased upstream tree: 20268 passed / 1 skipped / 0 failed on the second run; the first run failed 2 timing-sensitive cancellation tests (TestTaskStatusPerTurnOutcome::test_cancellation_records_halted_and_propagates, TestTurnFailureKinds::test_cancellation_halt_write_is_adapter_owned) that pass alone (3/3) and file-level (149 passed, 3 runs) - upstream load flakiness, not this member, which changes md files only. Batch context: this batch's flowrev001 variant (asyncio.to_thread call-site wraps plus a per-batch entry lock) was dropped in favor of the landed single-worker store_offload design (9ab9323f4, e033981a8). |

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
- **Requirement ID**: `REQ-001` (no duck-typed derivation), `REQ-002` (production-shaped tests), `REQ-003` (type checks stay clean)
- **Source issue**: issues/20261221-010540_replrev003_partial-text-derivation-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-100427_replrev003_partial-text-derivation-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-102007
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`
