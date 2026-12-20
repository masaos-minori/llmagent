## Goal

Confirm that `scripts/mcp_servers/mdq/mdq_capacity.py` behaves as designed, so the recorded cause stays a test-fixture gap rather than a sampler fault (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 4 of `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: the tracker property is at `scripts/mcp_servers/mdq/mdq_capacity.py:66` (`@property`; the `def tracker` line is `:67`), the freshness-gated `refresh()` at `:71` with the gate test at `:80-81`, and the measurement call at `:86`; construction performs no measurement, which the docstring at `:44` states and `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` pins.
- The integrity branch that reports `critical` at once is at `scripts/shared/capacity_metrics.py:220`, and `worst_level` contributes only measured-and-configured metrics (`scripts/db/maintenance.py:664`), so in a test run the only measured configured metric is `free_disk` (`scripts/shared/capacity_metrics.py:77`, low-water direction). This is the path the three test files read without supplying an input, and it is the fixture gap, not a defect here.
- Report-only citation-drift findings are recorded in the Plan's Assumptions.

## Design decisions

- A verify-only row changes nothing; the gate proves the recorded decision is consistent with the source.
- The seam belongs to the test files (rows 1-3): a test-owned tracker is a test input, and this module's freshness gate must not be weakened to make a test deterministic.

## Alternatives considered

N/A: changing the sampler to accept an injected level is closed by the Plan (REQ-001, REQ-007); the handler convention is what `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` pins.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_capacity.py`

### Procedure
Confirm the two contract members the tests read stay unchanged: `refresh()` measures only when unmeasured or past the window, and `tracker` returns the recorded level for store `mdq`. No edit.

### Method
Read `scripts/mcp_servers/mdq/mdq_capacity.py:66`, `:71`, `:86` and run the wiring control; no edit.

### Details
Lightweight row: verification only, no code change. The three procedure documents of rows 1-3 must not contradict this contract: their stand-in supplies both members the handlers read.

## Compatibility considerations

`tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` is the existing pin for construction and the call sites; it must stay green after the test-side change.

## Security considerations

N/A: verification; the module continues to read only the store path it is given, and tests keep `/opt/llm` paths closed through `tests/conftest.py` (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py -p no:randomly` — green.
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The wiring control passes with this module unchanged, which confirms the recorded cause: the production mapping is correct and the tests lacked their own input.

## Out of Scope

The seam and the pins (rows 1-3), `config/mdq_mcp_server.toml` thresholds, the known-failures baseline, and the eventbus health flakiness filed as `ebhealth001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the tracker and freshness-gate contract (REQ-001) | Completed | — | — | no edit cycle 2026-12-20: citations confirmed (:66 @property / :67 def tracker, :71 refresh, gate at :80-81, measurement at :86, no measurement at construction, docstring :44); capacity_metrics.py:220 integrity branch and :77 low_water, maintenance.py:664 worst_level confirmed; wiring control green (11 passed); no edit |
| 2 | Run the wiring control (REQ-006) | Completed | — | — | test-only change elsewhere cycle 2026-12-20: citations confirmed (:66 @property / :67 def tracker, :71 refresh, gate at :80-81, measurement at :86, no measurement at construction, docstring :44); capacity_metrics.py:220 integrity branch and :77 low_water, maintenance.py:664 worst_level confirmed; wiring control green (11 passed); no edit |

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
- **Related target files**: `scripts/mcp_servers/mdq/mdq_capacity.py`
