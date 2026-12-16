## Goal

- Delete the dead diagnostic facade: remove `save_diagnostic()` (`scripts/agent/session.py:223-232`), the `diagnostics_cfg` parameter (`:167`), the `build_agent_config()` fallback (`:184-185`), the `DiagnosticStore` construction (`:186-188`) and its `__init__` docstring paragraphs (`:172-176`), and the three now-unused imports `build_agent_config` (`:18`), `DiagnosticStore` (`:19`), and the `TYPE_CHECKING` `DiagnosticsConfig` (`:25`) (REQ-001, REQ-002).

## Scope

**Release unit**: facade deletion with its test replacement

## Assumptions

- Verified at HEAD 146f02001 (418 lines): `__init__` spans `:163-188` (`diagnostics_cfg` keyword `:167`, fallback `:184-185`, construction `:186-188`); `save_diagnostic` is `:223-232` (warn-and-return on `session_id is None`, else `self._diagnostic_store.save(self.session_id, kind="llm_transport_error", ...)`); the import block is `:10-26` with `SQLiteHelper` at `:15` and the `TYPE_CHECKING` block at `:24-26`.
- The `sessrev009` procedure (pass 20261216-051735) edits the same import block (`SessionTarget` move, `dataclass` import removal at `:11`); this file lands after it (Plan `Depends on` bullet), so locate the three deleted imports by name, not by line number.
- `scripts/agent/context.py:431` (`AgentSession(db_config=self.cfg.db)`) is the only production construction site and passes no `diagnostics_cfg`; if the REQ-003 scan at Plan step 1 finds any caller passing the keyword, stop and report (Issue stop condition).
- Re-verified at execution time 2026-12-16 (HEAD 9c094999f, post-`sessrev011` closeout): the `sessrev009`/`sessrev013` edits shifted the file -13 lines (405 lines now) - `SQLiteHelper` `:14`, `build_agent_config` `:17`, `DiagnosticStore` `:18`, the `TYPE_CHECKING` block `:23-26` (`DiagnosticsConfig` `:24`, keep `ConversationState` `:25`); `__init__` spans `:150-175` (`diagnostics_cfg` keyword `:154`, docstring paragraphs `:159-163`, fallback `:171-172`, construction `:173-175`); `save_diagnostic` is `:210-219`. The REQ-003 scan re-ran clean: `scripts/agent/context.py:431` (`AgentSession(db_config=self.cfg.db)`) is still the sole production construction site and no `AgentSession(` call passes `diagnostics_cfg`.
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 combines phases 2 and 3 (production deletion plus the facade-test replacement) so the suite is green at every commit; commit 2 (phase 4) is the doc edit. Phase 1 is the baseline capture plus the REQ-003 stop-condition scan, phase 5 the gate run.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the four target files, the sole production `AgentSession` construction site is `scripts/agent/context.py:431` (no `diagnostics_cfg`), and the three live `DiagnosticStore` sites (`scripts/agent/orchestrator.py:91`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:97`) are absent from this Plan's diff.

## Design decisions

- Delete the store, do not repurpose it (Plan Design decision 1): keeping `diagnostics_cfg` for future callers would keep a second, invisible owner of the diagstore002 injection contract; delegating to `ctx.diagnostics` would give `AgentSession` an upward dependency on `AgentContext`, which the import-layer contract forbids.
- The module-level `SQLiteHelper` import at `:15` stays untouched even though it sits next to the three deleted imports (Plan Design decision 3): `patch("agent.session.SQLiteHelper")` is the established convention across the session tests (AC-1 checks the name survives).
- Removing the fallback deletes a startup-time `build_agent_config()` side effect (fail-closed on a malformed `[diagnostics]` table) from a path nothing reads; live paths inject `ctx.cfg.diagnostics` (diagstore002, closed).

## Alternatives considered

- Keep `save_diagnostic` as a thin delegate to a constructor-injected store: rejected - it recreates the facade the Issue removes (Plan Design decision 1).
- Consolidate the import block during the edit: rejected - gratuitous reshuffling collides with the `sessrev009` edits on the same block (Plan Design decision 3).

## Implementation

### Target file
`scripts/agent/session.py`

### Procedure

1. Land in commit 1 together with the phase-3 test edits (Release unit 1): delete `save_diagnostic()`, the `diagnostics_cfg` keyword, the fallback branch and construction (`:184-188`), the `:172-176` docstring paragraphs (the remaining `__init__` docstring keeps its first sentence), and the `:18`, `:19`, `:25` imports.
2. Leave `:15` `SQLiteHelper`, `agent.services.models`, `agent.session_message_repo`, `agent.turn_persistence`, and the `TYPE_CHECKING` `ConversationState` import byte-identical.

### Method

- Pure deletion: no signature is rewritten and no behavior is added; `AgentSession.__init__` loses a public keyword with zero callers (REQ-003).

### Details

- The `agent.session -> agent.config_builders`, `agent.session -> agent.diagnostic_store` and type-only `agent.session -> agent.config_dataclasses` edges disappear (`:18-19`, `:25`); `PYTHONPATH=scripts uv run lint-imports` expects "Contracts: 10 kept, 0 broken" with fewer edges (report the result).

## Compatibility considerations

- Live `DiagnosticStore` sites `scripts/agent/orchestrator.py:91` (wired to `ctx.diagnostics` at `:94`), `scripts/agent/repl.py:83`, and `scripts/agent/services/session_transition.py:96-100` (`for_context()` fallback) stay byte-identical (AC-6, REQ-007).
- No scripts/ consumer of `save_diagnostic` exists (Plan consumer scan).

## Security considerations

- Removes a dead write path that could have inserted `session_diagnostics` rows outside the context-owned store; no new surface.

## Rollback considerations

- Commit 1 reverts as one unit (production deletion plus its test replacement); phase 2 alone would leave test files calling a deleted method.

## Validation plan

- `rg "save_diagnostic" scripts/ tests/`: no match after commit 1 (AC-1).
- `rg -n "diagnostics_cfg|_diagnostic_store|build_agent_config|DiagnosticStore|DiagnosticsConfig" scripts/agent/session.py`: no match (AC-1).
- `rg -n "SQLiteHelper" scripts/agent/session.py`: the module-level import is present (AC-1).
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent`: green with the three imports removed (AC-2).

## Completion criteria

- `AgentSession` persists messages only; `AgentContext.diagnostics` (or a caller-built store from `ctx.cfg.diagnostics`) is the single owner of session-diagnostic writes (REQ-001, REQ-002; AC-1, AC-2).

## Out of Scope

- `AgentContext.diagnostics` and `DiagnosticStore` behavior, capacity, and fail-closed policy; `SessionPersister`'s diagnostic paths; the `llm_turn_runner.py` best-effort writes; `context.py` (read, not edited).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the facade method, the store half of __init__, the docstring paragraphs, and the three imports in commit 1 | Completed | — | 2026-12-16 | REQ-001, REQ-002; commit 7656f735a; Plan step 2 |
| 2 | Run the AC-1 greps and the static gates for this file | Completed | — | 2026-12-16 | AC-1 greps + ruff/mypy; lint-imports 10 kept 0 broken |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261214-111825_sessrev001_remove-save-diagnostic-facade.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-183513_sessrev001_remove-save-diagnostic-facade.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-060700
- **Related target files**: `scripts/agent/session.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 9c094999f (post-`sessrev011` closeout): -13-line shift recorded (annotation bullet) - `SQLiteHelper` `:14`, `build_agent_config` `:17`, `DiagnosticStore` `:18`, `TYPE_CHECKING` block `:23-26` (`DiagnosticsConfig` `:24`, `ConversationState` `:25` kept), `__init__` `:150-175`, `diagnostics_cfg` `:154`, docstring paragraphs `:159-163`, fallback `:171-172`, construction `:173-175`, `save_diagnostic` `:210-219`. The REQ-003 scan re-ran clean: `scripts/agent/context.py:431` is still the sole production construction site and no `AgentSession(` call passes `diagnostics_cfg` (stop condition not triggered).
- Executed in commit 7656f735a: the method, the keyword, the fallback, the construction, and the `:159-163` paragraphs deleted (the remaining `__init__` docstring is the first sentence on one line); the `:17`, `:18`, `:24` imports deleted; `SQLiteHelper` and every other import byte-identical (Procedure step 2).
- Gates in the commit: AC-1 - `rg save_diagnostic scripts/ tests/` has zero `scripts/` matches and only the guard test's three lines in `tests/` (the AC's intent is the facade call/definition gone; the REQ-004 guard necessarily names the method); `rg -n "diagnostics_cfg|_diagnostic_store|build_agent_config|DiagnosticStore|DiagnosticsConfig" scripts/agent/session.py` empty; `SQLiteHelper` present at `:14`; ruff and mypy green; `lint-imports` "Contracts: 10 kept, 0 broken" with the `config_builders` / `diagnostic_store` / type-only `config_dataclasses` edges removed from `agent.session`; AC-6 paths byte-identical. Full gates Pass at base 9c094999f (hidden runtime-arg gates run standalone: `check_docs_consistency --domain agent` clean, `check_module_size` ALL OK).
