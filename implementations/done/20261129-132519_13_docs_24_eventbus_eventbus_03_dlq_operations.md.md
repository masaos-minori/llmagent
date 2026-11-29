## Goal
- Drop the stale "the current code still appends one (EVENTBUS-001)" clause from the post-commit side effects paragraph at `:59` (REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit
- Citation cleanup landing with procedures 06-10 after the `jsonl-removal` unit passes (Plan Step 4).

## Assumptions
- The first clause ("The EventBus creates no `events.jsonl` (ADR-006 INV-18)") stays; it becomes the plain statement of the now-implemented contract.

## Design decisions
- N/A: clause-level deletion.

## Alternatives considered
- N/A.

## Compatibility considerations
- `tools/check_known_deviation_sync.py` must see no dangling `EVENTBUS-001` citation; the ID is removed from all citing files in the same commit (procedures 06-09, 11, 12, 14, 15).

## Security considerations
- N/A: documentation edit.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`docs/24_eventbus/eventbus_03_dlq_operations.md`
### Procedure
1. At `:59`, delete `; the current code still appends one (EVENTBUS-001)` so the sentence ends at "The EventBus creates no `events.jsonl` (ADR-006 INV-18)."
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
- AC-5: the file contains no `EVENTBUS-001` citation and the rest of the paragraph is unchanged.

## Out of Scope
- The rest of the DLQ operations document and the other four EventBus docs (procedures 11, 12, 14, 15).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the clause per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 |  |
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
- **Related target files**: `docs/24_eventbus/eventbus_03_dlq_operations.md`