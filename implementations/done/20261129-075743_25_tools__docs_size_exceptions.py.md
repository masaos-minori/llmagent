## Goal

Re-record the four documentation size ceilings that this Plan's evidence and closure edits push past
their accepted sizes, and re-check the one entry with almost no headroom (REQ-006; AC-6).

## Scope
**Release unit**: N/A: validation-support row for the retention-core unit

- Updates `tools/_docs_size_exceptions.py` (Plan row 25).

## Assumptions

- The documents grow only after documents 17-20 land their evidence and closure text, so this row is
  executed last in Plan step 7.
- Before-sizes are the currently recorded ceilings: `adr_02_04_006_...md` 40950 (`:74`),
  `adr_02_04_013_eventbus-authentication-authorization.md` 35602 (`:88`, live size equals it exactly),
  `adr_01_index.md` 45685 (`:108`), `governance_03_...md` 41548 (`:131`, already re-accepted on
  2026-11-29 for the `AAL-042` approval record). `adr_02_05_008_...md` is 54845 against a 54865
  ceiling (`:65`), so its entry is re-checked and raised only if its content row (document 35) grows
  the file past 54865.

## Design decisions

- Follow the file's existing convention: one dated `Re-accepted at N (...)` comment block above
  the entry, naming the Plan or procedure that caused the growth and the before and after byte
  counts, with the ceiling set exactly to the accepted size.
- Change only the entries this Plan grows; every other entry stays untouched.

## Alternatives considered

- Splitting the added ADR evidence across existing ceilings to avoid raising them — rejected: the
  evidence rows required by AC-6 are fixed content and the size gate exists to record accepted
  growth, not to compress decisions.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

- Add a dated re-acceptance comment and raise the ceiling for
  `adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` (entry at `:74`).
- Add a dated re-acceptance comment and raise the ceiling for
  `adr_02_04_013_eventbus-authentication-authorization.md` (entry at `:88`), whose live size already
  equals its ceiling, so document 34 cannot land without this change.
- Add a dated re-acceptance comment and raise the ceiling for `adr_01_index.md` (entry at `:108`).
- Add a second dated re-acceptance comment and raise the ceiling for
  `governance_03_issue-and-uncertainty-management.md` (entry at `:131`), stacking on the
  2026-11-29 entry at 41548.

### Method

- Measure each file with `wc -c` after its content edit, then write the measured value as the new
  ceiling with the comment naming this Plan (`plans/20261128-182251_adrr004_eventbus-retention-replay.md`)
  and this procedure id (`20261129-075743_25`).

### Details

- Comment format example already in the file: `# Re-accepted at 40950 (2026-11-24, adrren001
  procedure 20261124-113849_15): ... grew the ADR 40944 -> 40950; the ceiling equals the accepted
  size.`
- Do not round the ceiling up: the checker reports a stale ceiling when the recorded size no longer
  matches the accepted size.
- For `adr_02_05_008_db-six-sqlite-store-separation.md`, measure the file after document 35 lands: if
  it exceeds the 54865 ceiling, add the dated re-acceptance comment for that entry (`:65`) too; if it
  stays within the ceiling, leave the entry untouched and record the measured size in the commit note.

## Compatibility considerations

- The file is under the 24576 B `tools/` size gate (12833 B before the change), so the added comment
  lines need no baseline entry.
- `tests/tools/test_check_docs_structure.py` is the test that pins the ceiling behavior: it must
  pass with the new values, unchanged.

## Security considerations

- N/A: a size-ceiling table contains no executable behavior beyond the checker that reads it.

## Rollback considerations

- N/A: revert the commit together with the document edits that grew the files (documents 17-20).

## Validation plan

- `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
- `uv run pytest tests/tools/test_check_docs_structure.py -q`

## Completion criteria

- AC-6: every cited document passes the size gate at its new recorded ceiling, and each ceiling equals
  its measured accepted size with a dated comment naming this Plan.

## Out of Scope

- Raising ceilings for any other document, and the content edits that cause the growth
  (documents 17-20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112956 | 20261129-112956 | Implemented and validated 2026-11-29: ceilings re-accepted adr_006 40950 -> 42729, adr_013 35602 -> 35654, adr_01_index 45685 -> 46268, adr_008 54865 -> 55003; governance_03 shrank 41548 -> 40130 so its entry stays; docs-structure/module-size/own tests pass. |
| 2 | Run the validation commands in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112956 | 20261129-112956 | Implemented and validated 2026-11-29: ceilings re-accepted adr_006 40950 -> 42729, adr_013 35602 -> 35654, adr_01_index 45685 -> 46268, adr_008 54865 -> 55003; governance_03 shrank 41548 -> 40130 so its entry stays; docs-structure/module-size/own tests pass. |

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
- **Related target files**: `tools/_docs_size_exceptions.py`
