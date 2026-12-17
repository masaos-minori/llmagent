## Goal
- Make the no-telemetry path use one no-op span class (`shared.otel_noop.NoOpSpan`) and one span protocol (`shared.otel_tracer.SpanProtocol`) by deleting the two private `_NoOpSpan` classes and the engine's private `_Span` protocol, without changing any span name, attribute key, or `nullcontext` wrapping.

## Priority
Medium

## Scope
- **In-Scope**: Adding `record_exception` to `NoOpSpan` in `scripts/shared/otel_noop.py` and to `SpanProtocol` in `scripts/shared/otel_tracer.py`; deleting `_Span` and `_NoOpSpan` from `scripts/agent/workflow/workflow_engine.py` and `_NoOpSpan` from `scripts/agent/llm_turn_runner.py`; repointing both `_span_ctx()` helpers and the engine's `tracer` constructor annotation to the shared names; one identity test per agent module, one `record_exception` test for the shared class, and one recording-tracer test that pins span names.
- **Out-of-Scope**: Typing the engine and adapter tracer injection parameters beyond the one annotation forced by deleting `_Span` (the flowrev011 item, "type the workflow engine injection"); typing the runner's `tracer: Any` or its `Any` return of `_span_ctx()`; removing `record_exception` as an unused member; adding span attributes or changing span names; changing `build_tracer()` or its SDK fallback warning; `scripts/eventbus/json_utils.py` helpers and the rag tracer usage.
- **Dependencies**: N/A: none blocking. The no-op class consolidation is independent of the flowrev011 item (type the workflow engine injection); that item is sequenced after this one so its engine tracer annotation can reference the surviving shared protocol (it has no plan yet at the time of writing, so it is named by id only).

## Background
- `scripts/shared/otel_noop.py` defines `NoOpTracer.start_as_current_span(name, **kwargs) -> NoOpSpan` and `NoOpSpan` with `__enter__`, `__exit__` and `set_attribute(_key, _value)`; it imports only `typing.Any`. `scripts/shared/otel_tracer.py:28-48` defines `SpanProtocol` (`__enter__`, `__exit__`, `set_attribute`) and `TracerProtocol` (`start_as_current_span(name, **kwargs)`), and `build_tracer()` returns `NoOpTracer()` when disabled or when the SDK is missing.
- `scripts/agent/workflow/workflow_engine.py:47-64` declares `class _Span(Protocol)` with five methods (`start_as_current_span`, `set_attribute`, `record_exception`, `__enter__`, `__exit__`); lines 67-88 implement `class _NoOpSpan(_Span)`. `_span_ctx()` (lines 179-183) returns `self._tracer.start_as_current_span(name)` when a tracer exists, else `nullcontext(_NoOpSpan())`, annotated `_Span or nullcontext[_NoOpSpan]`. Callers use `with self._span_ctx(...) as span:` at lines 286, 358, 383 and call only `span.set_attribute(...)`.
- `scripts/agent/llm_turn_runner.py:43-51` declares a second `_NoOpSpan` with only `set_attribute` and `record_exception`; `_span_ctx()` (lines 452-478) has six optional identity arguments, passes `attributes=attrs or None` to the tracer, returns `Any`, and falls back to `nullcontext(_NoOpSpan())`. Its single caller is `with self._span_ctx("final_answer"):` at line 489 (span variable unused). The runner's tracer parameter is `tracer: Any = None` (line 67).
- Corrected understanding found in Step 2 (not in the Issue): the engine's constructor parameter is annotated `tracer: _Span or None` at line 155, so the private `_Span` protocol is used as a tracer type as well as a span type. Deleting `_Span` therefore forces that one annotation to change; the shared `TracerProtocol` is the surviving name that has `start_as_current_span`. The production caller (`Orchestrator`, `scripts/agent/orchestrator.py:151`) passes a `tracer: Any`, so no call site changes type.
- Corrected understanding (Step 2): the engine's observable attribute set is wider than the Issue's Constraints list. Besides the listed keys it sets `workflow.version` (line 288), `workflow.attempt`, and `retry.attempt`, `retry.max_attempts`, `retry.error_type` (lines 359-366), and uses the span name `workflow.retry`. None of these change; the recording-tracer test pins the span names and a representative subset of keys.
- `rg "class _NoOpSpan|class _Span" scripts` finds exactly the three private classes; `rg "record_exception" scripts` finds only the three declarations and no call site; `rg "nullcontext\(" scripts` finds the two span sites plus an unrelated semaphore helper in `scripts/shared/tool_transport_invoker.py`.
- No test passes a tracer to `WorkflowEngine` or `LLMTurnRunner` (`rg "tracer" tests/agent/workflow/test_workflow_engine.py tests/agent/test_llm_turn_runner.py` has no match), so the no-tracer path is the only one currently exercised there and the enabled path has no test.
- `tests/shared/test_otel_tracer.py:26-27` imports `NoOpSpan as _NoOpSpan` and `NoOpTracer`; line 54 asserts `isinstance(span, _NoOpSpan)` for a disabled tracer.
- Docs: `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:89-91` describes `build_tracer` without listing `NoOpSpan` members; `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` mentions a NoOp implementation generically; neither names `_NoOpSpan` or `_Span`. Generated reference rows mention only `init_tracer -> TracerProtocol`.

## Problem
- The disabled-tracing path, used whenever `otel_enabled` is false, has three representations of a no-op span, and the engine carries a private structural copy of `SpanProtocol` (plus `record_exception`). The shared class is the tested contract (`tests/shared/test_otel_tracer.py`), while the agent-package classes silently drift from it, so a future span method must be added in three places before the disabled path behaves like the enabled one.

## Reason for Change
- The shared pair already exists, is tested, and is what `build_tracer()` returns in production. Consolidating removes two classes and one protocol with no behavior change, and gives the later typing work (flowrev011) a single protocol to reference.

## Implementation Intent
- Extend the shared no-op span and the shared protocol with `record_exception` (the one method the agent call sites declare), delete the private classes, and import the shared names in both agent modules. Keep each `_span_ctx()` signature, the engine's `nullcontext(...)` wrapping, and the runner's `attributes=` handling exactly as they are; only the referenced class and protocol names change.
- Per the Issue's second paragraph, if the engine's protocol surface had to stay wider than `SpanProtocol` it would live in `scripts/shared/otel_tracer.py`; it does not need to, because widening `SpanProtocol` with `record_exception` covers every method the engine's `_Span` declared on a span (see assumption A-1).

## Requirements
- `REQ-001`: `NoOpSpan` in `scripts/shared/otel_noop.py` has a no-op `record_exception` method in the same style as `set_attribute`, keeps the module stdlib-only, and `SpanProtocol` in `scripts/shared/otel_tracer.py` declares `record_exception` so the shared no-op satisfies it.
- `REQ-002`: `scripts/agent/workflow/workflow_engine.py` no longer defines `_Span` or `_NoOpSpan`; `_span_ctx()` returns the shared `SpanProtocol` or `nullcontext` of the shared `NoOpSpan`, the `tracer` constructor annotation is the shared `TracerProtocol` (or None), and span names, attribute keys and the `nullcontext` wrapping are unchanged.
- `REQ-003`: `scripts/agent/llm_turn_runner.py` no longer defines `_NoOpSpan`; its no-tracer path yields `nullcontext(NoOpSpan())` using the shared class, and the `_span_ctx()` signature, `Any` return type, `attributes=` handling and `tracer: Any` parameter are unchanged.
- `REQ-004`: Tests assert the consolidated behavior: the shared `NoOpSpan.record_exception` is callable and a no-op; with no tracer the engine's stage span and the runner's `final_answer` span are the shared `NoOpSpan`; with a recording tracer the engine emits the span names `workflow.run` and `workflow.stage` and the runner emits `final_answer` with unchanged attributes.
- `REQ-005`: No other behavior or interface changes: `rg "class _NoOpSpan|class _Span" scripts` has no match, `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept and 0 broken, and the shared, workflow and agent suites, mypy and ruff pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/otel_noop.py` | Add `NoOpSpan.record_exception` with a no-op body (underscore-prefixed parameter, matching `set_attribute`'s style and avoiding vulture findings); add nothing else and import nothing new | The agent no-op classes declare `record_exception`; the shared class lacks it, which is the only gap blocking consolidation | REQ-001, AC-1 | `NoOpSpan` has `__enter__`, `__exit__`, `set_attribute` only; module imports only `typing.Any` (checked in Step 3) | `tests/shared/test_otel_tracer.py` | Verified |
| `scripts/shared/otel_tracer.py` | Add `record_exception(self, exc: BaseException) -> None` with a docstring to `SpanProtocol`; leave `TracerProtocol`, `build_tracer()` and the SDK fallback warning unchanged | The engine's code and the acceptance criteria require the shared span protocol to carry the method that the private protocol had; a real OTel span already provides it | REQ-001, AC-1 | `SpanProtocol` at lines 28-41 declares three members; `build_tracer` at lines 52-70 returns `NoOpTracer` typed as `TracerProtocol` (checked in Step 3) | `tests/shared/test_otel_tracer.py` | Verified |
| `tests/shared/test_otel_tracer.py` | Add a test that `NoOpSpan().record_exception(ValueError("x"))` returns None and a mutation-pinning check that `record_exception` exists on the shared class returned by a disabled tracer's span | The shared class is the de facto contract and must pin the new method | REQ-001, REQ-004, AC-1, AC-4 | Existing `TestBuildTracerDisabled` at lines 41-60 asserts `isinstance(span, _NoOpSpan)` and `set_attribute` (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Add a test that a `WorkflowEngine` built without a tracer yields the shared `NoOpSpan` from `with engine._span_ctx("workflow.stage") as span`, and a test that a small recording tracer object passed as `tracer=` receives the span names `workflow.run` and `workflow.stage` and the attribute keys set on them during a successful run | The Issue requires one identity test per module written before the private class is deleted, and an enabled-path test that proves names are unchanged; no tracer test exists in this file today | REQ-004, AC-3, AC-4 | `rg "tracer" tests/agent/workflow/test_workflow_engine.py` has no match; engine constructed as `WorkflowEngine(wdef, store)` throughout (checked in Step 3) | itself | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Delete `class _Span` (lines 47-64) and `class _NoOpSpan` (lines 67-88); import `NoOpSpan` from `shared.otel_noop` and `SpanProtocol`, `TracerProtocol` from `shared.otel_tracer`; annotate `tracer` (line 155) as `TracerProtocol or None`; change `_span_ctx()` to return `SpanProtocol or nullcontext[NoOpSpan]` and `nullcontext(NoOpSpan())`; remove the now-unused `Protocol` import if nothing else uses it | The engine's private no-op and protocol duplicate the shared pair; the `tracer` annotation names `_Span`, so it must be repointed | REQ-002, REQ-005, AC-2, AC-5 | Classes at lines 47-88, `tracer: _Span or None` at line 155, `_span_ctx` at 179-183, `with ... as span` users at 286/358/383 call only `set_attribute` (checked in Step 3) | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_adapter_alias_surface.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Add a test that a runner with no tracer returns the shared `NoOpSpan` context from `_span_ctx("final_answer")`, and a test that a recording tracer object passed as `tracer=` receives span name `final_answer` and the `attributes=` mapping built from the identity arguments (or None when none are given) | One identity test per module plus an enabled-path pin of the `attributes=` handling the Issue says to preserve | REQ-004, AC-3, AC-4 | Fixtures `runner()` (line 144) and the `LLMTurnRunner(ctx, guard)` constructions build the runner without a tracer; no tracer test exists (checked in Step 3) | itself | Verified |
| `scripts/agent/llm_turn_runner.py` | Delete `class _NoOpSpan` (lines 43-51); import `NoOpSpan` from `shared.otel_noop`; change the fallback to `nullcontext(NoOpSpan())`; leave the `_span_ctx` signature, `Any` return, `attributes=` handling and `tracer: Any` as they are | The runner's private class duplicates the shared one; it is used only as `nullcontext(_NoOpSpan())` with the span variable unused | REQ-003, REQ-005, AC-2, AC-5 | Class at lines 43-51, fallback at line 478, sole caller at line 489, `tracer: Any = None` at line 67 (checked in Step 3) | `tests/agent/test_llm_turn_runner.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | `shared-is-leaf` forbids `shared` importing `agent`; `agent` importing `shared` is allowed, and both agent modules already import other `shared` names | REQ-001, REQ-005 |
| `scripts/agent/orchestrator.py` | Passes `tracer: Any` to `WorkflowEngine` (line 151) and the runner; confirms no production call site changes type | REQ-002, REQ-003 |
| `scripts/agent/startup_component_init.py` | Calls `init_tracer()` so production always supplies a tracer (`NoOpTracer` when disabled); the `nullcontext` fallback is reached only when a caller omits `tracer` | REQ-002, REQ-003 |
| `scripts/agent/factory.py` | `init_tracer()` returns `TracerProtocol` from `build_tracer()` | REQ-002 |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Section 6 documents `otel_tracer` without listing `NoOpSpan` members; no prose change expected | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `NoOpSpan` has `record_exception` (no-op, stdlib-only module) and `SpanProtocol` declares it; removing the method from `NoOpSpan` makes the new shared test fail (mutation check).
- `AC-2` (REQ-002, REQ-003): `rg "class _NoOpSpan|class _Span" scripts` returns no match, and `rg "NoOpSpan" scripts` shows the shared definition plus exactly the two agent-package imports and their uses.
- `AC-3` (REQ-004): With `tracer=None`, both the engine's stage span and the runner's `final_answer` span context yield the shared `NoOpSpan` (tests assert `isinstance`).
- `AC-4` (REQ-004): With a recording tracer, the engine produces the span names `workflow.run` and `workflow.stage` and the runner produces `final_answer`, with the same attribute keys as before the change.
- `AC-5` (REQ-005): `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken; `uv run pytest tests/shared/test_otel_tracer.py tests/agent/test_llm_turn_runner.py tests/agent/workflow/test_workflow_engine.py`, then `uv run pytest tests/agent/workflow tests/shared`, then `uv run pytest tests/agent` pass; `uv run mypy scripts/agent/workflow scripts/agent/llm_turn_runner.py scripts/shared` and `uv run ruff check` on the same paths are clean; `record_exception` remains uncalled by `scripts/`.

## Tests
- REQ-001: in `tests/shared/test_otel_tracer.py`, `NoOpSpan().record_exception(ValueError("x"))` returns None; a disabled tracer's span has a callable `record_exception`.
- REQ-004 (engine): no-tracer identity test and recording-tracer name test in `tests/agent/workflow/test_workflow_engine.py`; the recording tracer is a small local class whose `start_as_current_span(name)` appends the name and returns a context-manager span object that records `set_attribute` and `record_exception` calls.
- REQ-004 (runner): no-tracer identity test and recording-tracer test in `tests/agent/test_llm_turn_runner.py`, asserting `attributes=None` with no identity arguments and the exact mapping with `task_id`, `session_id`, `model_url`, `workflow_id`, `stage_id`, `attempt_id`.
- REQ-005: run the Issue's order: the three named files first, then `uv run pytest tests/agent/workflow tests/shared`, then `uv run pytest tests/agent`.
- Mutation check (REQ-001): remove `record_exception` from `NoOpSpan` in a scratch copy or temporarily, confirm the new shared test fails, restore; confirm by `rg` that no scripts-side call site depends on it.
- Order note (assumption A-3): the new tests are written first in each phase. The identity tests assert the shared class and so pass only once the private class is deleted in the same phase; each phase is validated after both its test and source rows are done.

## Documentation Impact
N/A: no `docs/*.md` names `_NoOpSpan` or the workflow `_Span` protocol, and `docs/40_shared/` does not list `NoOpSpan` members (REQ-001). Re-check with `rg "_NoOpSpan|NoOpSpan" docs registry` at implementation time; if a doc lists `NoOpSpan` members, add `record_exception` there. Run `uv run python tools/generate_reference_table.py --check`; regenerate (never hand-edit) only if it reports drift (at planning time the manifests list only `init_tracer`).

## Assumptions
- A-1: Owner decision defaults from the Issue apply (no owner decision is recorded for its three Unresolved Questions): add `record_exception` to the shared class and protocol (rather than deleting it from all three places), use the shared `SpanProtocol` in place of the engine's `_Span`, and leave the runner's `Any`-typed `_span_ctx()` and `tracer: Any` to the flowrev011 item. Falsifiable: an owner statement that `record_exception` is leftover would instead delete it from the engine and runner classes and the protocol and leave `NoOpSpan` unchanged (the same target rows, minus REQ-001's method), and `rg "record_exception" scripts` showing a call site would invalidate the "uncalled" premise.
- A-2: Path B. Seven target rows (more than 3) and a change to the shared `SpanProtocol` (public surface of `shared.otel_tracer`). Falsifiable: a reduction below four rows would make it Path A.
- A-3: The Issue's "write the identity tests before deleting the private classes" is honored by ordering the test row before its source row inside each phase and by writing the tests first; the identity assertions can only pass after deletion, so a phase is validated as a whole rather than test-first red/green. Falsifiable: a procedure that needs a failing-first run can run the test with the private class still present, where it fails on the `isinstance` check.
- A-4: The engine's `tracer` annotation becomes `TracerProtocol or None` as the minimal repair forced by deleting `_Span`, not as the flowrev011 typing work. The production caller passes an `Any`, and `NoOpTracer` and OTel SDK tracers satisfy `TracerProtocol`; the engine calls `start_as_current_span(name)` with no keyword arguments, which the protocol accepts. Falsifiable: mypy reporting an incompatibility at the `WorkflowEngine(...)` construction in `scripts/agent/orchestrator.py` or in tests.
- A-5: The engine's `_span_ctx()` annotation `SpanProtocol or nullcontext[NoOpSpan]` type-checks: the `as span` target is then a union of two types that both define `set_attribute`. Falsifiable: mypy failing at lines 286, 358 or 383, in which case the annotation becomes a context manager of `SpanProtocol` with the same runtime behavior.
- A-6: Overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported no overlap with another Frozen Plan; the sibling Plans created earlier in this batch (flowrev015, flowrev016, flowrev009) have no row in these seven files (checked by reading their target tables). Falsifiable: a later Frozen Plan listing any of the seven files, such as the flowrev011 item on `scripts/agent/workflow/workflow_engine.py`, would be judged compatible only if it edits other regions of that file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the agent packages were deliberately kept free of `shared.otel_*` imports (Issue Unresolved Question 1) | No owner statement; no contract forbids `agent -> shared` (`.importlinter`), and both modules import other `shared` modules, so the split looks incidental | Default A-1 applies; owner may veto at the procedure stage before the private classes are deleted | False |
| UNK-02 | Whether `record_exception` is reserved for a planned error-recording feature (Issue Unresolved Question 2) | No call site in `scripts/`; no doc or plan states a plan to call it | Default A-1 applies (keep and share it); the alternative is a deletion variant of the same rows | False |
| UNK-03 | Whether the runner's `_span_ctx()` should be typed against the shared protocol here or left to flowrev011 (Issue Unresolved Question 3) | No owner statement | Default (Issue AI Implementation Instruction) leaves `tracer: Any` and the `Any` return to flowrev011; this Plan does not touch that typing | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/otel_noop.py` | Modify | Low: one added method; sole importers are `shared/otel_tracer.py` and `tests/shared/test_otel_tracer.py` | 0 | High (100% single author) | Deploys to `/opt/llm/scripts/shared/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `scripts/shared/otel_tracer.py` | Modify | Low: one protocol member added; consumers are `agent/factory.py` and tests | 0 | High (92% single author) | Deploys to `/opt/llm/scripts/shared/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `tests/shared/test_otel_tracer.py` | Modify | Low: test only | 0 | High (100% single author) | None (tests are not deployed) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low: tests only | 7 | High (100% single author) | None (tests are not deployed) |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Medium: stage engine used by every turn; the change is names and annotations only | 5 | High (97% single author) | Deploys to `/opt/llm/scripts/agent/workflow/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low: tests only | 5 | High (100% single author) | None (tests are not deployed) |
| `scripts/agent/llm_turn_runner.py` | Modify | Low: one class removed, one fallback expression | 1 | High (94% single author) | Deploys to `/opt/llm/scripts/agent/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |

## Design
- Alternatives: (1) keep the engine's wider protocol in the workflow package (rejected, it is a structural copy of `SpanProtocol` plus one method); (2) put one widened protocol in `shared/otel_tracer.py` (chosen: only `record_exception` was missing); (3) delete `record_exception` everywhere (a different decision, listed as out of scope). Compatibility: `record_exception` on a Protocol only constrains implementers; `NoOpSpan` gains it, and the real OTel SDK span already has `record_exception`, so production types stay compatible.
- Phase order keeps every phase green: the shared module gains the method first (additive), then each agent module is repointed after the shared names provide everything it used. No release unit is needed.
- Consumer scan (`tools/scan_change_consumers.py --seed _NoOpSpan` and `--seed SpanProtocol`): `scripts/agent/llm_turn_runner.py:43,478` and `scripts/agent/workflow/workflow_engine.py:67,179,183` are target rows; `tests/shared/test_otel_tracer.py:11,26,54,57` use the shared class under an alias and are a target row (new test only; the existing lines stay); the `SpanProtocol` hits in `scripts/shared/otel_tracer.py` are a target row; nine `docs/10_adr/` candidates and the 53 patch-or-import candidates (such as `tests/agent/test_conversation_state_manager.py:36`) are `not affected: they cite test classes or import `LLMTurnRunner`, none reads the private span classes`. The scan lists candidates only; `rg` evidence in Background covers text references.
- Predictable fallout check: module size not affected (`workflow_engine.py` 19079 B and `llm_turn_runner.py` 23205 B both shrink, `otel_noop.py` 1036 B and `otel_tracer.py` 6176 B stay far below the 32768 B gate; the module-size gate covers `scripts/` and `tools/` only per `rules/tool-gates.md`, so the two test files that gain code are not gated); skill size not affected (no covered instruction file edited); pinned counts not affected (no test pins span class counts); tool inventory not affected (no `tools/` change); generated blocks not affected (manifests list `init_tracer` only; confirm with `tools/generate_reference_table.py --check`).
- Architecture: `.importlinter` has 10 contracts; at planning time `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken. `agent -> shared` is allowed; `otel_noop.py` stays stdlib-only so `shared-is-leaf` holds.
- Validation baseline (Step 5, Path B, Python targets under `scripts/`): `radon cc` reports grade A for all touched classes and methods except `LLMTurnRunner._span_ctx` (B, complexity 9, unchanged by this Plan); `vulture --min-confidence 80` on the four source files reports eight 100%-confidence unused-parameter findings on the protocol stubs and private no-op classes (`key`, `value` at `llm_turn_runner.py:46`, `workflow_engine.py:54,74`, `otel_tracer.py:39`); the deletions remove four of them, and the new protocol and no-op methods must use underscore-prefixed or otherwise used parameter names to add none; `bandit` reports one Low finding (`B101` assert at `llm_turn_runner.py:168`, pre-existing, untouched). diff-cover baseline (`rules/toolchain.md` section 7): the Plan's added production lines (two small methods and imports) are covered by the new tests; the 90% threshold on changed lines applies.

## Implementation steps
1. **Phase 1: Shared no-op span and protocol**
   - [ ] Add the no-op `record_exception` to `NoOpSpan` in `scripts/shared/otel_noop.py` (REQ-001, AC-1).
   - [ ] Add `record_exception` to `SpanProtocol` in `scripts/shared/otel_tracer.py` (REQ-001, AC-1).
   - [ ] Add the `record_exception` test and the mutation check in `tests/shared/test_otel_tracer.py` (REQ-001, REQ-004, AC-1).
2. **Phase 2: Workflow engine**
   - [ ] Add the identity test and the recording-tracer test in `tests/agent/workflow/test_workflow_engine.py` (REQ-004, AC-3, AC-4).
   - [ ] Delete `_Span` and `_NoOpSpan` from `scripts/agent/workflow/workflow_engine.py`, import the shared names, repoint the `tracer` annotation and `_span_ctx()` (REQ-002, REQ-005, AC-2, AC-5).
3. **Phase 3: LLM turn runner**
   - [ ] Add the identity test and the recording-tracer test in `tests/agent/test_llm_turn_runner.py` (REQ-004, AC-3, AC-4).
   - [ ] Delete `_NoOpSpan` from `scripts/agent/llm_turn_runner.py`, import the shared class, and update the fallback (REQ-003, REQ-005, AC-2, AC-5).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Tests-section order, `uv run mypy scripts/agent/workflow scripts/agent/llm_turn_runner.py scripts/shared`, `uv run ruff check` on the same paths plus the three test files, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/generate_reference_table.py --check`, and `rg "class _NoOpSpan|class _Span" scripts` (REQ-005, AC-5; covers `scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/llm_turn_runner.py`).
   - [ ] Deployment: `scripts/` changes, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate). No `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/otel_noop.py` and `scripts/shared/otel_tracer.py` | Unit: shared tracer and no-op tests | `uv run pytest tests/shared/test_otel_tracer.py`, `uv run mypy scripts/shared`, `uv run ruff check scripts/shared` | Pass; mutation check fails the new test when the method is removed |
| `scripts/agent/workflow/workflow_engine.py` | Unit: engine tests with and without a tracer | `uv run pytest tests/agent/workflow/test_workflow_engine.py`, `uv run pytest tests/agent/workflow`, `uv run mypy scripts/agent/workflow` | Pass; no `_Span` or `_NoOpSpan` left |
| `scripts/agent/llm_turn_runner.py` | Unit: runner tests with and without a tracer | `uv run pytest tests/agent/test_llm_turn_runner.py`, `uv run pytest tests/agent`, `uv run mypy scripts/agent/llm_turn_runner.py` | Pass; shared `NoOpSpan` identity asserted |
| Architecture | Import contracts | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken |
| Whole change | Text search, reference check, gates | `rg "class _NoOpSpan\|class _Span" scripts`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py` | No match; no drift; gates pass |

## Risks
- **Risk**: mypy rejects a real OTel tracer or the engine's tests' tracer doubles against `TracerProtocol` after the annotation change → **Mitigation**: the production caller passes `Any`; `build_tracer()` already casts the SDK tracer to `TracerProtocol`; run `uv run mypy scripts/agent` and fix at the annotation (assumption A-4).
- **Risk**: Widening `SpanProtocol` with `record_exception` breaks another implementer of the protocol (a test double or a future span class) → **Mitigation**: `rg "SpanProtocol|start_as_current_span" scripts tests` finds only the shared `NoOpTracer`/`NoOpSpan` and the two removed private classes; mypy over `scripts/shared` and `tests/shared` catches any other implementer.
- **Risk**: A span name or attribute key changes during the edit and silently alters the enabled-telemetry contract → **Mitigation**: the recording-tracer tests (REQ-004, AC-4) pin the names `workflow.run`, `workflow.stage`, `final_answer` and the runner's `attributes=` mapping; the edit changes only class names and annotations.
- **Risk**: Adding tests grows `tests/agent/test_llm_turn_runner.py` or `tests/agent/workflow/test_workflow_engine.py` past a size gate → **Mitigation**: at planning time `test_llm_turn_runner.py` is 69122 B; the module-size gate (`rules/tool-gates.md` `check_module_size.py` rows) applies to `scripts/` and `tools/` files, so a test file is not gated; the procedure phase still runs `uv run python tools/run_validation_gates.py`, which would report any other size baseline.
- **Risk**: The flowrev011 item edits the same engine annotation region concurrently → **Mitigation**: that item is sequenced after this one; `tools/finalize_plan.py --stage post-freeze` reports target overlaps once it is frozen, and re-locating by `rg` before editing avoids stale line numbers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `record_exception` to the shared `NoOpSpan` and `SpanProtocol` and test it (`scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `tests/shared/test_otel_tracer.py`) | Completed | — | 20261217-221153 |  |
| 2 | Add engine tests, then delete `_Span` and `_NoOpSpan` and repoint `_span_ctx()` (`tests/agent/workflow/test_workflow_engine.py`, `scripts/agent/workflow/workflow_engine.py`) | Completed | — | 20261217-221153 |  |
| 3 | Add runner tests, then delete `_NoOpSpan` and repoint the fallback (`tests/agent/test_llm_turn_runner.py`, `scripts/agent/llm_turn_runner.py`) | Completed | — | 20261217-221153 |  |
| 4 | Verify (pytest order, mypy, ruff, lint-imports, reference check, rg) and hand off deployment of the changed `scripts/` files | Completed | — | 20261217-221153 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191450_01_scripts_shared_otel_noop.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261217-191450_02_scripts_shared_otel_tracer.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261217-191450_03_tests_shared_test_otel_tracer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-191450_05_scripts_agent_workflow_workflow_engine.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261217-191450_07_scripts_agent_llm_turn_runner.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135107_flowrev007_single-noop-span-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-201411
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `tests/shared/test_otel_tracer.py`, `tests/agent/workflow/test_workflow_engine.py`, `scripts/agent/workflow/workflow_engine.py`, `tests/agent/test_llm_turn_runner.py`, `scripts/agent/llm_turn_runner.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (add `record_exception`); Constraints (stdlib-only shared module) | `scripts/shared/otel_noop.py` | 1, 4 | AC-1 | `tests/shared/test_otel_tracer.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (add `record_exception`); Constraints (stdlib-only shared module) | `scripts/shared/otel_tracer.py` | 1, 4 | AC-1 | `tests/shared/test_otel_tracer.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (add `record_exception`); Constraints (stdlib-only shared module) | `tests/shared/test_otel_tracer.py` | 1 | AC-1, AC-4 | `tests/shared/test_otel_tracer.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (one identity test per module) and Acceptance Criteria (recording tracer test) | `tests/shared/test_otel_tracer.py` | 1 | AC-1, AC-4 | `tests/shared/test_otel_tracer.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (one identity test per module) and Acceptance Criteria (recording tracer test) | `tests/agent/workflow/test_workflow_engine.py` | 2 | AC-3, AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (delete engine `_NoOpSpan` and `_Span`, repoint `_span_ctx`); Background `workflow_engine.py:47-88,155,179-183` | `scripts/agent/workflow/workflow_engine.py` | 2, 4 | AC-2, AC-5 | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_adapter_alias_surface.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria (`rg` check) and Constraints (lint-imports 10 kept) | `scripts/agent/workflow/workflow_engine.py` | 2, 4 | AC-2, AC-5 | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_adapter_alias_surface.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (one identity test per module) and Acceptance Criteria (recording tracer test) | `tests/agent/test_llm_turn_runner.py` | 3 | AC-3, AC-4 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (delete runner `_NoOpSpan`); Background `llm_turn_runner.py:43-51,452-478` | `scripts/agent/llm_turn_runner.py` | 3, 4 | AC-2, AC-5 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria (`rg` check) and Constraints (lint-imports 10 kept) | `scripts/agent/llm_turn_runner.py` | 3, 4 | AC-2, AC-5 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191450 -->
