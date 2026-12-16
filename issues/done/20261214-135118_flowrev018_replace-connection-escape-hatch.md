# Replace the `get_connection()` escape hatch with the interrupt capability it is used for

## Priority
Low

## Summary
`StateStore.get_connection()` hands out the store's write-capable `SQLiteHelper`, and its docstring tells callers to use it "when necessary". Its only production use is `repl.py` registering the workflow store with the shutdown coordinator, and the coordinator calls exactly one method on the object it receives: `interrupt_when()`. Replace the general DB handle with that one capability on the `StateStore`, and the escape hatch disappears; the twenty test references (in eight files) that use it for row inspection or patching then need a decision about how white-box assertions reach the database.

## Background
- `scripts/agent/workflow/state_store.py:69-76`: `def get_connection(self) -> SQLiteHelper:` with the docstring "Return the underlying SQLiteHelper connection. Used by external callers that need direct DB access for queries not covered by the StateStore CRUD API. Prefer using StateStore methods when possible; use this only when necessary."
- The only production caller: `scripts/agent/repl.py:172-174`
  ```
  self._shutdown.register_tracked_writer(
      "workflow_store", self._orchestrator.state_store.get_connection()
  )
  ```
  with the preceding comment "The same store is the long-lived write connection the settle step interrupts (REQ-005): cancelling the task is not enough when the task is blocked inside a SQLite statement."
- What the coordinator actually needs: `scripts/agent/resource_shutdown_coordinator.py:195-204` `def register_tracked_writer(self, name: str, db: SQLiteHelper) -> None` stores `(name, db)`; `_install_writer_interrupts()` (line 381-391) calls only `db.interrupt_when(stop)` inside a `try/except Exception  # noqa: BLE001` ("an uninterruptible writer is reported, not fatal to settling"), and `_release_writer_interrupts()` (line 393-399) looks the name back up to remove the handler. `interrupt_when` is `scripts/db/helper.py:188-215`, which installs a `set_progress_handler` on the open connection.
- The store's own connection lifecycle: `StateStore.__init__` opens `SQLiteHelper(target="workflow", ...)` with `open(write_mode=True, row_factory=True)`, `close()` closes it, and `repl.py:166-167` separately registers `self._orchestrator.close` as a close hook under the same `"workflow_store"` name. So the same store is registered twice under one name - once as a close hook, once as a tracked writer - and only the second registration required reaching through the facade.
- Test usage is the bulk of the call sites (first-draft per-file counts below are superseded by the 2026-12-16 recount in Target Files: 20 matching lines in 8 files): `rg -c "get_connection" tests` reports 3 in `tests/agent/workflow/test_workflow_state_store.py` (including an assertion that `get_connection()` returns the same `SQLiteHelper` instance as `_db`), 3 in `tests/agent/workflow/test_adapter_store_ownership.py`, 2 in `tests/agent/workflow/test_state_store.py`, 6 in `tests/agent/test_orchestrator.py`, 1 in `tests/agent/workflow/test_session_diagnostics_wiring.py`, and 2 in `tests/integration/test_replay_directive_across_restart.py`. Every test use is a raw `fetchall("SELECT ...")` row assertion or a direct `execute(...)` fixture write, not an interrupt.
- `get_connection` appears in no document and in no manifest: `rg "get_connection" docs registry` returns no match, so it is not a documented or fingerprinted public surface.
- The facade is otherwise complete for the workflow package's own needs: `StateStore` delegates to module-level ops (`task_ops`, `attempt_ops`, `artifact_ops`, `idempotency_ops`, `tool_call_state_ops`) and already exposes narrow read helpers (`get_task_count`, `get_workflow_count`, `get_execute_attempt_count`, `get_artifact_uris`, `_scalar_count`).
(Explicit in code, Confidence: High.)

## Problem
`get_connection()` converts a facade into an open door. Any code that holds a `StateStore` - the orchestrator, the adapter, a command handler, a future subsystem - can obtain a write-mode connection and execute SQL that bypasses every invariant the facade exists to enforce: the check-and-insert atomicity of `begin_stage_if_new()`, the WHERE-guarded compare-and-swap updates in `recover_stale_attempts()` and `classify_stale_pending()`, and the row-shape narrowing those ops do. The docstring's "prefer the methods, use this only when necessary" is a norm with no enforcement, and the one place it is used in production needs none of what the handle offers.

The mismatch also hides the real requirement. REQ-005 - "a store that is not registered here is invisible to settling" - is a capability requirement: the coordinator must be able to arm and disarm a progress-handler interrupt on a long-lived write connection. Registering a full `SQLiteHelper` expresses that as "the coordinator can do anything with the workflow database", which is why the coordinator's parameter is a concrete class (`SQLiteHelper`) rather than the capability: the coupling to `db.helper` in `resource_shutdown_coordinator.py` was introduced to satisfy the registration, not because settling understands SQLite.

Finally, the handle's existence shapes the tests. Twenty test references in eight files reach into or patch the facade's escape hatch, which pins the escape hatch in tests even after production stops using it - `test_workflow_state_store.py` explicitly asserts the accessor returns the same object as the private `_db`, making the workaround a tested contract.

## Reason for Change
The batch's remaining structural items (`flowrev020`, the output-port direction) are about dependency direction; this is the same category inside the workflow package, and it is cheap to close while the shutdown path is otherwise untouched. It also removes the only production reason for a facade bypass, which is the kind of precedent that makes the next bypass easier to add.

## Implementation Intent
Express the capability, not the handle:
- Declare an interrupt capability as a small `Protocol` (`InterruptibleWriter`, or a name the maintainer prefers) with `interrupt_when(self, stop: threading.Event | None, *, check_every: int = 1000) -> None`, and change `register_tracked_writer()`'s parameter to it. The coordinator's `_install_writer_interrupts`/`_release_writer_interrupts` already touch only that method.
- Give `StateStore` the capability: implement `interrupt_when()` on the store by delegating to `self._db`, so `repl.py` becomes `register_tracked_writer("workflow_store", self._orchestrator.state_store)`.
- Delete `get_connection()` from `StateStore`.
- Update the tests that used it: the interrupt/ownership tests assert through the store; the row-inspection tests either use the existing narrow read methods where they exist, or reach the store's private attribute the way they already reach `orch._state_store` (a white-box test seam that is not a public API). Decide which, and apply it consistently rather than file by file.

## Target Files or Areas
- `scripts/agent/workflow/state_store.py` (`get_connection`, new capability method)
- `scripts/agent/resource_shutdown_coordinator.py` (`register_tracked_writer`, `_install_writer_interrupts`, `_release_writer_interrupts`)
- `scripts/agent/repl.py` (the registration site, lines 172-174)
- `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_adapter_store_ownership.py`, `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_session_diagnostics_wiring.py`, `tests/integration/test_replay_directive_across_restart.py`, `tests/agent/test_resource_shutdown_coordinator.py`
- Missed by the first draft (verified 2026-12-16): `tests/agent/workflow/test_workflow_engine.py:1036-1042` (patches `agent.workflow.state_store.StateStore.get_connection` to raise, so the patch target vanishes with the method and the test must patch the new capability or be re-expressed) and `tests/integration/test_call_state_crash_injection_across_processes.py:171` (`conn = store.get_connection()`); `tests/agent/test_orchestrator.py:4272` asserts `get_connection.assert_not_called()` and `:4291` defines a fake `get_connection` carrying a `# type: ignore[override]` that must be removed with it

## Required Changes
- Introduce the interrupt capability type and use it in `register_tracked_writer()`'s signature.
- Add `StateStore.interrupt_when()` delegating to the store's own `SQLiteHelper`.
- Remove `StateStore.get_connection()` and rewrite its 1 production site and the test references listed in Target Files (20 matching lines in 8 test files).
- Keep the `"workflow_store"` name used by both the close hook and the tracked-writer registration, so shutdown report rows keep their current labels.
- Keep the coordinator's `try/except Exception  # noqa: BLE001` behavior around arming interrupts (uninterruptible writers are reported, not fatal).

## Constraints
- Behavior must not change: the settle step must still arm and release the progress handler on the exact same connection the workflow facade writes through (`self._db` opened with `write_mode=True`), and `get_write_gate().close()` ordering in `_step_settle_writers` stays as is.
- Import layer contract: the capability Protocol should live where its consumers can import it without a new upward edge. `agent -> db` and `agent -> shared` are already permitted (`resource_shutdown_coordinator.py` imports `db.write_gate`; `agent.workflow.state_store` imports `db.helper`); a Protocol in `db/` is importable by both sides, so either placement keeps `PYTHONPATH=scripts uv run lint-imports` at 10 contracts kept / 0 broken. Do not make `db/` import anything from `agent/` to host the type.
- The interrupt must stay a store-level capability, not a "run this SQL" method: no `execute`, `commit`, or `fetchall` passthrough may be added to `StateStore` in this issue - the point is to narrow the surface, not to rename it.
- `SQLiteHelper.interrupt_when()`'s contract stays unchanged (`check_every < 1` raises `ValueError`; `None` removes the hook; requires an open connection), and `tests/shared/` helper tests for it must stay green.
- Test rewrites must preserve what each test proves: `test_adapter_store_ownership.py` proves the orchestrator uses the store it was given (its assertions inspect rows to show which connection wrote them); `test_workflow_state_store.py` proves the store owns one connection. Do not weaken either into a weaker assertion just to avoid the accessor.
- `tests/integration/test_replay_directive_across_restart.py` writes a row through the accessor as a fixture; a fixture path that uses the store's own ops (`save_tool_call_state` or equivalent) is preferred over a new test-only method on the facade.
- No doc or manifest update is required for deletion (`get_connection` is not registered), but `registry/manifests/agent_api.yaml` must be re-checked with `uv run python tools/generate_reference_table.py --check` in case it records the signature.

## Acceptance Criteria
- `rg "get_connection" scripts tests` returns no match.
- `register_tracked_writer()` no longer requires the concrete `SQLiteHelper` type, and `rg "SQLiteHelper" scripts/agent/resource_shutdown_coordinator.py` shows no import of it for that parameter.
- `repl.py` registers the store itself, and the shutdown settle step still interrupts a blocked workflow write - proven by the existing coordinator/settle tests rather than a new mechanism.
- `uv run pytest tests/agent/test_resource_shutdown_coordinator.py tests/agent/workflow tests/integration -k "replay or shutdown or settle"` passes, then the full `tests/agent` suite passes.
- No new `# type: ignore` or `# noqa` is introduced (`rules/coding.md:42` suppression governance; `warn_unused_ignores` is on per `rules/coding.md:107`).

## Testing Expectations
- Run `uv run pytest tests/agent/test_resource_shutdown_coordinator.py tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_adapter_store_ownership.py` first, then `uv run pytest tests/agent`, then the replay/shutdown integration tests.
- Capability proof: register a fake writer that raises on `interrupt_when` and confirm the settle step still reports it as before (the coordinator's non-fatal path), which is what the narrowed type is for.
- `uv run mypy scripts/agent scripts/agent/workflow`, `uv run ruff check scripts/agent`, and `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
`docs/01_overview/overview_01_03-arch-features.md:67` and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:82` describe the Settle Writers step in behavior terms ("interrupts and joins the in-flight tracked writers") and do not name `get_connection()` or `SQLiteHelper`, so no prose change is expected. If a shutdown document enumerates which stores are registered, verify it still matches after the registration change; run the `rules/tool-gates.md` doc gates only for a document actually edited.

## Out of Scope
- Changing `SQLiteHelper`'s API, its write-gate integration, or `interrupt_when`'s progress-handler semantics.
- Other stores' shutdown registration (session store, rag store) beyond what `repl.py` and the coordinator already do.
- Adding read methods to `StateStore` for the tests' row-inspection needs (a facade-growth decision, tracked here as an open question rather than implemented).
- The output-port dependency direction (`issues/20261214-135120_flowrev020_move-port-below-commands.md`).

## Dependencies
- Independent of the other `flowrev` items; it touches `state_store.py` only in its facade header, not the recovery or classify paths `flowrev010`, `flowrev012`, and `flowrev019` edit. Sequence it after `flowrev012` if both are landed in one pass, to avoid two edits to `state_store.py`'s upper section.
- `tests/agent/workflow/test_adapter_store_ownership.py` is also touched by `flowrev009`'s dead-field work; land one at a time.

## Unresolved Questions
- Owner decision (2026-12-16, recorded from the batch instruction session): the interrupt capability Protocol lives in `scripts/db/` next to `SQLiteHelper` (importable by both `resource_shutdown_coordinator.py` and `state_store.py`, with `db/` importing nothing from `agent/`), and white-box tests reach the database through the private `store._db` attribute applied consistently, with no new read methods on `StateStore`. This resolves the Protocol-location and test-access questions below; the `test_workflow_state_store.py:385-386` same-instance assertion is to be re-expressed as `store._db` ownership.
- Needs confirmation: how white-box tests should reach the database once `get_connection()` is gone - private attribute access (`store._db`), new narrow read methods on `StateStore`, or a test-only fixture module. The existing tests use all three flavors today (`orch._state_store` private access plus the accessor), and the repository has no stated test-access policy (`不明`).
- Needs confirmation: whether `tests/agent/workflow/test_workflow_state_store.py:385-386`'s assertion that `get_connection()` returns the same instance as `_db` is intended as a contract (single-connection ownership) or as incidental coverage. If it is the contract, it should be re-expressed as "the store owns one connection" without an accessor.
- Needs confirmation: whether other stores are expected to become tracked writers in the future (`register_tracked_writer`'s docstring says "a store that is not registered here is invisible to settling"), which would make a capability Protocol on the store classes the right long-term shape.
- Needs confirmation: whether the interrupt capability type belongs in `db/` (next to `SQLiteHelper`) or in `agent/` (next to the coordinator). Both are layer-legal; the repository has no rule for where consumer-side Protocols live.

## AI Implementation Instruction
Add the capability, delete the accessor, and rewrite the tests so each keeps proving what it proves today. If a test cannot be rewritten without adding a new public read method to `StateStore`, stop and report which test and what it needs instead of growing the facade.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135118
- **Related target files**: `scripts/agent/workflow/state_store.py`, `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/repl.py`, `scripts/db/helper.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_adapter_store_ownership.py`
