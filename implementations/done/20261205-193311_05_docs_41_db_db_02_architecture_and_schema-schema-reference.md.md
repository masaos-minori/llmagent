## Goal

State the schema reference as the schema `scripts/db/schema_sql.py` declares at HEAD: the memory tables are
retired, not tables `session.sqlite` holds.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 4 (Phase 4) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 5): Modify — state the memory tables as retired rather than as tables `session.sqlite` holds, and
remove the present-tense `memories.session_id` description.

## Assumptions

- The session group at HEAD is `sessions`, `messages`, `session_diagnostics`, `episodic_events`,
  `episodic_relations`; no `memories`, `memories_fts`, `memories_vec`, `memory_links` declaration exists.
- `SHARED-003` stays open for the surviving sub-claims (Plan A5), so its citation is kept where the item
  still covers the statement.
- The overlap with Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` is compatible:
  that plan's row only verifies the `tool_call_state.state` CHECK vocabulary (Plan A10).

## Design decisions

- Table names are not scan names in the removed-name fence test, so they may remain in prose as historical
  record; the row's lines must carry a historical marker.

## Alternatives considered

- Removing the whole paragraph: rejected, because the retired shape is the historical record the docs-side
  check expects, and the paragraph also carries the retained `session_diagnostics` rationale.

## Implementation
### Target file
`docs/41_db/db_02_architecture_and_schema-schema-reference.md`

### Procedure

Reword `:36` so the memory tables are described as the retired shape that `scripts/db/schema_sql.py` no longer
declares, and reword `:38` and `:40` so the `memories.session_id` provenance statement is historical rather
than a current column description.

### Method

List the tables the schema declares at HEAD, then state the retired names as historical with a marker; keep the
retained part of the sentence (`session_diagnostics`, the no-foreign-key rationale) unchanged.

### Details

Lines to correct: `docs/41_db/db_02_architecture_and_schema-schema-reference.md:36` (lists the four memory
tables as held by `session.sqlite`), `:38` (`memories.session_id` records the source session), `:40` (the value
is retained after the source session is deleted). The reference source is `scripts/db/schema_sql.py`.

Step 3a findings recorded before execution:
- The Assumptions list names five tables; the session group also declares the derived indexes
  `episodic_events_fts` (`scripts/db/schema_sql.py:137`) and `episodic_events_vec` (`:158`), so the reworded `:36`
  names them and states the retired names as `legacy` with the `SHARED-003` citation kept.
- `:36` claimed `memories_vec` is "written only when `embed_enabled=True`"; no such write path exists for a table
  the schema does not declare, so the claim is dropped rather than reworded.
- `:38` and `:40` describe a column the schema does not declare. The no-foreign-key rationale is retained with the
  current subject, `episodic_events.session_id` and `episodic_events.turn_id` (`scripts/db/schema_sql.py:118-119`),
  and `:38` states `memories.session_id` as a historical column name, which is what Method requires.
- `check_docs_consistency.py --domain db` reports 3 warnings at HEAD, all from `db_05_api_and_operations-protocol-and-backend.md:34`
  (row 7); this file reports no finding. The domain reaches 0 findings only at the end-of-unit run.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain db`; cited by 14 files in `docs/`. `tests/tools/test_check_docs_consistency_checks.py`
re-reads the file, so the wording must satisfy the domain check, not only a manual reading.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain db`: no issues.
- `uv run python tools/check_db_separation.py`: table ownership inventory unchanged.
- `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The schema reference lists only tables the schema declares, the retired names appear as historical record with
a marker, and the db domain reports no issues (AC-002, AC-003).

## Out of Scope

The `tool_call_state.state` vocabulary verified by Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`;
the ADR index invariant evidence rows owned by `issues/20261127-085938_amem010_final-validation-gate.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:36`, `:38`, `:40` per Procedure/Method/Details | Completed | 20261205-232227 | 20261205-232227 | Plan step 4, frozen row 5 reworded :36 to the tables schema_sql.py declares, including the derived episodic_events_fts and episodic_events_vec, and kept the retired names as legacy with the SHARED-003 citation. :38 states memories.session_id as a historical column name and the no-foreign-key rationale is retained with episodic_events.session_id and turn_id. The embed_enabled write claim on :36 is dropped |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain db`, `check_db_separation.py`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-232227 | 20261205-232227 | `rules/tool-gates.md` docs rows documentation-only case. check_docs_consistency --domain db reports 3 warnings, all from db_05 row 7, none from this file; check_db_separation reports no violations; check_docs_structure on the file passes; check_docs_quality and check_docs_content_policy pass. Targeted test tests/tools/test_check_docs_consistency_checks.py 16 passed. Gates pass |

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
- **Related target files**: `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
