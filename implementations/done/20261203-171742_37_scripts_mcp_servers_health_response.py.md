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
- Correction on what the mapping can change: the body's top-level `status` and `ready` are derived from `deps` and the security posture (`scripts/mcp_servers/health_response.py:95` after the mapping was added), not from the capability map, so this row cannot make the top-level status `degraded` for a capacity level without changing the derivation for every server. AC-3 is satisfied at the capability axis: the entry for the store reports `degraded` and carries the reason code, and readiness remains the consumer's decision (Plan row 39).
- Correction on the warning level: the closed vocabulary has one capacity code, and it names the critical condition, so it cannot be written for a warning. The mapping is therefore: `critical` reports `degraded` with `capacity_critical`; `warning` reports `degraded` with no reason code, which is the documented meaning of `degraded` ("a problem that does not make the capability unserviceable"); `ok` and `None` report `ok` with no reason code, because a capability entry may carry a state without a code and an unmeasured metric is not a problem. The store as a whole stays serviceable at critical, because AC-4 keeps the safe reads available.
- Correction on the call shape: `make_health_response()`'s arguments are unchanged, so the mapping is a module-level function, `capability_state_for_level()`, that the producer calls before passing the capability map. `Plan row 38` (`scripts/mcp_servers/mdq/health_check.py`) is the caller for the mdq store; no plan row wires another server to it, so no other call site changes.
- No new key is added to the body: the level is expressed through the existing capability state and reason code, so `parse_health_body()`'s legacy branch (D-6) and the pinned reason-code set stay the only contract surface.
- The mapping does not decide readiness; readiness is the consumer's decision in `scripts/agent/services/mcp_health.py` (Plan row 39). This module only reports.

## Alternatives considered
- Computing the level inside this module — rejected: measurement belongs to the DB collector (Plan row 18) and this module has no store access.
- Adding a capacity-specific field to the response body — rejected: the body shape is the contract, and a new key would break the legacy branch that un-migrated servers still read.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`
### Procedure
- Add the mapping from a supplied capacity level to the capability state and the degraded reason code, using the constant the contract row adds: `capability_state_for_level(level)`, implemented through the contract's state constants and the capacity reason code.
- Keep the existing argument shape; the level arrives with the capability map the caller already passes.
### Method
- Reuse `CapabilityState` and the contract constants; no new dataclass and no new response key.
- A `None` level writes no reason code, which is how an unconfigured metric stays unreported.
### Details
- Correction on the degraded status: the status is derived from `deps` and the security posture, not from `degraded_reasons`, so a capacity level does not change the top-level status by itself; the capability entry and the reason list carry it. See the mapping correction in Design decisions.

## Compatibility considerations
- Verified against source: production fan-in is 9 and 12 modules call the builder (`tools/scan_import_graph.py mcp_servers.health_response`), so a behavior change here is visible to all servers; keeping the mapping additive keeps each server's existing body identical when no level is supplied. No call site changes in this row.
- Verified against source: the builder validates the codes it emits through `parse_health_body()` (`scripts/mcp_servers/health_response.py:87-93` after the mapping was added), so the mapping cannot write a code outside the closed vocabulary, and `tests/mcp_servers/test_health_response.py` reports 19 passed unchanged.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | capability_state_for_level() added: critical reports degraded plus the capacity reason code, warning reports degraded with no code (the closed vocabulary has one capacity code and it names the critical condition), ok and None report ok with no code. The builder's arguments are unchanged, so the producer calls the mapping before passing the capability map; Plan row 38 is the caller. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-04 | 2026-12-04 | Delivered by Plan row 41, which adds TestCapacityCapabilityMapping (5 cases) to tests/mcp_servers/test_health_response.py; the file reports 24 passed. Level asserted through the capability entry and the reason list, and one case asserts the round trip through parse_health_body(). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | ruff and mypy pass on the module; tests/mcp_servers/test_health_response.py reports 19 passed unchanged; check_test_taxonomy, generate_reference_table --check, lint-imports (10 kept) and the validation gates pass. Module 6996 B. Importer count verified as production fan-in 9 with 12 call sites. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 2026-12-04 | — | documentation is Plan row 48; nothing to update in this row. |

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
