## Goal

Make the bridge emit the two phases of one operation and classify a completion failure by the state reached.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 3 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 07): Modify: emit the intent event for the call, emit the completion event after the result, and classify a completion-commit failure by the state reached.

## Assumptions

- Sequencing dependency (Step 8b, 2026-12-04): Plan `auditsql003` row 17 switches this bridge's sink to the client first; the intent and completion phases belong to this Plan.
- `SHARED-009`: assertions run against the stand-in client until the Writer entry resolves.
- Baseline (2026-12-04): `record_tool_exec()` lines 24-46 passes `idempotency_key=call_id` and `dedup_state`; `record_transport_failure()` lines 49-62.

## Design decisions

- The bridge already carries the logical call id, which is the operation id for the join, so intent and completion events of one operation share it.

## Alternatives considered

N/A: a second record path is what the contract plan forbids.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`

### Procedure
Emit the intent event, then the completion event after the result; classify a completion-commit failure by the state reached.

### Method
Build both records through the contract shape and append through the client; keep the existing call-id passthrough.

### Details
The correlation join is asserted in `tests/agent/test_dedup_audit_correlation.py` (companion).

### Companion test files
- `tests/agent/test_dedup_audit_correlation.py`
  - Procedure: Assert the join by the logical call id, `args_hash`, and the audit `call` field for an intent and a completion event of one operation.
  - Validation: `uv run pytest tests/agent/test_dedup_audit_correlation.py -q`.

## Compatibility considerations

Leaf with one importer, `scripts/agent/tool_runner.py` (Plan row 6).

## Security considerations

Fail-closed: a completion-commit failure is reported, never dropped.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_dedup_audit_correlation.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Intent and completion events of one operation are asserted through the client with the correlation key.

## Out of Scope

The intent-gate placement, which Plan row 6 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add the two-phase emission per Procedure/Method and the companion assertions | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-005, REQ-006, REQ-010; AC-4, AC-5, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/tool_result_audit.py`, `tests/agent/test_dedup_audit_correlation.py`
