# Remove the dead fields from `WorkflowState`

## Priority
Medium

## Summary
`WorkflowState` carries two fields that no production or test code ever reads: `last_session_id` has no write or read anywhere in the repository, and `current_workflow_version` is written by the adapter but never read outside test assignments. Delete both, and resolve the asymmetry the second one creates: `_activate_workflow()` sets it while `deactivate_workflow()` does not clear it.

## Background
- `scripts/agent/context.py` defines the dataclass (line numbers re-verified 2026-12-16: the two dead fields are at lines 335-336, not 332-333 as first drafted; the remaining text below keeps the original numbers for the class body, which has shifted by three lines) with its docstring "Per-session workflow runtime state; transient, not persisted. Display cache only - not the authoritative source of truth. The authoritative state is in workflow.sqlite (StateStore).". Fields: `active`, `current_task_id`, `tool_call_recorder`, `workflow_id`, `current_workflow_version` (line 332), `last_session_id` (line 333).
- `rg "last_session_id" scripts tests docs registry` returns exactly one match: the field declaration at `context.py:333`. No writer, no reader, no doc, no manifest entry.
- `rg "current_workflow_version" scripts tests docs` returns the declaration (`context.py:332`), one production write (`workflow_engine_adapter.py:309`: `ctx.workflow.current_workflow_version = self._workflow_engine.version`), and five test assignments (`tests/agent/test_orchestrator.py:497,590,689,1069,1159`, all of the form `ctx_obj.workflow.current_workflow_version = orch._workflow_def.version`). None of those six sites reads the field. The same rg over `docs/` and `registry/` returns nothing.
- `workflow_engine_adapter._activate_workflow()` (lines 302-310) writes `current_task_id`, `tool_call_recorder`, `workflow_id`, `current_workflow_version`, then `active = True`. `deactivate_workflow()` (lines 312-318) clears `active`, `current_task_id`, `tool_call_recorder`, and `workflow_id` - it leaves `current_workflow_version` set. So even if a reader existed, it would observe the previous workflow's version after a session transition.
- The other four fields have production readers: `audit_event_emitter.py:93-94` reads `ctx.workflow.current_task_id` and `ctx.workflow.workflow_id`; `tool_runner.py:232-233,277` reads `ctx.workflow.tool_call_recorder` and `ctx.workflow.current_task_id`; `orchestrator.py:247` and `services/session_transition.py:141` read `ctx.workflow.active`. Those fields are not in scope.
- The version value itself is reachable without the state field: `WorkflowEngine.version` is a documented property (`workflow_engine.py:175-177`, "The workflow definition version, exposed so callers avoid reading _wdef"), and `orchestrator._workflow_def.version` is what the tests assign from.
- `WorkflowState` is registered in `registry/manifests/agent_api.yaml:309-310` and rendered in `docs/23_agent/agent_13_reference-api-generated.md:66` as a class row with the dataclass docstring as its summary; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:194` names `WorkflowState` in its Keywords list but documents no fields.
(Explicit in code, Confidence: High.)

## Problem
The dataclass advertises itself as a "display cache", so every field should be a value some display or diagnostic path reads. Two of them are not: one has never been written since it was declared, and one is written into a cache that nobody consults. A reader maintaining `_activate_workflow()` / `deactivate_workflow()` must decide, on each visit, whether the missing clear for `current_workflow_version` is a bug - and the answer today is that it does not matter, which is exactly the kind of question dead state keeps generating.

Stale fields on a per-session state object are also a correctness hazard in the specific way this repository has been bitten before: `ctx.workflow` survives session transitions, so a field that is set on activation and never cleared will report the previous session's value at the start of the next one. A field with no reader cannot cause a wrong display today, but it is one careless read away from causing one.

## Reason for Change
The workflow-state surface was reworked by `toolstate001` (the recorder wiring quoted at `workflow_engine_adapter.py:305-306`), and the session restore path was consolidated in the recent session batch. Both passes left these two fields untouched; deleting them now is a two-line change with no behavior to preserve, and it removes the only unbalanced write in the activation/deactivation pair.

## Implementation Intent
Delete `last_session_id` and `current_workflow_version` from `WorkflowState`, delete the adapter's `ctx.workflow.current_workflow_version = ...` line, and delete the five test assignments. If the maintainer wants the version observable in diagnostics instead, the alternative is to keep the field, clear it in `deactivate_workflow()`, and consume it where the other three fields are consumed (the audit emitter reads `workflow_id` and `task_id` today) - that is a feature decision, recorded as an open question below, not something this issue should assume.

## Target Files or Areas
- `scripts/agent/context.py` (lines 335-336)
- `scripts/agent/workflow_engine_adapter.py` (line 309, and `deactivate_workflow()` if the field is kept)
- `tests/agent/test_orchestrator.py` (lines 497, 590, 689, 1069, 1159)

## Required Changes
- Remove the two field declarations from the dataclass.
- Remove the adapter's version assignment from `_activate_workflow()`.
- Remove the five test assignments; keep the surrounding assertions those tests make about the workflow definition itself.
- Keep the dataclass docstring unchanged (it describes the remaining four fields accurately).

## Constraints
- The remaining four fields (`active`, `current_task_id`, `tool_call_recorder`, `workflow_id`) and their activation/deactivation pairing must not change in this issue.
- `WorkflowState` is a dataclass with defaults; deleting trailing fields must not reorder or retype the remaining ones.
- Do not remove `WorkflowEngine.version` or `orchestrator._workflow_def`: they are used by other paths (`workflow_engine.py:175-177` is the documented accessor, and tests assert against `orch._workflow_def`).
- `registry/manifests/agent_api.yaml` and the generated reference tables list `WorkflowState` as a class, not per-field, so no manifest edit is expected; verify with `uv run python tools/generate_reference_table.py --check` rather than assuming.
- `tests/agent/test_orchestrator.py` is a large file with workflow-alias assertions nearby (`tests/agent/workflow/test_adapter_alias_surface.py` pins the adapter's public surface); do not touch alias assertions while deleting version assignments.

## Acceptance Criteria
- `rg "last_session_id|current_workflow_version" scripts tests docs registry` returns no match.
- `_activate_workflow()` and `deactivate_workflow()` set and clear exactly the same four fields.
- `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_alias_surface.py`, and the workflow suite pass unmodified apart from the deleted assignments.
- `uv run python tools/generate_reference_table.py --check` reports no drift.

## Testing Expectations
- Run `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_alias_surface.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: add a `ctx.workflow.last_session_id` read in a scratch test and confirm mypy reports the missing attribute (proves the field is gone rather than defaulted).
- `uv run mypy scripts/agent scripts/agent/workflow` and `uv run ruff check scripts/agent tests/agent/test_orchestrator.py`.

## Documentation Impact
No narrative change expected: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` lists `WorkflowState` only as a keyword and documents no fields, and the generated rows in `docs/23_agent/agent_13_reference-api-generated.md:66` carry the class summary, not field lists. Run `uv run python tools/generate_reference_table.py --check` to confirm the class-level summary is unchanged; regenerate only if it reports drift.

## Out of Scope
- Adding a diagnostics or audit read of the workflow version (a feature decision, see Unresolved Questions).
- Changing activation/deactivation pairing for the four live fields.
- Session-transition behavior of `ctx.workflow` (covered by `docs/23_agent/agent_04_01_...` and the session batch issues).
- `WorkflowState`'s `ToolCallRecorder` protocol members defined just above it (`context.py:313-317`).

## Dependencies
- Independent of `flowrev001`-`flowrev008`; it touches `context.py` and the adapter, not the workflow package modules.
- Pairs naturally with `issues/20261214-135111_flowrev011_type-workflow-engine-injection.md`, which also edits `workflow_engine_adapter.py` and the orchestrator's engine/tracer injection.

## Unresolved Questions
- Needs confirmation: whether `current_workflow_version` was written as preparation for a planned diagnostics or audit surface. The audit emitter currently reports `workflow_id` and `task_id` (`audit_event_emitter.py:93-94`) but no version, and no doc mentions reporting a workflow version. If such a surface is planned, keep the field and fix the missing clear instead of deleting it (`不明`).
- Needs confirmation: whether `last_session_id` is a leftover from the session-restore work or reserved for cross-session workflow continuity. No code, doc, or issue in this repository references it (`不明`).

## AI Implementation Instruction
Delete the two fields, the one adapter write, and the five test assignments. Do not add a replacement feature. If `generate_reference_table.py --check` reports drift after the deletion, regenerate rather than hand-editing the doc block.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135109
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`
