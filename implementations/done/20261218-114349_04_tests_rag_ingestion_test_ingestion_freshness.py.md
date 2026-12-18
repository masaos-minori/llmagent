## Goal

Pin the current commit and decision behavior with characterization tests in `tests/rag/ingestion/test_ingestion_freshness.py`, then adapt its 6 `commit` and 5 decision call sites to the new contracts and assert the `CommitResult` fields (REQ-001, REQ-003, REQ-005, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Adversarial verification 20261218 at HEAD `0ae160159`: live anchors supersede the recorded ones. `tx_mgr.commit(` has 7 call sites, not 6 — `:507` (forced-abort, result discarded), `:537` (fresh payload, discarded), `:565` (`_, skipped, _`), `:611` (`returned, skipped, replaced` — asserts the never-set third position at `:626`), `:659` (`returned, skipped, replaced` — asserts it again at `:673`), `:724` (`new_doc_id, skipped, _`), `:778` (`new_doc_id, skipped, _` — the site the recorded count missed, `test_force_stale_commit_writes_incoming_metadata`); all 7 pass `[]` positionally for `prepared_paths`. Decision call sites are 7: `:172, :192, :213, :232, :250, :269, :294` (the last two are the tests test_get_or_create_not_registered_shape / test_get_or_create_reused_as_is_shape added by the ingestrev003 batch). All four characterization decision shapes already exist in the file, so Phase 1 adds only the `chunks.doc_id` equality tests (create and replace). AC-3 (`rg -n "get_or_create" scripts tests docs/21_rag` → no hits) additionally requires renaming those two test names and the comment block at `:121-127`. Directory baseline is 587 collected, not 563.
- New cross-file gap found in verification: `tests/rag/ingestion/test_rag_ingester.py` patches `TransactionManager.commit` with `return_value=(1, False, False)` at `:191`, `:225` and `:535`; a tuple mock breaks `ingest_url_group`'s `commit_result.aborted_stale` read, so those three mocks must become `CommitResult` constructions in plan Phase 2 (the plan lists the file only as a Reference File; recorded here as the test-owner adaptation).
- Superseded evidence anchors: 6 `tx_mgr.commit(` sites at `:470`, `:500`, `:528`, `:574`, `:626`, `:682` (all pass `[]` positionally as the fourth argument for `prepared_paths`; `:528` unpacks `_, skipped, _`, `:574` unpacks `returned, skipped, replaced`, `:626` and `:682` unpack `new_doc_id, skipped, _`, `:470` and `:500` discard the result inside forced-abort transaction tests); 5 decision call sites at `:173`, `:195`, `:218`, `:239`, `:259` in the TestGetOrCreateDocumentFreshness class (corrected 20261218: recorded as 7 — the two further matches were comment lines at `:125`/`:127`).
- Fixture helpers of this file are `_make_fake_db` (`:134`), `_make_freshness_db` (`:335`), `_freshness_row` (`:373`) and the `_seed_document`/`_prepared` builders used by the transaction tests; new tests must reuse them, not invent parallel fixtures.
- Shape coverage (plan Tests): the skip shape and the replace shapes already exist in the decision tests; the unregistered shape and the reused shape are the additions. Confirm coverage against the run, not against this document's wording.
- Landing order: Phase 1 tests land green on the current code (plan Phase 1); Phase 2/3 adaptations land with seq 01/02/03, after the ingestrev003 batch `20261218-104852` rewrote the same call sites (plan Dependencies); re-anchor by test name. The ingestrev002 batch `20261218-103626` also edits this file in different tests (plan Assumptions): compatible.

## Design decisions
- Characterization additions (plan REQ-005(a)): the unregistered URL returns `(None, False, False)` and the reused existing document returns `(doc_id, False, False)` through the decision method; both are added through the existing fixtures and must pass against the current code before any signature changes.
- `chunks.doc_id` equality (plan REQ-005(b)): after a create (`doc_id=None` into `commit`) and after a replace, assert every `chunks.doc_id` for the group equals the `documents.doc_id` row id — the missing join guarantee (AC-4's test half).
- Call-site adaptation (plan REQ-005(d)): each of the 6 `commit` sites drops the `[]` positional `prepared_paths` argument and asserts `result.aborted_stale` and `result.doc_id` attributes instead of tuple positions; assertions about routing and counts elsewhere stay untouched (plan Risks). The `replaced is False`-style assertions on the never-set third position are deleted with the position.
- Decision-site adaptation: rename to `decide_existing_document` and drop the `title` positional argument (the `chunking_strategy` argument is already omitted at all 5 sites).

## Alternatives considered
- A new test module for the characterization tests: rejected — the file already owns this area's fixtures and the plan names it as the test target.

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_freshness.py`

### Procedure
- Phase 1: add the two decision-shape tests and the `chunks.doc_id` equality tests (create and replace); run green against the current code and record the baseline count against 563 collected for the directory (20261218).
- Phase 2: adapt the 6 `commit` sites per Design decisions together with seq 01/03.
- Phase 3: adapt the 5 decision sites with seq 02/03.
- Phase 4: run plan REQ-006's mutations (remove `or replace` in the insert condition; flip the stale guard in `scripts/rag/ingestion/transaction_commit.py`); if either survives, add the direct tests named in the plan Tests section here and record the results.

### Method
- Plan Phases 1-4; the file must stay green after every phase except the recorded mutation runs, which are reverted immediately after being witnessed failing.

### Details
- Phase 1's characterization baseline is recorded against `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q`; the same test bodies stay unmodified in Phases 2/3 except for the call-site adaptation — same inputs, same outcomes (AC-5).

## Compatibility considerations
- The forced-abort transaction tests (`:440` area and the second commit site) discard the result today; after adaptation they assert `aborted_stale`/`doc_id` on the raised-path-free return instead, without changing the forced-`RuntimeError` patching.
- Suite delta is recorded (new characterization tests) against the directory baseline at AC-8.

## Security considerations
N/A: test-only change (in-memory SQLite fixtures).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingestion_freshness.py` | characterization before and after | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green at every phase; same outcomes old vs new (AC-5) |
| Mutation evidence | plan REQ-006 | flip each named mutation, run, revert | Each witnessed failing at least one test; recorded (AC-6) |
| Gates | Static | `uv run ruff check`; `uv run mypy scripts` | Green |

## Completion criteria
- The added characterization tests pass against both the old and the new code, the 6 `commit` sites assert `aborted_stale` and `doc_id` attributes, the 5 decision sites use `decide_existing_document`, and both mutation checks are recorded as witnessed failing (AC-5, AC-6).

## Out of Scope
- The result-log assertion (owned by `tests/rag/ingestion/test_ingester.py`, seq 05); production-code changes (seq 01/02/03); the ingestrev002/003 batches' own tests in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented 20261218: characterization tests green pre/post change; mutation witnesses 9 and 6 failures recorded; directory suite 591 passed |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | Implemented 20261218: characterization tests green pre/post change; mutation witnesses 9 and 6 failures recorded; directory suite 591 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented 20261218: characterization tests green pre/post change; mutation witnesses 9 and 6 failures recorded; directory suite 591 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06/07/08 |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (call-site adaptation); `REQ-005` (characterization and the `chunks.doc_id` test); `REQ-006` (mutation survivors)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `tests/rag/ingestion/test_ingestion_freshness.py`
