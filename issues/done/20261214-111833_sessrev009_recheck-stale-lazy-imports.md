# Resolve the import-cycle justification behind the session path's lazy imports

## Priority
Medium

## Summary
Three lazy imports in the session path are justified by "avoids an import cycle" comments, but the module-level import graph contains no cycle involving them. Either promote the import or remove the false justification, and for `SessionTarget` fix the underlying cause by moving the value type below the modules that need it at runtime.

## Background
The comments in question:
- `scripts/agent/bg_task_monitor.py`: `from agent.session import SessionTarget  # lazy import: avoids an import cycle` inside `current_task_target()`, while the same module already imports `SessionTarget` under `if TYPE_CHECKING:` for its return annotation.
- `scripts/agent/services/session_restore.py`: `from agent.context import ConversationState  # lazy import: avoids an import cycle` inside `_validated_history()`.
- `scripts/agent/session_persister.py`: a module-level comment "Lazy imports inside methods to avoid circular dependency at module level" sitting above the lazy `from agent.workflow.state_store import StateStore` in `_workflow_counts()`.
Method and result: parsing every module-level `agent.*` import under `scripts/` and searching for strongly connected components returns no multi-node cycle; promoting `agent.bg_task_monitor -> agent.session`, `agent.services.session_restore -> agent.context` and `agent.session_persister -> agent.workflow.state_store` each introduces none, because no module-level path leads back to the importer (Verified by repository analysis at review time).
`rules/coding.md` intentionally excludes `PLC0415` from the lint configuration, so a lazy import is not a lint finding; this issue is about the stated *reason* for it.
(Explicit in code for the comments; Verified for the graph. `Strongly implied` that the comments were true when written.)

## Problem
The comments state a constraint the codebase no longer has, and they function as a stop sign: a reader who wants to make the session dependency graph explicit is told a cycle exists and stops. Two concrete consequences:
- `SessionTarget` is a frozen value type defined in the `AgentSession` facade module, so any module that constructs one at runtime must import the facade. `bg_task_monitor` — a task-identity module — ends up depending on the session facade, and `scripts/agent/commands/session_title.py` imports both the type and the title-length constant from the same module.
- `agent.session` imports `agent.bg_task_monitor` through nothing today, but `scripts/agent/services/session_title.py` imports `agent.bg_task_monitor` at module level, so the cycle the comment fears is one import away from becoming real: the current safety is accidental, not designed.

## Reason for Change
The session-path ownership work in this batch (`sessrev003`, `sessrev006`) changes which module owns which piece of session state. Cleaning the import justifications first keeps those changes from having to re-litigate a cycle that does not exist, and moving `SessionTarget` out of the facade is the same kind of ownership move.

## Implementation Intent
Value types that several layers construct belong in the state/DTO layer, not in the facade that also opens database connections: relocate `SessionTarget` next to the other session DTOs so `agent.bg_task_monitor` can import it at module level, and `AgentSession` keeps `capture_target()` / `is_current_target()` as the behavior that produces and checks targets. For the other two lazy imports, promote them only after re-running the cycle check on the current tree; if a lazy import is kept for a real reason, state that reason instead of "avoids an import cycle".

## Target Files or Areas
- `scripts/agent/bg_task_monitor.py`
- `scripts/agent/services/session_restore.py`
- `scripts/agent/session_persister.py`
- `scripts/agent/session.py` (`SessionTarget`, title constants)
- `scripts/agent/commands/session_title.py`
- `scripts/agent/services/models.py` (candidate destination)

## Required Changes
- Relocate `SessionTarget` to the session DTO/state layer and update its import sites.
- Promote `from agent.session import SessionTarget` in `current_task_target()` to a module-level import once the relocation removes the facade dependency.
- Re-verify and then promote `from agent.context import ConversationState` in `_validated_history()`, or record the real reason it stays lazy.
- Replace the "avoid circular dependency" comment block in `scripts/agent/session_persister.py` with the actual reason for the `StateStore` lazy import, or promote it.
- Re-run the cycle check after the change and keep `lint-imports` green.

## Constraints
- `rules/coding.md` excludes `PLC0415`; do not "fix" lazy imports to satisfy a lint rule — the change must be justified by the dependency graph.
- Import cycles must be evaluated on the tree *after* each earlier issue in this batch has landed; the verified result here is a snapshot at review time.
- `SessionTarget` equality semantics (`session_id`, `generation`) and its frozen nature must not change; `is_current_target()` comparison behavior is covered by existing generation-safety tests.
- Keep the `if TYPE_CHECKING:` import in `bg_task_monitor.py` consistent with the final runtime import instead of leaving both.
- Do not promote an import that a runtime measurement shows is needed for startup cost; measure before promoting a heavy module.

## Acceptance Criteria
- No comment in the session path claims an import cycle that the current graph does not have.
- `agent.bg_task_monitor` has no runtime import of `agent.session`.
- `SessionTarget` is defined outside `scripts/agent/session.py`, and `AgentSession` still owns target capture and checking.
- The module-graph check is re-run and reported as part of the change.

## Testing Expectations
- `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py tests/agent/test_import_smoke.py tests/agent/test_session_restore.py tests/agent/workflow tests/agent/commands/test_agent_cmd_session.py` after each promotion.
- `PYTHONPATH=scripts uv run lint-imports` stays green; report which contract, if any, the promotion touches.
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` for the moved type.
- A short import-time check (`python -c "import agent.bg_task_monitor"`) to confirm no import-time failure.

## Documentation Impact
Update required: any architecture note that lists `SessionTarget` as part of the `AgentSession` facade (the generated subpackage index and `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, which describes the generation/target model) should name its new owner. Do not add an import diagram.

## Out of Scope
- The identical comment blocks in `scripts/agent/signal_handler.py` and other non-session modules; they belong to their own domains.
- Adding a `.importlinter` contract for intra-agent direction (raised in `sessrev006`).
- `SESSION_TITLE_*` constant ownership (owned by `issues/20261214-111834_sessrev010_name-title-truncation-caps.md`).

## Dependencies
- `issues/20261214-111827_sessrev003_extract-sessions-table-sql.md` — both issues move things out of `scripts/agent/session.py`; land them in one sequence to avoid touching the same import block twice.
- `issues/20261214-111830_sessrev006_move-session-stat-helpers.md` — the graph must be re-checked after that relocation.

## Unresolved Questions
- Needs confirmation: the destination module for `SessionTarget`. `agent.services.models` documents itself as importing only `agent.services.enums`, which fits a value type; a dedicated state-model module is the alternative. Confirm before moving.
- Needs confirmation: whether `ConversationState` in `_validated_history()` is kept lazy for a startup-cost reason rather than a cycle reason. Measure the import cost of `agent.context` before promoting.

## AI Implementation Instruction
Move the type, then remove the justifications; do not simply delete the comments while leaving the lazy imports in place. Promote one import at a time and run the session tests after each. Re-run the cycle check yourself rather than trusting this issue's snapshot. If a promotion reveals a real cycle, stop and report the cycle path instead of adding a new lazy import silently.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. All three comments exist, the graph claim was independently re-verified at HEAD with an AST module-level import scan (Tarjan SCC): **no multi-node cycle exists among `agent.*` module-level imports, and each of the three promotions has no back-path from its target to the importer**. Package `__init__` files (`agent`, `agent.services`) are docstring-only, so no package-initialization cycles; `uv run python -c "import agent.bg_task_monitor, agent.services.session_restore, agent.session_persister"` succeeds.

- Comments confirmed: `scripts/agent/bg_task_monitor.py:27` (`if TYPE_CHECKING: from agent.session import SessionTarget`) plus `:82` (`from agent.session import SessionTarget  # lazy import: avoids an import cycle` inside `current_task_target()`, used at `:87`); `scripts/agent/services/session_restore.py:171` (`from agent.context import ConversationState  # lazy import: avoids an import cycle` inside `_validated_history()`); `scripts/agent/session_persister.py:51-52` ("Lazy imports inside methods to avoid circular dependency at module level. / StateStore is only needed when workflow tracking is active") above the lazy `from agent.workflow.state_store import StateStore` in `_workflow_counts()` (`:216`). `rules/coding.md` PLC0415 exclusion and `signal_handler.py:54` (out-of-scope twin comment) confirmed.
- `SessionTarget` confirmed as a frozen dataclass at `scripts/agent/session.py:39-48` (`session_id`, `generation`); the facade keeps behavior at `capture_target()` (`:96-98`), `is_current_target()` (`:100`), `set_title(target=...)` (`:335`). Import sites: runtime — `bg_task_monitor.py:27`, `:82`, `commands/session_title.py:14`; tests — `tests/agent/test_orchestrator_bg_failure_threshold.py:19`, `tests/agent/commands/test_agent_cmd_session.py:26`, `tests/agent/test_orchestrator.py:26`. The "cycle one import away" claim is exact: `commands/session_title.py:9` imports `agent.bg_task_monitor` and `:14` imports `agent.session` at module level, while `session.py` imports neither.
- Destination decision (recommended): `scripts/agent/services/models.py`. Precedent: it already hosts `DeletedRow` (`:146`), which `session.py:20` imports at runtime — the edge `agent.session -> agent.services.models` already exists and is cycle-free, and `bg_task_monitor -> agent.services.models` adds no back-path. Note: `models.py`'s module docstring ("Imports only from agent.services.enums...") is already inaccurate — `:34` imports `agent.services.exceptions` — and must be corrected in the same change. The 6 import sites above should be updated to the new owner rather than keeping an `agent.session` re-export; `tests/agent/commands/test_agent_cmd_session.py:26` and `tests/agent/test_orchestrator.py:26` are shared import rows with the `sessrev003`/`sessrev004` plans, so sequence them in one order.
- Correction (StateStore promotion has a test cost the issue does not mention): `agent.workflow.__init__` re-exports `StateStore`, `workflow_engine` and `workflow_loader` (`workflow/__init__.py:14-29`), so a module-level `from agent.workflow.state_store import StateStore` initializes the whole `agent.workflow` package (including `agent.tool_preparation` via `workflow_engine.py:21`) — cycle-free but heavy. Worse, current tests patch the **string target** `agent.workflow.state_store.StateStore` (`tests/agent/test_session_persister.py:104`, `:261`), which only works while the import stays lazy inside the method; a promotion must move those patch targets to `agent.session_persister.StateStore`. Recommendation: **keep the `StateStore` lazy import** and rewrite the comment to the real reason — import-time weight of the `agent.workflow` package plus "only needed when a read group runs" — which satisfies AC without test churn. (`agent.workflow` is already loaded on every REPL start via `orchestrator.py:41`, so promotion would be startup-neutral but is still the higher-risk option.)
- `ConversationState` promotion is cost-free and recommended: `agent.context` is imported at module level by the startup path already (`startup.py:17` and 7 more), so laziness saves nothing, and `session_restore.py` already imports `agent.history` and `agent.services.*` at module level; the new edge `agent.services.session_restore -> agent.context` has no back-path (`context.py` imports `agent.session`, never back into `services.session_restore`).
- Lock to respect: `tests/agent/test_import_smoke.py` locks that `agent` exposes no component re-exports (`_REMOVED_REEXPORTS` includes `BgTaskMonitor`) and that importing a submodule must not load `agent.repl` — promotions must not add package-level re-exports. Docs: the generated rows `docs/23_agent/agent_13_reference-api-generated.md:42`, `:155` auto-regenerate with the move; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:38-40` describes the generation/target model in prose and never names `SessionTarget` or its owner module, so the issue's "should name its new owner" has no existing sentence to correct — a doc edit is optional, not required.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111833
- **Related target files**: `scripts/agent/bg_task_monitor.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/session_persister.py`, `scripts/agent/session.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/services/models.py`
