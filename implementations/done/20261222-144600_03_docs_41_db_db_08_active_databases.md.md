## Goal
- Delete the `memories_vec` legacy-name sentence from the `session.sqlite` "Vector schema" bullet of `docs/41_db/db_08_active_databases.md` (`REQ-004`: no retired-name narrative in current-spec prose).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the last sentence of the "Vector schema" bullet (`:56` at generation time).
- Out of scope: see the Out of Scope section.

## Assumptions
- Overlap judgment (Step 2): the overview001 procedure for this file (`20261222-143822_02_...`) rewrites the persistence-role sentence at `:33`; this edit touches `:56`. No shared line; sequencing dependency only. Re-read the file before editing.
- The removed-name check does not require the sentence (Plan Step 3); the validation gates confirm.

## Design decisions
- Delete the sentence only; the current table (`episodic_events_vec`), the mode switch, and the fingerprint refusal statements stay.

## Alternatives considered
- N/A: one sentence.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
1. In the "Vector schema" bullet, delete the final sentence ` `memories_vec` is the legacy name of the session vector table and `scripts/db/schema_sql.py` declares no such table.` (with its leading space), so the bullet ends with `needs operator Archive/Recreate.`

### Method
- Use `Edit` with the exact old text; it occurs once. Afterwards `rg -n "memories_vec" docs/41_db/db_08_active_databases.md` returns no match.

### Details
- Do not edit the other bullets or the operator resolution runbook.

## Compatibility considerations
- N/A: no checker pins the sentence.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py` and `uv run python tools/run_validation_gates.py` report no new finding.

## Completion criteria
- No `memories_vec` narrative remains in db_08 and the current table and mode statements are intact (`REQ-004`).

## Out of Scope
- The persistence-role sentence (overview001), `db_03` and `db_05` retired-name sentences (separate Issue proposal, Plan `UNK-02`), and ADR historical records.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `memories_vec` sentence | Completed | 20261222-155027 | 20261222-155040 | Files: docs/41_db/db_08_active_databases.md |
| 2 | Run the consistency check and the validation gates (`rules/tool-gates.md`) | Completed | 20261222-155040 | 20261222-155040 | check_docs_consistency --domain db pass; gates pass; documentation-only |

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
- **Requirement ID**: `REQ-004` (retired name), `REQ-006` (checks)
- **Source issue**: issues/20261222-113439_overview004_overview-memory-wal-accuracy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-130024_overview004_overview-memory-wal-accuracy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144600
- **Related target files**: `docs/41_db/db_08_active_databases.md`
