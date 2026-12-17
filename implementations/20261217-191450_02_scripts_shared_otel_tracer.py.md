## Goal
- Declare `record_exception` on `SpanProtocol` so the shared no-op satisfies the protocol the engine will use (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one protocol member. `TracerProtocol`, `build_tracer()` and the SDK fallback warning stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (the shared pins), then 01 and 02 (shared class and protocol), then 05 with its companion tests (the engine; the companion identity and recording tests are written before the class is deleted), then 07 with its companion tests (the runner); one commit per module group.
- Step 3a re-run at HEAD: the three private classes, the engine's `tracer: _Span | None` annotation, `_span_ctx` and the runner's fallback are unchanged; `NoOpSpan` has no `record_exception`; no test passes a tracer to the engine or runner. Overlap judgments (Step 2): other Frozen Plans (flowrev006, flowrev008, flowrev011 and others) edit other regions of `workflow_engine.py`; compatible, locate by content. The flowrev011 Plan consumes the shared `TracerProtocol` this Plan makes the engine annotation, so it follows this one.


## Design decisions
- A real OTel span already provides `record_exception`, so widening the protocol is safe for the enabled path.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/shared/otel_tracer.py`

### Procedure
1. Add the member with a docstring. 2. Run mypy.

### Method
- Add `record_exception(self, exc: BaseException) -> None` with a docstring and `...` body after `set_attribute`.

### Details
- mypy must still accept `NoOpTracer` as `TracerProtocol` in `build_tracer()`.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_otel_tracer.py tests/agent/workflow tests/agent/test_llm_turn_runner.py -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The member exists and `scripts/shared` type-checks (`REQ-001`).

## Out of Scope
- Tracer protocol; SDK wiring.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the protocol member | Pending | — | — | |
| 2 | Run mypy and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261214-135107_flowrev007_single-noop-span-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201411_flowrev007_single-noop-span-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191450
- **Related target files**: `scripts/shared/otel_tracer.py`
