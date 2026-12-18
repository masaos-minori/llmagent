## Goal
- Type the agent package's workflow-engine and tracer injection points against the real contracts (`WorkflowEngine | None` on `Orchestrator`, `TracerProtocol | None` on the six `tracer: Any` constructors, a protocol-based return type on the runner's `_span_ctx()`) so mypy checks the constructor boundary, with no runtime behavior change.

## Priority
Medium

## Scope
- **In-Scope**: Replacing `workflow_engine: Any` in `Orchestrator.__init__()` with `WorkflowEngine | None`; replacing the six `tracer: Any` parameters (`orchestrator.py`, `workflow_engine_adapter.py`, `audit_event_emitter.py`, `conversation_state_manager.py`, `llm_turn_runner.py`, `llm_turn_executor.py`) with `TracerProtocol | None` imported from `shared.otel_tracer`; replacing the `Any` return of `LLMTurnRunner._span_ctx()` with a protocol-based union; dropping a `typing.Any` import only where it becomes unused.
- **Out-of-Scope**: Consolidating the no-op span classes and span protocol (the flowrev007 item, a sibling Plan this one follows); adding tracing to modules that store a tracer but never use it (`audit_event_emitter.py`, `conversation_state_manager.py`) or removing those parameters; changing which component constructs `WorkflowEngine`; typing `_row_to_state()` and `_classify_running_attempts()` rows (flowrev012, flowrev013); removing the adapter's `WorkflowEngineWiringError` guards; editing test files; `factory.init_tracer()` (already returns `TracerProtocol`).
- **Dependencies**: This Plan follows the flowrev007 Plan, which deletes `_Span` and repoints `WorkflowEngine.tracer` to `TracerProtocol`, so the surviving shared protocol pair exists before these annotations name it. It shares `scripts/agent/workflow_engine_adapter.py` with the flowrev009 Plan (drop dead workflow fields) and the flowrev015 Plan (correct verify-stage docs); the overlap is compatible, see Assumptions.
  - **Depends on**: plans/20261216-201411_flowrev007_single-noop-span-helper.md | phase all | the engine's `tracer` annotation and `_span_ctx()` must already name the shared `TracerProtocol`/`SpanProtocol`/`NoOpSpan` (and `_Span` be deleted) before the remaining injection points are typed against them

## Background
- `scripts/agent/orchestrator.py:83` declares `workflow_engine: Any = None`; lines 149-158 pick `workflow_engine` or build `WorkflowEngine(...)`, and line 164 passes `workflow_engine=_engine` to `WorkflowEngineAdapter`, whose `workflow_engine: WorkflowEngine` parameter (line 93, keyword-only, no default) is typed. `orchestrator.py` already imports `WorkflowEngine` at module level (line 44), and `from __future__ import annotations` is active.
- `tracer: Any = None` appears in exactly six constructors (re-verified in Step 3 with `rg "tracer: Any" scripts`): `orchestrator.py:81`, `workflow_engine_adapter.py:97`, `audit_event_emitter.py:54`, `conversation_state_manager.py:77`, `llm_turn_runner.py:67`, `llm_turn_executor.py:43`. `WorkflowEngine.tracer` is the seventh tracer parameter and is typed today as the private `_Span | None` (`workflow_engine.py:155`; the Issue's line 154 is stale by one).
- `scripts/shared/otel_tracer.py:28-49` defines `SpanProtocol` and `TracerProtocol` (`start_as_current_span(name, **kwargs: Any) -> SpanProtocol`); `build_tracer()` returns `TracerProtocol`. `scripts/agent/factory.py:30,162` already imports `TracerProtocol` and declares `init_tracer(ctx) -> TracerProtocol`, so `factory.py` is not a target. No other agent module imports either protocol.
- Tracer usage: `Orchestrator` stores the tracer and forwards it to `AuditEventEmitter`, `ConversationStateManager`, `LlmTurnExecutor`, `WorkflowEngine` and `WorkflowEngineAdapter`; `LlmTurnExecutor` forwards it to `LLMTurnRunner`; the adapter, emitter and manager only store `self._tracer`; only the runner calls it (`llm_turn_runner.py:476`, `start_as_current_span(name, attributes=attrs or None)`), and `_span_ctx()` (line 452) returns `Any`.
- `workflow_engine=` is injected only by tests (`tests/agent/workflow/test_adapter_guards.py`, `test_adapter_alias_surface.py` with `MagicMock()`, `tests/agent/test_orchestrator.py` lines 296/357/382/877); `startup_component_init.py:119-128` passes callbacks and `tracer` only. `pyproject.toml` `[tool.mypy] files = ["scripts/", "tests/eventbus", "tools"]`, so `tests/agent/` is not type-checked and the `MagicMock` injections need no change.
- `wfaudit013` added the adapter's `WorkflowEngineWiringError` None checks; they are runtime protection for duck-typed injection and stay.

## Problem
The `Any` on `Orchestrator.workflow_engine` means mypy verifies nothing about the object forwarded to the adapter, which requires `WorkflowEngine`; a future caller or a changed `WorkflowEngine.__init__` fails only at runtime, where the only defense is the adapter's guard. Six `tracer: Any` parameters accept anything, although the repository built `TracerProtocol`/`SpanProtocol` for exactly this and they are unused by the agent package. A span attribute or tracer method added later cannot be checked anywhere in the agent package, and the runner's `attributes=` call type-checks only because its tracer is `Any`.

## Reason for Change
The flowrev007 Plan leaves one span contract (`SpanProtocol`/`NoOpSpan`) and repoints the engine to it. Typing the remaining injection points in the same area is what makes that consolidation enforceable.

## Implementation Intent
- Annotate `Orchestrator.__init__(workflow_engine: WorkflowEngine | None = None)` keeping None-means-build-my-own, so `_engine` infers as `WorkflowEngine` at the adapter call.
- Annotate the six tracer parameters as `TracerProtocol | None` (import from `shared.otel_tracer`; `agent -> shared` is allowed by `.importlinter`).
- Type `LLMTurnRunner._span_ctx()` as returning `SpanProtocol | nullcontext[NoOpSpan]`, the same shape the flowrev007 Plan gives the engine's `_span_ctx()`.
- `WorkflowEngine.tracer` and `_Span` are handled by the flowrev007 Plan; this Plan adds no engine row (see Assumptions).

## Requirements
- `REQ-001`: `Orchestrator.__init__` types `workflow_engine` as `WorkflowEngine | None` (no `Any`), keeping the None-means-default behavior.
- `REQ-002`: Each of the six agent-package constructors named in Background types `tracer` as `TracerProtocol | None` imported from `shared.otel_tracer`; no `tracer: Any` remains under `scripts/agent`.
- `REQ-003`: `LLMTurnRunner._span_ctx()` returns a protocol-based type (`SpanProtocol | nullcontext[NoOpSpan]`) instead of `Any`, with its body and the `attributes=` call unchanged.
- `REQ-004`: No runtime behavior change: parameter names, order and defaults are unchanged, the adapter's `WorkflowEngineWiringError` guards stay, and no new `type: ignore` is added.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Change `tracer: Any = None` (line 67) to `tracer: TracerProtocol or None`; change `_span_ctx()` return annotation (line 461) from `Any` to the union of `SpanProtocol` and `nullcontext[NoOpSpan]`; import `TracerProtocol` and `SpanProtocol` from `shared.otel_tracer` (`NoOpSpan` is imported by the flowrev007 Plan); leave the body, `attributes=` handling and `Any` uses elsewhere (lines 263, 305, 319, 486, 535) untouched | The only module that calls the tracer; its `Any` tracer and `Any` return hide the `attributes=` call from mypy | REQ-002, REQ-003, REQ-004, AC-2, AC-3, AC-4 | `tracer: Any = None` at line 67, `_span_ctx` at 452-478 returning `Any`, tracer call at line 476, sole caller `with self._span_ctx("final_answer")` at line 489; `Any` still used by other signatures so the `typing.Any` import stays (checked in Step 3) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/llm_turn_executor.py` | Change `tracer: Any = None` (line 43) to `tracer: TracerProtocol or None`; import `TracerProtocol`; remove `Any` from the `typing` import because line 43 is its only use | Forwards the tracer to `LLMTurnRunner(tracer=self._tracer)` (line 97), which will be typed | REQ-002, REQ-004, AC-2, AC-4 | Parameter at line 43, stored at 51, forwarded at 97; `rg "\bAny\b"` shows only the import (line 12) and line 43 (checked in Step 3) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/audit_event_emitter.py` | Change `tracer: Any = None` (line 54) to `tracer: TracerProtocol or None`; import `TracerProtocol`; keep `Any` import (used by `on_first_turn` and other signatures) | One of the six untyped injection points; the tracer is stored only (`self._tracer`, line 63) | REQ-002, REQ-004, AC-2, AC-4 | Parameter at line 54, stored at 63, no span use; `Any` has 4 occurrences in the file (checked in Step 3) | `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Change `tracer: Any = None` (line 77) to `tracer: TracerProtocol or None`; import `TracerProtocol`; keep `Any` import (used by `set[asyncio.Task[Any]]` and others) | One of the six untyped injection points; stored only (line 86) | REQ-002, REQ-004, AC-2, AC-4 | Parameter at line 77, stored at 86; `Any` has 5 occurrences in the file (checked in Step 3) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Change `tracer: Any = None` (line 97) to `tracer: TracerProtocol or None`; import `TracerProtocol`; remove `Any` from the `typing` import because line 97 is its only use; leave `workflow_engine: WorkflowEngine`, the guards and every other line untouched | The adapter already types its engine; its tracer is the remaining `Any` in the constructor; it is stored only (line 108) | REQ-002, REQ-004, AC-2, AC-4 | `workflow_engine: WorkflowEngine` at line 93, `tracer: Any = None` at line 97, stored at 108; `rg "\bAny\b"` shows only line 17 and line 97 (checked in Step 3) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/orchestrator.py` | Change `workflow_engine: Any = None` (line 83) to `workflow_engine: WorkflowEngine or None` and `tracer: Any = None` (line 81) to `tracer: TracerProtocol or None`; import `TracerProtocol`; keep the `Any` import (callbacks such as `on_first_turn` use it); leave the `_engine` selection and every call unchanged | The constructor boundary: the `Any` engine hides what is forwarded to the typed adapter, and the tracer is forwarded to five typed components | REQ-001, REQ-002, REQ-004, AC-1, AC-2, AC-4 | Lines 81-83, `_engine` selection at 149-158, `workflow_engine=_engine` at 164, `WorkflowEngine` imported at line 44, `Any` used by `on_first_turn`/`on_llm_wait_start` (checked in Step 3) | `tests/agent/test_orchestrator.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/otel_tracer.py` | Defines `TracerProtocol` and `SpanProtocol`; the flowrev007 Plan adds `record_exception` to `SpanProtocol` | REQ-002, REQ-003 |
| `scripts/shared/otel_noop.py` | Defines `NoOpSpan`, used in the `_span_ctx()` return union | REQ-003 |
| `scripts/agent/workflow/workflow_engine.py` | `WorkflowEngine.__init__` (lines 150-157) and its `tracer` annotation, repointed to `TracerProtocol` by the flowrev007 Plan; evidence that no row is needed here | REQ-001, REQ-002 |
| `scripts/agent/factory.py` | `init_tracer() -> TracerProtocol` (line 162) already landed; the type that flows into `Orchestrator` | REQ-002 |
| `scripts/agent/startup_component_init.py` | The only production `Orchestrator(...)` caller (line 119); passes `tracer` from `init_tracer()` and no `workflow_engine` | REQ-001, REQ-002 |
| `tests/agent/workflow/test_adapter_alias_surface.py` | Pins the adapter's public alias surface with `MagicMock()` injection; parameter names must not change | REQ-004 |
| `.importlinter` | `agent -> shared` is permitted; the 10-contract result must stay 10 kept | REQ-002 |
| `pyproject.toml` | mypy `files` scope excludes `tests/agent`, so test stand-ins need no change | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "workflow_engine: Any" scripts` returns no match and `Orchestrator.__init__` declares `workflow_engine: WorkflowEngine | None = None`; the None-means-default tests in `tests/agent/test_orchestrator.py` still pass.
- AC-2 (REQ-002): `rg "tracer: Any" scripts/agent` returns no match, and `rg "TracerProtocol" scripts/agent` matches each of the six annotated modules.
- AC-3 (REQ-003): `LLMTurnRunner._span_ctx` has no `Any` return annotation and `uv run mypy scripts/agent scripts/shared` passes (including the `attributes=` call).
- AC-4 (REQ-004): `rg "type: ignore" scripts/agent/orchestrator.py scripts/agent/workflow_engine_adapter.py scripts/agent/llm_turn_runner.py` reports no new suppression; `tests/agent/workflow/test_adapter_guards.py` and `test_no_workflow_bypass.py` pass unchanged; `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken; ruff reports no unused `Any` import.

## Tests
- REQ-001, REQ-004: run `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_adapter_alias_surface.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_agent_factory.py` first, then `tests/agent/workflow`, then `tests/agent`; no new test file is needed because the change is annotation-only and existing tests pin the behavior (guards, alias surface, None-means-default).
- REQ-001, REQ-002: static proof: in a scratch file under the scratchpad directory (not committed), pass a non-`WorkflowEngine` object as `workflow_engine=` and a plain object as `tracer=` to `Orchestrator(...)` and confirm mypy reports both.
- REQ-003: `uv run mypy scripts/agent scripts/shared` covers the `_span_ctx()` return and the `attributes=` call.

## Documentation Impact
N/A: annotations are not quoted in `docs/23_agent/`, and `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` section 6 does not list the protocols as shared-only. `registry/manifests/agent_api.yaml` records only `init_tracer`'s signature (already `TracerProtocol`), so `uv run python tools/generate_reference_table.py --check` is expected to report no drift; it is run at validation to confirm (REQ-002).

## Assumptions
- A-1: The Issue's three Unresolved Questions carry no owner decision; its defaults apply. (1) `tracer: Any` is treated as incidental, not a deliberate decoupling: `factory.py` already imports `shared.otel_tracer`, `.importlinter` allows `agent -> shared`, and the Issue's Implementation Intent names the typing. (2) The stored-but-unused tracers in `audit_event_emitter.py` and `conversation_state_manager.py` are typed, not removed (the Issue lists their removal as a different change, Out of Scope). (3) `MagicMock` injections stay. Falsifiable: an owner statement that the agent package must not import `shared.otel_tracer` would drop REQ-002 and REQ-003 and keep only the REQ-001 row (the Issue's narrower variant, which has no open question); `rg "otel_tracer" scripts/agent` already hits `factory.py`.
- A-2: After the flowrev007 Plan lands, `WorkflowEngine.tracer` is already `TracerProtocol | None` and `_Span` is deleted, so `scripts/agent/workflow/workflow_engine.py` is a Reference File here, not a target row (the Issue lists it under Target Files and Required Changes). Falsifiable: at implementation time `rg "_Span\b" scripts/agent/workflow/workflow_engine.py` still matches, in which case the flowrev007 Plan has not landed and this Plan must wait (its `Depends on` bullet).
- A-3: `tests/agent/workflow/test_adapter_guards.py` and `test_adapter_alias_surface.py` need no edit: `tests/agent` is outside mypy `files`, the `workflow_engine=None` call targets the adapter, and `MagicMock` injection is intentional. The Issue lists both files as Target Files but its Required Changes allows keeping `MagicMock`. Falsifiable by mypy being extended to `tests/agent` and reporting them; then a test row is added.
- A-4: Path B (six target rows, over the three-file limit); no public runtime interface or schema change, since annotations only. The runner's `_span_ctx()` is private.
- A-5: Overlap judgment on `scripts/agent/workflow_engine_adapter.py`: the flowrev009 Plan deletes one line in `_activate_workflow()` (the `current_workflow_version` write, near line 309), the flowrev015 Plan edits a comment inside `verify_fn` (lines 170-171), and this Plan edits the constructor signature (line 97) and the `typing` import (line 17). No shared lines and no contradicting design: compatible, no ordering dependency (hence no `Depends on` bullet for either). Falsifiable by a diff of any of the three changes touching another's lines, or by `finalize_plan.py --stage post-freeze` naming a different overlap.
- A-6: `SpanProtocol | nullcontext[NoOpSpan]` type-checks for the runner's `with self._span_ctx(...)` (no `as` target is used) and the tracer's return `SpanProtocol`. Falsifiable by mypy rejecting it; fallback is `AbstractContextManager[SpanProtocol]`, a same-row change.
- A-7: The unused `typing.Any` import must be removed in `llm_turn_executor.py` and `workflow_engine_adapter.py` (only use is the tracer line); ruff `F401` would flag it otherwise. Falsifiable by `rg "\bAny\b"` on those files.
- A-8: Overlap judgment (Step 8b, `finalize_plan.py --stage post-freeze`): the flowrev007 Plan also targets `scripts/agent/llm_turn_runner.py`; judged a sequencing dependency already recorded as the `Depends on` bullet. Its row deletes `_NoOpSpan` and changes the fallback line, and states it leaves `tracer: Any` and the `Any` return of `_span_ctx()` for this Plan, which edits exactly those two annotations; no shared lines and no contradicting design. The three-way overlap on `scripts/agent/workflow_engine_adapter.py` (flowrev015, flowrev009, this Plan) is the compatible case in A-5. Falsifiable by the flowrev007 implementation touching the `tracer` parameter or the `_span_ctx()` return annotation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tracer: Any` is deliberate to keep the agent package free of the OTel protocol shapes (Issue Unresolved Question 1) | No owner statement; no contract forbids `agent -> shared`, and `factory.py` already imports `shared.otel_tracer` | Default A-1 applies; owner may veto at the procedure stage, reducing the Plan to the REQ-001 row | False |
| UNK-02 | Whether the emitter and the state manager are meant to start using their stored tracer, in which case the parameters stay (Issue Unresolved Question 2) | No owner statement; no span use found in either file | Default A-1 applies (type, do not remove); removal would be a separate Issue | False |
| UNK-03 | Whether `MagicMock` test injection may be replaced by protocol-conforming fakes (Issue Unresolved Question 3) | No owner statement; alias-surface test uses `MagicMock()` deliberately | Default A-3 applies (no test edit); no target row changes | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Modify | Medium | 1 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_executor.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/audit_event_emitter.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Medium | 5 | High (96% single author) | not applicable (rsynced) |

## Design
- Alternatives: (1) keep `Any` and add runtime guards (rejected, this is the status quo the Issue criticizes); (2) a new agent-local protocol (rejected, it would recreate the duplication flowrev007 removes); (3) reuse `shared.otel_tracer.TracerProtocol`/`SpanProtocol` (chosen: they exist, `build_tracer()` and `init_tracer()` already return them, and `agent -> shared` is legal).
- Phase order keeps every phase green: annotations are independent, since an `Any`-typed caller accepts a typed callee and a typed caller passing `TracerProtocol | None` to a not-yet-typed `Any` callee also checks. Order runs consumers first (runner, executor, emitter, state manager, adapter) and the boundary (`Orchestrator`) last. No release unit.
- Consumer scan: no symbol is removed or renamed, no public name or signature parameter changes (only annotations), so `tools/scan_change_consumers.py` candidates are `not affected: annotation-only`. `registry/manifests/agent_api.yaml` records only `init_tracer` (already `TracerProtocol`); `generate_reference_table.py --check` confirms.
- Predictable fallout check: module size not affected (largest, `workflow_engine_adapter.py` 18527 B and `llm_turn_runner.py` 23205 B, stay far below the 32768 B gate; a few import lines are added); skill size not affected (no covered instruction file edited); pinned counts not affected; tool inventory not affected; generated blocks not affected (see above).
- Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at planning time; `agent -> shared` is allowed and `shared` stays a leaf.
- Validation baseline (Step 5, Path B, Python targets under `scripts/`): `radon cc -n C` flags `WorkflowEngineAdapter._run_execute_stage` (C, 13) and `LLMTurnRunner.run` (C, 15), both pre-existing and untouched; `vulture --min-confidence 80` reports only `key`/`value` at `llm_turn_runner.py:46` (the `_NoOpSpan` stub the flowrev007 Plan deletes); `bandit` reports three Low `B101` asserts (`conversation_state_manager.py:150,330`, `llm_turn_runner.py:168`), pre-existing and untouched. diff-cover (`rules/toolchain.md` section 7): the added lines are annotations and imports executed at import time, covered by any test importing the modules; the 90% threshold on changed lines is met by the existing suites.

## Implementation steps
1. **Phase 1: Runner and executor**
   - [ ] In `scripts/agent/llm_turn_runner.py` type `tracer` as `TracerProtocol | None` and the `_span_ctx()` return as `SpanProtocol | nullcontext[NoOpSpan]` (REQ-002, REQ-003, REQ-004, AC-2, AC-3).
   - [ ] In `scripts/agent/llm_turn_executor.py` type `tracer` and drop the now-unused `Any` import (REQ-002, REQ-004, AC-2).
2. **Phase 2: Stored-tracer components**
   - [ ] In `scripts/agent/audit_event_emitter.py` type `tracer` as `TracerProtocol | None` (REQ-002, AC-2).
   - [ ] In `scripts/agent/conversation_state_manager.py` type `tracer` as `TracerProtocol | None` (REQ-002, AC-2).
   - [ ] In `scripts/agent/workflow_engine_adapter.py` type `tracer` and drop the now-unused `Any` import, keeping the guards (REQ-002, REQ-004, AC-2, AC-4).
3. **Phase 3: Orchestrator boundary**
   - [ ] In `scripts/agent/orchestrator.py` type `workflow_engine` as `WorkflowEngine | None` and `tracer` as `TracerProtocol | None` (REQ-001, REQ-002, AC-1, AC-2).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Tests-section order, `uv run mypy scripts/agent scripts/shared`, `uv run ruff check scripts/agent scripts/shared`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/generate_reference_table.py --check`, `rg "tracer: Any|workflow_engine: Any" scripts`, and the scratch-file static proof (REQ-001 to REQ-004; covers `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`).
   - [ ] Deployment: `scripts/` changes, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate). No `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Unit plus static typing | `uv run pytest tests/agent/test_llm_turn_runner.py`; `uv run mypy scripts/agent scripts/shared` | Pass; `_span_ctx()` has a protocol return type, no new ignore |
| `scripts/agent/llm_turn_executor.py` | Unit plus lint | `uv run pytest tests/agent`; `uv run ruff check scripts/agent` | Pass; no unused `Any` import |
| `scripts/agent/audit_event_emitter.py` | Unit | `uv run pytest tests/agent` | Pass, behavior unchanged |
| `scripts/agent/conversation_state_manager.py` | Unit | `uv run pytest tests/agent` | Pass, behavior unchanged |
| `scripts/agent/workflow_engine_adapter.py` | Unit (guards, alias surface) | `uv run pytest tests/agent/workflow/test_adapter_guards.py tests/agent/workflow/test_adapter_alias_surface.py tests/agent/workflow` | Pass; `WorkflowEngineWiringError` guards and alias surface unchanged |
| `scripts/agent/orchestrator.py` | Unit plus static proof | `uv run pytest tests/agent/test_orchestrator.py tests/agent/test_agent_factory.py`; scratch-file `uv run mypy` | Pass; mypy rejects a non-`WorkflowEngine` engine at the call site |
| Package-wide | Architecture and drift | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py` | 10 contracts kept, 0 broken; no reference drift; gates pass |

## Risks
- **Risk**: mypy newly reports errors where an `Any` tracer or engine was forwarded to a differently typed callee (for example `WorkflowEngine(tracer=tracer)` before the flowrev007 Plan lands) → **Mitigation**: the `Depends on` bullet orders this Plan after flowrev007; the Tests step runs `mypy scripts/agent scripts/shared` before the suites, and any finding is fixed in the same row without `type: ignore`.
- **Risk**: removing `Any` from the `typing` import where other uses exist, or leaving it where none do → **Mitigation**: A-7 lists the two files where it is unused; `ruff check` (F401) is part of Phase 4.
- **Risk**: the `SpanProtocol | nullcontext[NoOpSpan]` union is rejected by mypy → **Mitigation**: A-6 fallback `AbstractContextManager[SpanProtocol]` in the same row; likelihood low because the flowrev007 Plan uses the same shape for the engine.
- **Risk**: edits to `workflow_engine_adapter.py` conflict with the flowrev009 and flowrev015 Plans → **Mitigation**: A-5 (disjoint regions); the post-freeze overlap report is the check.
- **Risk**: the owner vetoes `shared.otel_tracer` use in the agent package (UNK-01) → **Mitigation**: the REQ-001 row stands alone and is independently revertable; the tracer rows are separate phases.
- **Risk**: a runtime behavior change slips in through an annotation edit → **Mitigation**: REQ-004 and AC-4 pin parameter names and order; the adapter alias-surface and guard tests run first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type the tracer and the `_span_ctx()` return in the runner, and the tracer in the executor | Completed | 20261218-110650 | 20261218-110650 | Documents 01 and 02, commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43). The runner union is the recorded shape, accepted by mypy without the A-6 fallback. |
| 2 | Type the tracer in the emitter, the state manager and the adapter | Completed | 20261218-110650 | 20261218-110650 | Documents 03, 04 and 05, commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43). The unused-import removals are limited to the two modules recorded in A-7. |
| 3 | Type `workflow_engine` and `tracer` on `Orchestrator` | Completed | 20261218-110650 | 20261218-110650 | Document 06, commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43). AC-1, AC-2 and AC-3 green, and AC-4 reports no new suppression; lint-imports 10 kept, 0 broken. |
| 4 | Run mypy, ruff, import lint, reference check and suites; hand off deployment | In Progress | 20261218-110650 | — | Validation half is complete at commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43): the Tests-section order, mypy, ruff, import lint, reference check, the rg acceptance checks and the scratch-file static proof all green; full suite 19929 passed and 1 skipped in 336.68s, diff-cover exit 0 with the 8 measurable changed lines at 100 percent. The deployment half is open pending owner confirmation: scripts/ is shared infrastructure, the deployed tree at /opt/llm is at commit 869382f0f from 2026-12-02, and the recommended option is the whole-tree deploy plus the rebuild of the 11 stale binaries. The change has no runtime effect, annotations only with future annotations keeping them unevaluated, so it reaches the agent binary as recorded source after a rebuild; the resident agent process is restarted by its owner, which is part of the same confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191533_01_scripts_agent_llm_turn_runner.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261217-191533_02_scripts_agent_llm_turn_executor.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261217-191533_03_scripts_agent_audit_event_emitter.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261217-191533_04_scripts_agent_conversation_state_manager.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261217-191533_05_scripts_agent_workflow_engine_adapter.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261217-191533_06_scripts_agent_orchestrator.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135111_flowrev011_type-workflow-engine-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-201743
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes bullet 2; six `tracer: Any` sites (re-verified by `rg`) | `scripts/agent/llm_turn_runner.py` | 1, 4 | AC-2, AC-3, AC-4 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent (`_span_ctx()` return); `scripts/agent/llm_turn_runner.py:452-478` | `scripts/agent/llm_turn_runner.py` | 1, 4 | AC-2, AC-3, AC-4 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-004 | Issue Constraints and Required Changes bullet 4 | `scripts/agent/llm_turn_runner.py` | 1, 4 | AC-2, AC-3, AC-4 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2; six `tracer: Any` sites (re-verified by `rg`) | `scripts/agent/llm_turn_executor.py` | 1, 4 | AC-2, AC-4 | `tests/agent/test_llm_turn_executor.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Required Changes bullet 4 | `scripts/agent/llm_turn_executor.py` | 1, 4 | AC-2, AC-4 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2; six `tracer: Any` sites (re-verified by `rg`) | `scripts/agent/audit_event_emitter.py` | 2, 4 | AC-2, AC-4 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Required Changes bullet 4 | `scripts/agent/audit_event_emitter.py` | 2, 4 | AC-2, AC-4 | `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2; six `tracer: Any` sites (re-verified by `rg`) | `scripts/agent/conversation_state_manager.py` | 2, 4 | AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Required Changes bullet 4 | `scripts/agent/conversation_state_manager.py` | 2, 4 | AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2; six `tracer: Any` sites (re-verified by `rg`) | `scripts/agent/workflow_engine_adapter.py` | 2, 4 | AC-2, AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Required Changes bullet 4 | `scripts/agent/workflow_engine_adapter.py` | 2, 4 | AC-2, AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Explicit in issue |
| REQ-001 | Issue Required Changes bullet 1; `scripts/agent/orchestrator.py:83`, `:164` | `scripts/agent/orchestrator.py` | 3, 4 | AC-1, AC-2, AC-4 | `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2; six `tracer: Any` sites (re-verified by `rg`) | `scripts/agent/orchestrator.py` | 3, 4 | AC-1, AC-2, AC-4 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Required Changes bullet 4 | `scripts/agent/orchestrator.py` | 3, 4 | AC-1, AC-2, AC-4 | `tests/agent/test_orchestrator.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191533 -->
