## Goal

Add the normalization-failure group and the normalization-setting independence group to
`tests/rag/ingestion/test_chunk_splitter.py`, so ADR-009 INV-05 ("a normalization failure never
alters `content`") and INV-08 ("tokenizer or normalization changes do not change the original
LLM-facing text") have dedicated automated tests (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 1 (Plan Execution Status Step 1, rows 1-3). This document and procedures 02 and 03 pass
validation on their own; procedures 04-08 (the ADR, matrix, ceiling, pin, and manifest edits) land
in one later commit that cites the node ids named here.

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4`: `_StubToken` `:26`, `_StubTokenizer` `:36`,
  `_make_splitter` `:43`, `_make_ja_mixin` `:240`, `TestEmptyNormalization` `:377`,
  `_make_prune_splitter` `:1218`, `_write_prune_src` `:1231`, `_chunk_series` `:1244`,
  `test_broken_source_preserves_existing_series` `:1365`,
  `test_chunking_error_preserves_existing_series` `:1379`. Re-read them if another Plan lands first.
- The four classes named in the Plan Tests section (`TestNormalizationFailureIngest` (new) in this
  document, `TestTokenizerIndependence` (new) in this document, `TestEmptyNormalizedContent` (new) in
  procedure 02, `TestDerivedTextNeverRestored` (new) in procedure 03) occur zero times under `tests/`
  today (grep-verified 2026-11-30), so nothing here duplicates a landed test.
- The behavior is correct today: `scripts/rag/ingestion/chunk_japanese.py:87-91` converts a tokenizer
  `RuntimeError` to `TokenizationError`, and
  `scripts/rag/ingestion/chunk_splitter.py:212-231` records the file as `failed` and continues the
  loop. This Plan proves the contract, it does not fix a defect.
- `_map_failure_class` (`scripts/rag/ingestion/chunk_splitter.py:98-110`) maps `TokenizationError` to
  `UNEXPECTED_FAILURE`, so no assertion may name a normalization-specific reason code (Plan UNK-03).
- The module is 73505 B and test files are not size-gated (`tools/check_module_size.py` collects the
  scripts directory only), so no size work belongs here.

## Design decisions

- Inject the failure through the instance, not through a string target:
  `patch.object(splitter, "_tokenizer", _RaisingTokenizer())`. `tools/check_mock_patch_targets.py`
  flags `patch("origin.Symbol")` when the subject imports that name at module level, and the module's
  own precedent is the instance-level form at `:1862-1863`.
- Assert only what a stub can prove (Plan Risks): zero chunk files for the failing source, the
  pre-existing chunk series unchanged, one failed outcome, and the other sources in the same run still
  processed. The real-dictionary drill stays the matrix row's `Expected evidence:` (UNK-03).
- Non-duplication: `test_chunking_error_preserves_existing_series` (`:1379`) patches
  `_build_chunk_list`, which is a chunking error, and `TestEmptyNormalization` (`:377`) asserts the
  mixin pair. Neither drives a normalization failure at file level.

## Alternatives considered

- Extend `test_chunking_error_preserves_existing_series` with a second failure kind: rejected, that
  test asserts `process_file` re-raises, which is the opposite of the containment INV-05 requires.
- New test module for the four groups: rejected, the host modules already own the fixtures
  (`_make_prune_splitter`, the canonical DDL, the maintenance service wiring) and `tests/rag/` has no
  conftest.

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_splitter.py`

### Procedure

1. Add a module-level stub next to `_StubTokenizer` that fails tokenization, and one that returns
   fixed morphemes, both shaped like `_StubToken` (`:26`, `part_of_speech()` and
   `normalized_form()`).
2. Add `TestNormalizationFailureIngest` (new) with the node
   `TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks`.
3. Add `TestTokenizerIndependence` (new) with the node
   `TestTokenizerIndependence::test_content_unchanged_across_normalization_settings`.
4. Extend `_make_ja_mixin` (`:240-254`) with one optional `ja_stop_pos` (new) keyword defaulting to
   an empty frozenset, so the independence group can build two settings; existing callers are
   unchanged.
5. Change no existing test, helper body, or fixture in this file.

### Method

```text
# Group 1 (REQ-001), the shape to follow (test_broken_source_preserves_existing_series, :1365-1377):
# 1. Write two Japanese crawler sources under tmp_path, "page.json" and "other.json", through
#    `src.write_bytes(orjson.dumps(_make_crawl_json(lang="ja", content=..., url=...)))`:
#    `_write_prune_src` hardcodes lang="en" (`:1231-1241`) and normalization runs only on the
#    Japanese path (ChunkSplitter inherits ChunkJapaneseMixin). The two contents must differ, so the
#    raising stub can fail one source and let the other through.
# 2. Control run, unpatched: `splitter = _make_prune_splitter(tmp_path, max_chunk=600)`,
#    `splitter.run_all(force=True)` -> assert result.processed == 2, then record
#    `before = _chunk_series(tmp_path / "chunk", "page")` (non-empty) and the `content` bytes of
#    every "other" chunk through `read_chunk_json`.
# 3. Injected run with the same splitter config, so the two "other" chunk series are comparable.
# 4. splitter = _make_prune_splitter(tmp_path, max_chunk=600);
#    patch.object(splitter, "_tokenizer", <raising stub>) and run splitter.run_all(force=True).
#    force=True is load-bearing: the seeded run wrote the {stem}-0000.json sentinel, and
#    `is_already_processed(sentinel, force=False)` (`scripts/rag/ingestion/pipeline_utils.py:252`)
#    would classify the seeded source as skipped, so the injected failure would never run.
# 5. assert on the ChunkRunResult (chunk_splitter.py:89-96): result.failed == 1,
#    result.skipped == 0,
#    result.failures == {failing_src: IngestionFailureReason.UNEXPECTED_FAILURE}, result.processed == 1;
#    _chunk_series(tmp_path / "chunk", "page") == before (no new file, none removed);
#    no {stem}-*.json.tmp leftover in the chunk dir;
#    the processed source's chunk content bytes equal the control run's recorded values.
# Group 2 (REQ-002), the shape to follow (_make_ja_mixin, :240-254):
# a. pairs_default = mixin_a._chunk_japanese(text) with ja_stop_pos=frozenset()
# b. pairs_filtered = mixin_b._chunk_japanese(text) with ja_stop_pos=<_POS of the stub morphemes>
# c. assert [original for original, _ in pairs_default] == [original for original, _ in pairs_filtered]
#    and [norm for _, norm in pairs_default] != [norm for _, norm in pairs_filtered],
#    so the equality assertion is not vacuous (AC-2).
```

### Details

- The stub for group 1 must raise `RuntimeError`, not `TokenizationError`: only the `RuntimeError`
  path is converted at `scripts/rag/ingestion/chunk_japanese.py:87-91`.
- The stub for group 2 must return morphemes whose `part_of_speech()[0]` is a value the settings
  filter can drop, because `chunk_japanese.py:95` skips a morpheme when its first POS token is in
  `ja_stop_pos`.
- `run_all()` (`scripts/rag/ingestion/chunk_splitter.py:246-271`) is the aggregate entry point and returns
  `ChunkRunResult` (`:89-96`): `processed`, `skipped`, `failed` counts plus a `failures` map from path to
  `IngestionFailureReason`. `process_all()` returns only a chunk total and cannot express "failed for this
  file only".
- The ordering the test locks in is real: `process_file` calls `_build_chunk_list` at
  `scripts/rag/ingestion/chunk_splitter.py:291` before `_prune_stale_chunk_files` at `:294`, so a
  normalization failure raises before any existing chunk file is removed. A refactor that pruned first
  would break the assertion, which is the regression this test exists to catch. The prune branch is
  reached only when `force=True`, so the test must run with `force=True` for the ordering to be the
  thing under test.
- `run_all` reaches a seeded source only with `force=True`: `_iter_file_outcomes` (`:221-231`) passes
  `force` to `process_file`, which returns 0 (a `skipped` outcome) when the `{stem}-0000.json`
  sentinel exists and `force` is false (`scripts/rag/ingestion/pipeline_utils.py:252-254`). Verified
  against the current source at `cf657e2ea` 2026-11-30.
- Every new test uses `tmp_path` only. `tests/conftest.py:443` and `:479-515` fail any test that opens
  a guarded production path.

## Compatibility considerations

- The two cited node ids become matrix citations in procedure 05, which adds them to the pinned
  cited-node count procedure 07 re-measures, and they must carry no skip-family marker
  (`_SKIP_MARKER_RE` at `tools/check_adr_invariant_matrix.py:107`, enforced through
  `_marker_problem` at `:225-241`).
- `tools/check_test_taxonomy.py:66` classifies only `tests/agent` and `tests/shared`; `tests/rag/`
  carries no taxonomy marker, so no baseline entry is needed.
- No `scripts/` file is touched: `tools/check_module_size_baseline.txt` keeps its
  `rag/ingestion/chunk_splitter.py 27925` entry exactly at its ceiling.

## Security considerations

`N/A: test-only change; no production path or credential is touched.`

## Rollback considerations

`N/A: revert the commit`, which removes the two groups and the `ja_stop_pos` keyword.

## Validation plan

1. `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` -> all pass (AC-1, AC-2).
2. Failure-proofing (AC-1, Plan Validation plan row 2): temporarily make
   `scripts/rag/ingestion/chunk_splitter.py:212-231` re-raise instead of recording the failure, run
   `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q -k NormalizationFailure`, record that
   the new test fails, then `git checkout -- scripts/rag/ingestion/chunk_splitter.py`. Record the
   temporary change name in the Execution Status Notes.
3. Vacuity check (AC-2): record the differing `normalized_content` values the test asserts.
4. `uv run pytest tests/rag -q` -> all pass.
5. `uv run ruff check tests/rag/ingestion/test_chunk_splitter.py` and
   `uv run python tools/check_mock_patch_targets.py` -> no finding.

## Completion criteria

- `TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks` and
  `TestTokenizerIndependence::test_content_unchanged_across_normalization_settings` exist with those
  exact ids and pass.
- The failure group proves: no chunk file for the failing source, unchanged pre-existing series, one
  failed outcome, other sources still processed.
- The independence group asserts identical `content` lists with differing normalized values.
- The failure-proofing run is recorded, with the temporary change reverted.

## Out of Scope

- The ADR-009 body rows (procedure 04), the matrix rows and Pipeline Mapping Summary entry
  (procedure 05), the docs ceiling (procedure 06), the cited-node pin (procedure 07), and the manifest
  (procedure 08).
- `tests/rag/ingestion/test_ingester.py` (procedure 02) and `tests/rag/test_fts_sync.py` (procedure 03).
- Any change under `scripts/`: this Plan adds tests, it does not change chunking or normalization.
- The real Sudachi dictionary drill and the gate promotion decision (Plan UNK-01, UNK-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two stub tokenizers, the two test classes, and the `ja_stop_pos` keyword | Completed | 2026-11-30 | 2026-11-30 | Rows: REQ-001, REQ-002. Changed file: `tests/rag/ingestion/test_chunk_splitter.py` (only). Added `_StubMorpheme`, `_FixedTokenizer`, `_RaisingTokenizer`, `TestNormalizationFailureIngest`, `TestTokenizerIndependence`, `_make_ja_mixin(ja_stop_pos=...)` |
| 2 | Run the failure-proofing and vacuity checks named in the Validation plan | Completed | 2026-11-30 | 2026-11-30 | Temporary violation: `_iter_file_outcomes` (`scripts/rag/ingestion/chunk_splitter.py:224-227`) changed to `raise` instead of yielding the failed outcome; `pytest -k NormalizationFailure` -> 1 failed (TokenizationError escaped `run_all`), then `git checkout -- scripts/rag/ingestion/chunk_splitter.py`. Vacuity: 2 chunks per setting, normalized `'は 日本語 は 日本語 ...'` (ja_stop_pos empty) vs `'日本語 日本語 ...'` (ja_stop_pos={'助詞'}), original lists identical |
| 3 | Run `pytest tests/rag`, ruff, and the mock-patch gate | Completed | 2026-11-30 | 2026-11-30 | Targeted run passed: 83/83 in this file, 856/856 in `tests/rag`; ruff check and format clean; `check_mock_patch_targets.py` No findings; mypy 18 errors before and after (all pre-existing, no new finding). Batch end-of-batch full suite (one run for the whole adrr008 batch): `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` -> 16976 passed, 4 skipped, 0 failed; `uv run coverage xml` + `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` -> exit 0, "No lines with coverage information in this diff" (N/A: this batch changes no `scripts/` file) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| UNK-03 real-dictionary normalization-failure and SplitMode-change drill | 1 | Manual review evidence | Open | Maintainer | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (normalization failure creates no new chunk and leaves existing chunks unchanged), `REQ-002` (a tokenizer change does not change `content`)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`
