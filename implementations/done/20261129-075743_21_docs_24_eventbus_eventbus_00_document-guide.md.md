## Goal

Remove the `EVENTBUS-002` item from the Known Issue citation sentence in the EventBus
document guide once this Plan closes that issue (REQ-006; AC-6).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_00_document-guide.md` (Plan row 21).

## Assumptions

- Document 20 closes `EVENTBUS-002` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` before this edit (Plan step 7 order).
- `EVENTBUS-001` stays open and keeps its item in the same sentence; Plan adrr005 owns that item (Plan Assumptions overlap note).

## Design decisions

- Edit only the parenthetical citation sentence; the surrounding governance pointer sentence and the chapter's structure stay unchanged.
- Do not add a replacement limitation statement here: the guide's role is to point at the governance ledger, not to describe behavior.

## Alternatives considered

- N/A: single documentation target with one citation sentence to correct.

## Implementation
### Target file
`docs/24_eventbus/eventbus_00_document-guide.md`

### Procedure

- Citation sentence (`:73`): drop the `EVENTBUS-002: no retention, purge, capacity signal,
  replay floor, or HTTP 410 yet` item from the parenthetical list, keeping the
  `EVENTBUS-001` item and the surrounding sentence intact.

### Method

- One-line edit in place.

### Details

- Current text at `:73` names two items: `EVENTBUS-001` (the code still appends
  `events.jsonl`) and `EVENTBUS-002` (no retention, purge, capacity signal, replay floor, or
  HTTP 410 yet). After the edit the parenthetical names only `EVENTBUS-001`.

## Compatibility considerations

- Plan adrr005 edits the same sentence (drops the `EVENTBUS-001` item); the two edits touch
  different items and stay mergeable with a rebase between the Plan commits.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_00_document-guide.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-6: the guide no longer presents `EVENTBUS-002` as an open item, and the stale-citation
  checker reports no `EVENTBUS-002` claim in this file after the governance entry is closed.

## Out of Scope

- Closing `EVENTBUS-002` itself (document 20) and the `EVENTBUS-001` item (Plan adrr005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112054 | 20261129-112054 | Implemented and validated 2026-11-29: EVENTBUS-002 citation dropped; docs quality/consistency gates pass. |
| 2 | Run the documentation checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112054 | 20261129-112054 | Implemented and validated 2026-11-29: EVENTBUS-002 citation dropped; docs quality/consistency gates pass. |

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
- **Related target files**: `docs/24_eventbus/eventbus_00_document-guide.md`
