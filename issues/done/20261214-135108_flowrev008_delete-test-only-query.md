# Delete the test-only `pending_tool_calls` query

## Priority
Medium

## Summary
`tool_call_state_ops.pending_tool_calls()` documents itself as a "Test-only helper", has no caller in `scripts/`, and is not reachable through the `StateStore` facade - but it is still registered as a documented public API in the agent manifest and the generated reference table, and 17 test sites reach into `store._db` to call it. Delete the function and move those assertions onto the production entry point (`classify_stale_pending` / `reconstruct_replay_directives`) or a test-local helper.

## Background
- `scripts/agent/workflow/tool_call_state_ops.py:124-135`: `def pending_tool_calls(db: SQLiteHelper, task_id: str) -> list[ToolCallState]` with the docstring "Test-only helper: exercised by the workflow state-store tests. Kept cheap via the `idx_tool_call_state_task_state` index. The turn-entry stale-detection entry point is `classify_stale_pending` (`workflow_engine.py:180`)."
- `rg "pending_tool_calls" scripts` returns only the definition. `rg "pending_tool_calls" tests` returns 17 call sites (the first draft counted 16 throughout; verified 2026-12-16): `tests/agent/workflow/test_workflow_engine.py:896` (1) and `tests/agent/workflow/test_workflow_state_store.py:887,893,911,922,927,960,963,974,990,1024,1048,1056,1072,1074,1076,1215` (16), all of the form `tool_call_state_ops.pending_tool_calls(store._db, task.task_id)` - i.e. tests bypass the facade and pass the store's private `_db`.
- `StateStore` has no `pending_tool_calls` method (`rg "^    def " scripts/agent/workflow/state_store.py` lists `record_tool_call`, `finalize_tool_call`, `classify_stale_pending`, `reconstruct_replay_directives`, and the count/URI helpers). The facade methods delegate only to `record_tool_call`, `finalize_tool_call`, `classify_stale_pending`, and `reconstruct_replay_directives` (`state_store.py:156,162,178,189`).
- History: `issues/done/20261107-203222_wfaudit009_test-only-state-helpers.md` found `StateStore.pending_tool_calls` test-only (its record: "callers are five test sites in `test_workflow_state_store.py:706-735`, zero in `scripts/`") and removed the facade method, while its Constraints stated "Keep the ops-level query functions (used by the engine) intact". That constraint assumed the ops-level function is engine-used; `pending_tool_calls` is not - the engine's path is `classify_stale_pending` and `reconstruct_replay_directives`, which select `state='pending'`-derived and `state='interrupted'` rows respectively.
- The function is published as documentation-grade API: `registry/manifests/agent_api.yaml:2514-2518` registers it (`kind: function`, summary "Return the task's pending tool-call rows, oldest first.") and `docs/23_agent/agent_14_reference-api-subpackages-generated.md:295` renders that row.
- The same file's other query function, `get_tool_call_state()` (line 289), is used internally by `classify_stale_pending()` (`tool_call_state_ops.py:246,256`) and by `tests/agent/test_mcp_call_recovery.py`; it is not covered by this issue.
(Explicit in code, Confidence: High.)

## Problem
A function whose own docstring says "test-only" is nonetheless listed in the generated public API reference, so a reader looking for "how do I read a task's pending tool calls" is pointed at an entry no production code uses, while the real entry point (`classify_stale_pending`) does different work (it classifies stale rows and writes `interrupted`/`outcome_unknown`). That is the documentation-drift failure mode this repository has repeatedly filed as its own bug class.

Second, keeping the function pushes 17 test assertions onto `store._db`, a private attribute. Those tests therefore keep the `SQLiteHelper` shape of `StateStore` pinned: any change to how the store owns its connection requires editing this test file in 16 places, even though the production behavior under test is facade-level.

Third, the "pending" state is the transient dispatch-intent state that `classify_stale_pending()` rewrites at turn entry. A query whose contract is "rows still in `pending`" has no production meaning after the classification pass has run, so it drifts further from the domain every time dispatch states are extended (`mcpdl001` added `dispatch_starting`, `dispatched`, `response_received` to the vocabulary in `scripts/db/schema_sql.py:253`).

## Reason for Change
`wfaudit009` established the rule "for each test-only helper decide: production-consume or delete", with the default posture being delete-and-retarget. The facade copy was deleted under that rule; this is the remaining half that the same issue's "keep the ops-level functions" constraint shielded on an incorrect premise.

## Implementation Intent
Delete `pending_tool_calls()` from `tool_call_state_ops.py`, remove its manifest entry, and retarget the 16 assertions:
- assertions that count or inspect rows in `pending` for a task move to a small helper inside `tests/agent/workflow/` (for example a `pending_rows(store, task_id)` fixture helper that queries through the store's public surface, or a new facade read method if the maintainer wants a production query).
- assertions that verify replay visibility move to `store.reconstruct_replay_directives(task_id)` / `store.classify_stale_pending(...)`, which are the production reads.
Do not add a replacement facade method unless the retargeting proves one is genuinely needed; the default posture of `wfaudit009` is deletion.

## Target Files or Areas
- `scripts/agent/workflow/tool_call_state_ops.py`
- `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`
- `registry/manifests/agent_api.yaml` (lines 2514-2518)
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (line 295)

## Required Changes
- Delete the function and the `idx_tool_call_state_task_state` rationale comment tied to it.
- Retarget the 17 test call sites (1 in `test_workflow_engine.py`, 16 in `test_workflow_state_store.py`), preserving each test's asserted property (row count, ordering by `created_at`, specific field values).
- Remove the manifest entry and regenerate the reference block with `uv run python tools/generate_reference_table.py --manifests --type agent`.
- If a test-local helper is introduced, put it in the tests directory, not in `scripts/`.

## Constraints
- Test coverage must not drop: each of the 17 sites asserts something; the replacement must assert the same property. `wfaudit009` Constraints ("Test coverage must not drop: each removed helper's assertions must survive on the production helper") applies unchanged.
- Tests must stop passing `store._db` for this query; keep `store._db` usage elsewhere out of scope (other sites legitimately use it).
- No change to `classify_stale_pending()`, `reconstruct_replay_directives()`, `get_tool_call_state()`, or `record_tool_call()` behavior in this issue.
- `reconstruct_replay_directives()` selects `state='interrupted'`, so tests that assert on `pending` rows cannot be retargeted onto it blindly; use `classify_stale_pending()` or a test-local query for those.
- The `idx_tool_call_state_task_state` index is defined in `scripts/db/schema_sql.py` and is used by `classify_stale_pending()`'s scan; do not drop the index.

## Acceptance Criteria
- `rg "pending_tool_calls" scripts tests docs registry` returns no match.
- `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/workflow/test_workflow_engine.py` pass with the same number of assertions over the same scenarios, and no assertion in those files calls `tool_call_state_ops.pending_tool_calls`.
- `uv run python tools/generate_reference_table.py --check` reports no drift between `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.
- `tools/check_contract_drift.py` (if it inspects manifest/doc pairs) stays green.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_workflow_engine.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: make `pending`-state classification in `classify_stale_pending()` skip a row and confirm the retargeted tests fail (they must now observe it through the production read).
- `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow tests/agent/workflow`.

## Documentation Impact
Update required: delete the `agent_api.yaml` entry and regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md`. Check `docs/23_agent/agent_11_*` (memory) is unaffected; check the workflow chapters under `docs/23_agent/` and `docs/41_db/db_02_architecture_and_schema-schema-reference.md` for a sentence describing "pending tool-call rows" as an inspectable query - none was found during this review, so no narrative prose change is expected beyond the generated table.

## Out of Scope
- Deleting `get_tool_call_state()` or the `StateStore` facade methods.
- Changing the `tool_call_state` state vocabulary or its index.
- Typing `_row_to_state()` (`issues/20261214-135113_flowrev013_type-tool-state-rows.md`).
- The no-auto-retry filter duplication (`issues/20261214-135106_flowrev006_no-retry-rule-once.md`), which touches `reconstruct_replay_directives()` in the same file.

## Dependencies
- Builds on `issues/done/20261107-203222_wfaudit009_test-only-state-helpers.md` (resolved for the facade copy; this issue completes the ops-level half).
- Sequence with `issues/20261214-135106_flowrev006_no-retry-rule-once.md` and `issues/20261214-135113_flowrev013_type-tool-state-rows.md`: all three edit `tool_call_state_ops.py` and the same two test files. Land one at a time.

## Unresolved Questions
- Needs confirmation: whether the owner wants a production "list pending tool calls" read at all (for example for a future `/debug` or diagnostics command). If a production read is planned, the right outcome is a `StateStore` facade method with a documented contract rather than deletion, and this issue should be closed as superseded by that decision. `不明`: no doc or plan states such a need.
- Needs confirmation: whether the manifest registry intends to list private-package helper functions at all; `registry/manifests/agent_api.yaml` contains other helper-level entries, so the inclusion of a test-only function may be a generator policy rather than a mistake. Check `tools/generate_reference_table.py` selection rules before deleting the entry.

## AI Implementation Instruction
Delete the function, retarget all 17 test call sites without weakening any assertion, remove the manifest entry, then regenerate the reference table and run `--check`. Prefer a test-local helper over inventing a production facade method.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135108
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
