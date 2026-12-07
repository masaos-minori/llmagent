## Goal
- Put the two capacity reads on the client seam and the client itself, so a consumer decides from the state while `append` keeps working for a completion record (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/client.py`: the two methods on the `AuditWriter` protocol, the answers of `UnavailableWriter`, and the two reads on `AuditClient`. `append`, `caller_identity`, `flush` and the error types are not changed.

## Assumptions
- The state is reported as `str | None` rather than as a shared enum, so the client keeps no dependency on `scripts/audit_store/capacity.py`; the values are the constants that module defines.
- `UnavailableWriter` (line 52) answers `None` and false, because an explicit unavailable state must never read as accepting work (INV-04).
- The protocol methods are implemented by `scripts/audit_store/socket_writer.py` (row 12), which lands in the same change.
- `tests/conftest.py` is not a target row of this Plan, but its shared stand-in writer must answer the new protocol methods or the protocol conformance check fails at `build_audit_fixture` (line 588); recorded as a blocker.

## Design decisions
- The reads are methods, not attributes, so the seam stays the single place the state comes from and the existing `is_available` delegate (line 127) keeps its shape.
- `append` keeps only the availability check (line 136): a completion record of an operation that already ran must still reach the store when the state is critical, which is the part of AC-4 the gate alone cannot satisfy.
- `capacity_state` returns `None` for a seam that reports no state, so a consumer can tell "no state" from a state that happens to be healthy.

## Alternatives considered
- Refuse `append` when the state is critical: rejected by REQ-004, because the completion record of an operation that already ran would be lost.
- Put the decision in the client and leave the protocol unchanged: rejected, the consumer-facing client is the boundary the dispatch gate and the health body read, and a protocol without the read cannot be satisfied by the socket implementation.

## Implementation
### Target file
`scripts/audit_store/client.py`
### Procedure
- Add `capacity_state` (new) and `accepts_new_operations` (new) to the `AuditWriter` protocol (line 75), which becomes five methods.
- Implement both on `UnavailableWriter` (line 52): `None` and `False`.
- Add the two delegate reads to `AuditClient`, in the style of `is_available` (line 127): `capacity_state` (new) returns the seam's state and `accepts_new_operations` (new) returns the seam's decision.
- Leave `append` (line 136) unchanged.
### Method
- Delegate only; the client decides nothing about thresholds or state names, so the decision stays in one place per layer.
### Details
- The docstring for `append` gains one sentence stating that a critical state is not a refusal here, since the refusal rule lives at the call boundary.

### Companion test files
- `tests/audit_store/test_client.py`
  - Procedure: through the shared fixture, assert the two reads return the stand-in's values, that `append` still succeeds when the seam reports a critical state, and that `append` still raises `AuditUnavailableError` for an unavailable seam; keep the existing red-line cases unchanged.
  - Validation: `uv run pytest tests/audit_store/test_client.py -q` passes.

## Compatibility considerations
- The shared stand-in writer in `tests/conftest.py` (line 544) must gain the two methods, so the protocol change and the fixture change land together; this file is outside the Plan's target rows.
- `scripts/mcp_servers/dispatch.py` and `scripts/mcp_servers/health_response.py` read these two methods through the client, so rows 14 and 15 depend on this row.

## Security considerations
- No trust-boundary change: identity ownership and the allow-list rules are untouched.

## Rollback considerations
- Revert the commit; the protocol change has no persisted effect.

## Validation plan
- `uv run pytest tests/audit_store/test_client.py -q` — AC-4 client mapping.
- `uv run pytest tests/audit_store/test_package_contract.py -q` — the layer contract is unchanged.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.

## Completion criteria
- The protocol has five methods, `UnavailableWriter` answers `None` and false, `AuditClient` exposes both reads, and `append` succeeds for a completion record while the state is critical.

## Out of Scope
- The dispatch gate, the health mapping, and the socket implementation of the reads.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the protocol methods, the `UnavailableWriter` answers and the client reads | Pending | — | — | |
| 2 | Add the cases to the companion test per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The protocol change requires the shared stand-in writer `_StandInAuditWriter` in `tests/conftest.py` (line 544) to implement the two methods, and that file is not a target row of this Plan; countermeasure is a new target row or an approved exception | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (a completion record of an operation already started must still be appended at critical)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/audit_store/client.py`, `tests/audit_store/test_client.py`
