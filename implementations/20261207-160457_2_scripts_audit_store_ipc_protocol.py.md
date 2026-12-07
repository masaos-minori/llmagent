## Goal
- Add the typed reply code `capacity_critical` to the closed reply set so a capacity refusal is distinguishable from `queue_full` (REQ-003, REQ-006; AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/ipc_protocol.py`: one new reply-code constant and the reply set that carries it. The request kinds, the frame codec and the event contract are not changed.

## Assumptions
- The reply set is closed and `error_reply` refuses a code outside it at line 93, so the new code must be added to `REPLY_ERRORS` (line 42-51) and not merely defined.
- The string value is `capacity_critical`, the same spelling as `HEALTH_REASON_CAPACITY_CRITICAL` in `scripts/shared/mcp_health_contract.py` line 37, which this Plan does not modify; the two names live in different namespaces and are not shared.

## Design decisions
- Follow the existing constant style (`ERR_QUEUE_FULL` and its peers), so the new name is `ERR_CAPACITY_CRITICAL` (new).
- No new error kind or exception type: the reply is the same `ok: false` shape, so a client that does not understand the code still reads a refusal.

## Alternatives considered
- Reuse `bad_request` for a capacity refusal: rejected, AC-3 requires the caller to tell a capacity refusal from a protocol error, and the completion path must still be accepted at critical.

## Implementation
### Target file
`scripts/audit_store/ipc_protocol.py`
### Procedure
- Define `ERR_CAPACITY_CRITICAL` (new) as the literal `capacity_critical` next to the existing reply-code constants.
- Add it to `REPLY_ERRORS` (line 42-51), which becomes seven members.

### Method
- Constant and set literal change only; `error_reply` needs no change because it validates against the set.
### Details
- The file is 153 lines and stays well under the module-size gate; the change is three lines.

### Companion test files
- `tests/audit_store/test_ipc_protocol.py`
  - Procedure: `test_reply_set_is_exactly_the_typed_codes` (line 132) gains `capacity_critical`, and one case asserts `error_reply` answers with the new code; `test_request_kinds_are_append_only` (line 142) is unchanged.
  - Validation: `uv run pytest tests/audit_store/test_ipc_protocol.py -q` passes.

## Compatibility considerations
- `scripts/audit_store/client.py` and `scripts/audit_store/socket_writer.py` read the reply's `ok` flag, not the code name, so an existing caller still sees a refusal; the new code is only informational until the client rows use it.
- The reply set is pinned by a test that is this row's companion, so the code and the test land together.

## Security considerations
- No trust-boundary change: the code is a reply value, not a credential or path.

## Rollback considerations
- Revert the commit; no deployed store or process reads the reply set.

## Validation plan
- `uv run pytest tests/audit_store/test_ipc_protocol.py -q` — the pinned set has seven codes.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.

## Completion criteria
- The reply set contains exactly seven codes including `capacity_critical`, `error_reply` answers with it, and the request-kind test is unchanged.

## Out of Scope
- The Writer's decision to refuse an intent append, and any client-side interpretation of the code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constant and the reply-set entry | Pending | — | — | |
| 2 | Update the pinned reply set per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-003` (the typed capacity refusal) and `REQ-006` (the closed reply set gains one member)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/audit_store/ipc_protocol.py`, `tests/audit_store/test_ipc_protocol.py`
