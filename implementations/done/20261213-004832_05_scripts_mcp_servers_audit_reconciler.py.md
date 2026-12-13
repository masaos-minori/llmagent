## Goal
- Create the audit-backed reconciler: one read-only lookup of the audit trail that classifies one logical call
  and returns only the four reconcile outcomes, without ever authorizing re-execution (REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/mcp_servers/audit_reconciler.py` (new) — the reconciler class, the row classification, and
  the registration helper.
- Out of scope: the dispatch reconciler's mapping, the ledger transitions, the stored outcomes.

## Assumptions
- Applied-type `write_outcome` is `applied` and `partially_applied` (Plan Assumptions, falsifiable by maintainer
  review, UNK-04).
- The ledger key and the audit `idempotency_key` are the same header value, so `sha256(call_key)` equals the
  stored `idempotency_key_hash`; pinned by the test in row 6.
- Import layering: `mcp_servers` already imports `audit_store`, and this document imports `audit_store.maintenance_cli`
  for `run_command` only (Plan D-4, recorded as a Risk). `PYTHONPATH=scripts uv run lint-imports` must stay green.
- Cross-plan overlap (`scripts/mcp_servers/server.py`, `plans/20261212-182237_mcpgate001_keyless-gate-fail-closed.md`):
  that Plan changes the idempotency-set import and gate at lines 17-53 and 183-213, not the bootstrap block that
  calls this helper. Compatible; the bootstrap line numbers move.

## Design decisions
- The period start comes from an injected lookup of the ledger row's `created_epoch`, not from the protocol
  (Plan D-3); the lookup is supplied by `scripts/mcp_servers/control_api.py` and bound by the registration helper.
- The reconcile path uses the maintenance socket through `run_command`, one connection per call (Plan D-4).
- Classification keeps the documented table exactly: `allowed` marks an intent row, anything else is a completion
  row (Plan D-5).

## Alternatives considered
- A runtime-socket query kind: rejected, it is a larger contract change than two added reply fields.
- Widening the `Reconciler` protocol to carry a period: rejected, it changes a shared contract and every
  implementation.

## Implementation
### Target file
`scripts/mcp_servers/audit_reconciler.py` (new)

### Procedure
- Module docstring in the style of `scripts/mcp_servers/audit.py`: one read-only consumer of the query contract,
  no vocabulary of its own.
- `AuditReconciler` (new) implementing the `Reconciler` protocol, constructed with a `created_epoch_lookup` (new) callable and optional `row_limit` (new),
  `timeout` (new), and `socket_path` (new).
- `classify_rows` (new): map the reply rows to one of the four outcomes with the documented table.
- `register_audit_reconcilers` (new): for every tool entry whose `reconciliation_policy` is `local_state` or
  `external_state` and that has no entry in the control-API registry yet, call `register_reconciler`.

### Method
- `reconcile(tool_name, call_key, snapshot)`:
  - start = the injected `created_epoch_lookup` (new) result for `call_key`; an unknown value returns `unverifiable`.
  - end = the current time; the period and the row count are arguments that can only narrow the Writer's bounds.
  - build the request with `parse_maintenance_request` using `filter_column="idempotency_key_hash"` and
    `filter_value=idempotency_key_hash(call_key)`, and a small `limit` so the reply stays far from the frame cap.
  - call `run_command`; `MaintenanceUnreachableError`, a `ProtocolError` reply, and `truncated` each give
    `unverifiable` (REQ-003).
  - `digest` is a sha256 hex of the sorted `event_seq` values of the rows used, never a row value.
- Classification (REQ-002): completion rows with `outcome == "ok"` and an applied-type `write_outcome` give
  `evidence_found`; completion rows that disagree on whether the write landed give `ambiguous`; intent rows only
  or no rows give `no_evidence`; any other combination gives `unverifiable`.

### Details
- No write path: the module never calls a tool handler, never opens the dedup store, and never appends a record
  itself; the only record the run causes is the query's own `maintenance_op` record inside the Writer.
- Constants for the applied-type set come from `scripts/shared/write_outcome.py` (`APPLIED`, `PARTIALLY_APPLIED`),
  not a local literal.
- Module size stays well under the 32768 B gate.

## Compatibility considerations
- Existing registrations are untouched: the helper skips a tool that already has a reconciler, so the dispatch
  reconciler keeps its registration (REQ-004).
- `run_command` is the operator CLI client; using it from a server process is a new consumer of an operator
  module (Plan Risk). If the coupling grows, a separate client module is the follow-up.

## Security considerations
- The reconcile path is read-only and stays on the maintenance socket boundary (mode 0600, uid allow-list); the
  MCP server uid must be on the allow-list, which is UNK-02 checked at deploy.
- No raw path, URL, or credential enters the digest or the log line; the logger keeps the existing redaction
  filter.

## Rollback considerations
- Revert the commit. The module has no persisted state; the registration helper is the only behavior an operator
  sees, and removing the module removes it.

## Validation plan
- `uv run pytest tests/mcp_servers/test_audit_reconciler.py -v` (row 6)
- `uv run ruff format --check scripts/mcp_servers/audit_reconciler.py`, `uv run ruff check scripts/mcp_servers/audit_reconciler.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/mcp_servers/audit_reconciler.py` (no new C or higher)

## Completion criteria
- The four outcomes are produced from rows alone; every failure to ask or read gives `unverifiable`; the helper
  registers only tools with a declared policy and leaves existing registrations in place.

## Out of Scope
- An operator-resolution audit event (separate Issue, `plans/20261212-180559_audout003_operator-resolution-audit-event.md`).
- An index on `idempotency_key_hash`; an intent phase for `file_write`, `git`, and `shell`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module: reconciler class, `classify_rows` (new), `register_audit_reconcilers` (new) | Completed | 20261213-094035 | 20261213-094035 | Files: scripts/mcp_servers/audit_reconciler.py. Final shape: the intent split reads the documented intent definition through INTENT_EVENT_TYPES and INTENT_OUTCOME imported from audit_store.writer_server, so an intent row is an intent-type event with outcome allowed per Plan D-5. classify_rows keeps the documented table: completion rows that all say landed give evidence_found, disagreement gives ambiguous, a row the table names no case for gives unverifiable, and intent-only or no rows give no_evidence. digest is sha256 hex of the comma-joined sorted event_seq values of the reply rows. The helper registers tools declaring local_state or external_state only when the registry has no entry yet, skips entries without a name or policy, and returns the registration count. The Blocker Log entry for control_api.reconciled_tools is resolved by procedure 07. |
| 2 | Add or update tests per Validation plan (row 6 is its companion test module) | Completed | 20261213-101111 | 20261213-101111 | Files: scripts/mcp_servers/audit_reconciler.py. The companion test module tests/mcp_servers/test_audit_reconciler.py is created by procedure row 6 and its targeted run passes, 16 tests; the module-level completion awaits the end-of-batch full suite, so the row stays In Progress per Batch mode plan batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Files: scripts/mcp_servers/audit_reconciler.py. Verification at revision 9346491e3a82: structure and stale-reference checks clean, evidence freshness unchanged 8 changed 0. ruff format and check Pass; bandit 0 findings; lint-imports 10 contracts kept; radon reports no C or higher. The earlier mypy attr-defined finding is resolved after procedure 07 landed. End-of-batch full suite with coverage and diff-cover still pending, so the row stays In Progress per Batch mode plan batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A for this document; docs rows 10-12 own the text. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | mypy attr-defined: the helper reads the registry through control_api.reconciled_tools, which procedure 07 adds; the helper test in row 6 is expected red until row 7 lands | Yes | 2026-12-13 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (documented classification table), `REQ-003` (unverifiable cases), `REQ-004` (registration helper)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `scripts/mcp_servers/audit_reconciler.py`
