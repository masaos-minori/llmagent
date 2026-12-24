# Remove the SQLite store count from ADR-008 text and dependents

## Priority
Medium

## Summary
The ADR-008 file name no longer carries the store count, but the title, H1, Summary, DD-25, DD-26, INV-19, index, guide, and other documents still say "seven". Replace the count with a definition by the Recovery Policy Matrix and fix the inconsistent ordinals.

## Background
- The file was renamed to `adr_02_05_008_db-sqlite-store-separation.md` (commit 89741823f). The title is still "Separation and Lifecycle Policy for Seven SQLite Stores".
- Files with the phrase (command: `rg -il "seven SQLite|seven stores|seven-store" docs`): `docs/41_db/db_08_active_databases.md`, `db_01_architecture_and_schema-overview-and-config.md`, `db_09_mcp_dedup_and_execution_snapshot.md`, `docs/10_adr/adr_00_document-guide.md`, `adr_01_index.md`, ADR-004, ADR-006, ADR-008.
- Adversarial verification result (corrects the first draft): the ordinal claim is refuted for ADR-008 itself. ADR-008 says only that `audit.sqlite` "is the fifth platform domain" (Summary); the phrase "a seventh SQLite store" is in ADR-018 (`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, near line 56), so the words count different things (platform domains versus stores) rather than contradict each other. Both still pin a count.
- The first draft's file list missed occurrences: `docs/01_overview/overview_02_files.md` ("Seven isolated SQLite stores"), `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/41_db/db_08_active_databases.md` (the ADR-008 link text), and the module docstring of `tools/check_db_separation.py` ("six-store"). ADR-008 also says "the six configured store paths are distinct files" in its verification table (near line 331).
- Occurrences inside Approval Records (ADR-008 lines near 417-429, ADR-004 and ADR-006 amendment bullets dated 2026-12-04) are history and stay unchanged. `docs/41_db/db_01_*` and `db_03_*` mention "four platform databases", an enumerated list that is not the total store count; whether it should also lose its count is Needs confirmation.
- The 2026-12-03 and 2026-12-04 approvals cover the "seven-store scope including title and Summary", so the count is approved decision text.

## Problem
Any store addition or removal makes the title and decisions inconsistent again, which is why the file name was changed.

## Reason for Change
Same reason as the rename; the remaining occurrences keep the maintenance hazard alive.

## Implementation Intent
Define the scope as "the stores listed in the Recovery Policy Matrix" and remove numeric and ordinal counts. Do not rewrite past approval records (they keep "seven" as history). Submit as a pending amendment with an owner approval record.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- `docs/10_adr/adr_00_document-guide.md`, `docs/10_adr/adr_01_index.md`, ADR-004, ADR-006 (Related lines)
- `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/01_overview/overview_02_files.md`
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
- `tools/check_db_separation.py` (module docstring only; no test pins the count, `rg -n -i "seven|six-store" tests/db tests/tools` finds no store-count assertion)

## Required Changes
- Replace count wording and ordinals; keep approval records untouched.
- Re-run the reference check for the title and the matrix.

## Constraints
- Past Approval Record text must not change (`tools/check_adr_preservation.py`).
- Owner approval record is written by the owner.

## Acceptance Criteria
- `rg -in "seven (SQLite|stores)" docs` matches only Approval Record history.
- ADR checkers, `tools/check_db_separation.py`, and validation gates pass.

## Testing Expectations
Documentation consistency checks only.

## Documentation Impact
ADR-008, index, guide, db docs, ADR-004 and ADR-006 Related lines.

## Out of Scope
- Changing which stores exist.

## Dependencies
- Coordinate with issues/20261224-095251_adrrev003_owner-approval-aal-backup.md (same ADR-008 file).

## Unresolved Questions
- Whether the owner accepts the pending-amendment route for title text: 不明.

## AI Implementation Instruction
Keep edits to count wording. Do not touch Approval Record lines. Do not write approvals.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095254
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, `docs/41_db/db_08_active_databases.md`
