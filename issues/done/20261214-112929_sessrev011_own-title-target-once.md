# Capture the session-title target once and pass it to the write

## Priority
Medium

## Summary
`SessionTitleGen.generate()` computes a `SessionTarget` for the title flow, but `SessionTitleService._save()` re-derives the target independently when it writes the generated title. The command layer's fallback target never reaches the LLM-success write. Make the title flow capture the target once and pass it down.

## Background
`scripts/agent/commands/session_title.py` documents the rule it intends to follow: "Every write goes to the session target captured when the task was created (`current_task_target`), falling back to the live session when the task has no identity." Its body implements it as `target = current_task_target() or session.capture_target()`, then uses `target` for the title-pending flag, the fallback-title write (`session.set_title(fallback_title, target=target)`), the stale-target log, and the fallback audit record.
The success path does not use that value. It calls `SessionTitleService().generate(...)`, whose `_save()` calls `current_task_target()` again and passes the result to `AgentSession.set_title(title, target=target)`. With `target=None` — which is what happens whenever no task identity is bound — `set_title()` writes the *live* session unconditionally, because its own contract is "With no `target` the current session is written."
`AgentSession.set_title()`'s target check (`is_current_target`) and the generation/target model come from `implementations/done/20261123-094714_01_scripts_agent_session.py.md` and `implementations/done/20261123-094714_02_scripts_agent_services_session_transition.py.md`, which made `set_title` target-checked and title pending per target.
(Explicit in code, Confidence: High.)

## Problem
Two properties of the async title flow make the double acquisition observable:
- The LLM call is awaited between the two reads. When no task identity is bound, the command layer pins its pending flag and its audit record to the session captured at `capture_target()` time, while the service writes whatever session is live when the LLM responds. A `/clear new` or `/session load` completing during the LLM call writes the title into the new session while the pending flag and audit row describe the old one.
- The staleness guard is therefore asymmetric: the fallback-title write is target-checked, the LLM-generated title write is not. The service docstring claims "A stale target ... is refused by `set_title` and nothing is written", which is only true when a task identity existed.

The naming makes the same confusion easy: two modules named `session_title.py` in different packages, each importing `current_task_target` from `agent.bg_task_monitor`, each holding part of the title contract.

## Reason for Change
The generation/target staleness model exists precisely so a background task cannot write into a session that replaced the one it started in. The title path is the main user of that model, and its primary write currently bypasses it whenever the task identity is absent. Passing one captured target is also the smaller edit that the prompt-cap rename (`sessrev010`) depends on.

## Implementation Intent
One owner captures the target for a title flow and every step of that flow — pending flag, generation, persistence, fallback, audit, logging — receives the same value. `SessionTitleService` should not decide which session to write; it should report what it wants written to the layer that owns the target. Keep `AgentSession.set_title()`'s target semantics unchanged: the facade still refuses stale targets, and an explicitly absent target still means "the live session".

## Target Files or Areas
- `scripts/agent/commands/session_title.py`
- `scripts/agent/services/session_title.py`
- `scripts/agent/session.py` (read-only: `set_title` semantics must stay)
- `tests/agent/services/test_session_title.py`, `tests/agent/commands/test_agent_cmd_session.py`

## Required Changes
- Pass the captured target from `SessionTitleGen.generate()` into `SessionTitleService.generate()`, and have `_save()` use the passed target instead of calling `current_task_target()` itself.
- State what "no target" means on the service boundary, so the fallback to the live session is an explicit decision rather than a `None` default.
- Decide whether `SessionTitleService` may still be called without a target (for example a direct service caller in the future) and record the decision in the method docstrings.

## Constraints
- `AgentSession.set_title()`'s target-check behavior, its `set_title_pending` side effects, and its return-value contract must not change; they are covered by the generation-safety tests.
- Do not move `current_task_target()` out of `agent.bg_task_monitor`; the task-identity contract belongs there (`issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md` covers what `bg_task_monitor` imports, not who calls it).
- The fallback audit record's key set (`session_id`, `generation`, `error_code`) must stay as it is.
- Do not change title length caps here (`sessrev010`, and the closed decision in `plans/done/20261019-215053_plan.md`).

## Acceptance Criteria
- `rg "current_task_target" scripts/agent/services/session_title.py` reports no hit; the target enters the service as a parameter.
- The LLM-success write and the fallback write are checked against the same target value within one title flow.
- A test proves the pending flag, the persisted title, and the audit record name the same session in a flow whose session changed mid-call, or proves that the write is refused when it would not.
- The two `session_title.py` modules' docstrings state which one owns target capture and which one owns generation and persistence.

## Testing Expectations
- New regression test in `tests/agent/services/test_session_title.py`: simulate a target captured at flow start and a changed live session at write time, and assert the title write is refused (or goes to the captured session, per the decided semantics) consistently with the pending flag.
- `tests/agent/commands/test_agent_cmd_session.py` title-generation and fallback tests stay green, including the stale-target log assertions.
- `uv run pytest tests/agent/services/test_session_title.py tests/agent/commands/test_agent_cmd_session.py`, then `uv run pytest tests/agent`; `uv run ruff check scripts/agent`; `uv run mypy scripts/agent`.

## Documentation Impact
Update required: the session-title flow description in the agent_07 slash-command chapter should state that one captured target governs every write in a title flow. No new tables or signature listings.

## Out of Scope
- `AgentSession.set_title()`'s semantics and its truncation.
- Task-identity binding in `agent.bg_task_monitor` and the `SessionTarget` module location (`sessrev009`).
- Title prompt content and its input cap (`sessrev010`).
- Session-title audit record schema.

## Dependencies
- `issues/20261214-111834_sessrev010_name-title-truncation-caps.md` (blocks this issue: land the prompt-cap rename first, so only one change rewrites `SessionTitleService.generate()`).

## Unresolved Questions
- Needs confirmation: whether a title flow can legitimately run with no task identity in production, or whether `capture_target()` is always the intended target there. Inspect how `/session load` and the first-turn title task bind identity before choosing between "always require a target" and "keep an explicit live-session fallback".
- Needs confirmation: whether writing the generated title into the *new* live session is a desired behavior for any existing flow (for example a title generated after a manual session switch). Confirm with the owner of the generation/target model before changing it to a refusal.

## AI Implementation Instruction
Change the plumbing only: capture once, pass down, keep every public behavior of `AgentSession.set_title()`. Write the failing test first for the mid-flow session change. If the intended semantics for the no-identity case cannot be confirmed, implement the explicit parameter with a documented live-session fallback and record the open question instead of changing behavior silently.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The double acquisition is exactly as described, but the Problem section's production severity is overstated: today **every production title flow has a task identity bound**, so the live-session write it fears is currently reachable only from direct service calls. The plan should fix the plumbing as designed and record this scope fact.

- Confirmed: `commands/session_title.py::SessionTitleGen.generate()` captures `target = current_task_target() or session.capture_target()` (`:86`) and uses it for `set_title_pending(True, target.session_id)` (`:87`), the fallback write `set_title(fallback_title, target=target)` (`:99`), the stale-target log (`:92-96`), and `_emit_fallback_audit(target, ...)` (`:46-69`, audit keys `generation` + `session_id` confirmed at `:60-65`). `services/session_title.py::_save()` re-derives `current_task_target()` independently (`:35`) and calls `set_title(title, target=target)` (`:36`); the docstring "A stale target ... is refused by set_title and nothing is written" (`:31-32`) is indeed only true when the re-read returned non-`None`. `AgentSession.set_title()` semantics confirmed: `target is not None and not is_current_target(target)` -> clear pending + return False (`scripts/agent/session.py:345-347`); `None` target writes the live session (`:348-352`). Origin procedures `implementations/done/20261123-094714_01_scripts_agent_session.py.md` and `_02_..._session_transition.py.md` exist.
- Identity binding resolved (Unresolved Question 1): the only production entry is the first-turn path — `startup_component_init.py:124` wires `on_first_turn=self._cmds._generate_session_title` (via `orchestrator.py:114`, `:122`), and `conversation_state_manager.py:131-145` binds `new_task_identity(_FIRST_TURN_TASK_TYPE, target.session_id, target.generation)` around the `asyncio.create_task(self._on_first_turn(line))` call, so the task copies the identity and **both** `current_task_target()` reads return the same bound target inside one production title flow. `/session load` and `/clear new` do not run the title flow; after `/clear new` the next first turn rebinds identity to the new session. Consequence: today a mid-flow session switch causes the service write to be **refused** (checked), not misdirected; the unfalsifiable-by-design hazard is that the two reads agree only because they read the same contextvar, and any direct `SessionTitleService` caller (the shape pinned by `test_generate_success_returns_title` `:118`: `set_title(title, target=None)` -> live write) bypasses the guard silently.
- Pinned tests confirmed: `tests/agent/services/test_session_title.py` staleness trio (`:175`, `:193`, `:215` — bound-target refusals) and the `target=None` live-write pin (`:118`); `tests/agent/commands/test_agent_cmd_session.py` `test_fallback_title_goes_to_the_captured_target_not_the_current_session` (`:698`), `test_stale_fallback_write_is_not_audited` (`:748`), `test_audit_and_warning_carry_no_title_text_and_no_raw_reason` (`:722`). No existing test exercises the mid-flow switch through the real `generate()` chain — the new regression test in Testing Expectations is genuinely new coverage.
- Unresolved Question 2 decided (recommended): no production flow depends on the `None`-target live write; make the target **required** on the service boundary — `SessionTitleService.generate(ctx, first_input, *, target: SessionTarget)` with `_save(ctx, title, target)`, no default — and state in both docstrings that the service never resolves which session to write; the command layer remains the sole capture owner (`current_task_target() or capture_target()`). Update `test_generate_success_returns_title` (`:118`) to pass the target explicitly. This converts the latent hole into a static impossibility and matches the Implementation Intent; the alternative (keep an `Optional` target with a documented live-session fallback) preserves a path no production caller uses. `AC-46` is then mechanical: the `agent.bg_task_monitor` import at `services/session_title.py:14` disappears.
- Correction (doc chapter): as recorded in `sessrev010`, `agent_07_07` has no title-generation flow description (only the `/session rename` row at `:60`); the target-flow sentence to amend is `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:40` ("carries the target captured when it was created") — extend it to state one captured target governs every write in a title flow, with the fallback table at `:74-82` unchanged unless wording conflicts.
- Dependency confirmed both ways: `sessrev010` lands first (same `generate()` body, `:60` prompt line; shared rows `services/session_title.py` and `tests/agent/services/test_session_title.py`); `sessrev009` owns the `SessionTarget` module location — if `sessrev009` lands first, both title modules update their imports in that step and this change must use the new owner path.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-112929
- **Related target files**: `scripts/agent/commands/session_title.py`, `scripts/agent/services/session_title.py`, `scripts/agent/session.py`, `tests/agent/services/test_session_title.py`, `tests/agent/commands/test_agent_cmd_session.py`
