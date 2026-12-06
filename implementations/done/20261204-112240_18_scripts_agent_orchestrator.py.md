## Goal

Report audit failure inside exception handling instead of hiding it.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 18): Modify: audit failure inside exception handling is reported, not swallowed.

## Assumptions

- The counter source must be stated against the fail-closed decision (ADR-018 Decision 7, INV-04).

## Design decisions

- Failure behavior is a caller-visible state, not a log line.

## Alternatives considered

N/A: swallowing an audit failure is the defect the issue names.

## Implementation
### Target file
`scripts/agent/orchestrator.py`

### Procedure
Report the audit failure raised inside the `finally` blocks (lines 219, 229).

### Method
Propagate the typed unavailable or failure state to the caller-visible reporting; keep the exception-handling behavior for non-audit errors unchanged.

### Details
This is the highest-impact Agent consumer test-wise; the counted-failure reconciliation is recorded in the audit doc by Plan row 57.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: Assert that an audit failure is reported inside exception handling.
  - Validation: `uv run pytest tests/agent/test_orchestrator.py -q`.

## Compatibility considerations

236 internal importers through the orchestrator path.

## Security considerations

Fail-closed: no silent drop of audit evidence.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_orchestrator.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

An audit failure in exception handling is observable to the caller and asserted.

## Out of Scope

The per-server counted-failure wording recorded in the MCP audit doc (Plan row 57).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/orchestrator.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_orchestrator.py: 150 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-011 (counted-failure policy reconciled with the fail-closed decision, counter source stated), REQ-014 (assertions updated without weakening)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`
