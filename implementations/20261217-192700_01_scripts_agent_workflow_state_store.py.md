## Goal
- Emit the startup recovery summary once per completed pass and document the report attribute as a test seam (`REQ-001`, `REQ-002`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the position of the summary log call in `recover_stale_attempts()`, the docstring sentence about the report attribute and a comment at the attribute assignment in the constructor. The guarded UPDATE, the pair deletion, the reconciliation transaction, the commit placement, the returned count and the first docstring line of `RecoveryReport` stay.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: startup recovery is log-only (option 2): the summary log line is the documented record, the attribute stays only as a test observation seam, and nothing is wired to the stats surfaces. Execution preconditions: the flowrev012 procedure is executed first (the classified rows are typed). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests (the tests are written first and the mutation check recorded), then 03, 04, 05 (docs); one commit.
- Step 3a re-run at HEAD: the summary call still sits inside the `if stale:` block next to the commit; the attribute is read only by tests; the docs still name the attribute (three sentences in `agent_03_03` and the ADR, one clause in `db_07`, which now sits in the logical-recovery paragraph). Overlap judgments (Step 2): the flowrev001, 002, 003, 005 and 012 procedures edit other regions of the store module; the flowrev002 and flowrev015 procedures edit other sentences of `agent_03_03`; compatible, locate by content.


## Design decisions
- The log call moves after the `if stale:` block (next to the report assignment) with identical text and values; the commit and the reconciliation loop stay inside the block.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Write the companion tests first (the live-only test is recorded failing against the current position). 2. Move the log call. 3. Add the seam wording. 4. Run the mutation check.

### Method
- Move the `logger.info("startup recovery: ...")` statement out of the `if stale:` block; the four values are unchanged.
- Docstring: the classification and reconciliation counts are logged in the summary line; the report attribute is a startup-scoped test observation seam, not an operator surface. Add a one-line comment at the attribute initialization saying the same.
- Mutation check recorded as evidence: moving the call back inside the block makes the live-only test fail; revert.

### Details
- A pass with no running rows now also logs the summary line (all counts zero).

### Companion test files
- `tests/agent/workflow/test_state_store.py`
  - Procedure: next to `test_recover_unparseable_lease_is_reported_not_skipped` add tests that capture INFO records of the store logger with `caplog` and assert the summary line with `recovered=0 still_live=1` for one live-leased row and `recovered=0 unparseable=1` for one unparseable row.
  - Validation: `uv run pytest tests/agent/workflow/test_state_store.py -q`; the live-only test fails when the call is inside the `if stale:` block (evidence) and passes after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent/workflow`; `uv run ruff check scripts/agent/workflow tests/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The summary is emitted once per completed pass, the seam is documented and existing readers pass unmodified (`REQ-001`, `REQ-002`, `REQ-007`).

## Out of Scope
- Wiring the counts to stats surfaces; renaming the attribute; recovery behavior; the per-row unparseable log.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests first and record the failing mutation | Pending | — | — | |
| 2 | Move the summary log call and add the seam wording | Pending | — | — | |
| 3 | Run the suites and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-007`
- **Source issue**: issues/20261214-135110_flowrev010_wire-recovery-report-reader.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-210618_flowrev010_wire-recovery-report-reader.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192700
- **Related target files**: `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_state_store.py`