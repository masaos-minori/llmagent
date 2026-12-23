## Goal
- `LLMTurnRunner` keeps one copy of the best-effort diagnostic write and of the control-entry validation, and `_span_ctx` takes only the name (REQ-001 one diagnostic-write helper; REQ-002 one entry-validation helper; REQ-003 name-only `_span_ctx`; REQ-004 behavior unchanged).

## Scope
**Release unit**: span-signature
- In-Scope: two private helpers replacing five repeated blocks, and the `_span_ctx` signature reduction.
- Out-of-Scope: budget enforcement (moved by the replref005 Plan after this one lands), loop guard logic, and `WorkflowEngine._span_ctx`.

## Assumptions
- The function-local import of `validate_message` stays inside the helper, so the existing patch of `agent.message_schema.validate_message` still applies (Plan Assumptions).
- The overlap with the sessref003 Plan on the test module is compatible: it deletes one mock line.

## Design decisions
- The diagnostic helper formats the warning with the kind twice, so the rendered text equals today's (Plan Design).
- The validation helper receives both message formats because the two sites word them differently and the Issue requires the labels kept.

## Alternatives considered
- Recorded in the Plan: leaving the repeated blocks (rejected: the repetition hides what differs).

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`

### Procedure
1. Add `_save_diagnostic` (new), an async private method that runs a diagnostic writer in a worker thread via `asyncio.to_thread` and logs the existing warning format, with its `kind=` label, on failure.
2. Add `_entry_passes_validation` (new), a private method that keeps the function-local import, calls `validate_message`, and logs the caller's rejection or exception message; it returns whether the entry passes.
3. Replace the three best-effort writes in `_handle_llm_error` (llm_transport_error, partial_completion, mid_turn_error) with calls to the diagnostic helper.
4. Replace the two `validate_message` blocks in `_build_control_entry` and `_finalize_after_guard` with calls to the validation helper, keeping each site's fallback.
5. Reduce `_span_ctx` to take only the span name and keep the production call `with self._span_ctx("final_answer"):` unchanged.
6. Update the companion span cases and confirm the module shrinks (well under the 32768 B gate).

### Method
- Extract-behind-identical-output: helper bodies are today's blocks moved verbatim; call sites keep their fallback branches.

### Details
- Keep the exact warning strings ("Failed to persist ... diagnostic for %s (kind=...)") so the existing `caplog` assertions on `kind=` pass (Plan Risks mitigation).
- Keep the exception handling shape of each replaced block: the diagnostic writes are best-effort (their own failure is logged, not raised); the validation helper must preserve each site's handling of a rejection result versus a raised exception.
- `rg -c "Failed to persist|validate_message\(" scripts/agent/llm_turn_runner.py` must show one warning format per kind at most across the three helper call sites and one `validate_message` call total (Plan AC-1): the acceptance is that the warning format text appears in the helper only and the import and call appear in the validation helper only.

### Companion test files
- `tests/agent/test_llm_turn_runner.py`
  - Procedure: in `TestLLMTurnRunnerSpanOwnership`, change the case that calls `runner._span_ctx("final_answer", task_id="t1", model_url="http://m")` to call it with the name only and assert the recorded span without attributes.
  - Validation: `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_llm_partial_completion.py`; the error, guard, and control-message cases pass unchanged before and after the refactor.

## Compatibility considerations
- `_span_ctx` is private and used by the runner and its tests only (Plan consumer scan); `mypy` covers any missed caller.
- Public surface, log messages, and fallbacks are unchanged (REQ-004).

## Security considerations
- N/A: private refactoring; no new inputs or trust-boundary change.

## Rollback considerations
- Revert the commit; the retargeted span cases revert with it (release unit: existing span cases pass the removed parameters, so code and test land together).

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_llm_partial_completion.py`
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- The warning formats and the `validate_message` call each appear once in the module (Plan AC-1); the runner, executor, and partial-completion tests pass with unchanged assertions (AC-2); the module contains no `_span_ctx` parameters beyond the name.

## Out of Scope
- Budget enforcement and its members (replref005 Plan, which runs after this Plan); `WorkflowEngine._span_ctx`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two helpers and replace the five blocks and the `_span_ctx` signature | Completed | 20261223-123359 | 20261223-123359 | Implemented; gates and tests/agent pass |
| 2 | Update the companion span cases | Completed | 20261223-123359 | 20261223-123359 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-123359 | 20261223-123359 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/20261223-002438_replref004_llm-runner-repeated-blocks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015409_replref004_llm-runner-repeated-blocks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093842
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`
