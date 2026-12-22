## Goal

Record the shipped threading posture in the "Threading boundary" section: the two patterns that now
exist (serialized cross-thread `StateStore` reuse; dedicated single-worker audit-append executor)
and the recorded posture decision (offload, not an event-loop exception).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): final row of the original pass; documents the behavior landed in rows 01-08

## Assumptions
- The shipped code matches the procedure designs of rows 01-07 when this row is executed last in the batch order.

## Design decisions
- State current behavior only (no historical phrasing; `check_docs_quality` history rule). Keep the existing default rule and the single authorized exception text; add the `StateStore` case as an instance of the authorized exception, and one paragraph for the audit-append executor.

## Alternatives considered
- Recording the decision outside the doc (issue comment only): rejected — REQ-006 requires the doc section itself to name the posture decision.

## Implementation
### Target file
`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

### Procedure
- In the "Threading boundary" section, add: `StateStore` opens its long-lived workflow connection with `check_same_thread=False`, uses it sequentially under an internal per-operation lock, and turn-path calls execute off the loop via `asyncio.to_thread`.
- Add the dedicated single-worker audit-append executor owned by `agent.tool_audit`, including the FIFO arrival-order guarantee for gathered tool groups.

### Details
- English; present tense; no claim about non-turn-path sync call sites (they are out of scope).

## Compatibility considerations
- The existing "Threading boundary" statements (default rule, single authorized exception, turn-boundary pattern) stay valid; the added text only extends the exception instance list and the executor pattern, so `check_docs_consistency.py --domain agent` doc cross-references stay consistent.

## Security considerations
N/A.

## Rollback considerations
Doc-only revert (git); no code coupling.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` (and `--domain agent` per the Documentation Impact section); docs gate via `uv run python tools/run_validation_gates.py`.

## Completion criteria
The section describes exactly the shipped patterns and names the posture decision (AC-6).

## Out of Scope
`agent_03_03` and `agent_04_03` text changes (checked for consistency, no change needed per Documentation Impact).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | The Threading boundary section now names the two shipped instances (`StateStore` per-operation lock, `AuditStore` whole-transaction lock) and the dedicated single-worker audit-append executor with the FIFO arrival-order guarantee; the synchronous halt-write exception sentence added (:56-58). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Docs-only row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | `check_docs_consistency.py --domain db` and `check_docs_structure.py` green (2026-12-22). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation itself. |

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
- **Requirement ID**: REQ-006
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-22 10:23:47 JST
- **Related target files**: `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`
