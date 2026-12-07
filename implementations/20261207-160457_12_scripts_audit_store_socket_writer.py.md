## Goal
- Cache the capacity state the `status` reply carries, expose it, and give the client a decision method that keeps completion records working while the store is critical (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/socket_writer.py`: the cache entry, the state read, and `accepts_new_operations` (new). The connection handling, the frame exchange, `append`, `caller_identity` and `close` are not changed.

## Assumptions
- The reply keys `capacity_state` and `readings` are added by the server row (row 5); this row reads `capacity_state` only, so a reply from a Writer that predates that change reports no state.
- The state strings are the ones the capacity module defines (`STATE_CRITICAL` and its peers), so the comparison here uses that module's constants and not a literal.
- The cache window stays one second (`STATUS_CACHE_SECONDS`, line 24); the state is not cached longer than the availability answer, so both parts of the entry expire together.
- A reply with no state is not critical, so `accepts_new_operations` (new) is true for it. This follows the Plan's rule literally; the Writer always reports a state after its first sample, so this case is the window before the server row lands.
- `tests/conftest.py` is not a target row of this Plan, but the shared stand-in writer it defines must answer the two new protocol methods; recorded as a blocker.

## Design decisions
- The cache entry holds the availability bool and the state together, so one `status` exchange answers both reads; `is_available` still returns only the bool, which keeps the cached-window case of the companion test unchanged.
- `accepts_new_operations` (new) reads the cache rather than probing, so a client that checks availability and then the decision does not send two requests within one window.
- An unreachable Writer is false for `accepts_new_operations` (new), the same fail-closed reading `is_available` already has; `UnavailableWriter` in `scripts/audit_store/client.py` answers false for the same reason, so a consumer never sees an unreachable Writer as accepting work.

## Alternatives considered
- Compare the state string against a local literal: rejected, the state names have one owner in `scripts/audit_store/capacity.py` and a duplicated literal is the drift the shared vocabulary exists to prevent.
- Let `is_available` itself mean "accepts new operations": rejected, AC-4 requires a completion record of an operation that already ran to be appended at critical, so the two reads must stay distinguishable.

## Implementation
### Target file
`scripts/audit_store/socket_writer.py`
### Procedure
- Extend the cached entry (field `_available`, line 51) to carry the state read from the reply, and keep one entry per window.
- Add `capacity_state` (new): the cached state, or `None` when the cached reply carried none or the Writer is unreachable.
- Add `accepts_new_operations` (new): the cached availability and the state is not `STATE_CRITICAL`; false for an unreachable Writer.
- Read the state in the same `status` exchange that `is_available` (line 119) already performs, so no second request path is introduced.
### Method
- Read-only change; no new socket, no new timeout, and no change to the retry-once rule in `_exchange`.
### Details
- The state read is not exposed as a public writer attribute: consumers reach it through the client, as the import-layer contract requires.

### Companion test files
- `tests/audit_store/test_socket_writer.py`
  - Procedure: add cases for the state in the cached entry inside the window and refreshed after it, `accepts_new_operations` (new) false when the stand-in answers a critical state, true when the answer is available with no state, and false for an unreachable stand-in; keep the existing cache case (line 219) unchanged.
  - Validation: `uv run pytest tests/audit_store/test_socket_writer.py -q` passes.

## Compatibility considerations
- The `AuditWriter` protocol in `scripts/audit_store/client.py` gains the two methods in row 13, so this row implements them and does not restate the protocol; the two rows land in the same change.
- `scripts/mcp_servers/health_response.py` reads the state through the client, so it depends on row 13's protocol change, not on this row directly.
- `append` behavior is unchanged: a critical state is not a refusal here, only a reported state.

## Security considerations
- No trust-boundary change: the socket path resolution, the peer credential check and the allow-list are untouched.

## Rollback considerations
- Revert the commit; the cache holds no persisted state and nothing is deployed.

## Validation plan
- `uv run pytest tests/audit_store/test_socket_writer.py -q` — AC-4 client-side cases.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.
- `uv run bandit -r scripts/ -c pyproject.toml` — no new finding against the Step 5 baseline.

## Completion criteria
- One `status` exchange answers both the availability and the state, the state is not older than the cache window, `accepts_new_operations` (new) is false at critical and for an unreachable Writer, and `append` still succeeds at critical.

## Out of Scope
- The classification, the reply contents, the protocol method declarations, and the dispatch gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the cached state and the two client-side reads | Pending | — | — | |
| 2 | Add the cases to the companion test per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `tests/conftest.py` is not a target row of this Plan, but its shared stand-in writer must answer the two new protocol methods, so the plan-coverage gate cannot be satisfied without a target row or an approved exception | No | — |
| 1 | The state names come from the frozen Plan's own vocabulary, pending the owner decision recorded in the Plan's Blocker Log | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the client must know the state to stop new side effects without refusing completion records)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`
