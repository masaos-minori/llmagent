## Goal
- Drop the stale "current code still appends" sentence at `:59` of the persistence-schema-and-replay document (REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit
- Citation cleanup landing with procedures 06-10 after the `jsonl-removal` unit passes (Plan Step 4). This file was also edited by the executed adrr004 procedures; this row touches only the JSONL sentence.

## Assumptions
- The whole sentence at `:59` ("The current code still appends an `events.jsonl` file after the commit (EVENTBUS-001); it is never read as primary data and is not part of the contract.") is deleted, per the frozen row "drop the 'current code still appends' sentence": with the append removed, no part of the sentence remains informative.

## Design decisions
- Delete the full sentence rather than only its first clause: the second clause ("never read as primary data") only qualifies a file that will no longer exist.

## Alternatives considered
- Rewrite as "No `events.jsonl` file is part of the contract": rejected — the preceding sentence already states the no-replica contract, so the rewrite would duplicate it (`check_docs_quality.py` penalizes duplicate wording).

## Compatibility considerations
- `tools/check_known_deviation_sync.py` must see no dangling `EVENTBUS-001` citation; the ID is removed from all citing files in the same commit (procedures 06-09, 11-12, 15).

## Security considerations
- N/A: documentation edit.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`
### Procedure
1. At `:59`, delete the sentence "The current code still appends an `events.jsonl` file after the commit (EVENTBUS-001); it is never read as primary data and is not part of the contract."
### Method
- Single sentence deletion.
### Details
- N/A.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Docs quality | `uv run python tools/check_docs_quality.py` | Exit 0 |
| Known-deviation sync | `uv run python tools/check_known_deviation_sync.py` | Exit 0 |

## Completion criteria
- AC-5: the file contains no `EVENTBUS-001` citation and no "current code still appends" claim.

## Out of Scope
- The replay/retention text adrr004 already updated in this file, and the other four EventBus docs (procedures 11-13, 15).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the sentence per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 |  |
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
- **Related target files**: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`