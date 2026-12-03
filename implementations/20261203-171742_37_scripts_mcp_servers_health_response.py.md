## Goal

Map the shared capacity level to the capability state and the reason code in the health body, so a capacity-critical store is reported through the existing contract rather than through a new body key (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/health_response.py`. The reason-code vocabulary it writes is another Plan row.

## Assumptions
- This module composes the body from what the caller supplies; it takes no measurement and reads no configuration, so the level arrives as an argument from the process that owns the store.
- A legacy body (no capabilities supplied) has no reason field, so the capacity mapping is only visible when the caller supplies the capability map.

## Design decisions
- The mapping stays in this builder because every MCP server composes its health body through `make_health_response()`; the reason-code definitions stay owned by `scripts/shared/mcp_health_contract.py`, which is the only source both sides read.
- No new key is added to the body: the level is expressed through the existing capability state and reason code, so `parse_health_body()`'s legacy branch (D-6) and the pinned reason-code set stay the only contract surface.
- The mapping does not decide readiness; readiness is the consumer's decision in `scripts/agent/services/mcp_health.py` (Plan row 39). This module only reports.

## Alternatives considered
- Computing the level inside this module — rejected: measurement belongs to the DB collector (Plan row 18) and this module has no store access.
- Adding a capacity-specific field to the response body — rejected: the body shape is the contract, and a new key would break the legacy branch that un-migrated servers still read.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`
### Procedure
- Add the mapping from a supplied capacity level to the capability state and the degraded reason code, using the constant the contract row adds.
- Keep the existing argument shape; the level arrives with the capability map the caller already passes.
### Method
- Reuse `CapabilityState` and the contract constants; no new dataclass and no new response key.
- A `None` level writes no reason code, which is how an unconfigured metric stays unreported.
### Details
- The degraded status itself is already derived from `degraded_reasons`; the capacity code joins the same list, so status semantics are unchanged.

## Compatibility considerations
- Every MCP server's health endpoint calls this builder, so a behavior change here is visible to all servers; keeping the mapping additive keeps each server's existing body identical when no level is supplied.
- `tests/mcp_servers/test_health_response.py` is the health-body test, handled as its own Plan row (row 41).

## Security considerations
- No new trust boundary; the module reports a level the caller computed. No sensitive value is written: the body carries the reason code, not a measurement.

## Rollback considerations
- Revert the commit; the reason code it writes is defined by Plan row 36 and must be reverted together.

## Validation plan
- `uv run pytest tests/mcp_servers/test_health_response.py` (Plan row 41)
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity-critical store is reported through the capability state and the reason code, and the health body reports degraded for it (AC-3).

## Out of Scope
- The reason-code vocabulary, the readiness classification, and the store measurement.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan row 36 |
| 2 | Add or update tests per Validation plan | Pending | — | — | Test is Plan row 41, not a companion |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is Plan row 48 |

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
- **Requirement ID**: `REQ-007`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/mcp_servers/health_response.py`
