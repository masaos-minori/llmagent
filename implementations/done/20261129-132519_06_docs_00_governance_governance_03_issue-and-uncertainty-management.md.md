## Goal
- Close Known Issue `EVENTBUS-001` in the `governance_03` active inventory once the JSONL removal and its tests exist, with the closing evidence carried by the new test paths registered in the ADR and manifest rows (REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit
- Lands after the `jsonl-removal` unit (procedures 01-05) passes, in the same commit as procedures 07-10 and 11-15 (Plan Step 3: "Only after step 1-2 tests pass").

## Assumptions
- Governance closure means removal, not a Closed status: `governance_03` states a resolved item "is removed, not retained here with a closed-out status" (`:60`, `:350`, `:441`), and the entry's own Recommended Action says "Remove the JSONL append and its metric through an implementation issue, then remove this entry" (`:212`). The adrr004 precedent did exactly this for `EVENTBUS-002` (`implementations/done/20261129-075743_20_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md`).
- The approval behind the change (ADR-006 Current Decision Approval, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:360`, previously `AAL-040`) has no live AAL ledger entry to annotate, so no ledger bullet is appended here; the closing evidence is the test node IDs written by procedures 07, 08, and 10.

## Design decisions
- Delete the whole `#### EVENTBUS-001` entry and cite the closing evidence in the evidence rows (procedures 07-10) rather than in the removed entry; the Plan row's "with the closing evidence citing the new tests" is satisfied by those rows plus the commit that removes the entry.

## Alternatives considered
- Keep the entry with `Status: Closed` plus a closing-evidence bullet: rejected — the document's Resolution Rules explicitly forbid retained closed-out entries.

## Compatibility considerations
- The removal must land in the same commit as every other `EVENTBUS-001` citation removal (procedures 07-09, 11-15); `tools/check_known_deviation_sync.py` reports a dangling ID citation as an error otherwise.
- Current live citations confirmed by grep 2026-11-29: this file, `adr_02_04_006` (`:305`, `:321`), `adr_01_index` (`:208`, `:222`), `adr_02_05_008` (`:361`), and the five `docs/24_eventbus/` rows (procedures 11-15). No other file cites the ID.

## Security considerations
- N/A: governance record edit.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
1. Delete the entire `#### EVENTBUS-001` block at `:194-213` (heading, all field bullets, and the blank line before `#### SHARED-003`).
2. Leave every other entry, both Part headings, the AAL ledger, and the Resolution Rules section unchanged.
### Method
- Entry-level deletion, mirroring the executed adrr004 procedure for `EVENTBUS-002` (delete heading plus field bullets; no new "closed" section).
### Details
- `EVENTBUS-002` is already gone from this inventory (deleted by adrr004, commit `4208eb063`); this row covers only `EVENTBUS-001`.
- Before committing, confirm `grep -rn "EVENTBUS-001" docs/` returns nothing once procedures 06-09 and 11-15 are applied.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Known-deviation sync | `uv run python tools/check_known_deviation_sync.py` | Exit 0; no dangling `EVENTBUS-001` citation |
| ADR structure (ledger cross-refs) | `uv run python tools/check_adr_structure.py` | Exit 0 |
| Docs quality | `uv run python tools/check_docs_quality.py` | Exit 0 |

## Completion criteria
- AC-5: `EVENTBUS-001` is no longer in the active inventory and no document cites it.

## Out of Scope
- `SHARED-003` (Agent-memory JSONL half, owned by issue adrr010) and every other governance entry.
- The ADR, index, ADR-008, and manifest evidence edits (procedures 07-10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `EVENTBUS-001` entry per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Only after procedures 01-05 are implemented and their tests pass |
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
- **Requirement ID**: `REQ-005` (Known Issue closed in the governance inventory)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`