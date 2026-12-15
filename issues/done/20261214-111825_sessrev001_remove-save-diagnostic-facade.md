# Remove the dead `save_diagnostic` facade and the store it alone serves

## Priority
Medium

## Summary
`AgentSession.save_diagnostic()` has no production caller, and it is the only user of the `DiagnosticStore` instance `AgentSession` builds in its own `__init__`. Delete the method together with that store construction and its `diagnostics_cfg` fallback, so `AgentContext.diagnostics` stays the single owner of session-diagnostic writes.

## Background
Production diagnostic writes go through the context-owned store: `LLMTurnRunner` persists the `llm_transport_error` and partial-completion diagnostics through `ctx.diagnostics.save(...)` and `ctx.diagnostics.save_partial_completion(...)`, and `SessionPersister` receives its store as a constructor parameter — `SessionTransitionService.for_context()` and the REPL/shutdown callers build one from `ctx.cfg.diagnostics`. `AgentSession`'s `self._diagnostic_store` is a second, unrelated instance.
Repository-wide search for `save_diagnostic` returns only `scripts/agent/session.py` and `tests/agent/test_agent_session.py`; the test coverage is `TestSaveDiagnosticIsolation`, which replaces `session._diagnostic_store` with a mock and asserts the mock was called.
Removing a dead facade method here has a precedent and a test convention: `AgentSession.delete_last_turn` was removed in an earlier cycle and `tests/agent/test_agent_session.py` keeps `test_delete_last_turn_absent_from_facade` as the absence guard.
(Explicit in code, Confidence: High.)

## Problem
Every `AgentSession` — including the one `AgentContext` creates with `AgentSession(db_config=...)`, where no caller passes `diagnostics_cfg` — runs `build_agent_config()` inside `__init__` and constructs a `DiagnosticStore` that nothing reads. Two `DiagnosticStore` instances exist per process, and the `REQ-001` "validated config snapshot, no per-operation `agent.toml` read" contract is implemented twice: once through the injected `ctx.cfg.diagnostics`, once through this fallback build. A reader of `AgentSession` cannot tell which store a diagnostic write goes to.

## Reason for Change
The fallback config build is a startup-time side effect (it fails closed on a malformed `[diagnostics]` table) attached to a store nobody uses. Keeping it means a future change to diagnostics configuration handling must be made in two owners, and `AgentSession` keeps a DB-touching collaborator whose purpose is invisible from the class's own API. This is maintenance risk rather than a live defect, so the change is opportunistic but cheap.

## Implementation Intent
`AgentContext.diagnostics` (or the store a caller builds from `ctx.cfg.diagnostics`) is the only owner of session-diagnostic writes; the facade that receives diagnostics persists messages only. `AgentSession` keeps no store, no diagnostics config parameter, and no config fallback. Preserve the documented isolation property the deleted test asserted — a diagnostic never enters the `messages` table — as an absence guard plus the existing `DiagnosticStore` and `LLMTurnRunner` tests, which already own that behavior.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/context.py`
- `tests/agent/test_agent_session.py`
- `docs/23_agent/agent_12_reference-api.md`

## Required Changes
- Delete `AgentSession.save_diagnostic()`.
- Delete `AgentSession._diagnostic_store`, the `diagnostics_cfg` keyword of `AgentSession.__init__`, and the `build_agent_config().diagnostics` fallback; drop the now-unused `DiagnosticStore` / `DiagnosticsConfig` / `build_agent_config` imports.
- Replace `TestSaveDiagnosticIsolation` with an absence guard in the style of `test_delete_last_turn_absent_from_facade`.
- Update the `AgentSession` Primary API line in `docs/23_agent/agent_12_reference-api.md`, and regenerate the `agent_14` index if it still lists the method.

## Constraints
- `AgentSession.__init__` is public API: confirm no caller passes `diagnostics_cfg` before removing the keyword. Verified at review time that `scripts/agent/context.py` passes `db_config` only; re-verify at implementation time.
- `SessionTransitionService.for_context()` keeps its own `DiagnosticStore` fallback for a context whose `ctx.diagnostics` is unset; that path is unrelated to this facade and must stay.
- `scripts/agent/session.py` must keep its module-level `SQLiteHelper` import name: `patch("agent.session.SQLiteHelper")` is the established test convention across the session tests.

## Acceptance Criteria
- `rg "save_diagnostic"` finds no production hit; `AgentSession` has no `_diagnostic_store` attribute and no `diagnostics_cfg` parameter.
- `AgentSession.__init__` performs no config build and no store construction.
- `docs/23_agent/agent_12_reference-api.md` and the generated index no longer list the method.
- The session-domain test suite is green.

## Testing Expectations
- Regression: the absence guard test asserting `not hasattr(AgentSession, "save_diagnostic")`.
- Existing suites must stay green without edits other than deleting the replaced isolation tests: `tests/agent/test_agent_session.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_llm_partial_completion.py`, `tests/agent/test_session_persister.py`, `tests/agent/services/test_session_transition.py`.
- `uv run pytest tests/agent -k "session or diagnostic"`, then the full suite.
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` for the removed imports.

## Documentation Impact
Update required: the `AgentSession` Primary API list in `docs/23_agent/agent_12_reference-api.md`, and any sentence describing who owns the session diagnostics store. State the ownership boundary (context owns the store, the facade does not); do not add method catalogs. Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` with `tools/generate_reference_table.py`.

## Out of Scope
- `AgentContext.diagnostics`, `DiagnosticStore` behavior, and its capacity/fail-closed policy.
- `SessionPersister`'s diagnostic read and write paths.
- The `except Exception: noqa: BLE001` best-effort diagnostic writes in `scripts/agent/llm_turn_runner.py`.

## Dependencies
- `issues/20261214-111825_sessrev001_remove-save-diagnostic-facade.md` blocks nothing; it must be re-verified after `plans/done/20261114-161816_diagstore002_diagnostic-store-fail-closed.md` (In Progress) is closed, because that plan owns `DiagnosticStore` construction sites.

## Unresolved Questions
- Needs confirmation: whether any operator-facing documentation or script calls `AgentSession.save_diagnostic()` outside the repository search scope (for example a REPL command not matched by the current symbol search). Check `scripts/agent/commands/` at implementation time.
- Needs confirmation: whether `AgentSession.__init__` keeping no `diagnostics_cfg` parameter conflicts with a documented constructor contract in `docs/23_agent/agent_09_01_data-layer-session-db.md`.

## AI Implementation Instruction
Delete the method and the collaborator behind it; do not reimplement diagnostic persistence in the facade. Keep every change inside `AgentSession` and its tests plus the two documentation rows. If a caller that passes `diagnostics_cfg` is found, stop and report instead of changing the signature. Do not touch `DiagnosticStore` or the turn-runner diagnostic paths.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The core decision stands: the facade is dead and its store is dead. One factual error and two omissions below must be carried into the plan.

- Confirmed: `AgentSession.save_diagnostic()` exists at `scripts/agent/session.py:223` and has no production caller. The only production construction site is `scripts/agent/context.py:431` (`AgentSession(db_config=self.cfg.db)`); no `scripts/agent/commands/` or REPL path calls the method (Unresolved Question 1 resolved).
- Confirmed: `__init__` runs the config fallback at `session.py:184-185` and constructs `DiagnosticStore` at `:186-187`. Imports to drop: `build_agent_config` (`:18`), `DiagnosticStore` (`:19`), and the `TYPE_CHECKING` import `DiagnosticsConfig` (`:25`). The module-level `SQLiteHelper` import (`:15`) must stay, as the Constraints state.
- Error: the claim that a repository search "returns only `scripts/agent/session.py` and `tests/agent/test_agent_session.py`" is false. `tests/agent/test_regression_diagnostic_persist.py` also calls `session.save_diagnostic()` twice in `TestSaveDiagnosticRoutesToDiagnosticsTable` (`:155-215`), patching `agent.session.SQLiteHelper`, `agent.session_message_repo.SQLiteHelper`, and `agent.diagnostic_store.SQLiteHelper`. See the target-row section below.
- Correction: "Two `DiagnosticStore` instances exist per process" understates the count. Current construction sites: `scripts/agent/orchestrator.py:91` (wired to `ctx.diagnostics` at `:94`), `scripts/agent/repl.py:83`, `scripts/agent/session.py:186`, and the conditional fallback in `scripts/agent/services/session_transition.py:97`. The issue's point (AgentSession's instance is the dead one) is unaffected.
- Confirmed: the absence-guard precedent exists — `test_delete_last_turn_absent_from_facade` at `tests/agent/test_agent_session.py:863-865`. `TestSaveDiagnosticIsolation` is at `:868-897`, both tests replacing `session._diagnostic_store` with a `MagicMock`, as described.
- Resolved: `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `agent_13_reference-api-generated.md` do not list `save_diagnostic`; the only doc listing is `docs/23_agent/agent_12_reference-api.md:182` (Primary API line). Regeneration of the `agent_13`/`agent_14` index is needed only if the docs tooling reports drift after the `agent_12` edit.
- Resolved: `docs/23_agent/agent_09_01_data-layer-session-db.md` documents the `session_diagnostics` table role (`:27-96`) but no `AgentSession` constructor contract naming `diagnostics_cfg` (Unresolved Question 2 resolved: no conflict).
- Dependency satisfied: `plans/done/20261114-161816_diagstore002_diagnostic-store-fail-closed.md` is now implemented — all 12 of its procedures sit in `implementations/done/`, commit `edc79f698` ("fix(diagstore002): make DiagnosticStore consume injected DiagnosticsConfig") landed the injection, and the current `session.py` docstring (`:172-176`) is the post-diagstore002 state. The stale "In Progress" wording in the Dependencies section no longer blocks this issue. No pending procedure references `AgentSession.save_diagnostic`.

## Facts the issue omits that a plan must treat as target rows
- `tests/agent/test_regression_diagnostic_persist.py`: the two tests in `TestSaveDiagnosticRoutesToDiagnosticsTable` (`:155-215`) call `session.save_diagnostic()` and must be deleted in the same commit, while the file's remaining `DiagnosticStore.fetch` / `session_id=None` tests (`:85-149`) stay untouched. The Testing Expectations list must include this file among the suites that legitimately change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111825
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/context.py`, `tests/agent/test_agent_session.py`, `docs/23_agent/agent_12_reference-api.md`
