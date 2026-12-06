## Goal

State the session vector table as `episodic_events_vec` in the active-databases document.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 4 (Phase 4) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 8): Modify — state the session vector table as `episodic_events_vec` rather than `memories_vec`.

## Assumptions

- `scripts/db/schema_sql.py:158` defines `episodic_events_vec` with the L2 distance metric, so the metric claim
  stays; only the table name is stale.
- The embedding dimension constant reference in the same line is not part of the change unless it no longer
  resolves.

## Design decisions

- The retired name may stay only as a historical mention with a marker; the current-state sentence names the
  table the schema declares (Plan `Design`).

## Alternatives considered

- Keeping `memories_vec` and adding a parenthetical note: rejected, because the sentence is a current-state
  claim about which table the store owns, and the domain check compares it against `scripts/`.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure

Reword `:56` so the vector schema line names `episodic_events_vec`; keep any retired-name mention as historical
record with a marker.

### Method

Use the table name as `scripts/db/schema_sql.py:158` declares it and keep the metric and dimension statements as
they are, since they still match the code.

### Details

Line to correct: `docs/41_db/db_08_active_databases.md:56` ("**Vector schema**: `memories_vec` with an L2
distance metric"). Rows 6 and 9 state the same fact and must agree with this wording.

Step 3a findings recorded before execution:
- `:56` is confirmed at HEAD and the metric and dimension statements still match the code: `episodic_events_vec`
  uses `distance_metric=L2` (`scripts/db/schema_sql.py:161`) and `QWEN3_EMBEDDING_DIMS` resolves at
  `scripts/db/store_protocols.py:22`, so both are kept.
- The Compatibility claim that the domain check compares this line against `scripts/` did not produce a finding at
  HEAD: table names are not symbol references, so the stale name was not reported. The change is a content
  correction, not a checker-detected fix, and the db domain was clean before and after it.
- Row 6 (procedure 06) now agrees with this wording; row 9 (`docs/01_overview/overview_01_03-arch-features.md:61`)
  still names `memories_vec` at HEAD and is converged by procedure 09.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain db`; cited by 16 files in `docs/`. The three documents that
name the session vector table (rows 6, 8, 9) must converge in one pass, because the domain check runs over the
whole `docs/` set.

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

The active-databases document names the table the schema declares, and the db domain reports no issues
(AC-002, AC-003).

## Out of Scope

`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` (row 6);
`docs/01_overview/overview_01_03-arch-features.md` (row 9); the DDL itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:56` per Procedure/Method/Details | Completed | 20261205-233250 | 20261205-233250 | Plan step 4, frozen row 8 reworded :56 to episodic_events_vec and kept the L2 and QWEN3_EMBEDDING_DIMS statements, which still match schema_sql.py:161 and store_protocols.py:22. memories_vec is kept as a legacy name in a separate sentence |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain db`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-233250 | 20261205-233250 | `rules/tool-gates.md` docs rows documentation-only case. check_docs_consistency --domain db reports no issues. Targeted test tests/tools/test_check_docs_consistency_checks.py 16 passed. Gates pass. Row 9 still names memories_vec and is converged by procedure 09 |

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
- **Related target files**: `docs/41_db/db_08_active_databases.md`
