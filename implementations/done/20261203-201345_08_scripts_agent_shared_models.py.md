## Goal

Add the `write_outcome` (new) field to `ToolExecEvent` so the Agent audit record carries the outcome as data, per `REQ-007` (record in the Agent audit).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Event-field style follows the existing `ToolExecEvent` conventions; the audit-store column stays out of scope (Plan Assumptions).

## Design decisions

- The outcome is recorded as event data, not as part of the result text (Plan reason); `agent.shared.models -> shared.write_outcome` is the contract-legal direction.
- Note (Step 3a correction): `dedup_state` is not an event field — the writer adds it to the payload only when non-empty (`scripts/agent/tool_audit.py:302-303`); the outcome follows the event-field path, not that payload pattern.

## Alternatives considered

- Encode the outcome in the event text: rejected per REQ-007's data requirement.

## Compatibility considerations

- Event consumers that do not read the field keep working with the empty default.

## Security considerations

- N/A: data field addition only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/agent/shared/models.py`

### Procedure
Add the `write_outcome` (new) field to `ToolExecEvent` (lines 41-64), typed with `WriteOutcome`, default `""`.

### Method
Match the existing event-model field style (`error_type` is the closest precedent); no changes to other event types.

### Details

- The writer in document 09 and the bridge in document 10 carry the value into this field.
- Verification correction (2026-12-03 recheck): lines 41-64 match the current source. Because `audit_tool_exec` serializes the event with `dataclasses.asdict()` (`scripts/agent/tool_audit.py:300`), the added field changes the `tool_exec` payload key set; the exact key-set assertion in `tests/agent/test_tool_audit.py:393-410` must gain `write_outcome` (document 19).

### Companion test files
- `tests/agent/test_tool_models.py` (row 18)
  - Procedure: assert `ToolExecEvent` carries the outcome field.
  - Validation: `uv run pytest tests/agent/test_tool_models.py`

## Validation plan

- Event field test via the companion above; full sequence per `rules/toolchain.md`.

## Completion criteria

- `ToolExecEvent` exposes the field with an empty default; companion assertion passes.

## Out of Scope

- The audit-store `audit_events` emitter gap (`scripts/audit_store/events.py:181`) belongs to the auditsql004 plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: write_outcome field added to ToolExecEvent as event data (REQ-007); the asdict payload key set change is recorded in document 19 |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Executed: 4 pins added in tests/agent/test_tool_models.py (companion row 18) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-007` (record in the Agent audit)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/agent/shared/models.py`, `tests/agent/test_tool_models.py`
