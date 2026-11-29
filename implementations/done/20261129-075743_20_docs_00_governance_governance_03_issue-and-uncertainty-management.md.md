## Goal

Remove the resolved `EVENTBUS-002` entry from the governance issue inventory and record the implementation status against `AAL-042` (REQ-006; AC-6).

## Scope
**Release unit**: N/A: evidence-registration row

- Updates `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (Plan row 20).

## Assumptions

- The governance document keeps no closed-out entries: `governance_03:59-60` states that a resolved item is removed from the active inventory, and `:717` sets the resolution rule (implementation and design agree).
- The `AAL-042` approval entry (`:704-711`) already records the approved model (commit `c1eadf27b`); only its implementation status remains to record.

## Design decisions

- Closure is performed as a deletion of the `#### EVENTBUS-002` block (`:214-232`), not a status flip; the durable closing evidence lives in ADR-006 (document 17) and the invariant index and manifest (documents 18-19).
- `AAL-042` gains one implementation-status sentence naming the Plan, the implementation files, and the test files, so the approval record points at the evidence without restating the decision.

## Alternatives considered

- Keeping the entry with `Status: closed`: rejected — it contradicts the document's own removal convention at `:59-60`.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure

- Delete the `#### EVENTBUS-002` heading and its field bullets (`:214-232`).
- Append to the `AAL-042` entry: `- **Implementation status:** implemented by `plans/20261128-182251_adrr004_eventbus-retention-replay.md`; see `scripts/eventbus/retention.py`, `scripts/eventbus/schema.sql`, and the tests `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `tests/eventbus/test_eventbus_health.py`.`
- Leave `AAL-007` and every other entry untouched.

### Method

- Entry-level deletion plus one added bullet; the Part headings and Resolution Rules section are unchanged.

### Details

- Every citation of `EVENTBUS-002` elsewhere under `docs/` must be removed in the same commit (documents 17 and 21-24, 37); `tools/check_known_deviation_sync.py` reports a dangling ID citation as an error otherwise.
- The unimplemented age measurement (Plan UNK-04) is not carried here as an issue: it is recorded in the Plan's Unknowns table and in the EventBus documents that state the gap.

## Compatibility considerations

- Cross-plan sequencing: issue adrr005 also edits this file (Scope sequencing note); implement the Plans in memo order and rebase between them.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit; the entry reappears as open.

## Validation plan

- `uv run python tools/check_known_deviation_sync.py`
- `uv run python tools/check_adr_structure.py` (Approval Record cross-references)
- `uv run python tools/check_docs_quality.py`

## Completion criteria

- AC-6: `EVENTBUS-002` is no longer in the active inventory, no document cites it, and `AAL-042` records the implementation evidence.

## Out of Scope

- The ADR-side closure text (document 17) and the index and manifest updates (documents 18-19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112028 | 20261129-112028 | Implemented and validated 2026-11-29: EVENTBUS-002 entry deleted, AAL-042 Implementation status bullet added; known-deviation-sync/adr-structure/docs-quality/structure gates pass (file shrank 41548 -> 40130, no ceiling change needed). |
| 2 | Run the validation sequence (`rules/tool-gates.md` governance checks) | Completed | 20261129-112028 | 20261129-112028 | Implemented and validated 2026-11-29: EVENTBUS-002 entry deleted, AAL-042 Implementation status bullet added; known-deviation-sync/adr-structure/docs-quality/structure gates pass (file shrank 41548 -> 40130, no ceiling change needed). |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/done/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
