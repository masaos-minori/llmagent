## Goal
- Wire the audit reconciler once at the server bootstrap: configure the declared policy map and register the
  reconciler for every tool in this server's tool list that needs reconciliation (REQ-004, REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the bootstrap block of `scripts/mcp_servers/server.py` (lines 469-493).

## Assumptions
- One bootstrap site configures every MCP server, and `getattr(self, "mcp_tools", ())` is the tool list available
  there, the same source `configure_tool_retry_policies` uses at line 493.
- Cross-plan overlap (`scripts/mcp_servers/server.py`, `plans/20261212-182237_mcpgate001_keyless-gate-fail-closed.md`):
  that Plan edits the idempotency-set import and the gate (lines 17, 40-53, 183-213), not this block. Compatible;
  the line numbers of this row move after that Plan's row lands, so cite the block by name, not by number, when
  executing.

## Design decisions
- Registration happens after `configure_control`, because the helper writes into the control-API registry and the
  creation-time lookup reads the store handle that `configure_control` opens.
- No per-tool wiring in each server module: the tool list carries the declared policy, so one call covers every
  server (Plan D-6).

## Alternatives considered
- Registering in each server subclass: rejected, ten duplicated call sites and no single place to check.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
- Add the local imports for `register_audit_reconcilers` from `mcp_servers.audit_reconciler` and
  `configure_reconciliation_policies` from `mcp_servers.control_api`, in the existing local-import group at
  lines 444-449.
- After `configure_control(control_token, dedup_cfg, self.server_name)` at line 475, call
  `configure_reconciliation_policies(getattr(self, "mcp_tools", ()))` and
  `register_audit_reconcilers(getattr(self, "mcp_tools", ()), control_api.created_epoch_for)`.

### Method
- Keep the call order: policy map first, then registration, so the control API reads the declared policy for a tool
  that this same call registers.
- Keep the existing audit-client bootstrap and the retry-policy call unchanged.

### Details
- A tool table without `reconciliation_policy` (non-production fixture servers) leaves the map empty, matching the
  fail-safe behavior of `configure_tool_retry_policies`.

## Compatibility considerations
- This is the bootstrap of every MCP server, so a registration error would affect all servers; the helper must not
  raise for an entry without a name or policy, and the change is guarded by row 6's helper tests.
- Bus factor is high (single author) and churn is 11 over 30 days: run the full `tests/mcp_servers` suite.

## Security considerations
- No new credential or boundary. The reconciler uses the maintenance socket path resolved by
  `resolve_maintenance_socket_path` and inherits the existing uid allow-list.

## Rollback considerations
- Revert the commit; removing the two calls leaves the previous behavior with the reconciler module unused.

## Validation plan
- `uv run pytest tests/mcp_servers/test_audit_reconciler.py tests/mcp_servers/test_call_state_api.py -v`
- `uv run pytest tests/mcp_servers -q` (bootstrap regression)
- `uv run ruff format --check scripts/mcp_servers/server.py`, `uv run ruff check scripts/mcp_servers/server.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- Every server with tool entries declaring `local_state` or `external_state` has the audit reconciler registered,
  and the dispatch reconciler's registration is still in place.

## Out of Scope
- The gate and idempotency-set changes owned by `plans/20261212-182237_mcpgate001_keyless-gate-fail-closed.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the imports and the two bootstrap calls after `configure_control` | Completed | 20261213-095419 | 20261213-095419 | Files: scripts/mcp_servers/server.py. Local imports added in the bootstrap local-import group: register_audit_reconcilers from mcp_servers.audit_reconciler and configure_reconciliation_policies plus created_epoch_for from mcp_servers.control_api, cited by block name because the mcpgate001 overlap moves line numbers. After the configure_control call, the policy map is configured from getattr(self, mcp_tools, ()) first, then the reconciler is registered for every declared tool bound to created_epoch_for, which reads the store handle configure_control opened. The existing audit-client bootstrap and the retry-policy call are unchanged. The lookup is passed as the imported name created_epoch_for, the same construct the procedure cites as control_api.created_epoch_for. |
| 2 | Add or update tests per Validation plan (covered by row 6) | Completed | 20261213-095419 | 20261213-095419 | Files: no new tests; covered by row 6's helper tests, which pass. The helper does not raise for an entry without a name or policy, as row 6's skip tests assert. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Files: scripts/mcp_servers/server.py. ruff format and check Pass; mypy on scripts Pass, 514 source files; lint-imports 10 contracts kept. Targeted run 39 passed; the bootstrap regression run tests/mcp_servers -q passed, 4739 passed 4 skipped, 4 skipped. The end-of-batch full suite with coverage and diff-cover is still pending, so the row stays In Progress per Batch mode plan batch. |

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
- **Requirement ID**: `REQ-004` (bootstrap registration), `REQ-005` (policy configuration)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `scripts/mcp_servers/server.py`
