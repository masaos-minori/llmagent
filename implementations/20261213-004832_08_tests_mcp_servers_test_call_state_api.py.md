## Goal
- Add control-API tests for the declared-policy branch, the creation-time lookup, and the offloaded build
  (REQ-005; AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/test_call_state_api.py`, the reconcile test class at lines 296-368.

## Assumptions
- The existing tests only cover registration, ambiguity, and failure, so the policy branch needs its own case.
- The offload is asserted through the thread the build runs on, not by timing.

## Design decisions
- Reuse the module's `_setup`, `_seed`, `_headers`, and `_StubReconciler` fixtures; the stub records the thread
  name it ran on so the offload assertion is deterministic.

## Alternatives considered
- N/A: this row only adds tests for row 7.

## Implementation
### Target file
`tests/mcp_servers/test_call_state_api.py`

### Procedure
- Add `test_not_required_policy_reports_not_reconcilable_even_when_registered` (new): configure the policy map for
  the seeded tool with `not_required`, register a stub reconciler, POST the reconcile path, and assert
  `error_code == "not_reconcilable"`, that the stub was never called, and that the row stayed `pending`.
- Add `test_created_epoch_lookup_returns_the_seeded_row_time` (new): call `created_epoch_for` (new) for a seeded
  key and assert the value equals the row's `created_epoch`, and `None` for an unknown key.
- Add `test_reconcile_build_runs_off_the_event_loop` (new): assert `build_reconcile` is reached through the
  offload path by recording the thread name inside the stub and comparing it with the event-loop thread.

### Method
- Reset the module state for every test, as the module docstring requires, including the new policy map.

### Details
- Keep the existing four reconcile tests unchanged; they are the regression guard for the unchanged ledger movement.

## Compatibility considerations
- The tests must not depend on the real maintenance socket; the reconciler used here is the stub, and the audit
  lookup tests live in row 6.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_call_state_api.py -v`
- `uv run ruff format --check tests/mcp_servers/test_call_state_api.py`, `uv run ruff check tests/mcp_servers/test_call_state_api.py`, `uv run mypy tests/mcp_servers`

## Completion criteria
- The three new tests pass, the existing reconcile tests still pass, and the policy branch is covered by a case
  that proves the reconciler is not consulted.

## Out of Scope
- Deployment checks (Plan step 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the policy, lookup, and offload tests | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (policy-aware control API)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `tests/mcp_servers/test_call_state_api.py`
