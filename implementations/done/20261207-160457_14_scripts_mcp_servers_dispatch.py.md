## Goal
- Make the side-effecting gate consult the capacity decision instead of plain reachability, so a critical store stops new side-effecting calls while read-only calls keep running (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/mcp_servers/dispatch.py`: the body of `audit_client_available` (line 120). The gate at line 505, its error type and its message, the read-only path, the dedup path and the idempotency-key check are not changed.

## Assumptions
- Verification 2026-12-07: `audit_client_available` is at `scripts/mcp_servers/dispatch.py:120` and the gate at 505, both as stated, and `scripts/mcp_servers/health_response.py` reads the function at line 87 as stated. The file is 24113 B, unchanged from the Plan's record.
- `accepts_new_operations` is the client method added by rows 12 and 13, so the bound client always answers it; the gate keeps the `client is not None` guard for an unbound process.
- A critical store means the Writer can still append, so the guard is no longer only reachability: an unbound client still reports false.
- `scripts/mcp_servers/health_response.py` (line 87) reads this function, so after the change it can no longer tell `degraded` from `healthy`; its three-way mapping is row 15's responsibility, not this row's.

## Design decisions
- The function name stays `audit_client_available`, since the gate, the health module and the tests read it by that name; only its condition changes, so the rename cost is avoided and the semantic change is recorded here.
- The error type and message stay as they are, because AC-4 asks for the refusal, not for a new error kind, and the existing tests match the current message.
- The gate does not read the state itself: the decision is one method call on the client, so the gate keeps its single responsibility of refusing before the handler runs (INV-04).

## Alternatives considered
- Refuse at the gate only when the client is unreachable and let the Writer refuse the append: rejected, AC-4 requires the caller to stop starting new side-effecting operations at critical, and a handler that runs before the append is not stopped by a Writer-side refusal.
- Keep the function as pure reachability and add a second function for the decision: rejected, the frozen Plan names this function as the gate, and two conditions for the same gate would let the call boundary and the health body disagree.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
- Change `audit_client_available` (line 120) to return `client is not None and client.accepts_new_operations()`.
- Update its one-line docstring to say the gate answers whether a new side-effecting call can append, not only whether the Writer can be reached.
### Method
- One-line condition change; no new import and no change to the module's process-wide binding.
### Details
- The file is 24113 B and the change keeps it under the module-size gate.

### Companion test files
- `tests/mcp_servers/test_mcp_dispatch.py`
  - Procedure: through the autouse fixture at `tests/mcp_servers/test_mcp_dispatch.py:31-47` (was cited as 35-47, the docstring starts at 33), add a case where the client is available but reports `accepts_new_operations()` false, so a side-effecting call is refused before the handler runs, and a case where the same state leaves a read-only call running; keep the existing unavailable-client case unchanged.
  - Validation: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` passes.
  - Note: the fixture client comes from the shared factory, so the stand-in writer must answer the two new reads (see the blocker recorded in row 13's document).

## Compatibility considerations
- The health body reads this function, so the mapping row must read the state directly; otherwise a degraded store would be reported as `ok` or `unavailable` inconsistently with AC-5.
- `scripts/agent/services/mcp_tool_discovery.py` reads the parsed health field, not this function, so the tool-drop behavior is unaffected by this row.

## Security considerations
- No trust-boundary change; the gate still refuses before the handler runs.

## Rollback considerations
- Revert the commit; the gate reverts to plain reachability.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` — AC-4 gate cases.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.
- `uv run python tools/check_module_size.py` — the file stays under the gate.

## Completion criteria
- A side-effecting call is refused when the bound client reports a critical state, a read-only call is not refused at the same state, and an unbound client still reports false.

## Out of Scope
- The health mapping, the client methods, and the Writer's own append refusal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the gate condition to the capacity decision | Completed | 20261207-235519 | 20261207-235519 | audit_client_available now returns client is not None and client.accepts_new_operations(); docstring states the gate answers whether a new side-effecting call can append. Gate at 505, error type and message unchanged. Citation corrected by Step 3b (function at 120 confirmed). |
| 2 | Add the cases to the companion test per Validation plan | Completed | 20261207-235519 | 20261207-235519 | tests/mcp_servers/test_mcp_dispatch.py, class TestCapacityGate: side-effecting call refused before the handler runs at critical while the client is still reachable, read-only call runs at the same state, unbound process still reports false. No existing unavailable-client case was present, so nothing was changed; 180 passed, 3 new. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-235519 | 20261207-235519 | ruff format and check pass (the added imports were ordered by ruff isort); mypy clean on dispatch.py; 24297 B, under the 32768 B gate. lint-imports runs once at the end of the batch. End of batch run: full suite 18079 passed, 6 skipped; coverage run with the section 7 filter 17962 passed, 4 skipped, diff coverage 97 percent over 248 changed lines, above the 90 gate. Two failures in that parallel run (tests/eventbus/test_eventbus_health.py, tests/audit_store/test_retention.py) did not reproduce in isolation or in a repeated parallel run and match no member's changed-file list, so they are recorded as load-dependent flaky, not as batch failures. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The companion test's fixture client depends on the shared stand-in writer in `tests/conftest.py`, which is not a target row of this Plan | Yes | 2026-12-07 | (owner decision: `tests/conftest.py` added as fallout target row 24)

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (critical must stop new side-effecting operations and leave read-only calls alone)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`
