## Goal
- Make `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` carry one cadence claim: rotation-archive cleanup is operator-scheduled with no in-repo caller (REQ-001, single non-contradicting claim).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the relative clause of the artifact-retention paragraph at `:58`; the "Note on retention" `:82` is left as the file's single archive-cleanup claim.
- Plan: `plans/20261221-135112_dbrev003_archive-cleanup-doc-contradiction.md`, row 1.
- `docs/00_index.md` task-scope mapping: no task row maps `41_db/db_06*` at HEAD (verified 2026-12-21); the change is on this Plan's own task scope, so no index row is touched.

## Assumptions
- Docs-only route (the Plan's UNK-01 resolution, recommended proposal): no scheduler, cron entry, or job-framework wiring; "weekly" stays as a suggested operator cadence, not in-repo automation.
- The policy basis is the recorded dbreview008 decision, `plans/done/20261115-054021_dbreview008_artifact-retention-gaps.md` work item WI-008-1 (`:225`): sweeps landed, scheduling deliberately left operator-side, no caller wired.
- At HEAD `:58` sits under `## 7. DB Rotation` (`:48`) and `:82` under `### 7.1` (`:62`), so the Plan's "section 7" reference resolves at HEAD.

## Design decisions
- Reword only the relative clause so `:82` stays the file's one claim about `rotate_all_dbs()`/`rotate_workflow_db()` archives; the Note is not edited (REQ-001).
- Keep the weekly word as the suggested operator cadence rather than removing the cadence, so the sentence agrees with the reworded `scripts/db/maintenance.py` table (Plan row 3).

## Alternatives considered
- N/A: the wiring alternative is the Plan's rejected route (UNK-01 resolved as docs-only).

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Procedure
- At `:58`, replace "which runs on the same weekly schedule as `purge_corrupt_archives()`" with the operator-scheduled framing: the sweep is a procedure an operator or external job invokes, on a suggested weekly cadence, and the repository has no caller for it. State `purge_corrupt_archives()` as the same kind of operator-invoked procedure; do not change the six config keys, the count/age rule order, the `*_corrupt_*` exclusion, the never-delete-the-newest protection, or the one-day stale-work rule in that paragraph.
- Confirm after the edit that the file states exactly one claim about rotation-archive cleanup, consistent with `:82`.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language).

### Details
- `purge_archive_artifacts()` and `purge_corrupt_archives()` stay as written; they are existing definitions at `scripts/db/artifact_retention.py:299` and `scripts/db/maintenance.py:562`.
- The glob claim the sentence rests on was re-verified at HEAD: `scripts/db/artifact_retention.py:152` excludes `{stem}_corrupt_*` from the rotation-archive sweep, so the paragraph and the Note describe the same files.

## Compatibility considerations
- N/A: prose only, no behavioral claim changes.

## Security considerations
- N/A: prose only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` — no issues.
- `uv run python tools/check_docs_structure.py` — Pass.
- `uv run python tools/check_docs_quality.py` — Pass.
- `uv run python tools/check_docs_content_policy.py --strict` — Pass.
- `rg` over `docs/41_db/db_06*.md` — one consistent rotation-archive claim (AC-001).
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- Section 7 no longer promises in-repo weekly automation, `rg` yields one consistent claim about rotation-archive cleanup consistent with the Note, and the docs checkers report no issues (AC-001).

## Out of Scope
- The `scripts/db/maintenance.py` cadence table (Plan row 3) and the `db_07` sentences (Plan row 2); sweep behavior and its tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-071946 | 20261222-071946 | Files: docs/41_db/db_06 (relative clause at :58 reworded; the paragraph keeps the six config keys, rule order, *_corrupt_* exclusion, never-delete-the-newest, one-day rule; :82 Note untouched; one consistent rotation-archive claim confirmed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-071946 | 20261222-071946 | N/A: documentation-only change; replaced by run_validation_gates.py. check_docs_consistency --domain db, check_docs_structure, check_docs_quality, check_docs_content_policy --strict Pass; awaiting end-of-batch full suite |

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
- **Requirement ID**: `REQ-001` (one non-contradicting archive-cleanup claim in `db_06`)
- **Source issue**: `issues/20261221-055131_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135112_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-202023
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
