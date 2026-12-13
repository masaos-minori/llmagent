## Goal
- Make the control plane read the declared `reconciliation_policy`, supply the ledger row's creation time to the
  reconciler, and keep the blocking reconcile build off the event loop (REQ-005; AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/mcp_servers/control_api.py` — the policy map, the policy-aware branch in `build_reconcile`,
  the creation-time lookup, the offload in the middleware, and the registered-tool accessor.
- Out of scope: the ledger transitions themselves and the reconcile payload shape.

## Assumptions
- `build_reconcile` is called from the async middleware at line 132 and the Writer round trip has a 5 s default
  timeout, so the call must move to a worker thread (Plan D-6).
- The store handle is opened with `check_same_thread=False` and guards itself with a lock, so the worker thread is
  safe (`scripts/shared/mcp_dedup.py` line 157).
- The policy vocabulary is the closed set in `scripts/shared/resource_scope.py` (`RECONCILIATION_POLICY_VALUES`);
  `not_required` means there is nothing to resolve, so the answer must be `not_reconcilable` even when a
  reconciler is registered.

## Design decisions
- The policy map is configured at the bootstrap next to the retry policy map and follows its shape: a tool with no
  entry has no policy, and the declared policy is read before the registry (Plan D-6).
- The creation time is exposed as a lookup function rather than by widening the `Reconciler` protocol (Plan D-3),
  so existing implementations are untouched.

## Alternatives considered
- Passing the period through `snapshot`: rejected, `snapshot` is the recorded call snapshot and is not a period.
- Keeping the build on the event loop: rejected, a 5 s socket round trip would stall the server.

## Implementation
### Target file
`scripts/mcp_servers/control_api.py`

### Procedure
- Add `import asyncio`.
- Add `_reconciliation_policies` (new) module state and `configure_reconciliation_policies` (new) that builds
  `name -> reconciliation_policy` from the injected tool entries, mirroring `configure_tool_retry_policies` in
  `scripts/mcp_servers/dispatch.py` line 215.
- In `build_reconcile` (lines 191-289), before the registry lookup, report `not_reconcilable` when the declared
  policy for `view.tool_name` is `not_required`.
- Add `created_epoch_for` (new): read `store.get_execution(key).created_epoch` through the store handle this
  module already opens; return `None` when the row is absent.
- Add `reconciled_tools` (new): return the tool names present in `_reconcilers`.
- Change the middleware call at line 132 to `await asyncio.to_thread(build_reconcile, store, key)`.

### Method
- The policy check runs on the `pending` path only, after the `completed`, non-pending, live-lease, and
  attempts-exhausted branches, so those responses keep their current codes.
- `created_epoch_for` (new) is the lookup the registration helper binds into the reconciler; it must not open a second
  store handle.

### Details
- The reconcile history write, the `_move_and_report` path, and the error payload shape are unchanged.
- `configure_reconciliation_policies` (new) is called from the server bootstrap (row 9), the same place the retry policy
  map is configured.

## Compatibility considerations
- Behavior change is limited to tools declaring `not_required` that have a reconciler registered: they now report
  `not_reconcilable` instead of running the reconciler. The existing tests at lines 296-368 cover registration,
  ambiguity, and failure and must keep passing.
- `build_reconcile` stays synchronous so the existing tests can call it directly; only the middleware awaits the
  thread.

## Security considerations
- No new boundary: the control plane is still Bearer-authenticated and the reconcile response carries only
  structured fields. The creation time is not logged.

## Rollback considerations
- Revert the commit. Removing `configure_reconciliation_policies` (new) restores the previous behavior because the map
  stays empty and the policy branch is not taken.

## Validation plan
- `uv run pytest tests/mcp_servers/test_call_state_api.py tests/mcp_servers/test_audit_reconciler.py -v`
- `uv run ruff format --check scripts/mcp_servers/control_api.py`, `uv run ruff check scripts/mcp_servers/control_api.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/mcp_servers/control_api.py` (no new finding above the existing C for `build_reconcile`)

## Completion criteria
- A tool declared `not_required` reports `not_reconcilable` before the registry is read; the reconcile build runs
  in a worker thread; the creation time reaches the reconciler through the exposed lookup.

## Out of Scope
- The ledger movement for each result (unchanged, Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the policy map and the policy-aware branch in `build_reconcile` | Completed | 20261213-093828 | 20261213-093828 | Files: scripts/mcp_servers/control_api.py. Module state _reconciliation_policies and configure_reconciliation_policies mirror configure_tool_retry_policies, skipping entries without a name or policy. The policy-aware branch in build_reconcile runs on the pending path after the completed, non-pending, live-lease, and attempts-exhausted branches and before the registry lookup, reporting not_reconcilable without moving the row. radon keeps build_reconcile at C, 12 to 13. |
| 2 | Add `created_epoch_for` (new) and `reconciled_tools` (new) | Completed | 20261213-093828 | 20261213-093828 | Files: scripts/mcp_servers/control_api.py. created_epoch_for reads store.get_execution(key).created_epoch through the module's own store handle and returns None when the store is not configured or the row is absent, never opening a second handle. reconciled_tools returns the tool names present in _reconcilers. Both resolve the expected red recorded in the Blocker Logs of procedures 05 and 06, whose helper tests now pass. |
| 3 | Offload the middleware call to a worker thread | Completed | 20261213-093828 | 20261213-093828 | Files: scripts/mcp_servers/control_api.py. The middleware POST reconcile branch calls await asyncio.to_thread(build_reconcile, store, key); build_reconcile stays synchronous so the existing tests call it directly. |
| 4 | Add or update tests per Validation plan (row 8) | N/A | 20261213-093828 | — | no documentation row matched this procedure's scope |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Files: scripts/mcp_servers/control_api.py. Gates Pass; ruff format and check Pass; mypy on scripts Pass, 514 source files; lint-imports 10 contracts kept; bandit -ll reports only the pre-existing B105 Medium-confidence finding on the unchanged _control_token line, identical at HEAD, no new finding; radon C(13) is not above the existing C. The 6 mypy findings in tests/mcp_servers/test_call_state_api.py are pre-existing in unchanged lines. End-of-batch full suite with coverage and diff-cover still pending, so the row stays In Progress per Batch mode plan batch. |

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
- **Requirement ID**: `REQ-005` (policy-aware control API, creation time, offload)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `scripts/mcp_servers/control_api.py`
