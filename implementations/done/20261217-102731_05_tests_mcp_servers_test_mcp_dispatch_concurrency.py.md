## Goal
Give `TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs` more than 0.7 s of margin before the first renewal (`REQ-006`) and record characterization and mechanism (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `tests/mcp_servers/test_mcp_dispatch_concurrency.py` only; `scripts/mcp_servers/dedup_gate.py` and `dispatch.py` MUST NOT change.

## Assumptions
- Mechanism: the heartbeat renews every `store.lease_seconds / 2` (`scripts/mcp_servers/dedup_gate.py:397-450`); with `LEASE_SECONDS = 1` the first renewal is at 0.5 s and the handler ends at 1.2 s (`tests/mcp_servers/test_mcp_dispatch_concurrency.py:150`, `:196`), so an event-loop stall above 0.7 s puts `handler-end` before `renew` and fails `:208`. Label: `Strongly implied by code`; two occurrences, both `passes alone`.
- The class constant feeds three places: both fixtures (`:156`, `:175`), the node (`:196`) and `test_lost_lease_surfaces_without_redispatch` (`:219`, `1.4 * LEASE_SECONDS`). With 2 the node handler lasts 2.4 s, the lost-lease test 2.8 s.

## Design decisions
- Change the one class constant rather than the handler length, so the 1.2x and 1.4x ratios that define the cases stay intact.

## Alternatives considered
- A node-local lease only: the fixture reads the class constant, so it would need a second fixture; rejected as larger than needed.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch_concurrency.py`

### Procedure
1. Characterize with `--rerun-alone`; record the label.
2. Set `LEASE_SECONDS = 2` at `:150`.

### Method
- Single-line constant change; update the node docstring only if it states the 1 s value (verify with `rg -n "1 s|1s" tests/mcp_servers/test_mcp_dispatch_concurrency.py`).

### Details
- The first renewal now happens at 1.0 s against a 2.4 s handler, a margin of 1.4 s; the class adds about 3 s of runtime in total.

## Compatibility considerations
N/A: test-only change; `TestConcurrentDispatch` uses its own constants.

## Security considerations
N/A: test-only change; no runtime, credential or trust-boundary effect.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch_concurrency.py -p no:randomly -q` (all three `TestLeaseHeartbeat` cases pass).
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the file.

## Completion criteria
- The node still asserts `events.index("renew") < events.index("handler-end")` with a lease of at least 2 s.
- `scripts/` is unchanged.

## Out of Scope
- `TestConcurrentDispatch`, the production heartbeat interval, the five-run series.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize `test_lease_renewed_while_the_handler_runs` with `--rerun-alone`; record the label | Completed | 20261217-111727 | 20261217-111727 |  |
| 2 | Raise `TestLeaseHeartbeat.LEASE_SECONDS` to 2 | Completed | 20261217-111727 | 20261217-111727 |  |
| 3 | Run the targeted validation commands and ruff/mypy on the file | Completed | 20261217-111727 | 20261217-111727 |  |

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
- **Requirement ID**: `REQ-006`, `REQ-001`
- **Source issue**: issues/done/20261215-064740_flaky001_flaky-full-suite-nodes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-100628_flaky001_flaky-full-suite-nodes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102731
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch_concurrency.py`
