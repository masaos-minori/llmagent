## Goal

Make the runner the place that refuses dispatch before the side effect when the intent is not committed.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 3 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 06): Modify: insert the intent commit between `pending` and `dispatch_starting`, await the Writer acknowledgment, map an intent failure to `audit_intent_persist_failed` (new) with the not-applied outcome, and keep the preview path free of any intent or state row.

## Assumptions

- Sequencing dependency (Step 8b, 2026-12-04): Plan `auditsql003` moves the record path of this call boundary to the client first; this row adds the intent phase on top, not a second record path.
- The intent event is committed through the single client entry point defined by the contract plan; `SHARED-009` means acknowledgment has no runtime counterpart yet, so assertions run against a stand-in client.
- Module size: 24565 B, 8203 B headroom under the 32768 B gate (re-measured 2026-12-04), the tightest target; run `uv run python tools/check_module_size.py` after the change (UNK-07).
- Baseline (2026-12-04): `_record_pending_state()` lines 157-203 fail closed through `IntentRecordUnavailableError` for side-effecting tools, called at line 101, preview returns at line 173.

## Design decisions

- The runner is the single writer of the agent-side state row, so the gate belongs here rather than in a consumer.

## Alternatives considered

N/A: gating after dispatch cannot refuse the side effect.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
Insert the intent commit between `pending` and `dispatch_starting`; map an intent failure or a timeout before dispatch to `audit_intent_persist_failed` (new) with the not-applied outcome; leave the preview path free of any intent or state row.

### Method
Await the client acknowledgment before entering `dispatch_starting`; reuse the failure state that `scripts/agent/tool_exceptions.py` defines for an uncommitted audit-required request.

### Details
The preview guarantee is asserted by `tests/agent/test_tool_preparation.py` (Plan row 16).

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: Fault-injecting fake audit client: no transport call when the intent fails, `applied_audit_failed` when completion fails after `response_received`, zero client calls for a preview.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py -q`.

## Compatibility considerations

The runner is the execution path for the Agent layer; the failure mapping becomes visible to callers.

## Security considerations

Fail-closed per ADR-018 INV-04: an uncommitted intent refuses the side-effecting call, with no automatic retry.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_runner.py -q`.
- `uv run python tools/check_module_size.py`: the file stays under the gate.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The intent gate, the failure mapping, and the preview exclusion are asserted, and the module-size gate passes.

## Out of Scope

The completion-event classification, which Plan row 7 owns; the recovery gate, Plan row 8.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Insert the gate per Procedure/Method and the companion assertions | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the module-size gate | Pending | — | — | |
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
- **Requirement ID**: REQ-004, REQ-005, REQ-008, REQ-010; AC-1, AC-3, AC-7
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`
