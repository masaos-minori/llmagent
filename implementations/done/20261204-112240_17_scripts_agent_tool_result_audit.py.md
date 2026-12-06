## Goal

Make the execution-record bridge write through the client with the contract shape.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 17): Modify: `record_tool_exec()` and `record_transport_failure()` write through the client.

## Assumptions

- Sequencing dependency (Step 8b, 2026-12-04): Plan `auditsql004` owns the intent-before-dispatch gate on this file and executes after this Plan for the client entry point; this row only switches the sink, the intent-phase work stays in that Plan.
- `SHARED-009`: assertions run against the stand-in client.

## Design decisions

- The bridge already carries the logical call id, so identity is passed once through the client.

## Alternatives considered

N/A: an emitter with its own shape and failure handling is the state the Plan removes.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`

### Procedure
Write `record_tool_exec()` (line 24) and `record_transport_failure()` (line 51, re-measured 2026-12-04) through the client.

### Method
Keep the `idempotency_key=call_id` and `dedup_state` inputs; replace the local record build and write with the client append.

### Details
Called from `scripts/agent/tool_runner.py:45`, which this row does not modify.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: Assert execution records through the client and the retained `outcome_unknown`.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py -q`; 2026-12-04 per-file baseline is the reference, the recorded audit-assertion count is not reproducible.

## Compatibility considerations

Leaf with one importer, `scripts/agent/tool_runner.py`.

## Security considerations

Fail-closed; `outcome_unknown` stays a member of `NO_AUTO_RETRY_OUTCOMES`.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_runner.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The bridge has no local shape and no local sink; the retained outcome is asserted.

## Out of Scope

The intent-before-dispatch gate and the outcome vocabulary owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/tool_result_audit.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_tool_runner.py: 120 passed |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-003 (retention of `outcome_unknown`), REQ-005 (one record shape), REQ-009 (caller identity passed once)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/tool_result_audit.py`, `tests/agent/test_tool_runner.py`
