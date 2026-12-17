## Goal
- Delete the engine's private `_Span` and `_NoOpSpan`, use the shared classes and repoint the `tracer` annotation and `_span_ctx()` (`REQ-002`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two private classes, the imports, the constructor annotation, `_span_ctx()` and the unused `Protocol` import. Span names, attribute keys and the `nullcontext` wrapping stay.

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
- The `tracer` annotation becomes `TracerProtocol | None` because the deleted `_Span` doubled as a tracer type; production passes `Any`, so no call site changes.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
1. Write the companion tests first and run them green on the current code. 2. Import the shared names. 3. Delete the classes. 4. Repoint annotations. 5. Re-run.

### Method
- Import `NoOpSpan` from `shared.otel_noop` and `SpanProtocol`, `TracerProtocol` from `shared.otel_tracer` in the existing import block.
- Delete both private classes; annotate `tracer` as `TracerProtocol | None`; `_span_ctx()` returns `SpanProtocol | nullcontext[NoOpSpan]` and `nullcontext(NoOpSpan())`; drop `Protocol` from the typing import if nothing else uses it.

### Details
- `rg "class _NoOpSpan|class _Span" scripts/agent/workflow` returns nothing; `lint-imports` stays 10 kept.

### Companion test files
- `tests/agent/workflow/test_workflow_engine.py`
  - Procedure: add an identity test (no tracer gives the shared `NoOpSpan` from `_span_ctx("workflow.stage")`) and a recording-tracer test that pins the span names `workflow.run` and `workflow.stage` and the attribute keys set during a successful run.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_engine.py -q` green before and after the class deletion.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_otel_tracer.py tests/agent/workflow tests/agent/test_llm_turn_runner.py -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No private span class remains in the engine and the recording-tracer test sees `workflow.run` and `workflow.stage` unchanged (`REQ-002`, `REQ-005`).

## Out of Scope
- Engine tracer injection typing beyond this annotation (flowrev011).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests and run them on the current code | Completed | 20261217-221153 | 20261217-221153 | implemented 2026-12-17: shared NoOpSpan.record_exception + SpanProtocol member added with pins; engine and runner private span classes deleted and repointed to the shared helper; companion tests pin run/stage/final_answer spans; 329 targeted tests green; canonical mypy clean; lint-imports 10 kept |
| 2 | Import the shared names and delete the private classes | Completed | 20261217-221153 | 20261217-221153 | implemented 2026-12-17: shared NoOpSpan.record_exception + SpanProtocol member added with pins; engine and runner private span classes deleted and repointed to the shared helper; companion tests pin run/stage/final_answer spans; 329 targeted tests green; canonical mypy clean; lint-imports 10 kept |
| 3 | Repoint the annotation and `_span_ctx()` and run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-221153 | 20261217-221153 | implemented 2026-12-17: shared NoOpSpan.record_exception + SpanProtocol member added with pins; engine and runner private span classes deleted and repointed to the shared helper; companion tests pin run/stage/final_answer spans; 329 targeted tests green; canonical mypy clean; lint-imports 10 kept |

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
- **Requirement ID**: `REQ-002`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135107_flowrev007_single-noop-span-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201411_flowrev007_single-noop-span-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191450
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_engine.py`