## Goal
- Delete the runner's private `_NoOpSpan` and use the shared class in the no-tracer fallback (`REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the private class, one import and the fallback expression. The `_span_ctx` signature, `Any` return, `attributes=` handling and `tracer: Any` stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (the shared pins), then 01 and 02 (shared class and protocol), then 05 with its companion tests (the engine; the companion identity and recording tests are written before the class is deleted), then 07 with its companion tests (the runner); one commit per module group.
- Step 3a re-run at HEAD: the three private classes, the engine's `tracer: _Span | None` annotation, `_span_ctx` and the runner's fallback are unchanged; `NoOpSpan` has no `record_exception`; no test passes a tracer to the engine or runner. Overlap judgments (Step 2): other Frozen Plans (flowrev006, flowrev008, flowrev011 and others) edit other regions of `workflow_engine.py`; compatible, locate by content. The flowrev011 Plan consumes the shared `TracerProtocol` this Plan makes the engine annotation, so it follows this one.


- Memo3 adversarial revalidation at HEAD `2e05acd4e` (2026-12-17): `NoOpSpan` (`shared/otel_noop.py`)
  has `set_attribute` and no `record_exception`, and the module's only import is stdlib
  (`typing.Any`); `SpanProtocol.set_attribute` is `otel_tracer.py:39` with no `record_exception`,
  `TracerProtocol` (`:44`) returns `SpanProtocol`; the engine's `_Span` is `workflow_engine.py:47`,
  `_NoOpSpan` `:67`, `tracer: _Span | None` `:155`, `_span_ctx()` `:179-183`, and `Protocol`
  (`:17`) is used only by `_Span`; the runner's `_NoOpSpan` is `llm_turn_runner.py:43` with the
  fallback `nullcontext(_NoOpSpan())` at `:478` and `tracer: Any` at `:67`; the adapter holds
  `tracer: Any = None` (`:97`); no test passes a tracer to the engine or runner; span names
  `workflow.run` `:286`, `workflow.retry` `:358` and `workflow.stage` `:383`, runner `final_answer`
  `:489`; the existing disabled-tracer pins are `tests/shared/test_otel_tracer.py:26/54/57/110`.
  Note: the `workflow.retry` span exists in the current engine; a successful run records no retry
  span, so the document-05 recording test pins only `workflow.run` and `workflow.stage`.
## Design decisions
- The span variable is unused at the sole caller, so the narrower shared class is safe.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`

### Procedure
1. Write the companion tests first. 2. Import the shared class. 3. Delete the private class. 4. Change the fallback.

### Method
- Import `NoOpSpan` from `shared.otel_noop`; delete `class _NoOpSpan`; the fallback becomes `nullcontext(NoOpSpan())`.

### Details
- `rg "_NoOpSpan" scripts/agent` returns nothing.

### Companion test files
- `tests/agent/test_llm_turn_runner.py`
  - Procedure: add an identity test (no tracer gives the shared `NoOpSpan` from `_span_ctx("final_answer")`) and a recording-tracer test pinning the span name `final_answer` and the `attributes=` mapping built from the identity arguments (None when none are given).
  - Validation: `uv run pytest tests/agent/test_llm_turn_runner.py -q` green before and after the class deletion.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_otel_tracer.py tests/agent/workflow tests/agent/test_llm_turn_runner.py -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No private span class remains in the runner; the recording-tracer test sees `final_answer` with unchanged attributes (`REQ-003`, `REQ-005`).

## Out of Scope
- Typing the runner's tracer parameter.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests and run them on the current code | Completed | 20261217-221153 | 20261217-221153 | implemented 2026-12-17: shared NoOpSpan.record_exception + SpanProtocol member added with pins; engine and runner private span classes deleted and repointed to the shared helper; companion tests pin run/stage/final_answer spans; 329 targeted tests green; canonical mypy clean; lint-imports 10 kept |
| 2 | Import the shared class, delete the private class and change the fallback | Completed | 20261217-221153 | 20261217-221153 | implemented 2026-12-17: shared NoOpSpan.record_exception + SpanProtocol member added with pins; engine and runner private span classes deleted and repointed to the shared helper; companion tests pin run/stage/final_answer spans; 329 targeted tests green; canonical mypy clean; lint-imports 10 kept |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-221153 | 20261217-221153 | implemented 2026-12-17: shared NoOpSpan.record_exception + SpanProtocol member added with pins; engine and runner private span classes deleted and repointed to the shared helper; companion tests pin run/stage/final_answer spans; 329 targeted tests green; canonical mypy clean; lint-imports 10 kept |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135107_flowrev007_single-noop-span-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201411_flowrev007_single-noop-span-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191450
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`