## Goal

- Extend the "Retrieval leg failure" row of the RagPipeline error table in `docs/21_rag/rag_05_04-error-handling-reference.md` with the declared catch set and the escape set, and add one sentence recording that `MqeStage` and `RerankStage` convert their own rag-layer failures before the stage lifecycle sees them (REQ-007, REQ-008).

## Scope

**Release unit**: boundary stated on both pages

## Assumptions

- Verified at HEAD 146f02001: the RagPipeline table spans `:132-140`; the "Retrieval leg failure" row is `:138` and already states the per-leg counters and the `failure` / "all search legs failed" and `degraded` / "search leg failure" statuses correctly - what it lacks is the name `_LEG_ERRORS` and the escape set; `:139` is the "Cross-encoder failure" row, whose lifecycle sentence (`Other exceptions from the stage propagate to the stage lifecycle, which records `StageResult.status="failure"` for `RuntimeError`, `sqlite3.OperationalError`, `httpx` errors, and `TimeoutError` ...`) is the already-correct lifecycle record this Plan leaves untouched; `:101-105` is the exception-sibling paragraph still naming `SearchQueryError` (re-located at HEAD: the paragraph opening "`RagLayerError` (the rag-layer base class) and `ValueError`. Its sibling classes ..."); file size 11025 B.
- The stage-level conversions the sentence records exist at HEAD: `scripts/rag/stages/mqe.py:50` is `except RagExpansionError:` (recording `mqe_exception`) and `scripts/rag/stages/rerank.py:66` is `except RagRerankError:` (recording `rerank_exception`, already stated in the `:139` row); the lifecycle tuple at `scripts/rag/stage_lifecycle.py:91-97` is `RuntimeError`, `sqlite3.OperationalError`, `httpx.HTTPStatusError`, `httpx.RequestError`, `TimeoutError`, and `TestRunStageDirect` (`tests/rag/test_stage_lifecycle.py:535-554`, `:556-566`) pins both sides of it (Plan row evidence).
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 8 - that Plan rewrites the `:101-105` exception-sibling paragraph above this table, shifting the table's line numbers; and `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 6 - that Plan adds one RagPipeline table row (its `sqlite_vec_so` config-validation row) into the same table this Plan edits, shifting them again; re-locate by content anchors all of them preserve - the `| Retrieval leg failure |` row, the `| Cross-encoder failure |` row, and the exception-sibling paragraph (Plan Scope `Depends on`, Assumptions).

## Design decisions

- Edit the table row, not the paragraph: the `:101-105` region belongs to the closed `piprev004` Plan (its REQ-010), and this Plan's narrowing is explicit - "the region this Plan edits is the RagPipeline table row, not the paragraph `piprev004` owns" (Plan Assumptions, REQ-008).
- Record the lifecycle tuple as a defensive net in one sentence rather than editing the `:139` row: the row's lifecycle text already matches the code, and AC-5 requires the row unchanged in the diff (Plan REQ-007, AC-5).

## Alternatives considered

- Rewriting the "Cross-encoder failure" row to add the set names: rejected - AC-5 names the row as unchanged, and the lifecycle decision is record-only, so the sentence belongs beside the table (Plan AC-5).
- Adding the escape-set statement only to the search-stage page: rejected - the Issue's Required Changes forbid leaving one page naming the escape set while the error-reference table still reads as unconditional per-leg catching (Plan Scope, Release units reason).

## Implementation

### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`

### Procedure

1. Read the RagPipeline table in its post-`piprev004` and post-`piprev009` state (the sibling paragraph has been rewritten and the table has one added row) and re-locate the `| Retrieval leg failure |` and `| Cross-encoder failure |` rows by content (Plan Phase 1, 5).
2. Extend the "Retrieval leg failure" row with the declared catch set (`_LEG_ERRORS`: `sqlite3.OperationalError`, `RuntimeError`, `ValueError`, `OverflowError`, `struct.error`) and the escape set (`sqlite3.DatabaseError` that is not `OperationalError`, `sqlite3.InterfaceError`, `TypeError`, rag-layer classes that mix in no builtin type), keeping its existing counter and status sentences (Plan Phase 5, REQ-007).
3. Add one sentence beside the table naming `mqe_exception` and `rerank_exception` as the stage-level conversions of rag-layer LLM failures, so the lifecycle tuple documented in the "Cross-encoder failure" row reads as a defensive net rather than the LLM-failure handler, leaving `:139`'s text itself unchanged (Plan Phase 5, REQ-007).
4. Confirm `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` and the "Cross-encoder failure" row are unchanged in the diff and that `scripts/rag/exceptions.py` and `scripts/rag/stage_lifecycle.py` are absent from the diff, then run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` (Plan Phase 5, REQ-008).

### Method

- One row extension plus one added sentence; the AC-5 diff-scope checks and the two docs checkers are the validation.

### Details

- Do not restate the per-leg counter model beyond extending the existing row - the row already carries it and `docs/21_rag/rag_04_dto-models-types.md:91` settles it (Plan Assumptions, Scope Out-of-Scope).
- Do not name deleted rag-layer classes: after the closed `piprev004` Plan lands, `SearchQueryError`, `EmbeddingSchemaError`, and `UnknownMetadataError` no longer exist, and the escape family must be stated generically ("rag-layer classes that mix in no builtin type") (Plan REQ-006 wording shared with seq 03).

## Compatibility considerations

- The page is the highest-churn target of this Plan (5 edits in 30 days, Affected areas), and three closed Plans have touched or will touch it (`piprev004` phase 8, `piprev009` phase 6, and the region ownership recorded in both Plans' Assumptions); the content anchors make the edit order-insensitive once those land.
- `docs/21_rag/rag_05_04-error-handling-reference.md:126` (ingestion-side row) and `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` stay out of the diff (Plan recorded-unchanged list, AC-7).

## Security considerations

- Documentation-only change; the escape-set claim is the probe-measured behavior recorded in the Issue.

## Rollback considerations

- Reverting the documentation commit removes exactly one row extension and one sentence; the paragraph region and the "Cross-encoder failure" row are owned by the closed `piprev004` Plan's edit and this Plan never touches them.

## Validation plan

- The "Retrieval leg failure" row names the declared set and the escape set, and the page contains one sentence naming `mqe_exception` and `rerank_exception` as the stage-level conversions (AC-5).
- `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` and the "Cross-encoder failure" row are unchanged in the diff; `scripts/rag/exceptions.py` and `scripts/rag/stage_lifecycle.py` are absent from the diff (AC-5).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issues (Plan Phase 5).

## Completion criteria

- The table row names both sides of the boundary, the one conversion sentence is present, the recorded-unchanged regions are absent from the diff, and both docs checkers are clean (REQ-007, REQ-008; AC-5).

## Out of Scope

- The search-stage blockquote (seq 03); the `:101-105` exception-sibling paragraph (closed `piprev004` Plan REQ-010); the lifecycle tuple itself and any lifecycle test (closed-scope record-only decision); the `sqlite_vec_so` table row (closed `piprev009` Plan phase 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the RagPipeline table in its post-`piprev004` / post-`piprev009` state and re-locate the two rows by content (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 2 | Extend the "Retrieval leg failure" row with the declared catch set and the escape set (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 3 | Add the one stage-level-conversion sentence beside the table (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 4 | Confirm the recorded-unchanged regions and run the two docs checkers (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |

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
- **Requirement ID**: REQ-007, REQ-008
- **Source issue**: issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-125921_piprev012_leg-failure-taxonomy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-024429
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`

## Execution Result (2026-12-16)
- Verification at HEAD 75449514f: the table is in its post-`piprev004` / post-`piprev009` state - the `| Retrieval leg failure |` row sits at `:140`, the `| Cross-encoder failure |` row at `:141` with its already-correct lifecycle sentence, and the `sqlite_vec_so` row added by `piprev009` closes the table at `:143`; the exception-sibling paragraph above no longer names `SearchQueryError` (rewritten by `piprev004` REQ-010); the stage-level conversions were re-confirmed live: `scripts/rag/stages/mqe.py:50` `except RagExpansionError:` records `mqe_exception` at `:52`, and `scripts/rag/stages/rerank.py:66` `except RagRerankError:` records `rerank_exception`.
- Executed in Commit 4 (22d6b1fb5): the 'Retrieval leg failure' row was extended with the declared set (`_LEG_ERRORS` and its five members) and the escape set before its existing counter and status sentences, which are kept verbatim; one sentence was added beside the table naming `mqe_exception` and `rerank_exception` as the stage-level conversions of rag-layer LLM failures, so the lifecycle catch tuple documented in the 'Cross-encoder failure' row reads as a defensive net rather than the LLM-failure handler.
- Gates and scope: the diff for this file is exactly one changed row line plus two added lines; the 'Cross-encoder failure' row and the `:101-105` paragraph region are unchanged in the diff and `scripts/rag/exceptions.py` and `scripts/rag/stage_lifecycle.py` are absent from it (REQ-008, AC-5); `check_docs_quality.py` and `check_docs_consistency.py --domain rag` clean.
