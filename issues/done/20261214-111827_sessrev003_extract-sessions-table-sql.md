# Move the `sessions`-table SQL out of the `AgentSession` facade

## Priority
Medium

## Summary
`AgentSession` delegates every `messages`-table access to `SessionMessageRepository` but writes the `sessions` table itself: `start()`, `set_title()`, `list_sessions()` and `delete_session()` each open a `SQLiteHelper("session", ...)` connection and inline their SQL. Move the `sessions`-table statements to the repository layer that already owns session persistence, so the facade has one data-access style.

## Background
The split is visible inside the same class: message operations go through the lazily rebound `_message_repo` (`AgentSession.save()`, `save_many()`, `replace_messages()`, `fetch_messages()`, `undo_last_turn()`, `count_messages_up_to()`, `turn_boundary()`), while the session-record operations hold raw SQL. `SessionMessageRepository` already touches the `sessions` table for the `/undo` boundary (`UPDATE sessions SET undo_floor_message_id = ...` and its reads), so the two `sessions`-table owners inside the agent layer are both session-persistence modules. The remaining `sessions`-table writers are maintenance-level (`scripts/db/maintenance.py` retention purge, `scripts/db/session_consistency.py` integrity counts) and have a different responsibility.
`plans/done/20261025-121815_sess001_repo-staleness-after-restore.md` established that the facade owns its repository binding; that decision is about the *message* repository and does not decide where `sessions`-table SQL belongs.
(Explicit in code, Confidence: High.)

## Problem
Two access styles in one class mean the rules that apply to session writes are stated twice: which statements open a write connection, which errors propagate as `sqlite3.Error`, where `SchemaMissingError` is raised, and where truncation happens before a write. `AgentSession.start()` is the only place that knows the `sessions` schema must pre-exist (its `sqlite_master` pre-flight and its `SQLITE_ERROR` fallback), and `AgentSession.set_title()` is the only place that knows the storage cap `SESSION_TITLE_STORAGE_MAX_CHARS`. A caller that needs the same guarantees — for example a future session-record repository or a maintenance repair — cannot reuse them.
`AgentSession` also documents itself as owning "all DB operations related to sessions/messages", which hides from a reader that half of them are already delegated.

## Reason for Change
The facade is the largest module in the session path and the only one mixing both styles, so every future change to session-row storage (a new column, a new retention rule) has to be found in two places. Extracting the statements is also the prerequisite for typing `list_sessions()` as a DTO instead of a dict (a separate issue), because the DTO belongs next to the SQL that produces it.

## Implementation Intent
One repository-layer owner inside the agent package holds the `sessions`-table statements: create, set title, list, delete, and the `/undo` boundary writes already living in `SessionMessageRepository`. `AgentSession` keeps session identity state (`session_id`, `generation`, degraded flag, title-pending set) and delegates every read and write. Keep `SchemaMissingError` translation and the `sqlite3.OperationalError` fallback for an unreachable schema as documented behavior of the create path (`plans/done/20261025-123145_sess002_unreachable-sqlite-error-fallback.md`).

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_message_repo.py`
- `scripts/agent/services/session_restore.py` (read-only: consumes `AgentSession.list_sessions()` indirectly through services)
- `scripts/agent/commands/cmd_session.py`
- `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/commands/test_agent_cmd_session.py`

## Required Changes
- Introduce the `sessions`-table statement owner in the agent repository layer (extend `SessionMessageRepository` or add a sibling repository module) covering create, set-title, list, and delete.
- Make `AgentSession.start()`, `set_title()`, `list_sessions()` and `delete_session()` thin delegations that keep their public contracts and return types.
- Move the schema pre-flight and the `SQLITE_ERROR` fallback into the create path of the new owner, keeping `SchemaMissingError` as the public error.
- Keep `SQLiteHelper("session", db_config=...)` store-name selection in one place.

## Constraints
- `patch("agent.session.SQLiteHelper")` is pinned by many session tests; if the facade stops importing `SQLiteHelper`, those patches must move to the new owner in the same change, and the change must be reported rather than hidden.
- `AgentSession.set_title()`'s target-staleness check (`is_current_target`) and its title-pending side effects stay on the facade: identity rules are not repository behavior.
- `delete_session()`'s "return False when not found" contract and its `ON DELETE CASCADE` assumption must not change.
- `db/maintenance.py` and `db/session_consistency.py` are a different layer and are not the destination for these statements.

## Acceptance Criteria
- No `INSERT INTO sessions`, `UPDATE sessions`, `DELETE FROM sessions` or `FROM sessions` statement remains in `scripts/agent/session.py`.
- `AgentSession` public API, return types and raised error types are unchanged.
- `SchemaMissingError` is still raised by the create path for a missing schema, with its existing test coverage intact.
- `lint-imports` still passes with no new contract violation.

## Testing Expectations
- Behavior-lock tests before the move: existing `tests/agent/test_agent_session.py` cases for `start()`, `set_title()`, `list_sessions()`, `delete_session()` and the schema-missing cases run unchanged.
- New repository-layer tests for the moved statements at their new location.
- Update the `patch("agent.session.SQLiteHelper")` call sites in the affected test modules consistently.
- `uv run pytest tests/agent`, `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Update required: `docs/23_agent/agent_09_01_data-layer-session-db.md` should state which module owns the `sessions`-table statements and that the facade holds identity state only. No new tables or SQL listings.

## Out of Scope
- Typing `list_sessions()`'s return value (separate issue).
- Retention/purge and integrity-check SQL in `scripts/db/`.
- `SessionMessageRepository`'s role-guard and insert-row consolidation (separate issue).

## Dependencies
- `issues/20261214-111827_sessrev003_extract-sessions-table-sql.md` blocks `issues/20261214-111828_sessrev004_type-list-sessions-rows.md`: the DTO should be produced by the new statement owner.
- `plans/done/20261025-123145_sess002_unreachable-sqlite-error-fallback.md` (done) records the fallback this issue must preserve.

## Unresolved Questions
- Needs confirmation: whether the new owner should be a separate module (for example `scripts/agent/session_store_repo.py`) or additional methods on `SessionMessageRepository`. The module name `SessionMessageRepository` argues for a separate owner; the existing `undo_floor_message_id` statements argue for keeping them together. Confirm with `skills/DESIGN.md` module-size guidance before choosing.
- Needs confirmation: whether `list_sessions()`'s `LEFT JOIN messages` aggregate should stay in the same owner as the single-table statements, or be reported as a query-service concern.

## AI Implementation Instruction
Move statements, do not redesign behavior: keep every public signature, return value and raised error identical. Keep identity rules (generation, target staleness, degraded flag, title-pending) on the facade. Run the session tests after each moved method, not only at the end. Do not merge the maintenance-layer SQL into the new owner. If a test patch target must move, list the moved files in the commit message.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The four inline-`sessions`-SQL sites exist exactly as claimed and the extraction is feasible; three facts materially enlarge the change surface and must be planned.

- Confirmed in `scripts/agent/session.py`: `start()` (`:278-313`, `sqlite_master` pre-flight, `SchemaMissingError`, `SQLITE_ERROR` extended-code fallback, `INSERT INTO sessions`), `set_title()` (`:343-367`, `UPDATE sessions`, truncation at `:356`), `list_sessions()` (`:369-390`, `FROM sessions s LEFT JOIN messages m ... LIMIT ?`), `delete_session()` (`:406-421`, `SELECT`/`DELETE FROM sessions`, False-when-not-found). `SessionMessageRepository` does hold `sessions`-table statements (`replace_messages` `UPDATE sessions SET undo_floor_message_id`, `capture_session_image` / `restore_session_image` / `undo_deleted_rows` / `fetch_messages` reads), as Background says. `scripts/db/maintenance.py` and `scripts/db/session_consistency.py` are the maintenance-level writers, confirmed separate.
- `plans/done/20261025-123145_sess002_unreachable-sqlite-error-fallback.md` exists (done) and its fallback is present verbatim in `start()`; `plans/done/20261025-121815_sess001_repo-staleness-after-restore.md` concern (message-repo binding) confirmed orthogonal.
- Omission 1 (test blast radius): `patch("agent.session.SQLiteHelper")` has **28 call sites across 16 test files** — `test_agent_session.py` (10), `test_regression_diagnostic_persist.py` (2), `commands/test_agent_cmd_session.py` (2), `test_orchestrator.py` (2 plus a docstring at `:3985`), and one each in `test_llm_turn_runner.py:920`, `services/test_session_title.py:161`, `services/test_session_transition.py:58`, `test_undo_db_memory_parity.py:143`, `test_regression_undo_artifact.py:139`, `test_session_memory_boundary.py:186`, `test_session_message_repo.py:535`, `test_turn_persistence.py:161`, `test_session_restore.py:681`, `test_tool_round_completion.py:343`, `test_history_compression_consistency.py:128`. Once the facade drops the import, every site must move in the same change per the Constraint; the Target Files list names only 3 of these 16 files.
- Omission 2 (public names defined in the facade): `SchemaMissingError` is **defined** in `session.py:31-33` (not imported) and imported from `agent.session` by `scripts/agent/repl_input_loop.py:26`, `tests/agent/test_agent_session.py:26`, and `tests/agent/test_repl.py:1253`. `SESSION_TITLE_STORAGE_MAX_CHARS = 32` is defined at `session.py:35` and imported from `agent.session` by `scripts/agent/commands/cmd_session.py:380` (lazy import) and `tests/agent/test_agent_session.py:24` (value pinned `== 32` at `:541`). Recommendation: define both in the new owner module and keep `agent.session` re-exporting them (facade imports the repository, same direction as today, no cycle) so every existing import site stays untouched.
- Omission 3 (the DTO already exists): `SessionRow` is already defined in `scripts/agent/services/models.py:418-427` ("One row from session.list_sessions()") with fields `session_id`, `title`, `created_at`, `is_current`, `message_count`, while `list_sessions()` still returns `list[dict]`. The Dependencies line "the DTO should be produced by the new statement owner" should read: the DTO type exists and stays in `agent/services/models.py`; the new owner produces rows that the facade converts to it in the sessrev004 step.
- Unresolved Question 1 decided (recommended): a **separate sibling module** (e.g. `scripts/agent/session_store_repo.py`) for create/set-title/list/delete. `SessionMessageRepository` is already 508 lines — extending it directly conflicts with the `skills/DESIGN.md` File Split Rule trigger ("exceeds 400 lines AND contains multiple independent responsibilities"). Deviation from the issue's Implementation Intent: the `/undo` boundary statements must **stay** in `SessionMessageRepository`, because they are interleaved inside single transactions with message writes (`replace_messages` DELETE+INSERT+UPDATE, `capture_session_image`/`restore_session_image` one `begin_immediate`, `undo_deleted_rows` one gate-and-delete transaction) and because `TurnPersistence` calls them through `session._message_repo` directly (`scripts/agent/turn_persistence.py:179`, `:266`, `capture`/`restore`/`turn_start_marker`/`delete_messages_from`). Splitting them would break AC-005 all-or-none semantics and rewire the boundary, which the Constraints put out of scope.
- Unresolved Question 2 decided (recommended): keep the `LEFT JOIN messages` aggregate in the new owner — it is one read of the `sessions` lifecycle with a row count; a separate query service adds a layer without reuse. `is_current` is a facade identity rule (`r["session_id"] == self.session_id`, `session.py:386`): the owner returns raw rows and the facade injects `is_current`.
- Confirmed: `.importlinter` contracts allow a new `agent.*` module importing `db.helper`/`db.config` (agent -> db is a permitted direction); no contract change is needed. Facade-side `logger.info` lines (`start`, `delete_session`) stay on the facade unless tests pin them at the statement site.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111827
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/commands/test_agent_cmd_session.py`
