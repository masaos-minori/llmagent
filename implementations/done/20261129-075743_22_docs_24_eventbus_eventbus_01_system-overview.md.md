## Goal

Rewrite the Retention bullet and the Known Issues sentence so a closed `EVENTBUS-002` is no
longer described as unimplemented (REQ-006; AC-6).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_01_system-overview.md` (Plan row 22).

## Assumptions

- Document 20 closes `EVENTBUS-002` before this edit (Plan step 7 order).
- The retention behavior this Plan ships is what the overview may state as implemented; the
  missing EventBus-generated event timestamp and the age signal remain a documented gap
  (Plan UNK-04) and must not be claimed as implemented.

## Design decisions

- Keep the bullet's existing cross-reference to `eventbus_05_dlq_offsets_and_delivery_semantics.md`
  as the normative statement of the retention contract; the overview summarizes, it does not restate the contract.
- State the gap without a Known Issue citation, matching the pattern document 24 uses for
  the remaining gaps.

## Alternatives considered

- N/A: single documentation target with two sentences to correct.

## Implementation
### Target file
`docs/24_eventbus/eventbus_01_system-overview.md`

### Procedure

- Retention bullet (`:39`): replace "it is not yet implemented (EVENTBUS-002)" with the
  implemented behavior: state-aware, bounded retention with the participant registry, the
  blocker-checked single-transaction purge, and the persisted replay floor (ADR-006 Decision
  Details 18 to 20); add that no age criterion is applied because the `events` table stores no
  EventBus-generated event timestamp yet.
- Known Issues sentence (`:61`): drop the `EVENTBUS-002` clause (retention, replay floor, and
  capacity signals are not implemented), keeping the `EVENTBUS-001` clause and the governance
  pointer.

### Method

- Edit the two sentences in place; no section restructuring.

### Details

- The overview must keep the `eventbus_05_dlq_offsets_and_delivery_semantics.md` pointer for
  offset and resume semantics, including the ACK-order obligation.

## Compatibility considerations

- Same-sentence overlap with Plan adrr005 applies to `eventbus_00_document-guide.md`
  (document 21), not to this file: `:61` names both issues in one sentence, so the adrr005
  edit of the same sentence must be rebased between the Plan commits (Plan Assumptions).

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_01_system-overview.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-6: the overview describes retention and the replay floor as implemented behavior and no
  longer cites `EVENTBUS-002`, while the event-timestamp gap stays stated as a gap.

## Out of Scope

- Closing `EVENTBUS-002` (document 20) and the endpoint-level contracts (documents 13-15).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112125 | 20261129-112125 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |
| 2 | Run the documentation checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112125 | 20261129-112125 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |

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
- **Requirement ID**: `REQ-006` (register evidence and close `EVENTBUS-002`)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_01_system-overview.md`
