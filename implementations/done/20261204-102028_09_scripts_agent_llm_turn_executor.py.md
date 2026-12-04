## Goal
- Own the contract mapping: turn the enforcement outcome into the typed error and return the safe aggregate metadata as the turn result (`REQ-003` mapping in `LlmTurnExecutor`, `REQ-007` / `AC-3`).

## Scope
**Release unit**: Contract and enforcement

- In scope: `scripts/agent/llm_turn_executor.py` only.

## Assumptions
- The enforcement point (row 10) raises the typed error inside `LLMTurnRunner.run()`; this module is the place that converts it into a `TurnResult`, because it already owns the result shape for the caller.
- The caller-facing return stays `tuple[str, str | None, bool]` from `process_turn_result()`, so no signature changes for `scripts/agent/orchestrator.py` or `scripts/agent/workflow_engine_adapter.py`.
- `is_partial` stays `False` for this outcome: partial text is a `LLMTransportError` property, tested at `scripts/agent/llm_turn_executor.py:122-126`.

## Design decisions
- Catch the exception in `handle_llm_turn()` (`scripts/agent/llm_turn_executor.py:75`) and build a `TurnResult` with `action = "fail"`, `error_kind` set to the string constant from row 8, and the exception carried on `exception`; the existing `call_on_error()` receives the same exception, so the error callback path is unchanged.
- No new public method: the mapping is one branch inside the existing call, because the module's responsibility is already the result shape.

## Alternatives considered
- Catching the exception in `process_turn_result()`: rejected, that method receives a `TurnResult` and cannot create one; the plan names the mapping in the executor's turn execution.
- Raising the exception to the orchestrator instead of returning a `TurnResult`: rejected, the executor's contract is to return a result, and ADR-014 invariants require no state decision here.

## Implementation
### Target file
`scripts/agent/llm_turn_executor.py`

### Procedure
1. Add the import of `ContextBudgetExceededError` (new, defined by row 8) to the existing `agent.turn_result` import block.
2. In `handle_llm_turn()`, add an `except ContextBudgetExceededError` branch before the generic handling that constructs the fail `TurnResult` with `error_kind` from the exception's reason code and no answer text.
3. Keep `call_on_error()` invoked with the exception, and keep `call_on_llm_wait_end()` in the `finally` block (`scripts/agent/llm_turn_executor.py:96-103`).

### Method
- Add one branch; do not change `process_turn_result()`, the constructor, or the callback signatures.

### Details
- The `TurnResult.answer` must stay empty; the aggregate metadata is reachable only through the exception fields (REQ-010).
- Do not add a model-switching or retry path here (`REQ-008`).

## Compatibility considerations
- `scripts/agent/orchestrator.py` reads `error_kind` and prints a message from the string, so a new `error_kind` value is display data, not a new branch.
- Existing tests assert single-executor ownership and the source boundary; they are not affected (plan Consumer scan).

## Security considerations
- The branch must not include message text, repository content or tool results in the constructed result (REQ-010).

## Rollback considerations
- Revert the commit together with rows 7, 8 and 10 (one release unit).

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_executor.py` — the enforcement outcome maps to the typed error and the returned result carries aggregate metadata only (plan Tests, `REQ-003` / `AC-3`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The executor returns a fail `TurnResult` carrying the typed error for an oversized payload, with `error_kind` set and `answer` empty.
- No content appears in the returned result or in the error callback argument.

## Out of Scope
- The budget model (row 7), the exception definition (row 8), the enforcement call before `llm.stream()` (row 10), the tokenizer outcome (row 11), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the mapping branch in `handle_llm_turn()` | Completed | 20261204-125857 | 20261204-125857 | Needs rows 7 and 8 first Except branch added in handle_llm_turn(): error_kind is the row 8 constant, answer empty, reason carries the reason code, exception carries the aggregate fields. call_on_error receives the same exception and call_on_llm_wait_end stays in the finally block. |
| 2 | Add the mapping cases in `tests/agent/test_llm_turn_executor.py` (error_kind set, answer empty, no content) | Completed | 20261204-125857 | 20261204-125857 | TestBudgetOutcomeMapping in tests/agent/test_llm_turn_executor.py (4 cases): fail result with the documented kind, the error callback receives the same exception, only aggregate values are string fields, the wait-end callback still runs. Targeted run 16 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-125857 | — | Fast gates pass; mypy, lint-imports, bandit clean. Full suite deferred to the end of the release unit per batch mode. Release-unit close numbers: full suite 18065 passed, 6 skipped, 1 flaky failure outside this plan (tests/mcp_servers/test_mcp_dispatch_concurrency.py TestLeaseHeartbeat test_lease_renewed_while_the_handler_runs, passes on isolated and module re-run), diff coverage 100 percent over 319 diff lines against the 90 percent threshold. Fast gates pass on the target files. |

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
- **Requirement ID**: `REQ-003` (mapping in `LlmTurnExecutor`), `REQ-007` (map overflow to the typed error) / `AC-3`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/llm_turn_executor.py`
