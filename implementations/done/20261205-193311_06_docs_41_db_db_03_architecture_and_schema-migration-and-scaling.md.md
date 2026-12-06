## Goal

Remove the claim that `session.sqlite` owns a `memories_vec` vec0 table defined in `db/schema_sql.py`.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 4 (Phase 4) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 6): Modify — remove the claim that `session.sqlite` owns a `memories_vec` vec0 table.

## Assumptions

- The session vector table at HEAD is `episodic_events_vec` (`scripts/db/schema_sql.py:158`); `chunks_vec` in
  `rag.sqlite` is the other vec0 table the sentence compares.
- `memories_vec` may remain as a historical name because table names are not fence-test scan names.

## Design decisions

- The sentence's purpose (vec0 tables are excluded from the migration/scaling rule) stays; only the ownership
  claim changes to the table the schema declares.

## Alternatives considered

- Deleting the sentence: rejected, because the exclusion rule is still in force for `chunks_vec` and
  `episodic_events_vec`.

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure

Reword `:66` so the vec0 tables named are `chunks_vec` (`rag.sqlite`) and `episodic_events_vec`
(`session.sqlite`), and any mention of `memories_vec` is phrased as the retired table.

### Method

Name the table as `scripts/db/schema_sql.py:158` defines it, and keep the retired name inside a historical-marker
sentence from `tools/_docs_consistency_lib.py`.

### Details

Line to correct: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md:66` ("The `chunks_vec`
(`rag.sqlite`) and `memories_vec` (`session.sqlite`) tables defined in `db/schema_sql.py`"). Rows 8 and 9 name
the same table and must agree with this wording.

Step 3a findings recorded before execution:
- `:66` is confirmed at HEAD and is reworded to `episodic_events_vec`; the retired name is kept as a legacy
  sentence, which is what Method requires.
- Rows 8 and 9 do not agree at HEAD: `docs/41_db/db_08_active_databases.md:56` states the vector schema as
  `memories_vec`, and `docs/01_overview/overview_01_03-arch-features.md:61` states that `session` owns
  `memories_vec`. The divergence is closed by procedures 08 and 09, which are later rows, and confirmed at the
  end-of-unit run.
- `check_docs_consistency.py --domain db` reports 3 warnings at HEAD, all from
  `db_05_api_and_operations-protocol-and-backend.md:34` (row 7); this file reports no finding.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain db`; cited by 12 files in `docs/`. The same fact is stated in
`docs/41_db/db_08_active_databases.md` (row 8) and `docs/01_overview/overview_01_03-arch-features.md` (row 9),
so the three must not diverge.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain db`: no issues.
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py`: no findings.
- `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The sentence names the vec0 tables the schema declares, the retired name carries a historical marker, and the db
domain reports no issues (AC-002, AC-003).

## Out of Scope

`docs/41_db/db_08_active_databases.md` (row 8); `docs/01_overview/overview_01_03-arch-features.md` (row 9); the
DDL itself, which is not changed by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:66` per Procedure/Method/Details | Completed | 20261205-232618 | 20261205-232618 | Plan step 4, frozen row 6 reworded :66 to chunks_vec and episodic_events_vec, with memories_vec kept as a legacy name on a separate sentence. Rows 8 and 9 still name memories_vec at HEAD, so agreement is confirmed when procedures 08 and 09 run |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain db`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-232618 | 20261205-232618 | `rules/tool-gates.md` docs rows documentation-only case. check_docs_consistency --domain db reports 3 warnings, all from db_05 row 7, none from this file; check_docs_structure on the file passes; check_docs_quality and check_docs_content_policy pass. Targeted test tests/tools/test_check_docs_consistency_checks.py 16 passed. Gates pass |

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
- **Requirement ID**: `REQ-002` (current-state claims match `scripts/` at HEAD); `AC-002`, `AC-003`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
