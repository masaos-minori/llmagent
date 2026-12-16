# Type the workflow-engine and tracer injection points

## Priority
Medium

## Summary
`Orchestrator.__init__()` accepts `workflow_engine: Any` while the adapter it hands that object to requires `workflow_engine: WorkflowEngine`, and every agent-package tracer parameter is `tracer: Any` except the engine's, which uses a private `_Span` protocol - even though `shared/otel_tracer.py` already exports `TracerProtocol` and `SpanProtocol` and `build_tracer()` returns them. Type the injection points against the real contracts so the constructor boundary is checked.

## Background
- `scripts/agent/orchestrator.py:83` declares `workflow_engine: Any = None`. Lines 149-158 build `_engine = workflow_engine if workflow_engine is not None else WorkflowEngine(self._workflow_def, self._state_store, pending_timeout_minutes=..., tracer=tracer, call_state_resolver=McpCallRecoveryService(...))`, and line 164 passes `workflow_engine=_engine` to `WorkflowEngineAdapter`.
- `scripts/agent/workflow_engine_adapter.py:88-99` requires `workflow_engine: WorkflowEngine` (keyword-only, no default) alongside typed `state_store: StateStore`, `conversation_manager: ConversationStateManager`, `llm_executor: LlmTurnExecutor`, but `tracer: Any = None`.
- The engine's own contract is typed: `scripts/agent/workflow/workflow_engine.py:150-157` takes `workflow_def: WorkflowDef`, `store: StateStore`, `pending_timeout_minutes: int = _DEFAULT_PENDING_TIMEOUT_MINUTES`, `tracer: _Span | None = None`, `call_state_resolver: CallStateResolver | None = None`. `_Span` is the private protocol declared at `workflow_engine.py:47-64`.
- `tracer: Any` appears in SIX agent-package constructors (verified 2026-12-16; the first draft counted five): `orchestrator.py:81`, `workflow_engine_adapter.py:97`, `audit_event_emitter.py:54`, `conversation_state_manager.py:77`, `llm_turn_runner.py:67`, and `llm_turn_executor.py:43`, which the first draft missed (the engine's own `tracer: _Span | None` is typed, not an `Any`). Only `workflow_engine.py:154` types it (`tracer: _Span | None`), and `llm_turn_runner.py:460` types its `_span_ctx()` return as `Any` while passing `attributes=attrs or None` to the tracer.
- The shared protocols exist and are unused by the agent package: `scripts/shared/otel_tracer.py:28-49` defines `SpanProtocol` (`__enter__`, `__exit__`, `set_attribute`) and `TracerProtocol` (`start_as_current_span(name, **kwargs) -> SpanProtocol`); `build_tracer(...)` returns `TracerProtocol`. CORRECTION (verified 2026-12-16): the first draft said `scripts/agent/factory.py:164` declares `init_tracer(...) -> object` and that no agent module imports either protocol. Both are stale: `scripts/agent/factory.py:30` already imports `TracerProtocol, build_tracer` and `factory.py:162` declares `def init_tracer(ctx: AgentContext) -> TracerProtocol:`. So the `init_tracer` return annotation is already done and `factory.py` is no longer a change target; the six `tracer: Any` parameters and `workflow_engine: Any` remain.
- The `Any` engine parameter is exercised only by tests: `rg "workflow_engine=|workflow_engine:" scripts tests` shows the orchestrator declaration and `workflow_engine=_engine` as the only scripts-side sites, while `tests/agent/workflow/test_adapter_guards.py:35,62` (`workflow_engine: object`, `workflow_engine=None`), `tests/agent/workflow/test_adapter_alias_surface.py:27` (`workflow_engine=MagicMock()`), and `tests/agent/workflow/test_no_workflow_bypass.py:124` inject stand-ins. No production caller passes `workflow_engine` to `Orchestrator` (`startup_component_init.py:119-128` passes callbacks and `tracer` only).
- `wfaudit013` deliberately added the adapter's `WorkflowEngineWiringError` None checks, so the adapter now validates at runtime what its annotation already states - a runtime guard compensating for an unchecked boundary.
(Explicit in code, Confidence: High.)

## Problem
The `Any` on `Orchestrator.workflow_engine` means mypy verifies nothing about the object the orchestrator forwards to a constructor that demands `WorkflowEngine`. A future call site that injects a duck-typed wrapper, or a refactor that changes `WorkflowEngine.__init__`'s required arguments, will pass static checks and fail at runtime, where the only defense is the adapter's `WorkflowEngineWiringError` guard added by `wfaudit013`.

The tracer situation is the mirror image: six parameters accept anything, so the one place that names a protocol (`_Span`) is the least authoritative one, and the protocols the repository actually built for this (`TracerProtocol`, `SpanProtocol`) are referenced by nothing outside `shared/`. The engine's private `_Span` also declares `start_as_current_span` on the span type, which the shared protocol puts on the tracer type - so the two spellings disagree about which object owns that method, and the runner's `attributes=` call today type-checks only because its tracer is `Any`.

The practical cost is instrumentation drift: adding a span attribute name, or a tracer method such as `record_exception`, currently cannot be checked anywhere in the agent package. `flowrev007` shows the consequence concretely - three no-op span implementations exist because no shared typed contract forces one.

## Reason for Change
`flowrev007` consolidates the no-op span class and protocol. Doing the typing here, in the same area, is what makes that consolidation enforceable: after `flowrev007` there is one span contract to point annotations at.

## Implementation Intent
- Annotate `Orchestrator.__init__(workflow_engine: "WorkflowEngine | None" = None)` and keep the None-means-build-my-own behavior, so `_engine` is inferred as `WorkflowEngine` at the adapter call.
- Type the six `tracer: Any` parameters (the five originally listed, with `conversation_state_manager.py` at line 77, plus `llm_turn_executor.py:43`) as `tracer: TracerProtocol | None` (importing `shared.otel_tracer.TracerProtocol`, which `agent -> shared` import layering permits) and type `WorkflowEngine.tracer` as `TracerProtocol | None` too, deleting the private `_Span` protocol after `flowrev007` has consolidated the span side.
- (`factory.init_tracer()` already returns `TracerProtocol`; nothing to change there.)
- Type `llm_turn_runner._span_ctx()`'s return as `Iterator[SpanProtocol]` or keep `nullcontext`-based typing precise enough for mypy without `Any`.
If the maintainer rejects widening `shared` usage in the agent package, the narrower variant is to type the engine parameter and `init_tracer`'s return only, and record the tracer decision as accepted debt.

## Target Files or Areas
- `scripts/agent/orchestrator.py` (lines 81, 83)
- `scripts/agent/workflow_engine_adapter.py` (line 97)
- `scripts/agent/workflow/workflow_engine.py` (lines 47-64, 154)
- `scripts/agent/llm_turn_runner.py` (lines 67, 452-478)
- `scripts/agent/audit_event_emitter.py` (line 54), `scripts/agent/conversation_state_manager.py` (line 77), `scripts/agent/llm_turn_executor.py` (line 43)
- `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_adapter_alias_surface.py`

## Required Changes
- Replace `workflow_engine: Any` with `WorkflowEngine | None` (string annotation or import, matching how `orchestrator.py` already imports `WorkflowEngine`).
- Replace the six `tracer: Any` parameters with `TracerProtocol | None` (`init_tracer`'s return type is already `TracerProtocol`).
- Point `WorkflowEngine.tracer` and the span-using helpers at the shared protocol pair, and delete the private `_Span` protocol (after `flowrev007`).
- Keep the adapter's `WorkflowEngineWiringError` guards: they are runtime protection for duck-typed test injection, not a substitute for annotations.
- Where tests inject stand-ins, use a `WorkflowEngine` subclass or a `Protocol`-conforming fake rather than `MagicMock`, or keep `MagicMock` and silence only the specific call sites the type checker reports.

## Constraints
- Import layer contract: `agent -> shared` is allowed (`.importlinter` contract `shared-is-leaf` only constrains `shared`), so importing `shared.otel_tracer` from agent modules is legal; `PYTHONPATH=scripts uv run lint-imports` must remain at 10 contracts kept, 0 broken.
- The engine's `_Span` methods used today are `start_as_current_span` (on the tracer) and `set_attribute` (on the span); `shared.otel_tracer.SpanProtocol` has no `record_exception` today - coordinate with `flowrev007`, which adds it.
- Do not change runtime behavior: no signature reordering, no new required parameters, no change to which constructor builds the engine.
- `tests/agent/workflow/test_adapter_alias_surface.py` pins the adapter's public alias surface; annotations must not change parameter names.
- `wfaudit013`'s None-check behavior must stay: the adapter must still raise `WorkflowEngineWiringError` for a None engine rather than rely on the annotation.
- Tests that pass `workflow_engine=None` (`test_adapter_guards.py:62`) target the adapter, not the orchestrator; the orchestrator's None-means-default behavior must stay.

## Acceptance Criteria
- `rg "tracer: Any" scripts/agent` returns no match (or matches only call sites explicitly justified and recorded), and `rg "workflow_engine: Any" scripts` returns no match.
- `rg "TracerProtocol|SpanProtocol" scripts/agent` returns matches in each annotated module (it already matches `factory.py`, so a match there alone proves nothing).
- `uv run mypy scripts/agent scripts/agent/workflow scripts/shared` passes with no new `Any`-related ignores, and `rg "type: ignore" scripts/agent/orchestrator.py scripts/agent/workflow_engine_adapter.py scripts/agent/llm_turn_runner.py` reports no new suppressions (per `rules/coding.md` suppression governance).
- The workflow and orchestrator suites pass with unchanged behavior, including `tests/agent/workflow/test_adapter_guards.py` and `tests/agent/workflow/test_no_workflow_bypass.py`.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_adapter_guards.py tests/agent/workflow/test_adapter_alias_surface.py tests/agent/test_orchestrator.py tests/agent/test_agent_factory.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Static proof: temporarily pass a non-`WorkflowEngine` object at the orchestrator call site in a scratch file and confirm mypy reports it (the point of the change).
- `uv run mypy scripts/agent scripts/shared`, `uv run ruff check scripts/agent scripts/shared`, and `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Check `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` and the adapter chapter for sentences describing injectable engine or tracer types; annotations are not usually quoted, so the expected change is none. `docs/40_shared/` describes the OTel helpers: if it lists `TracerProtocol`/`SpanProtocol` as shared-only, add that agent modules now consume them. Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` only if `uv run python tools/generate_reference_table.py --check` reports signature drift, since the manifest records signatures (`registry/manifests/agent_api.yaml`).

## Out of Scope
- Consolidating the no-op span classes and span protocol (`issues/20261214-135107_flowrev007_single-noop-span-helper.md`), which this issue builds on.
- Adding tracing to modules that currently receive a tracer but never use it (`audit_event_emitter.py:63`, `conversation_state_manager.py:85` store `self._tracer` without span usage found in this review).
- Changing which component constructs `WorkflowEngine` (`redundant_workflow_engine_instantiation` is resolved: reuse is documented).
- `_row_to_state()` and `_classify_running_attempts()` row typing (`flowrev012`, `flowrev013`).

## Dependencies
- Land `issues/20261214-135107_flowrev007_single-noop-span-helper.md` first: the surviving shared protocol is what these annotations should name.
- Touches the same adapter region as `issues/20261214-135109_flowrev009_drop-dead-workflow-fields.md`; sequence them to avoid conflicting edits in `workflow_engine_adapter.py`.

## Unresolved Questions
- Needs confirmation: whether `tracer: Any` is deliberate to keep the agent package free of a hard dependency on the OTel protocol shapes. `rules/coding.md` and `skills/DESIGN.md` define the import layer but not this choice (`不明`).
- Needs confirmation: whether `audit_event_emitter.py` and `conversation_state_manager.py` are intended to start using their stored tracer. If they are not, those parameters should be removed rather than typed, which is a different change.
- Needs confirmation: whether test injection via `MagicMock` may be replaced by protocol-conforming fakes. `tests/agent/workflow/test_adapter_alias_surface.py:27` uses `MagicMock()` deliberately to pin the alias surface, so some mock injection is intentional.

## AI Implementation Instruction
Type the boundaries, do not change runtime behavior or parameter names. Sequence after `flowrev007`, and if the tracer-typing half is rejected, still land the `workflow_engine: WorkflowEngine | None` annotation, which has no open question (`init_tracer() -> TracerProtocol` already landed).

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135111
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/factory.py`, `scripts/shared/otel_tracer.py`, `tests/agent/workflow/test_adapter_guards.py`
