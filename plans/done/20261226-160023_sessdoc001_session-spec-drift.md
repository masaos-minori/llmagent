## Goal
- Make two statements of the session state model document match the code, so that readers do not rely on an audit record or a write guarantee that does not exist.

## Priority
Medium

## Scope
- **In-Scope**: The title-fallback audit description and the turn-persistence-boundary write statement in the state model document.
- **Out-of-Scope**: Any change to `scripts/`; other statements of the same document that the session Plans for interrupted turns, locking, identity reuse, and load integrity change.
- **Dependencies**: N/A: none. The sessturn001, sessproc001, sessid001, and sessload001 Plans edit other parts of the same document and are ordered after this one.

## Background
N/A: covered by Summary

## Problem
- Confirmed (reproduced by calling the emitter): the title-fallback section of `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` documents an audit entry `session_title_fallback ... error=<exception class>`. `scripts/agent/commands/session_title.py` appends a `privileged_action` event with the fixed `error_code` `provider_error`, the `generation`, and the `session_id`. The exception class goes only to the log line. The record is appended only when the fallback title was persisted.
- Confirmed by reading code: the same document says the turn boundary owns every `messages` write of a turn, but `save_memory_position` in `scripts/agent/session_message_repo.py` writes a row outside it. `persist_rows_before_coverage` calls it during a turn (`scripts/agent/context_payload.py`), and `delete_messages_from` deliberately leaves the row.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Correct the document. The code behavior is intentional in both cases.

## Requirements
- `REQ-001`: The title-fallback text MUST state that the audit record is a `privileged_action` event with `error_code` `provider_error`, the `generation`, and the `session_id`, appended only when the fallback title was persisted, and that the exception class appears only in the log line.
- `REQ-002`: The boundary text MUST state that the memory position row is the one `messages` write outside the boundary: it can be written during a turn for earlier turns' rows, and compensation leaves it.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the fallback audit sentence and the Turn Persistence Boundary paragraph. | Both statements contradict the code. | REQ-001, REQ-002 | `scripts/agent/commands/session_title.py` `_emit_fallback_audit` and `_ERROR_CODE_GENERATION`; `scripts/agent/session_message_repo.py` `save_memory_position`; `scripts/agent/context_payload.py` `_extract_before_coverage` (checked in Step 3) | N/A: documentation only | Verified |

### Direct route details
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`: location: section Session Title (sentence starting `All failure cases are non-blocking`) and section Turn Persistence Boundary (first paragraph); method: rewrite the two sentences as REQ-001 and REQ-002 state; validation: uv run python tools/run_validation_gates.py

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/session_title.py` | Source of the audit record fields. | REQ-001 |
| `scripts/agent/session_message_repo.py` | `save_memory_position` and `delete_messages_from`. | REQ-002 |
| `scripts/agent/context_payload.py` | The in-turn caller of the position write. | REQ-002 |
| `docs/41_db/db_10_audit_store.md` | Closed audit error vocabulary that the code follows. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): The document names the event type, the error code, and the recorded fields of the fallback audit record, and no longer names `session_title_fallback ... error=<exception class>` as an audit entry.
- `AC-2` (REQ-002): The boundary paragraph names the memory position row as the exception and says why compensation keeps it.

## Tests
- REQ-001, REQ-002: documentation consistency checks selected by `tools/run_validation_gates.py`. No code test: no behavior changes.

## Documentation Impact
The Plan is a documentation change (REQ-001, REQ-002) to the Agent state model document.

## Assumptions
- The audit record shape is the intended one, because the code comment cites the closed `error_code` vocabulary (`docs/41_db/db_10_audit_store.md`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None open. Decision taken: fix the document, not the audit event. | N/A: decided | N/A: decided | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: prose only | N/A | N/A | not applicable (not deployed) |

## Design
Path A, documentation only. `count_and_report(..., "session_title_fallback", "session_title")` remains a counter tag for an unwritten record and is not an audit entry; the document may mention it only as such. Consumer scan: not applicable. Module and skill size: not affected (a `docs/` file).

## Implementation steps
1. **Phase 1: Correct the two statements**
   - [ ] Rewrite the fallback audit sentence (REQ-001; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)
   - [ ] State the memory position exception in the boundary paragraph (REQ-002; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)
   - [ ] Run the documentation gates (REQ-001, REQ-002; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Documentation check | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time: the file is unchanged |

## Risks
- **Risk**: A later session Plan edits the same section and re-introduces the old wording. → **Mitigation**: Order those Plans after this one; each states only its own sentences.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the two statements | Completed | 20261226-171626 | 20261226-171626 | Files: docs/23_agent/agent_04_01_state-and-persistence-state-model.md. run_validation_gates pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152542_sessdoc001_session-spec-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160023
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem, first item | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 1 | AC-1 | Documentation gates | Confirmed by repository evidence |
| REQ-002 | Problem, second item | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 1 | AC-2 | Documentation gates | Confirmed by repository evidence |
