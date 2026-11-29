## Goal
- Drop the stale `EVENTBUS-001` citation from the known-issues sentence at `:61` of the EventBus system overview (REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit
- Citation cleanup landing with procedures 06-10 after the `jsonl-removal` unit passes (Plan Step 4).

## Assumptions
- The pointer sentence keeps its governance reference and area; only the `: EVENTBUS-001 (...)` citation tail is removed. The following offset/resume sentence stays unchanged.

## Design decisions
- N/A: single-citation deletion.

## Alternatives considered
- N/A.

## Compatibility considerations
- `tools/check_known_deviation_sync.py` must see no dangling `EVENTBUS-001` citation; the ID is removed from all citing files in the same commit (procedures 06-09, 11, 13-15).

## Security considerations
- N/A: documentation edit.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`docs/24_eventbus/eventbus_01_system-overview.md`
### Procedure
1. At `:61`, delete `: EVENTBUS-001 (the code still appends `events.jsonl`, which ADR-006 no longer permits)` so the sentence ends at "...(Part 1, Area: EventBus)."
### Method
- Single in-sentence deletion.
### Details
- N/A.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Docs quality | `uv run python tools/check_docs_quality.py` | Exit 0 |
| Known-deviation sync | `uv run python tools/check_known_deviation_sync.py` | Exit 0 |

## Completion criteria
- AC-5: the file contains no `EVENTBUS-001` citation and the rest of the sentence is unchanged.

## Out of Scope
- The offset/resume sentence in the same line group and the other four EventBus docs (procedures 11, 13-15).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the citation per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-005` (stale citation removed)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `docs/24_eventbus/eventbus_01_system-overview.md`