## Goal

Correct the vec0 table named for the `session` store so the overview matches `scripts/db/schema_sql.py` at HEAD.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 5 (Phase 5) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 9): Modify — correct the vec0 table named for the `session` store.

## Assumptions

- `scripts/db/helper.py:137` loads `vec0` for the `rag` and `session` stores, which is the implemented condition
  the sentence describes (Plan A4).
- The retired table name may stay only as a historical mention with a marker.

## Design decisions

- The sentence's rule (the extension is loaded only for the stores that own a vec0 table) is correct and stays;
  only the named table changes.

## Alternatives considered

- Rewording the sentence to avoid naming a table: rejected, because the overview's purpose is to name the store
  and its vector table, and the domain check compares the name against `scripts/`.

## Implementation
### Target file
`docs/01_overview/overview_01_03-arch-features.md`

### Procedure

Reword `:61` so the `session` store's vec0 table is `episodic_events_vec`, and keep the `rag` store's `chunks_vec`
statement as it is.

### Method

Name the table as `scripts/db/schema_sql.py:158` declares it; if the retired name is kept, put it in the same
sentence with a marker from `tools/_docs_consistency_lib.py`.

### Details

Line to correct: `docs/01_overview/overview_01_03-arch-features.md:61`, which names the `session` store's vec0
table as `memories_vec`. Rows 6 and 8 state the same fact; the three must agree.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain overview`; cited by 4 files in `docs/`.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain overview`: no issues.
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py`: no findings.
- `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The named vec0 table matches the schema at HEAD and the overview domain reports no issues (AC-002, AC-003).

## Out of Scope

`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` (row 6);
`docs/41_db/db_08_active_databases.md` (row 8); `scripts/db/helper.py`, which is a reference row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:61` per Procedure/Method/Details | Pending | — | — | Plan step 5, frozen row 9 |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain overview`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` docs rows |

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
- **Related target files**: `docs/01_overview/overview_01_03-arch-features.md`
