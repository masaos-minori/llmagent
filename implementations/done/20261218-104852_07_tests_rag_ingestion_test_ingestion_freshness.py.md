## Goal

Update the 13 `handle_existing_document`/`get_or_create` call sites in `tests/rag/ingestion/test_ingestion_freshness.py` and add the statement-count and missing-shape tests (REQ-003, REQ-004, REQ-005, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 after the ingestrev002 batch `20261218-103626` landed: the file is that batch's edited file (36 collected tests: the mirrored guard class deleted, two commit-level tests added), not the unchanged evidence-revision file; directory `tests/rag/ingestion` collects 573 today. Live anchors: the 8 `handle_existing_document` calls at `:398`, `:416`, `:426`, `:444`, `:714`, `:803`, `:823`, `:838` pass `fetched_at` and a lambda (7 `lambda u: False`, one `startswith` lambda at `:721`); the 5 `get_or_create` calls at `:169`, `:191`, `:214`, `:235`, `:255` pass `db` and the required `fetched_at` keyword; `_FreshnessSQLiteHelper` (`:303-326`) wraps a real SQLite connection and provides `fetchall`; `TestGetOrCreateDocumentFreshness` (`:161`), `TestFreshnessAtomicity` (`:390`) and `TestHandleExistingDocumentHttpValidators` (`:774`) hold the shape and commit cases (`DocumentStore(` constructions in this file now 12, up from 11).
- Landing order: the call-site deletions land with seq 02/03/04/05 (plan Phase 3); the new tests land after the consolidation (plan Phase 4). Cross-plan: the ingestrev002 procedures (batch `20261218-103626`) delete the mirrored guard class (`:709-797`) and add a commit-level both-`None` test near `:493-590` — this file is sequenced after that batch (plan Dependency); its deletions and additions sit in different regions from this row's edits.

## Design decisions
- Counting wrapper: `_CountingFreshnessHelper` (new), a subclass of `_FreshnessSQLiteHelper` counting `fetchall` calls whose SQL selects from `documents` — the plan's Tests design, taken. It asserts the AC-2 outcomes for `resolve_incoming`: stale payload 1 read (2 before the consolidation), fresh payload 1, both-`None` with a stored row 1, both-`None` with no row 1, malformed incoming 0 reads.
- Shape tests added for the two `get_or_create` shapes missing today: not-registered returns `(None, False, False)` and registered-reused-as-is returns `(doc_id, False, False)` (plan Tests: the stored-row-missing-between-lookup-and-decision route, constructed with a stub manager); the existing skip and replace cases stay.

## Alternatives considered
- Counting through the MagicMock db in `test_ingester_etag_guard.py`: rejected — AC-2 needs the decision *and* the resolution path against realistic row data; the real-connection fake is already the harness of this file.

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_freshness.py`

### Procedure
- Drop the trailing `fetched_at` value and lambda argument from each of the 8 `handle_existing_document` calls; drop the `db,` positional and the `fetched_at=` keyword from each of the 5 `get_or_create` calls (`TestGetOrCreateDocumentFreshness` included).
- Add `_CountingFreshnessHelper` (new) and a statement-count test class with the five AC-2 assertions (`test_resolve_incoming_stale_issues_single_read` (new), `test_malformed_incoming_performs_zero_reads` (new)).
- Add the two shape tests (`test_get_or_create_not_registered_shape` (new), `test_get_or_create_reused_as_is_shape` (new)) next to the existing cases in `TestGetOrCreateDocumentFreshness`.
- Run the two mutation checks from the plan Tests section and record them: `read_stored_freshness` (new) always returning `None` must fail the stale tests; re-introducing a second read in `resolve_incoming` must fail the statement-count test. Restore the code; do not commit the flipped state.

### Method
- Phase 3 edits (call sites) commit with the production rows; Phase 4 additions commit after the consolidation, per the Issue.

### Details
- Mutation evidence (stale-test failure counts, statement-count failure) is recorded in the implementation commit message per the plan Tests section.

## Compatibility considerations
- The plan's Risk 2 mitigation is executed here: run `rg -n "DocumentStore\(" tests` at implementation and confirm no test builds the store and the transaction manager from different handles (re-verified today: none); if one appears, fix it to share one handle and record the reason.
- `TestFreshnessAtomicity` and `TestHandleExistingDocumentHttpValidators` assertions stay unmodified except for the dropped arguments.

## Security considerations
N/A: test-only change (tmp SQLite fixtures).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingestion_freshness.py` | integration + counting fake | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; AC-2 counts, AC-6 shapes |
| Mutation checks | plan Tests section | flip and restore as described | Both mutations witnessed failing; recorded |
| Suite delta | directory run | `uv run pytest tests/rag/ingestion -q` | Green with the recorded count delta (4 added in this file: 2 count tests holding the five AC-2 assertions + 2 shape tests; corrected at adversarial verification from the earlier "7" — directory 573 today, 580 expected with seq 06's 3) |

## Completion criteria
- 13 call sites match the narrowed signatures; the five statement-count assertions and both shape tests pass; both mutation checks are recorded (AC-3, AC-4, AC-6).

## Out of Scope
- The mirrored guard class deletion and the commit-level both-`None` test (ingestrev002 batch); the guard fixture widening (seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-151212 | 20261218-151212 | 20261218: 13 call sites updated; fixture fetchall/fetched_at column widened; mutation witnesses recorded (reader-None flip: 27 failed; second-read flip: statement-count test failed); file 40 tests |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | 20261218-151212 | 20261218-151212 | 20261218: _CountingFreshnessHelper + 2 count tests (five AC-2 assertions) + 2 shape tests; file 36->40, directory 573->580 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-152215 | 20261218-152215 | 20261218 batch-end validation: directory 580 green; full suite 20057 passed 1 skipped; diff-cover 100% (40 lines); mypy 719 files; lint-imports 10 kept; validation gates pass |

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
- **Requirement ID**: `REQ-003`/`REQ-004`/`REQ-005` (call-site updates); `REQ-007` (statement-count and shape tests, mutation evidence)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `tests/rag/ingestion/test_ingestion_freshness.py`
