# Implementation Procedure — docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md

## Goal

Align the mdq runbook rows with the mdq-specific sidecar handling, re-index verification, and
failure rollback, and cross-reference the recreation procedure that owns them (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirement: REQ-005. Acceptance criterion: AC-5.

## Assumptions
- Lightweight fill: the change is prose in two table rows, with no code, persistence, or security
  impact.
- Cross-plan overlap: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md` also targets
  this file. Compatible ordering overlap — this plan owns the runbook rows, and 006 adds the FTS5
  identity statement; this plan executes first per the dependency bullets.
- Runbook ownership: this file keeps the per-store table and cross-references db_07 section 11,
  which owns the procedure steps (the Plan's Design section).

## Design decisions
- The mdq rows name the three missing steps rather than restating the procedure: sidecar
  quarantine before deletion, verification that the recreated store matches the canonical shape,
  and rollback by restoring the archived file.
- The recovery path stays archive-and-recreate: no migration or in-place repair wording is added,
  per ADR-008 Decision Detail 22.

## Alternatives considered
- Write the full mdq procedure in this file: rejected, because section 11 of db_07 owns the
  procedure and duplicating it would create two sources of truth.

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure
- Extend the mdq row of the accepted-schema table at line 74: archive the file, quarantine its
  `-wal`/`-shm` sidecars, then re-index.
- Extend the mdq row of the recreation-impact table at line 84 with the verification step and the
  rollback step.

### Method
- Both rows keep their existing cross-reference to db_07 section 11, so the procedure steps are
  stated once. Corrected during verification: at HEAD the mdq rows cross-reference section 8d of this
  file, not db_07 section 11; the db_07 section 11 anchor appears only in the two table lead-in
  sentences. The rows keep section 8d and gain the db_07 section 11 reference, so the steps stay stated
  once in section 11 while the row names them.

### Details
- Re-index verification for mdq means the recreated store is accepted by the fingerprint gate and
  the re-indexed row counts match the Markdown sources; failure rollback restores the archived file
  and re-runs the re-index.
- Recorded during execution: the scratch-database run per `rules/persisted-schema-change.md` passes
  against the new shape — an old-shape store is refused with the archive-and-recreate guidance, its
  rows stay intact, `foreign_key_check` and `integrity_check` are clean, and a fresh new-shape store is
  accepted and the rerun is idempotent. The run uses a scratch database under `/tmp/opencode` only, so
  no deployed store is touched.

## Compatibility considerations
- The reference table entries for this file are generated; the row wording must keep the anchors
  that `generate_reference_table.py` reads.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The mdq rows state sidecar handling, re-index verification, and failure rollback, and the
  scratch-database recreation run per `rules/persisted-schema-change.md` passes against the new
  shape (AC-5).

## Out of Scope
- The procedure steps themselves (seq 20); the canonical DDL (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-202428 | 20261128-202428 | files: docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md. Line 74 (accepted-schema table) and line 84 (recreation-impact table) matched HEAD exactly. The mdq rows name sidecar quarantine before removal, verification that the recreated store is accepted by the shared fingerprint and the re-indexed counts match the Markdown sources, and rollback by restoring the archived file; recovery path stays archive-and-recreate. Method corrected: at HEAD the mdq rows cross-referenced section 8d only, and the db_07 section 11 anchor was in the table lead-ins; the rows keep section 8d and gain the db_07 section 11 reference. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | Documentation gates: `check_docs_content_policy.py` and `generate_reference_table.py --check` Documentation gates Pass: check_docs_content_policy (no finding on this file; one pre-existing warning on an unchanged file), generate_reference_table --check no drift. Also Pass: check_docs_structure, check_docs_quality, check_docs_consistency --domain db, check_db_separation, check_workitem_structure, run_validation_gates.py fast mode. Completion criteria: the scratch-database recreation run passes against the new shape (old shape refused with archive-and-recreate guidance, rows intact, fk/integrity ok, new shape accepted, rerun idempotent). stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Requirement ID**: REQ-005 (mdq runbook alignment)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`