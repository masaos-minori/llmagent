# Read the stale-scan rows once instead of requerying each one

## Priority
Low

## Summary
`classify_stale_pending()` scans with a two-column SELECT, then re-reads the full row through `get_tool_call_state()` once for each resolver consultation and again after each successful UPDATE, so one turn-entry classification costs up to two extra full-row queries per stale row. `ToolCallState` is already a plain dataclass, and `reconstruct_replay_directives()` in the same module scans `SELECT *`. Select the full row in the scan and reuse it, and decide in writing whether the post-UPDATE re-read is a concurrency hedge or simply convenience.

## Background
- `scripts/agent/workflow/tool_call_state_ops.py:154-160` builds the scan:
  ```
  _STALE_SCAN_SQL = (
      "SELECT idempotency_key, state FROM tool_call_state"  # nosec B608 ...
      " WHERE task_id=? AND state IN (" + ", ".join("?" for _ in _STALE_SCAN_STATES) + ") AND created_at < ?"
  )
  ```
  It returns two columns, so the rows it yields cannot be mapped to `ToolCallState` (which has `idempotency_key`, `task_id`, `tool`, `state`, `retry_class`, `args_hash`, `created_at`, `updated_at` - `tool_call_state_ops.py:28-41`).
- `classify_stale_pending()` (lines 201-260) then issues, per stale row:
  - resolver consultation: `target_state = _resolved_target(resolver, get_tool_call_state(db, str(row["idempotency_key"])))`, with the in-code comment "The scan selects key and state only, so the resolver is given the full tool-call record through the existing helper."
  - post-UPDATE re-read: after the WHERE-guarded `UPDATE tool_call_state SET state=?, updated_at=? WHERE idempotency_key=? AND state=?` and `if cursor.rowcount == 1:`, it calls `get_tool_call_state(db, str(row["idempotency_key"]))` again and appends the result to the returned list.
- `get_tool_call_state()` (lines 291-299) runs `db.fetchall("SELECT * FROM tool_call_state WHERE idempotency_key=?")` and maps `row[0]` - `fetchall` for a single-key lookup, called in a loop.
- `reconstruct_replay_directives()` (lines 262-290), the very next function in the module and the next thing the same turn does, scans `SELECT * FROM tool_call_state WHERE task_id=? AND state='interrupted' AND retry_class='retryable' ORDER BY created_at ASC` - i.e. the module's own convention for a row-wide read is a full-column scan, mapped through `_row_to_state`.
- What the returned rows are used for: `WorkflowEngine.build_turn_control_message()` (`workflow_engine.py:206-231`) reads only `c.state` and `c.retry_class` from them (`unreplayable = [c for c in classified if c.state in NO_AUTO_RETRY_OUTCOMES or (c.state == "interrupted" and c.retry_class != "retryable")]`), while the replay directives are built by a separate query path (`_build_replay_directives()` -> `reconstruct_replay_directives()`, which re-queries the same rows it just transitioned).
- Call frequency: `build_turn_control_message()` is invoked once per turn from the adapter (`workflow_engine_adapter.py:387-393`, "Turn-entry replay detection (toolexec001 row 08)"), and the whole detection block is wrapped in `except Exception  # noqa: BLE001` so store failures degrade the turn rather than failing it.
- The resolver needs more than the scan provides: `CallStateResolver.resolve_state(row: ToolCallState)` (`tool_call_state_ops.py:47-52`) is implemented by `scripts/agent/mcp_call_recovery.py:161-172`, whose `_read()` uses `self._server_for_tool(row.tool)` and the row's identity - a full `ToolCallState` is required, which is exactly why the requery exists.
- Test surface: `tests/agent/test_mcp_call_recovery.py` calls `tool_call_state_ops.classify_stale_pending(...)` directly in eleven places, so the function's returned-row shape is behavior-pinned by tests rather than only by the engine.
(Explicit in code, Confidence: High.)

## Problem
The two-column scan is the reason the requeries exist. Because the scan refuses to read the columns the rest of the function needs, the code pays a per-row `SELECT *` to rebuild what a single wider scan would have returned, and then pays it a second time to read back a value the code already knows: the guarded UPDATE succeeded (`rowcount == 1`), so the row's state is `target_state` and its `updated_at` is the `now` the code just bound.

Two consequences follow. First, cost scales with the number of stale rows on the turn-entry path, which is the path every user turn crosses: a session with several abandoned tool calls issues 1 scan plus up to 2N single-row queries, and then `reconstruct_replay_directives()` scans the same rows a third time. Second, the intent is invisible: a reader cannot tell whether the post-UPDATE read is deliberate (detecting a concurrent writer that changed the row again between the UPDATE and the read) or just the easiest way to get a `ToolCallState` object. That distinction matters because the two readings have different guarantees - the re-read can return a state the classification did not write, while `dataclasses.replace(scanned_row, state=target_state, updated_at=now)` describes exactly the transition the guarded UPDATE claimed.

The asymmetry with the sibling function makes the oddity concrete: `reconstruct_replay_directives()` reads full rows and maps them directly, `classify_stale_pending()` reads two columns and re-queries per row. Both read the same table, in the same turn, for the same feature.

## Reason for Change
`flowrev017` is deciding the timeout window this classification consumes, and `flowrev012` types row-mapping contracts in the workflow package. Doing the read-shape change here keeps the row contract in one place: once the scan returns full rows, `_row_to_state()` (retyped by `flowrev013`) is the single mapping point for this path, and the returned-row shape is something a type can describe.

## Implementation Intent
Make the scan carry what the function needs, and reuse it:
- Widen `_STALE_SCAN_SQL` to `SELECT *` (keeping the same `WHERE` clause, the same state tuple, the same `# nosec B608` justification and its reasoning), map each scanned row through `_row_to_state()` once, and use that object for both the `source_state` decision and the resolver consultation. The resolver call then takes the already-loaded row, deleting one query per dispatched row.
- Decide and document the post-UPDATE read: either keep it as an explicit hedge with a comment stating what it detects, or replace it with `dataclasses.replace(row, state=target_state, updated_at=now)` built from the scanned row. Prefer the replacement only if the maintainer accepts that a concurrent re-transition between the UPDATE and the return is not worth a query - this is a semantic choice, not a mechanical one, so the chosen option and its reason must be recorded in the function docstring.
- Replace `fetchall(...)[0]` in `get_tool_call_state()` with the helper's single-row read if one exists on `SQLiteHelper` (`fetchone`), so the remaining single-key lookups stop pretending to be multi-row reads.

## Target Files or Areas
- `scripts/agent/workflow/tool_call_state_ops.py` (`_STALE_SCAN_SQL`, `classify_stale_pending()`, `get_tool_call_state()`)
- `scripts/agent/workflow/state_store.py` (the `classify_stale_pending` wrapper, lines 164-186; verification only)
- `scripts/agent/workflow/workflow_engine.py` (`build_turn_control_message()`, verification only)
- `tests/agent/test_mcp_call_recovery.py`, `tests/agent/workflow/test_workflow_state_store.py`

## Required Changes
- Widen the scan to full columns and map scanned rows with `_row_to_state()`.
- Remove the resolver-path requery.
- Keep or replace the post-UPDATE re-read, with the reason stated in the docstring.
- Keep the returned value the same: the rows this call transitioned, as `ToolCallState` objects, with `state` reflecting the transitioned value and `updated_at` reflecting the value written.
- Keep the guarded UPDATE statement text unchanged (`WHERE idempotency_key=? AND state=?`), and keep `db.commit()` where it is.

## Constraints
- State-transition semantics are pinned by resolved requirements quoted in this module's docstrings (`mcpdl001` REQ-009, `mcpdl004` REQ-005, REQ-004/REQ-006/AC-6): a dispatched row's resolver answer replaces `outcome_unknown` only when it is a state in `TOOL_CALL_STATES`; `in_progress` leaves the row untouched; a resolver failure never changes a row that would otherwise become `outcome_unknown`. Reusing the scanned row must preserve all three.
- The "Idempotent on re-run" property in the docstring must survive: transitions must still be attempted only for rows in the source state listed beside them, i.e. the WHERE guard is the authority, not the scanned state.
- Optimistic-lock discipline: `recover_stale_attempts()` and `classify_stale_pending()` are documented as sharing the same WHERE-guarded-UPDATE discipline (`tool_call_state_ops.py:226-229`, `state_store.py:187`); do not weaken the guard or reorder the commit.
- `NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES` (`_NO_AUTO_RETRY_STATES`) stays the only source of the no-auto-retry rule; do not restate the vocabulary here (`rules/coding.md` Shared Constants).
- `tool_call_state_ops.py` must stay config-free, as its docstring states ("The timeout value comes from the caller ... this module stays config-free"): no config import may be added while reshaping the queries.
- The `# nosec B608` justification text on `_STALE_SCAN_SQL` ("the concatenation only emits literal ? placeholders from a module-constant tuple; all values bind through the placeholders") remains accurate only if the `WHERE` clause keeps the same placeholder-built `IN (...)` list; a wider column list must not introduce any interpolated value.
- `docs/41_db/` documents the `tool_call_state` column contract; the SELECT list may enumerate columns instead of `*`, but the set of fields returned to callers must stay identical.
- Tests in `tests/agent/test_mcp_call_recovery.py` assert returned-row contents (`state`, `retry_class`, resolver-driven outcomes); they must pass unmodified if the replacement path preserves the same values.

## Acceptance Criteria
- `rg "get_tool_call_state" scripts/agent/workflow/tool_call_state_ops.py` shows no call inside `classify_stale_pending()`'s loop (the resolver path and the post-UPDATE path either reuse the scanned row or are documented as a deliberate re-read), and the scan selects the columns needed to build `ToolCallState`.
- A classification run that transitions N rows issues one scan query plus N UPDATEs (no per-row SELECT), proven by a count assertion in a test or by a documented query-count check.
- `uv run pytest tests/agent/test_mcp_call_recovery.py tests/agent/workflow/test_workflow_state_store.py` passes unmodified, including the resolver-consulation and no-auto-retry cases.
- `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow` pass, with no new suppressions (`rules/coding.md:42`).

## Testing Expectations
- Run `uv run pytest tests/agent/test_mcp_call_recovery.py` first (it drives `classify_stale_pending()` directly in eleven cases), then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Query-count proof: instrument `SQLiteHelper` (or a recording fake) in a scratch test that seeds several stale rows and confirm the classification issues one scan plus one UPDATE per transitioned row, i.e. the per-row SELECTs are gone.
- Concurrency-semantics check if the post-UPDATE re-read is kept: assert the documented behavior the re-read exists to catch, or delete the re-read and confirm the same tests stay green.
- `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`.

## Documentation Impact
`docs/41_db/db_02_architecture_and_schema-schema-reference.md` and the `tool_call_state` sections of `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` and `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:72` describe the row lifecycle and the stale-to-`interrupted` transition in behavior terms; none describes the per-row re-read, so no prose change is expected. `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` documents the turn-entry detection step - verify its wording still matches after the change (the transition semantics are unchanged, so the expected edit is none). Run the `rules/tool-gates.md` doc gates only for a document actually edited. No manifest change: `classify_stale_pending()`'s signature and return type are unchanged.

## Out of Scope
- The timeout value and its default/range (`issues/20261214-135117_flowrev017_single-pending-timeout-default.md`).
- `reconstruct_replay_directives()`'s separate scan of the same rows (the third read) - worth measuring after this change lands, and out of scope here because it is a different query with its own ordering contract (`ORDER BY created_at ASC`).
- Retyping `_row_to_state()` (`issues/20261214-135113_flowrev013_type-tool-state-rows.md`), which the new call depends on for style.
- The `NO_AUTO_RETRY` enforcement gap for `applied_audit_failed` (`NC-004`, open, owned by Plan `auditsql005`).
- Resolver lookup budgets (`McpCallRecoveryService`'s `max_lookups`) and control-client behavior.

## Dependencies
- Sequence after `issues/20261214-135113_flowrev013_type-tool-state-rows.md` and `issues/20261214-135106_flowrev006_no-retry-rule-once.md`: all three edit `tool_call_state_ops.py`; land one at a time to keep the diffs reviewable.
- Pairs with `issues/20261214-135117_flowrev017_single-pending-timeout-default.md` (the same behavior path, different statements); either order is safe.

## Unresolved Questions
- Needs confirmation: whether the post-UPDATE `get_tool_call_state()` is an intentional hedge against a concurrent writer re-transitioning the row between the guarded UPDATE and the return. The docstring's idempotency paragraph explains the UPDATE guard but never mentions the re-read (`不明`).
- Needs confirmation: whether returning `ToolCallState` objects that were read after the write is part of the contract callers rely on (for example an operator surface that must show the persisted `updated_at`), or whether a value-equivalent reconstructed object is acceptable. `tests/agent/test_mcp_call_recovery.py` compares fields, not read-time provenance.
- Needs confirmation: whether `SQLiteHelper` has a single-row read helper that preserves `row_factory=True` behavior, which `get_tool_call_state()` would then use. `scripts/db/helper.py` was inspected for `fetchall` only in this review (`fetchone` is referenced by other packages but was not verified for the workflow store's row factory).

## AI Implementation Instruction
Widen the scan, map once, and delete the per-row SELECTs. If you keep the post-UPDATE read, add the sentence that says why; if you drop it, prove with the existing tests that the returned fields are identical. Do not change the UPDATE text, the commit point, or the state vocabulary.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135119
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/mcp_call_recovery.py`, `tests/agent/test_mcp_call_recovery.py`
