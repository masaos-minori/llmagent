## Goal

Confirm that `scripts/mcp_servers/mdq/health_check.py` composes the corpus capability as the documented contract, so the recorded cause stays a test-fixture gap rather than a mapping defect (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 6 of `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: `_corpus_capability` is at `scripts/mcp_servers/mdq/health_check.py:95`, the documented `ok`-to-`degraded` mapping sentence is at `:111`, and the mapping is applied at `:124` through `capability_state_for_level`, defined at `scripts/mcp_servers/health_response.py:56` and documented at `:70-75`. The injection demonstration confirmed the mapping behaves as documented: a supplied `critical` level reports `degraded` with the capacity reason code, an `ok` level reports `ok` with no code.
- The observed condition stays authoritative when it already reports more than `ok` (`scripts/mcp_servers/mdq/health_check.py:112`), so the degraded and unavailable tests in the changed test files keep their existing pins unchanged (REQ-003).
- Report-only citation-drift findings are recorded in the Plan's Assumptions.

## Design decisions

- A verify-only row changes nothing; the gate proves the recorded decision is consistent with the source.
- No new doc contract statement is needed: `Documentation Impact` is None, and ADR-006's mapping matches the code as verified.

## Alternatives considered

N/A: changing the mapping is closed by the Plan (REQ-001, REQ-007); the mapping is the shared producer contract already pinned by its own tests.

## Implementation
### Target file
`scripts/mcp_servers/mdq/health_check.py`

### Procedure
Confirm the three cited parts stay unchanged: the capability composition at `:95`, the documented mapping sentence at `:111`, the application at `:124`. No edit.

### Method
Read the cited lines and run the health tests plus the mapping tests; no edit.

### Details
Lightweight row: verification only, no code change. The pins added by rows 1 and 3 assert the composition through the seam, which is what these files claim; they must not re-assert the mapping itself, which `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` already pins.

## Compatibility considerations

The health-body shape (`report.ready`, `report.capabilities`, `report.degraded_reasons`) that `parse_health_body` produces stays the same, so no documentation or contract change is required; the pending `mcpready001` work on `scripts/mcp_servers/health_response.py` is a separate plan and this row targets no overlap.

## Security considerations

N/A: verification; the health body still carries no configuration path, database path, or database-wide count (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_health.py tests/mcp_servers/mdq/test_mdq_health_endpoint.py -p no:randomly` — green after the test-side change.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py -p no:randomly` — the mapping pins stay green.
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The mapping and the composition pass unchanged against the changed tests, which confirms the recorded cause: the tests read the level without supplying one.

## Out of Scope

The seam and the pins (rows 1-3), `config/mdq_mcp_server.toml` thresholds, the known-failures baseline, and the eventbus health flakiness filed as `ebhealth001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the capability composition and the documented mapping (REQ-001) | Pending | — | — | no edit |
| 2 | Run the health tests and the mapping control (REQ-006) | Pending | — | — | test-only change elsewhere |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01 and UNK-02 are non-blocking | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the recorded cause decision with the injection demonstration as evidence)
- **Source issue**: `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-153420
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`
