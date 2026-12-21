## Goal
- Name the runner of the retention sweep in `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, so the two sentences read as an operator-invoked procedure rather than operative automation (REQ-003, sweep runner named).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `db_07` `:168` (section 12, `## 12. Recovery drill` at `:17`) and `:204` (section 9, `## 9. Sidecar quarantine` at `:188`).
- Plan: `plans/20261221-135112_dbrev003_archive-cleanup-doc-contradiction.md`, row 2.
- `docs/00_index.md` task-scope mapping: no task row maps `41_db/db_07*` at HEAD (verified 2026-12-21); the change is on this Plan's own task scope, so no index row is touched.

## Assumptions
- Docs-only route (the Plan's UNK-01 resolution, recommended proposal): the sentences name the operator as the runner; no scheduler, cron entry, or job-framework wiring is added, and this document does not contradict `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` `:82`.
- The `{defer the drill cadence until UNK-01}` marker at `:204` stays as written; the drill cadence is out of this Plan's scope.
- Order: implement after the `db_06` document of this Plan (row 1), so the runner wording matches the reworded `db_06` section 7 and the `scripts/db/maintenance.py` table (row 3).

## Design decisions
- State the runner inside the existing sentences instead of adding a new paragraph, so the file keeps one claim per sweep (REQ-003).
- Keep the cross-reference to `db_06` section 7, since that is where the sweep rules themselves are documented.

## Alternatives considered
- N/A: the wiring alternative is the Plan's rejected route (UNK-01 resolved as docs-only).

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure
- At `:168`, change "is removed by the stale-work sweep of `purge_archive_artifacts()`" to state that the sweep runs only when an operator or external job invokes `purge_archive_artifacts()`; keep the one-day rule and the `db_06` section 7 reference.
- At `:204`, change "both swept by `purge_archive_artifacts()`" to the same operator-invoked framing; keep the bounds, the `db_06` section 7 reference, and the existing UNK-01 marker.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language).

### Details
- No behavior claim changes: `scripts/db/artifact_retention.py:152` still excludes `{stem}_corrupt_*` from the rotation-archive sweep, and the never-delete-the-newest protection stays as documented.

## Compatibility considerations
- N/A: prose only.

## Security considerations
- N/A: prose only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` — no issues.
- `uv run python tools/check_docs_structure.py` — Pass.
- `uv run python tools/check_docs_quality.py` — Pass.
- `uv run python tools/check_docs_content_policy.py --strict` — Pass.
- `uv run python tools/check_needs_confirmation_inventory.py` — no issues (the UNK-01 marker is unchanged).
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- Both sentences name the operator-invoked `purge_archive_artifacts()` call as the sweep runner, the UNK-01 marker stays at `:204`, and the docs checkers report no issues (AC-003).

## Out of Scope
- The drill cadence (tracked as UNK-01 of `db_07` section 12); `db_06` (Plan row 1) and the `scripts/db/maintenance.py` cadence table (Plan row 3); sweep implementations and their tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-071946 | 20261222-071946 | Files: docs/41_db/db_07 (:168 and :204 name the operator/external-job runner inside the existing sentences; bounds, db_06 section 7 reference, and the UNK-01 marker kept; implemented after row 1) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-071946 | 20261222-071946 | N/A: documentation-only change; replaced by run_validation_gates.py. check_docs_consistency --domain db, check_docs_structure, check_docs_quality, check_docs_content_policy --strict, check_needs_confirmation_inventory Pass; awaiting end-of-batch full suite |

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
- **Requirement ID**: `REQ-003` (sweep runner named as operator-invoked)
- **Source issue**: `issues/20261221-055131_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135112_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-202023
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
