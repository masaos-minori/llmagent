## Goal

State the implemented HTTP 410 `replay_position_expired` contract and consumer handling for `/replay` and `/subscribe` in the replay endpoint document (REQ-003; AC-3).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_11_replay_endpoint.md` (Plan row 13).

## Assumptions

- The "Retained History and Expired Positions" section (`:66-68`) already names `earliest_available_seq`, the 410 status, and the `replay_position_expired` error code, and ends with the gap sentence "the implementation ... does not enforce the floor yet (EVENTBUS-002)".
- Documents 06-07 define the implemented response body fields.

## Design decisions

- Keep the section's existing sentences and replace only the closing gap sentence with the implemented contract: the response body carries `error="replay_position_expired"`, `requested_seq`, and `earliest_available_seq` (Plan AC-3), matching document 06.
- Add the consumer-handling guidance the Plan's Risk row requires: a below-floor position must be re-established from the reported floor value, and no consumer offset advances on rejection.

## Alternatives considered

- N/A: the contract section already exists and needs only its gap closed.

## Implementation
### Target file
`docs/24_eventbus/eventbus_11_replay_endpoint.md`

### Procedure

- In "Retained History and Expired Positions" (`:66-68`): drop "which does not enforce the floor yet (EVENTBUS-002)" and record the implemented behavior on both `/replay` and `/subscribe`, including the body fields and that the check runs before any fetch, count, delivery, or offset write.
- "Invalid Parameters" (`:61-64`): keep the sentence that 410 is a retention condition, not a 422 parameter error.

### Method

- Documentation-only edit; no generated content in this file.

### Details

- Keep the cross-reference to `eventbus_03_dlq_operations.md` for the subscribe resume case (document 23 rewrites its clauses).

## Compatibility considerations

- The file is 3169 B, far below the docs size gate; no ceiling entry needed.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-3: the document states the 410 body contract as implemented behavior with no remaining EVENTBUS-002 gap sentence for the floor.

## Out of Scope

- The health and config documentation (documents 15-16) and the governance closure itself (document 20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-110742 | 20261129-110742 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |
| 2 | Run the validation sequence (`rules/tool-gates.md` docs checks) | Completed | 20261129-110742 | 20261129-110742 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_11_replay_endpoint.md`
