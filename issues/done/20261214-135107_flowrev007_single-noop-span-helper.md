# Keep one no-op span implementation and one span protocol

## Priority
Medium

## Summary
`scripts/shared/otel_noop.py` already provides the shared no-op tracer and span, and `scripts/shared/otel_tracer.py` already defines `SpanProtocol` and `TracerProtocol`. Two agent modules nevertheless define their own private no-op span classes and, in one case, its own span protocol: `workflow/workflow_engine.py` (`_Span` + `_NoOpSpan`) and `llm_turn_runner.py` (`_NoOpSpan`). Consolidate on the shared pair so the no-telemetry path has one implementation and one protocol.

## Background
- `scripts/shared/otel_noop.py` defines `NoOpTracer` (`start_as_current_span(name, **kwargs) -> NoOpSpan`) and `NoOpSpan` (`__enter__`, `__exit__`, `set_attribute`). `scripts/shared/otel_tracer.py:29-45` defines `SpanProtocol` (`__enter__`, `__exit__`, `set_attribute`) and `TracerProtocol` (`start_as_current_span(name, **kwargs)`).
- `scripts/agent/workflow/workflow_engine.py:47-64` declares a private `class _Span(Protocol)` with `start_as_current_span`, `set_attribute`, `record_exception`, `__enter__`, `__exit__`; lines 67-90 implement `class _NoOpSpan(_Span)` with all five methods. `_span_ctx()` (lines 179-183) returns `self._tracer.start_as_current_span(name)` when a tracer exists, else `nullcontext(_NoOpSpan())`, typed `_Span | nullcontext[_NoOpSpan]`.
- `scripts/agent/llm_turn_runner.py:43-51` declares a second `class _NoOpSpan` with only `set_attribute` and `record_exception` (no `__enter__`/`__exit__`, no inheritance), used by `_span_ctx()` (lines 452-478) as `nullcontext(_NoOpSpan())`. That `_span_ctx()` has six optional identity arguments and passes `attributes=attrs or None` to the tracer; its return type is `Any`, and the runner's `tracer` parameter is `tracer: Any = None` (line 67).
- `rg "nullcontext\(" scripts` finds exactly these two span sites (plus an unrelated semaphore helper in `shared/tool_transport_invoker.py`). `rg "start_as_current_span" scripts` finds the two private implementations plus the shared tracer and noop modules.
- Production always supplies a tracer: `startup_component_init._init_orchestrator()` calls `init_tracer(self._ctx)` and passes `tracer=tracer` to `Orchestrator` (lines 116-128); `factory.init_tracer()` (lines 164-170) returns `build_tracer(...)`, which returns `NoOpTracer()` when `otel_enabled` is false or the SDK is missing (`shared/otel_tracer.py:52-70`). So the `nullcontext(_NoOpSpan())` fallback is reached only when a caller omits `tracer` - which happens in `tests/agent/test_orchestrator.py:3163` (`patch("agent.startup_component_init.init_tracer", return_value=None)`) and in direct unit construction.
- `record_exception` is declared on the engine's `_Span` protocol, on the engine's `_NoOpSpan`, and on the runner's `_NoOpSpan`; `rg "record_exception" scripts` returns those three declarations and no call site.
- `tests/shared/test_otel_tracer.py:26-27` imports `shared.otel_noop.NoOpSpan as _NoOpSpan` and `NoOpTracer as _NoOpTracer`, and asserts `isinstance(span, _NoOpSpan)` for a disabled tracer - i.e. the shared no-op class is already treated as the contract for the disabled-tracing path.
(Explicit in code, Confidence: High.)

## Problem
The disabled-tracing path is the one path every deployment uses when `otel_enabled` is false, and it has three different representations. The two private no-op classes are not interchangeable: the engine's needs `start_as_current_span` and a context-manager protocol because its `_span_ctx` result is used as `with ... as span:` and then receives `span.set_attribute(...)` calls (`workflow_engine.py:286,358,383`); the runner's is only ever used as `nullcontext(_NoOpSpan())` with the span variable unused (`llm_turn_runner.py:489`). A reader cannot tell which class is "the" no-op span, and `tests/shared/test_otel_tracer.py` pinning the shared class means the shared class is the de facto contract while the agent-package classes silently drift from it (they have `record_exception`, the shared one does not).

The duplicated protocol has the same cost in the other direction: the engine's `_Span` is a structural copy of `shared.otel_tracer.SpanProtocol` plus two methods. Because the runner types its tracer as `Any` and its `_span_ctx` as `Any`, neither the shared protocol nor the engine protocol is actually enforced across the tracer boundary, which is the same typing gap filed separately as `issues/20261214-135111_flowrev011_type-workflow-engine-injection.md`.

## Reason for Change
The shared pair exists, is tested, and is what `build_tracer()` returns in production. Having agent packages re-derive their own no-op span means every future span method (for example a real `record_exception` call) has to be added in three places before the disabled-telemetry path behaves the same as the enabled path.

## Implementation Intent
Extend `scripts/shared/otel_noop.NoOpSpan` with the one method the agent call sites declare (`record_exception`), and let `workflow_engine.py` and `llm_turn_runner.py` use `shared.otel_noop.NoOpSpan` and `shared.otel_tracer.SpanProtocol` instead of their private copies. Keep each `_span_ctx()` signature and behavior as it is today, including the engine's `nullcontext(...)` wrapping and the runner's `attributes=` handling; the change is which class and which protocol name they reference.

If the engine's protocol surface must stay wider than `SpanProtocol` (because its tracer parameter is duck-typed against real OTel tracers), keep one protocol and put it in `scripts/shared/otel_tracer.py` rather than keeping it inside the workflow package, and have both agent modules import that single protocol.

## Target Files or Areas
- `scripts/shared/otel_noop.py`
- `scripts/shared/otel_tracer.py` (only if the shared protocol is widened)
- `scripts/agent/workflow/workflow_engine.py`
- `scripts/agent/llm_turn_runner.py`
- `tests/shared/test_otel_tracer.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/workflow/test_workflow_engine.py`

## Required Changes
- Add `record_exception()` to `shared.otel_noop.NoOpSpan` (no-op body, matching `set_attribute`'s no-op style).
- Delete `workflow_engine._NoOpSpan` and `llm_turn_runner._NoOpSpan`; import the shared class in both.
- Point the engine's `_span_ctx()` return annotation at the shared protocol instead of the private `_Span`, and delete the private protocol.
- Add one test per module asserting the no-tracer path yields the shared `NoOpSpan` instance (mirroring `tests/shared/test_otel_tracer.py:54`).

## Constraints
- `shared-is-leaf` contract (`.importlinter` at the repository root; there is no `scripts/.importlinter`): the shared no-op module must not import anything from `agent`, `rag`, `db`, or `mcp_servers`. Adding `record_exception` keeps it stdlib-only.
- `PYTHONPATH=scripts uv run lint-imports` must stay at 10 contracts kept, 0 broken.
- The engine's `with self._span_ctx(...) as span:` usage must keep working with no tracer: `nullcontext(NoOpSpan())` already satisfies it today, so keep the `nullcontext` wrapping rather than returning the span directly.
- Span names and attribute keys must not change: `workflow.run`, `workflow.stage`, `workflow.retry`, `workflow.attempt`, `workflow.task_id`, `workflow.session_id`, `workflow.workflow_id`, `workflow.stage_id`, `workflow.attempt_id`, `llm.model_url`, `final_answer` are the observable telemetry contract when OTel is enabled.
- Do not change `build_tracer()` behavior or the SDK fallback warning in `shared/otel_tracer.py:64`.
- Typing the runner's `tracer` parameter is `flowrev011`; this issue may leave `tracer: Any` as long as the no-op class is shared.

## Acceptance Criteria
- `rg "class _NoOpSpan|class _Span" scripts` returns no match, and `rg "NoOpSpan" scripts` shows the shared definition plus its two agent-package imports.
- `record_exception` exists on the shared `NoOpSpan` and on the shared span protocol, and remains uncalled by scripts (no behavior change).
- With `tracer=None`, both `WorkflowEngine` stage spans and the runner's `final_answer` span yield the shared `NoOpSpan`, and the corresponding tests assert that identity.
- Enabled-tracing behavior is unchanged: the same span names and attributes are produced (verified by a test that patches a recording tracer object and asserts the names).

## Testing Expectations
- Run `uv run pytest tests/shared/test_otel_tracer.py tests/agent/test_llm_turn_runner.py tests/agent/workflow/test_workflow_engine.py` first, then `uv run pytest tests/agent/workflow tests/shared`, then `uv run pytest tests/agent`.
- Mutation check: remove `record_exception` from the shared class and confirm the new tests fail; confirm no scripts-side call site depends on it.
- `uv run mypy scripts/agent/workflow scripts/agent/llm_turn_runner.py scripts/shared` and `uv run ruff check` on the same paths, then `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Check the tracing chapter under `docs/23_agent/` (turn-processing-flow and observability documents) for any statement that names `_NoOpSpan` or the workflow `_Span` protocol; those names are private, so the expected outcome is no prose change. `docs/40_shared/` documents the shared OTel helpers: if it lists `NoOpSpan` members, add `record_exception` there. Regenerate the agent reference block (`docs/23_agent/agent_14_reference-api-subpackages-generated.md`) only if the manifests list these private classes today.

## Out of Scope
- Typing the engine and adapter tracer/injection parameters (`issues/20261214-135111_flowrev011_type-workflow-engine-injection.md`).
- Removing `record_exception` entirely as an unused protocol member (the maintainer may prefer that; it is a different decision than consolidating).
- Adding span attributes or changing span names.
- Consolidating `scripts/eventbus/json_utils.py`'s private helpers or the rag tracer usage.

## Dependencies
- Depends on the typing question in `issues/20261214-135111_flowrev011_type-workflow-engine-injection.md` only for the protocol-placement half; the no-op class consolidation is independent.
- `flowrev011` should land after this issue so the engine's tracer annotation can reference the surviving shared protocol.

## Unresolved Questions
- Needs confirmation: whether the agent packages were deliberately kept free of `shared.otel_*` imports. No contract forbids `agent -> shared`, and both modules already import other `shared` names, so the split looks incidental; confirm the owner does not intend a per-package span shim. `不明`.
- Needs confirmation: whether `record_exception` is reserved for a planned error-recording feature (the OTel SDK span type provides it, and both private no-op classes implement it while nothing calls it). If it is reserved, the shared class should gain it; if it is leftover, delete it from both protocols instead.
- Needs confirmation: whether the runner's `Any`-typed `_span_ctx` should be typed against the shared protocol in this change or left for `flowrev011` (the two issues edit the same function).

## AI Implementation Instruction
Extend the shared no-op span with the one missing no-op method, delete the two private no-op classes and the private span protocol, and repoint both `_span_ctx()` helpers to the shared names without changing span names, attributes, or the `nullcontext` wrapping. Write the identity tests before deleting the private classes, and leave the runner's `tracer: Any` typing to `flowrev011`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135107
- **Related target files**: `scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/llm_turn_runner.py`, `tests/shared/test_otel_tracer.py`
