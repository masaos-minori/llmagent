## Goal
- Cover the new reconciler with tests for the four outcomes, the `unverifiable` cases, the no-replay guarantee,
  the key-hash agreement, and the registration helper (REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-5, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/test_audit_reconciler.py` (new).

## Assumptions
- Rows are stand-in dicts shaped like the query reply, so the tests read the reply contract, not the store
  (the reply row keys are the projection fields plus the two outcome fields added by rows 1 and 2).
- Key-hash agreement (UNK-03) is pinned here rather than by an end-to-end run: `sha256(call_key)` must equal
  `idempotency_key_hash(call_key)` from `scripts/mcp_servers/audit.py` line 155.

## Design decisions
- Stub `run_command` in the test rather than opening a socket, so the tests do not depend on a running Writer;
  the stub returns the same reply shape `run_command` returns.
- Follow the existing reconciler test pattern (`tests/mcp_servers/test_call_state_api.py` lines 296-368 and the
  stub reconciler in `tests/integration/conftest.py` line 314): register through the control-API seam, assert the
  outcome, and assert the ledger is not written.

## Alternatives considered
- N/A: this row only adds tests for row 5.

## Implementation
### Target file
`tests/mcp_servers/test_audit_reconciler.py` (new)

### Procedure
- Fixture `row(**overrides)` (new) that builds a dict from the reply projection, including `outcome` and
  `write_outcome`.
- `stub_reply(rows, truncated=False)` (new): monkeypatch `run_command` to return a reply in the reply-field shape.
- Tests:
  - each outcome from a row fixture: `evidence_found`, `no_evidence`, `ambiguous`, `unverifiable` (AC-1);
  - intent told apart from completion by `event_type` and `outcome == "allowed"`;
  - `unverifiable` for an unreachable socket (`MaintenanceUnreachableError`), a refused query (a `ProtocolError`
    reply, including a period beyond the bound), a truncated reply, and an unknown creation time (AC-6);
  - no-replay: a spy proves no tool handler is called and the dedup store is never written; the only write the run
    causes is the query's own `maintenance_op` record, asserted through the stub (AC-2);
  - key-hash agreement (UNK-03);
  - the registration helper: registers a tool with `local_state` or `external_state`, skips a tool already
    registered, skips a tool declared `not_required` (AC-5).

### Method
- Assert the outcome value, not the message text; the digest assertion uses the stub's sorted `event_seq` value.

### Details
- Keep the module under the test-time guard used by the other `tests/mcp_servers/` modules; no network or socket
  is opened.

## Compatibility considerations
- The tests depend on rows 1 and 2 being in place for the reply field names.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_audit_reconciler.py -v`
- `uv run ruff format --check tests/mcp_servers/test_audit_reconciler.py`, `uv run ruff check tests/mcp_servers/test_audit_reconciler.py`, `uv run mypy tests/mcp_servers`
- `uv run diff-cover` against the 90% threshold of `rules/toolchain.md` section 7.

## Completion criteria
- All four outcomes, every `unverifiable` case, the no-replay guard, the hash agreement, and the three helper
  cases have a passing test.

## Out of Scope
- Integration coverage of the round trip (`tests/integration/test_audit_maintenance_roundtrip.py`, run only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test module with the fixtures and the outcome tests | Completed | 20261213-093028 | 20261213-093028 | Files: tests/mcp_servers/test_audit_reconciler.py. Fixture row builds a reply row from protocol.QUERY_ROW_FIELDS plus the two outcome fields; stub_reply returns the run_command reply shape; outcome tests cover evidence_found, no_evidence, ambiguous, unverifiable, and the intent split by event_type and outcome allowed. 13 passed on the targeted run. |
| 2 | Add the no-replay, key-hash, and registration-helper tests | Completed | 20261213-094035 | 20261213-094035 | Files: tests/mcp_servers/test_audit_reconciler.py. Unverifiable cases covered for MaintenanceUnreachableError, a refused query reply, a ProtocolError period beyond the bound, a truncated reply, and an unknown creation time asserted before the socket is reached. Key-hash pin asserts request filter_column idempotency_key_hash and sha256 of the call key equals idempotency_key_hash. No-replay test uses the control-API seam and asserts the ledger row is unchanged. The three registration-helper tests pass once procedure 07 added control_api.reconciled_tools; the Blocker Log entry is resolved. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Files: tests/mcp_servers/test_audit_reconciler.py. Targeted run 16 passed, 0 failed after procedure 07 landed; the fixture resets the reconciler registry and the policy map for every test. ruff format and check Pass; mypy on the changed file Pass. The stale-reference Fail on procedure 05 is new_target_exists for its own created target, the expected post-implementation state per tools/run_procedure_cycle_checks.py. End-of-batch full suite with coverage and diff-cover, which this row's Validation plan requires, still pending, so the row stays In Progress per Batch mode plan batch. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The three registration-helper tests call control_api.reconciled_tools, which procedure 07 adds; expected red until row 7 lands | Yes | 2026-12-13 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (classification), `REQ-003` (unverifiable), `REQ-004` (registration helper)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `tests/mcp_servers/test_audit_reconciler.py`
