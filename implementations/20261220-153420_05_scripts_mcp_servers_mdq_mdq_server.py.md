## Goal

Confirm that `scripts/mcp_servers/mdq/mdq_server.py`'s handler wiring is the intended `f57033105` behavior, so the fix stays on the test side and the server is not changed to make a test pass (REQ-001, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 5 of `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: the sampler import is at `scripts/mcp_servers/mdq/mdq_server.py:42`, the module state at `:84` and `:90`, and the handler reads at `:290`, `:302`, `:547`, `:549`. The refresh-then-pass order is the convention the module docstring records and `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` pins.
- Report-only citation-drift findings are recorded in the Plan's Assumptions.
- The import-layer contract is unchanged: `mcp_servers.mdq.mdq_server` fan-in 1, fan-out 20, no cycle touching the module (`tools/scan_import_graph.py` at the evidence revision), and the test-side seam adds no import edge.

## Design decisions

- A verify-only row changes nothing; the guard and the health body keep reading the process-global tracker, and the tests supply their own input instead (rows 1-3).

## Alternatives considered

N/A: making the handler accept a per-request tracker, or reading the level from the config, is closed by the Plan (REQ-001); the handler convention is the pinned contract.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure
Confirm the four call sites stay unchanged: `:290` and `:302` refresh then pass `_capacity.tracker` to the write path, `:547` refreshes and `:549` passes the tracker to `check_health`. No edit.

### Method
Read the cited lines and run the import-layer gate plus the wiring control; no edit.

### Details
Lightweight row: verification only, no code change. The test-side stand-in must satisfy exactly the two members these call sites use, `refresh()` and `tracker`, so no handler change is needed for the seam to work.

## Compatibility considerations

The write guard's refusal shape (`scripts/mcp_servers/mdq/mdq_service.py:158-176`, refusal at `:173`) is what the audit file asserts through `details_json`; the change on the test side must not alter that shape.

## Security considerations

N/A: verification; no production path is read by the changed tests and `tests/conftest.py` keeps every `/opt/llm` path closed (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `PYTHONPATH=scripts uv run lint-imports` — no new edge, no cycle.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py -p no:randomly` — green.
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The handler wiring passes unchanged and the import-layer gate stays clean, which confirms the recorded cause: the tests lacked their own capacity input, not a wiring defect.

## Out of Scope

The seam and the pins (rows 1-3), `config/mdq_mcp_server.toml` thresholds, the known-failures baseline, and the eventbus health flakiness filed as `ebhealth001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the handler wiring and the import-layer contract (REQ-001, REQ-007) | Completed | — | — | no edit cycle 2026-12-20: call sites confirmed (:42 import, :84 and :90 module state, :290, :302, :547, :549 refresh-then-pass); lint-imports 10 kept 0 broken; graph fan-in 1 fan-out 20 no cycle; wiring control green; no edit |
| 2 | Run `lint-imports` and the wiring control (REQ-006) | Completed | — | — | test-only change elsewhere cycle 2026-12-20: call sites confirmed (:42 import, :84 and :90 module state, :290, :302, :547, :549 refresh-then-pass); lint-imports 10 kept 0 broken; graph fan-in 1 fan-out 20 no cycle; wiring control green; no edit |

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
- **Requirement ID**: `REQ-001` (the recorded cause decision), `REQ-007` (constraints: no production change, thresholds unchanged)
- **Source issue**: `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-153420
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`
