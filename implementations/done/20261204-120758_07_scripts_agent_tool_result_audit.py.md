## Goal

Make the bridge emit the two phases of one operation and classify a completion failure by the state reached.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 3 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 07): Modify: emit the intent event for the call, emit the completion event after the result, and classify a completion-commit failure by the state reached.

## Assumptions

- Sequencing dependency (Step 8b, 2026-12-04): Plan `auditsql003` row 17 switches this bridge's sink to the client first; the intent and completion phases belong to this Plan.
- `SHARED-009`: assertions run against the stand-in client until the Writer entry resolves.
- Baseline (2026-12-04): `record_tool_exec()` lines 24-46 passes `idempotency_key=call_id` and `dedup_state`; `record_transport_failure()` lines 49-62.
- Correction (re-measured 2026-12-06, HEAD `7df285b9c3aa`): the ranges start at the `def` lines, 23 and 50, and `record_transport_failure()` runs to line 64; both claims are off by one. The call-id passthrough and `dedup_state` are as described.
- Correction (2026-12-06): the contract cannot carry a `phase` detail on the agent-side record. `DETAILS_ALLOW_LIST` registers `phase` only for `mcp_tool_exec` (`scripts/audit_store/events.py` line 154), and `tool_exec` allow-lists `operation_type`, `resource_scope`, `dedup_state`, `execution_snapshot_json`, `artifact_uri` (line 191). `call` is not a details key at all: events.py maps it to the contract field `operation_id`, which `scripts/agent/tool_audit.py::build_event()` does not populate. Both files are outside this Plan's frozen target table, so the two-phase emission needs an owner decision before Step 3d.
- Owner decision (2026-12-06): do not register a new details key or change the allow list. The two-phase shape of this row is expressed through the record shape and the `intent`/`completion` phase vocabulary, and the intent failure is reported through the existing closed code `database_unavailable` (Plan row 6). The correlation key is the existing `idempotency_key` carrier, not `operation_id`.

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

Recorded during implementation (2026-12-06): the two phases are told apart by `outcome` (`allowed`
for the intent, `ok` for the completion), the vocabulary the File delete reference implementation
uses, and joined on `idempotency_key_hash` plus `args_hash`; the classifier is called from the
runner at the completion-commit failure (Plan row 6). The two new bridge functions are registered
in `registry/manifests/agent_api.yaml` and the generated reference table.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261206-131431 | record_tool_intent() and classify_completion_audit_failure() added; the client append is the acknowledgment, a refused append fails closed. |
| 2 | Add the two-phase emission per Procedure/Method and the companion assertions | Completed | — | 20261206-131431 | companion join asserted on the contract carrier (idempotency_key_hash) and args_hash against the stand-in client; 2 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261206-131431 | release unit B boundary: full suite 17614 passed, 4 skipped, 1 pre-existing HEAD failure (tests/docs/test_command_docs_sync.py, out of scope); diff-cover 100% on changed lines; fast gates and pre-commit pass. |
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
