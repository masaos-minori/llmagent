## Goal
- Make `classify_stale_pending()` in `scripts/agent/workflow/tool_call_state_ops.py` read each stale row once: widen the scan to the full row, map it through `_row_to_state()`, feed that object to the resolver, and delete the resolver-path `get_tool_call_state()` requery. Keep the post-UPDATE re-read as an explicitly documented hedge, and prove the new query shape with a count test.

## Priority
Low

## Scope
- **In-Scope**: Widen `_STALE_SCAN_SQL` from a two-column SELECT to `SELECT *` with an unchanged WHERE clause, state tuple and `# nosec B608` justification. Map each scanned row once with `_row_to_state()` and use the mapped object for the `source_state` decision, the resolver consultation, and the guarded UPDATE parameters. Remove the resolver-path requery. Keep the post-UPDATE `get_tool_call_state()` call and add a docstring sentence stating what it detects. Add two tests to `tests/agent/workflow/test_workflow_state_store.py`: a statement-count test and a test that pins the documented re-read behavior.
- **Out-of-Scope**: The timeout value and its default (flowrev017). `reconstruct_replay_directives()` and its separate scan. Retyping `_row_to_state()` (flowrev013). Replacing the post-UPDATE re-read with `dataclasses.replace(...)` (recorded as a possible follow-up, see Assumptions). `get_tool_call_state()` itself and any `SQLiteHelper` change (`fetchone` does not exist). The `NC-004` enforcement gap for `applied_audit_failed`. Resolver lookup budgets and control-client behavior. Any change to `_resolved_target()`, the guarded UPDATE text, the commit point, or the state vocabulary. Any `docs/` edit.
- **Dependencies**: This change must land after the flowrev013 and flowrev006 Plans, because all three edit `scripts/agent/workflow/tool_call_state_ops.py` and land one at a time (both recorded as `Depends on` bullets below). The flowrev008 Plan (delete the test-only query) edits `pending_tool_calls()` in the same file, a disjoint region, so it is a compatible overlap with no ordering requirement. The flowrev017 item (single pending-timeout default, no Plan yet) pairs with this one on the same behavior path with different statements; either order is safe, and it is named by id only.
  - **Depends on**: plans/20261216-204945_flowrev013_type-tool-state-rows.md | phase all | flowrev013 retypes `_row_to_state()` (parameter `sqlite3.Row`, ignore removed); this Plan makes `_row_to_state()` the single mapping point for the stale scan and must follow it so the new call is written against the final signature
  - **Depends on**: plans/20261216-204511_flowrev006_no-retry-rule-once.md | phase all | flowrev006 rewrites `reconstruct_replay_directives()` and the docstring of `_is_no_auto_retry()` in the same file; landing one at a time keeps the diffs reviewable

## Background
- `scripts/agent/workflow/tool_call_state_ops.py:154-160` builds `_STALE_SCAN_SQL` as `SELECT idempotency_key, state FROM tool_call_state` plus `WHERE task_id=? AND state IN (<placeholders from _STALE_SCAN_STATES>) AND created_at < ?`. The `# nosec B608` comment sits on the first literal line and says the concatenation only emits literal `?` placeholders from a module-constant tuple.
- `classify_stale_pending()` (def at line 201) iterates the two-column rows. For a dispatched row with a resolver it calls `_resolved_target(resolver, get_tool_call_state(db, str(row["idempotency_key"])))` (lines 244-247), under the comment that the scan selects key and state only. After a guarded UPDATE with `cursor.rowcount == 1` it calls `get_tool_call_state()` again and appends the result when it is not None (lines 255-258). `db.commit()` follows the loop (line 259).
- `get_tool_call_state()` (line 289) is `db.fetchall("SELECT * ... WHERE idempotency_key=?")` mapped through `_row_to_state(row[0])`. `SQLiteHelper` has only `fetchall` (`scripts/db/helper.py:593`), so no single-row helper exists and no helper change is in scope.
- `reconstruct_replay_directives()` (line 263) already scans `SELECT *` and maps rows through `_row_to_state`, so full-row scanning is the module's own convention.
- `ToolCallState` has eight fields (`idempotency_key`, `task_id`, `tool`, `state`, `retry_class`, `args_hash`, `created_at`, `updated_at`, lines 29-41). All eight columns are `NOT NULL` in `scripts/db/schema_sql.py` (the `tool_call_state` DDL), so mapping a scanned row cannot fail on a null.
- Consumers: `WorkflowEngine.build_turn_control_message()` reads only `c.state` and `c.retry_class` from the returned rows; `McpCallRecoveryService.resolve_state(row: ToolCallState)` (`scripts/agent/mcp_call_recovery.py:161`) needs a full `ToolCallState` (it uses `row.tool`); the `StateStore.classify_stale_pending` wrapper (`scripts/agent/workflow/state_store.py:164-186`) is a pass-through. The turn-entry call site is `scripts/agent/workflow_engine_adapter.py` near line 387.
- Test surface verified: `tests/agent/test_mcp_call_recovery.py` has exactly eleven direct `tool_call_state_ops.classify_stale_pending(` calls (lines 158, 181, 209, 234, 247, 259, 383, 400, 458, 491, 555). `tests/agent/workflow/test_workflow_state_store.py` drives it through the store wrapper and pins `_resolved_target(_Answering(), None) == "outcome_unknown"` at line 1199 (see Design: this keeps the `None` branch of `_resolved_target()` alive). Baseline run at the evidence revision: the two test files give 86 passed.
- Corrections to the Issue found by verification: (1) the Issue's count criterion "N rows give one scan plus N UPDATEs (no per-row SELECT)" cannot hold while the post-UPDATE re-read is kept; with the re-read kept the exact count is one scan SELECT, N UPDATEs and N re-read SELECTs, and the resolver-path SELECTs are what disappear (Assumptions A-1). (2) `_resolved_target()` still needs its `None` parameter branch because a test pins it, even though `classify_stale_pending()` will never pass `None` after this change.
(Explicit in code, Confidence: High.)

## Problem
The two-column scan is the reason the resolver-path requery exists. Each dispatched row consulted by a resolver costs a full-row `SELECT *` that a single wider scan would have returned, so the turn-entry classification, which every user turn crosses, issues 1 scan plus one extra query per resolver-consulted row plus one re-read per transitioned row. The post-UPDATE re-read is also undocumented: a reader cannot tell whether it is a deliberate guard against a concurrent writer or only the easiest way to obtain a `ToolCallState`, and the two readings give different guarantees.

## Reason for Change
The sibling `reconstruct_replay_directives()` already reads full rows and maps them through `_row_to_state()`. Once flowrev013 types `_row_to_state()`, making it the single mapping point for this path keeps the row contract in one place, and fixing the read shape now (before flowrev017 changes the timeout this function consumes) keeps the two changes reviewable separately.

## Implementation Intent
Make the scan carry what the function needs and reuse it:
- Widen `_STALE_SCAN_SQL` to `SELECT *`, leave the WHERE clause, the state tuple and the `# nosec B608` justification untouched, and map every scanned row once through `_row_to_state()`.
- Use the mapped object for the `source_state` decision, as the argument of `_resolved_target()`, and for the key and source state bound into the guarded UPDATE. The resolver call then takes the already-loaded row, deleting one query per dispatched row when a resolver is present.
- Keep the post-UPDATE `get_tool_call_state()` call and state in the docstring what it detects, so the hedge is explicit. Replacing it with `dataclasses.replace(scanned, state=target_state, updated_at=now)` is a possible follow-up and is not part of this Plan.
- Add a statement-count test and a hedge-behavior test next to the existing `classify_stale_pending` tests.

## Requirements
- `REQ-001`: Widen `_STALE_SCAN_SQL` to select the full row (keeping the WHERE clause, state tuple and `# nosec B608` justification), map each scanned row once through `_row_to_state()`, and use that object for the `source_state` decision and the guarded UPDATE parameters.
- `REQ-002`: Pass the already-mapped scanned row to `_resolved_target()` and remove the resolver-path `get_tool_call_state()` call, so no `get_tool_call_state()` call remains before the UPDATE inside the loop.
- `REQ-003`: Keep the post-UPDATE `get_tool_call_state()` re-read as an explicit hedge and add a docstring sentence to `classify_stale_pending()` stating what it detects (the persisted row after the guarded UPDATE, so a concurrent re-transition or deletion in that window is reflected or skipped, not masked by the intended state).
- `REQ-004`: Preserve behavior: the guarded UPDATE text (`WHERE idempotency_key=? AND state=?`) and `db.commit()` position stay unchanged; the returned value stays the list of transitioned rows as `ToolCallState` objects; the resolver semantics (a stored state replaces `outcome_unknown`, `in_progress` leaves the row untouched, a resolver failure never changes an `outcome_unknown` row) and the idempotent-on-re-run property are unchanged; `_resolved_target()` and `get_tool_call_state()` are not modified; no config import is added.
- `REQ-005`: Prove the new query shape and the hedge with two new tests in `tests/agent/workflow/test_workflow_state_store.py`, and keep every existing test in `tests/agent/test_mcp_call_recovery.py` and `tests/agent/workflow/test_workflow_state_store.py` passing unmodified.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | In `_STALE_SCAN_SQL` replace the column list `idempotency_key, state` with `*` and keep the rest of the statement and the `# nosec B608` comment text as is. In `classify_stale_pending()` map each scanned row with `_row_to_state()` once at the top of the loop, read `source_state` from the mapped object, pass the mapped object to `_resolved_target()` (deleting the `get_tool_call_state()` argument and the comment that justified it), and bind the mapped object's `idempotency_key` into the UPDATE parameters. Keep the post-UPDATE `get_tool_call_state()` and its `is not None` guard, and add one docstring sentence stating what that re-read detects. Do not touch the UPDATE text, `db.commit()`, `_resolved_target()`, or `get_tool_call_state()` | The two-column scan forces a per-row `SELECT *` on the resolver path; the undocumented re-read hides its intent | REQ-001, REQ-002, REQ-003, REQ-004, AC-1, AC-2, AC-3, AC-4, AC-5 | `_STALE_SCAN_SQL` at lines 154-160, `classify_stale_pending()` at lines 201-260, `_resolved_target()` at line 171, `_row_to_state()` at line 55, `get_tool_call_state()` at line 289 (checked in Step 3) | `tests/agent/test_mcp_call_recovery.py`, `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Add two tests after `test_classify_stale_pending_forwards_the_resolver` (def at line 1133) in `TestToolCallStateOps`. (1) A statement-count test: seed one `pending` row and two `dispatched` rows older than the timeout, record statements with `store._db._require_conn().set_trace_callback(...)` (reset it to `None` in a `finally`), call `store.classify_stale_pending(task.task_id, 60.0, resolver=...)` with a resolver that answers `completed` and records the keys it saw, then assert exactly one scan `SELECT` plus one re-read `SELECT` per transitioned row (4 SELECT statements for 3 rows), 3 `UPDATE tool_call_state` statements, and that the resolver saw exactly the two dispatched keys with fully populated rows. (2) A hedge test: wrap `store._db.execute` with `monkeypatch.setattr` so that right after the guarded UPDATE it also runs a second UPDATE moving the same row to `failed`, then assert the returned row's `state` is `failed` (the persisted value), documenting what the re-read detects. Existing tests stay unmodified | No test pins the statement count or the re-read behavior today; both are the plan's observable claims | REQ-005, AC-2, AC-3, AC-6 | Existing resolver tests at lines 1133-1210, seeding pattern with `store.record_tool_call` / `finalize_tool_call` / `created_at` backdating at lines 1133-1150, `execute` at `scripts/db/helper.py:559` and `fetchall` at line 593 (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/state_store.py` | `StateStore.classify_stale_pending` wrapper (lines 164-186) is a pass-through; it also opens the DB with `row_factory=True` (line 62), so scanned rows are `sqlite3.Row` | `REQ-001`, `REQ-005` |
| `scripts/agent/workflow/workflow_engine.py` | `build_turn_control_message()` reads only `state` and `retry_class` of the returned rows | `REQ-004` |
| `scripts/agent/workflow_engine_adapter.py` | Turn-entry call site (near line 387) wraps the detection in a broad `except` | `REQ-004` |
| `scripts/agent/mcp_call_recovery.py` | `resolve_state(row: ToolCallState)` (line 161) needs the full row, including `tool` | `REQ-002` |
| `tests/agent/test_mcp_call_recovery.py` | Eleven direct `classify_stale_pending` calls that must pass unmodified | `REQ-005` |
| `scripts/db/helper.py` | `execute` (line 559) and `fetchall` (line 593) define the statement surface the count test observes; no `fetchone` exists | `REQ-005` |
| `scripts/db/schema_sql.py` | `tool_call_state` DDL: all eight columns `NOT NULL`, `state` CHECK list | `REQ-001`, `REQ-005` |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Stale-pending classification paragraph (around line 383); describes behavior, not the re-read, so no edit | `REQ-004` |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): `rg -n "get_tool_call_state" scripts/agent/workflow/tool_call_state_ops.py` shows its call inside `classify_stale_pending()` only after the guarded UPDATE (the documented hedge) and none in the resolver path, and `_STALE_SCAN_SQL` selects all columns needed to build `ToolCallState`.
- AC-2 (REQ-001, REQ-002, REQ-005): For a run that transitions N rows with a resolver present, the statement-count test shows exactly one scan SELECT, N UPDATEs and N post-UPDATE re-read SELECTs, so the per-dispatched-row resolver SELECTs of the old code are gone (old code on the same seed: 6 SELECTs, new: 4). This replaces the Issue's literal "one scan plus N UPDATEs" criterion, which is unreachable while the re-read is kept (Assumptions A-1).
- AC-3 (REQ-003, REQ-005): `classify_stale_pending()`'s docstring contains a sentence stating what the post-UPDATE re-read detects, and the hedge test passes (a row re-transitioned after the guarded UPDATE is returned with its persisted state).
- AC-4 (REQ-004): The UPDATE statement text, the `db.commit()` position, the `# nosec B608` justification text, and the `_resolved_target()` and `get_tool_call_state()` bodies are byte-identical to before; the diff of `tool_call_state_ops.py` adds no import.
- AC-5 (REQ-004, REQ-005): `uv run pytest tests/agent/test_mcp_call_recovery.py tests/agent/workflow/test_workflow_state_store.py` passes with no existing test modified (baseline 86 passed; the two new tests make 88).
- AC-6 (REQ-005): `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow tests/agent/workflow/test_workflow_state_store.py` and `uv run bandit scripts/agent/workflow/tool_call_state_ops.py -c pyproject.toml` pass with no new suppression (`rules/coding.md`).

## Tests
- `REQ-001`, `REQ-002`, `REQ-004`: Run the existing suites first: `uv run pytest tests/agent/test_mcp_call_recovery.py` (eleven direct calls, resolver outcomes, `in_progress`, failures), then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`. They must pass unmodified.
- `REQ-002`, `REQ-005`: New statement-count test (see the second row of Implementation Target Files). It must fail against the pre-change code (6 SELECTs on the same seed) and pass after.
- `REQ-003`, `REQ-005`: New hedge test: a second UPDATE injected immediately after the guarded UPDATE changes the row to `failed`; the returned row must read `failed`.
- `REQ-001`, `REQ-005`: `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow tests/agent/workflow/test_workflow_state_store.py`, `uv run bandit scripts/agent/workflow/tool_call_state_ops.py -c pyproject.toml` (B608 remains skipped by the unchanged `# nosec B608` comment).

## Documentation Impact
N/A: no `docs/*.md` change. `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (stale-pending paragraph around line 383), `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` (line 79) and the generated reference `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (line 293) describe the transition and the unchanged signature `classify_stale_pending(db, task_id, timeout_seconds, resolver) -> list[ToolCallState]`; none mentions the per-row re-read (checked with `rg` in Step 3). The signature, return type and transition semantics are unchanged, so no manifest or reference regeneration is expected; REQ-004 drives that conclusion.

## Assumptions
- A-1 (adopted default for the Issue's open question on the post-UPDATE read): the re-read is kept as a documented hedge; the scan is widened and the resolver requery is removed. Consequence: the Issue's literal criterion "N transitioned rows issue one scan plus N UPDATEs" is replaced by "one scan, N UPDATEs and N re-read SELECTs, no resolver-path SELECT". Falsifiable: if the owner prefers `dataclasses.replace(scanned, state=target_state, updated_at=now)`, the hedge test and the re-read count change and a follow-up Plan is needed. That replacement is a possible follow-up only and is not part of this Plan.
- A-2: A value-equivalent reconstructed object is not required by any caller today, and the returned rows are read-after-write objects. Falsifiable: `build_turn_control_message()` reads only `state` and `retry_class` (`workflow_engine.py`), and the tests compare fields; no caller depends on read-time provenance. Keeping the re-read makes this moot for this Plan.
- A-3: The resolver now receives the row as scanned instead of re-read at consultation time. The two can differ only if another writer changed the row between the scan and the resolver call; the guarded UPDATE (`WHERE idempotency_key=? AND state=?`) remains the authority and simply affects no row in that case. Falsifiable by a test that mutates the row between scan and resolve; none is added because the guard is unchanged.
- A-4: The deleted `row is None` path of `_resolved_target()` (row vanished between scan and requery, resolved to `outcome_unknown`) becomes unreachable from `classify_stale_pending()`, because the scanned row is never None. `_resolved_target()` is deliberately left unchanged because `tests/agent/workflow/test_workflow_state_store.py` line 1199 pins `_resolved_target(_Answering(), None) == "outcome_unknown"`; narrowing its signature would modify an existing test and is a separate cleanup.
- A-5: Counting statements with `sqlite3.Connection.set_trace_callback` through `store._db._require_conn()` is acceptable test-side coupling to a private accessor. Falsifiable: if `_require_conn` is renamed, the test fails loudly at that line; the fallback is to wrap `store._db.fetchall` and `store._db.execute` with counters via `monkeypatch.setattr`.
- A-6: Overlap judgment with the flowrev013, flowrev006 and flowrev008 Plans on `scripts/agent/workflow/tool_call_state_ops.py`: flowrev013 edits the import block and `_row_to_state()` (lines 55-56), flowrev006 edits `reconstruct_replay_directives()` and the docstring of `_is_no_auto_retry()`, flowrev008 deletes `pending_tool_calls()`. This Plan edits `_STALE_SCAN_SQL` and `classify_stale_pending()` only, so regions are disjoint; the first two are recorded as `Depends on` for sequencing, flowrev008 is compatible. Line numbers in this Plan shift after any of them lands, so the procedure phase must locate code by symbol.
- A-8: Post-freeze overlap findings (Step 8b, `finalize_plan.py --stage post-freeze`), both judged compatible. (1) `scripts/agent/workflow/tool_call_state_ops.py`, also targeted by the flowrev003, flowrev008, flowrev006 and flowrev013 Plans: flowrev003 edits the guard in `finalize_tool_call()` and an import line, flowrev008 deletes `pending_tool_calls()` (and relies on `get_tool_call_state()` staying used, which the kept post-UPDATE read still guarantees), flowrev006 and flowrev013 are the recorded `Depends on` items; no region is shared with `_STALE_SCAN_SQL` or `classify_stale_pending()`. (2) `tests/agent/workflow/test_workflow_state_store.py`, also targeted by the flowrev001, flowrev002, flowrev004, flowrev006 and flowrev008 Plans: they edit imports, one patch string, the 16 `pending_tool_calls` call sites and other test additions; this Plan only adds two new methods after `test_classify_stale_pending_forwards_the_resolver` and uses no `pending_tool_calls` call or touched import, so the regions are disjoint and no further `Depends on` is needed. Line numbers shift as the others land; locate code by symbol.
- A-7: The validation quality baseline was recorded at the evidence revision: `radon cc` gives `classify_stale_pending` B (9) and `_resolved_target` B (6), all others A; `vulture --min-confidence 80` reports nothing; `bandit` reports 0 issues with 1 specifically disabled (the `# nosec B608`). The full diff-cover run (`rules/toolchain.md` section 7) was not executed this cycle; the changed `scripts/` lines are all executed by the targeted tests, and the full coverage run belongs to the implementation phase (Phase 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer wants the post-UPDATE re-read kept long term or replaced by `dataclasses.replace` (the Issue's open question, `不明`) | No document or Plan states the intent of the re-read | The conservative default is adopted (A-1); the owner decision is a possible follow-up and does not change which file or symbol any row of this Plan edits | False |
| UNK-02 | Where the `NC-004` enforcement decision for `applied_audit_failed` is tracked: the `auditsql005` Issue is archived and no open Issue or Plan owns it | Only the comment above `_STALE_REPLAYABLE_STATES` in `scripts/agent/workflow/tool_call_state_ops.py` records it | This Plan does not change the no-auto-retry membership (`_NO_AUTO_RETRY_STATES` is untouched), so it does not need the answer; the owner names the tracking item when `applied_audit_failed` becomes a `tool_call_state` member | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Low: one private SQL constant and one function; the public signature and return type are unchanged, callers are the `StateStore` wrapper and the tests | N/A | N/A | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low: two added tests in one class; no existing test touched | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two target files, no public or runtime-facing interface change, no schema change. The consumer scan is not required in its strict form (no persisted schema, public API or shared constant changes; `_STALE_SCAN_SQL` and `_row_to_state` are module-private, and `rg "_STALE_SCAN_SQL|_resolved_target|get_tool_call_state" scripts tests tools` shows `_STALE_SCAN_SQL` used only by `classify_stale_pending()`, `_resolved_target` by that function and one test, and `get_tool_call_state` by tests and the post-UPDATE read).
- Predictable fallout check: module size gate not reached (`tool_call_state_ops.py` is 12540 B against 32768 B; the change shrinks or keeps it); `tests/` has no size gate; no tool, inventory, pinned count or generated block is affected (the generated `agent_14` reference lists an unchanged signature); not affected.
- Loop shape: map first (`for scanned in map(_row_to_state, rows)` or an equivalent list comprehension), derive `source_state` from `scanned.state`, and call `_resolved_target(resolver, scanned)` only for a dispatch-stage row when a resolver is given. The branches that decide `target_state` (`interrupted` for `_STALE_REPLAYABLE_STATES`, otherwise `outcome_unknown`, then the resolver override, then `None` leaving the row untouched) are unchanged.
- Scan result type: `db.fetchall()` returns `list[Any]` and the rows are `sqlite3.Row` (store opens with `row_factory=True`), so `_row_to_state()` accepts them without a cast, before and after flowrev013.
- Hedge sentence (REQ-003) says in substance: the returned rows are re-read after the guarded UPDATE, so each reflects the persisted state and `updated_at`; a row re-transitioned by a concurrent writer after the UPDATE is returned in its new state, and a row deleted in that window is skipped. The exact wording is the implementer's, constrained to those two facts.
- The hedge test injects the concurrent write by wrapping `store._db.execute`: after delegating the guarded UPDATE it executes `UPDATE tool_call_state SET state='failed' WHERE idempotency_key=?` for the same key. `failed` is in the DDL `CHECK` list and in `TOOL_CALL_STATES`. The wrapper returns the first cursor, so `rowcount == 1` still holds.
- The count test classifies statements by their leading keyword after stripping whitespace (`SELECT` versus `UPDATE tool_call_state`), ignoring `BEGIN`, `COMMIT` and `PRAGMA` text emitted by the driver or helper.

## Implementation steps
1. **Phase 1: Widen the scan and map once**
   - [ ] Change `_STALE_SCAN_SQL` to select `*` and rewrite the loop in `classify_stale_pending()` to map each row once via `_row_to_state()` and pass it to `_resolved_target()`, deleting the resolver-path `get_tool_call_state()` call and its comment (REQ-001, REQ-002, REQ-004; `scripts/agent/workflow/tool_call_state_ops.py`)
   - [ ] Keep the post-UPDATE `get_tool_call_state()` and add the docstring sentence for the hedge (REQ-003; `scripts/agent/workflow/tool_call_state_ops.py`)
   - [ ] Run `uv run pytest tests/agent/test_mcp_call_recovery.py tests/agent/workflow/test_workflow_state_store.py`, `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow` and `uv run bandit scripts/agent/workflow/tool_call_state_ops.py -c pyproject.toml` (REQ-004; `scripts/agent/workflow/tool_call_state_ops.py`)
2. **Phase 2: Add the count and hedge tests**
   - [ ] Add the statement-count test and the hedge test after `test_classify_stale_pending_forwards_the_resolver`; confirm the count test fails against the pre-change code by running it once against a scratch copy of the pre-change module, then passes (REQ-005; `tests/agent/workflow/test_workflow_state_store.py`)
   - [ ] Run `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`, and `uv run ruff check tests/agent/workflow/test_workflow_state_store.py` (REQ-005; `tests/agent/workflow/test_workflow_state_store.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the diff-cover baseline sequence of `rules/toolchain.md` section 7 with `--fail-under=90`, `uv run python tools/run_validation_gates.py`, and confirm `rg -n "get_tool_call_state" scripts/agent/workflow/tool_call_state_ops.py` shows no resolver-path call; hand off to `skills/deploy/SKILL.md` for the `scripts/` change, whose prerequisite is that the change is committed and pushed first, and whose execution is the user's decision (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Unit: existing recovery and state-store tests, unmodified | `uv run pytest tests/agent/test_mcp_call_recovery.py tests/agent/workflow/test_workflow_state_store.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` | All pass; 86 existing tests unchanged |
| `scripts/agent/workflow/tool_call_state_ops.py` | Static: type, lint, security | `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`, `uv run bandit scripts/agent/workflow/tool_call_state_ops.py -c pyproject.toml` | Clean; B608 still disabled only by the unchanged `# nosec B608` |
| `tests/agent/workflow/test_workflow_state_store.py` | Unit: statement count (1 scan SELECT, N UPDATEs, N re-read SELECTs) and hedge behavior | `uv run pytest tests/agent/workflow/test_workflow_state_store.py -k "classify_stale_pending"` | New tests pass after the change; the count test fails on the pre-change code |
| `tests/agent/workflow/test_workflow_state_store.py` | Static: lint of the added tests | `uv run ruff check tests/agent/workflow/test_workflow_state_store.py` | Clean, no new suppression |
| Both files | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At or above 90 percent |

## Risks
- **Risk**: Keeping the re-read leaves one SELECT per transitioned row, so the saving is limited to the resolver-consulted rows → **Mitigation**: the saving is stated honestly in AC-2 and A-1; the `dataclasses.replace` follow-up is recorded for the owner to decide, and the new count test makes either outcome measurable.
- **Risk**: The resolver now sees a row that may be marginally older than a requery would give → **Mitigation**: the guarded UPDATE remains the authority (A-3); the resolver is read-only evidence and an affected-row count of zero simply omits the row.
- **Risk**: Mapping every scanned row up front raises for a malformed row that previously only failed when requeried → **Mitigation**: all eight columns are `NOT NULL` with a `CHECK` on `state`, and the turn-entry call site already degrades a store failure to a no-detection turn through its broad `except`.
- **Risk**: The count test is coupled to `_require_conn()` and to driver statement text → **Mitigation**: it classifies by leading keyword only and fails loudly on a rename; the documented fallback is wrapping `fetchall` and `execute` (A-5).
- **Risk**: Concurrent edits from the flowrev013, flowrev006 and flowrev008 Plans collide textually in `tool_call_state_ops.py` → **Mitigation**: the regions are disjoint, the first two are ordered by `Depends on`, and the procedure phase re-reads the file and locates code by symbol (A-6).
- **Risk**: The `# nosec B608` justification becomes inaccurate if the WHERE clause is edited while widening the column list → **Mitigation**: AC-4 requires the statement tail and the comment text to stay byte-identical; only the column list changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Widen the scan, map once, remove the resolver requery, document the hedge, run tests and static checks | Completed | — | 20261218-170941 |  |
| 2 | Add the statement-count test and the hedge test and run the workflow and agent suites | Completed | — | 20261218-170941 |  |
| 3 | Diff-cover, validation gates and deploy hand-off | In Progress | 20261218-170941 | — | Implementation and verification complete; deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192532_01_scripts_agent_workflow_tool_call_state_ops.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135119_flowrev019_avoid-stale-scan-requery.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-205320
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (widen scan, map once); `tool_call_state_ops.py` `_STALE_SCAN_SQL` | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 1 | AC-1, AC-4 | Existing recovery and store tests, mypy, ruff, bandit | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (remove resolver-path requery); resolver comment in `classify_stale_pending()` | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 1 | AC-1, AC-2 | Statement-count test, `test_mcp_call_recovery.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes and Unresolved Questions (document the post-UPDATE read); owner default A-1 | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 1 | AC-3 | Hedge test, docstring review | Derived from confirmed evidence |
| REQ-004 | Issue Constraints (UPDATE text, commit point, resolver semantics, config-free, nosec text) | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 1, Phase 3 | AC-4, AC-5 | Existing tests unmodified, bandit, diff review | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria and Testing Expectations (query-count proof, concurrency-semantics check) | `tests/agent/workflow/test_workflow_state_store.py` | Phase 2, Phase 3 | AC-2, AC-3, AC-5, AC-6 | New count and hedge tests, ruff, mypy | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192532 -->
