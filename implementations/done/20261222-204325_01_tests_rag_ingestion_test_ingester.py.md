# Implementation procedure: tests/rag/ingestion/test_ingester.py

## Goal
- Add the stale-skip artifact test: drive the ingest path with the commit outcome stubbed as `aborted_stale`, pin destination `registered/`, journal status `moved`, the skipped group counters, and exit code 0 (REQ-001, AC-1).

## Scope
**Release unit**: N/A: no release unit (Plan Release units)

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 at revision bca66ea45e6a — all 8 citations `unchanged`; fixture anchors re-read directly: `tests/rag/ingestion/test_ingester.py:204` (`_journal_reasons`), `:219` (`_route_capture`, used at `:984`, `:1050`, `:1233` via `patch.object(ingester._file_router, "route", side_effect=_route_capture(ingester._file_router, routed))`), `:1777` (`test_ingest_all_ingests_only_the_active_generation` in class `TestActiveGenerationResolution`), and the commit-stub pattern at `:909` (`patch.object(TransactionManager, "commit")`).
- No existing stale test in the module (Plan Step 2 scan; re-verified: the only "stale" hit is a comment) — the new test is the artifact-side complement of `tests/rag/ingestion/test_ingestion_freshness.py:581` (`test_stale_http_commit_skips_replacement`, guard side).
- Owner decision per the Plan's recommended option: the document-plus-test route, no distinct `RoutingStatus` value, no production code change (memo policy: proceed with the recommended proposal; UNK-01 stays non-blocking — if the owner later treats `registered/` as a DB audit surface, the distinct-status route reopens as a new issue).
- Cross-plan overlap judgment (`check_plan_target_overlaps.py`): `tests/rag/ingestion/test_ingester.py` is also targeted by the ingestrev002 Plan (processed earlier in this batch; its row 7 document adapts 2-tuple `route` calls and reason-text pins). Compatible: this test is a pure addition, renames nothing, and routes only successful paths (an empty failed list), so the 3-part failed-entry shape lands independently of it. Implement this test after ingestrev002's test updates so the harness matches the post-002 helper shapes.

## Design decisions
- Test home and fixture pattern: the new test sits in `TestActiveGenerationResolution` (the class at `:1758`), next to the selection-side pin at `:1777`, reusing its `_write_generations` / `write_pointer` harness so both sides of the stale-generation rule pin in one class (Plan Assumption: this module carries the route-capture and journal fixtures; the freshness module has neither).
- Stub the commit outcome only: `patch.object(TransactionManager, "commit", return_value=CommitResult(doc_id=1, aborted_stale=True))` — the stale guard itself stays pinned by the freshness module (Plan Risks mitigation: documented division of coverage).
- The real `route()` stays unpatched except through the `_route_capture` wrapper (REQ-001's fixture pattern), so destination, journal, and routing results are real artifacts.
- `ingest_all` end-to-end rather than a direct `ingest_url_group` call: only the full run exposes the summary counters and `exit_code()` the REQ pins; the per-group values `(n_success=0, n_failed=0, skipped=True)` are pinned through the summary fields they map to (`chunks_skipped == 1`, `chunks_succeeded == 0`, `chunks_failed == 0`, `groups_failed == 0` — the counter mapping is `_build_summary` at `scripts/rag/ingestion/ingester.py:585-601`).
- Embedding patch `patch.object(ingester._client, "post", return_value=_fake_embed_resp())` so prepare succeeds and `prepared_paths` is non-empty — the routing pin needs moved files, not an empty group.

## Alternatives considered
- Drive `ingest_url_group` directly and stub the summary away: rejected — REQ-001 pins exit code 0, which only exists at the summary level, and the end-to-end run keeps the routing artifacts real.
- A distinct `RoutingStatus` value for stale-skip moves: not taken per the Plan's recommended option (owner decision open; document-only route keeps the routing contract stable).

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- Add one test method to `TestActiveGenerationResolution` (name it following the file's `test_*` style, conveying: stale-skip routes the files and the run reports a skip).
- Fixture block mirroring `:1777-1796`: `_make_db()`, `_write_generations(chunk_dir)`, `write_pointer(chunk_dir, "doc", self._NEW)`, `_make_ingester(tmp_path)`, `routed: list[RoutingResult] = []`, then patches:
  - `patch("rag.ingestion.ingester.SQLiteHelper", return_value=fake_db)`,
  - `patch.object(ingester._client, "post", return_value=_fake_embed_resp())`,
  - `patch.object(TransactionManager, "commit", return_value=CommitResult(doc_id=1, aborted_stale=True))`,
  - `patch.object(ingester._file_router, "route", side_effect=_route_capture(ingester._file_router, routed))`.
- Call `summary = ingester.ingest_all(force=False)`.
- Assertions (REQ-001 / AC-1, four groups):
  - Destination: the new-generation file exists under `tmp_path / "registered"` (same naming as the existing `test_moves_processed_files_to_registered` pattern) and is no longer in `chunk/`.
  - Routing results: `len(routed) == 1`, `routed[0].status is RoutingStatus.MOVED`, `routed[0].failure_reason is None`.
  - Journal: read `tmp_path / "journal.jsonl"` following the `_journal_reasons` load pattern (`orjson.loads` per line); the entry for the stem has `entry["status"] == "moved"` and `entry["failure_reason"] is None`.
  - Summary: `summary.chunks_skipped == 1`, `summary.chunks_succeeded == 0`, `summary.chunks_failed == 0`, `summary.groups_failed == 0`, `summary.exit_code() == 0`.

### Method
- Pure addition: one test method, no helper or existing-test edits; `CommitResult` is already imported in the module (`:33` imports `TransactionManager` from `rag.ingestion.transaction_commit` — extend the import line with `CommitResult` if it is not yet imported).

### Details
- The stale branch itself (`scripts/rag/ingestion/ingester.py:468`) logs a warning and returns `IngestUrlResult.skip`; routing already happened inside `commit_url_group` (`:551`) — the test asserts the artifacts, not the log.
- `TestActiveGenerationResolution._OLD`/`_NEW` generation ids stay as they are; only the new-generation file is selected, so the moved-file pin has exactly one source.

### Companion test files
- None: the row's Related Tests entry is the file itself; the Plan's Reference Tests file is a guard-side module kept green unmodified (see Compatibility considerations).

## Compatibility considerations
- The freshness module (`test_ingestion_freshness.py:581`) keeps pinning the guard; this test must not weaken or touch it (Plan Risks mitigation).
- With ingestrev002 landed first: `route`'s failed-list shape is 3-part but this test passes `[]` as the failed list and captures successful moves — no interaction.
- Journal `status` key: `str(RoutingStatus.MOVED)` writes `"moved"` (`file_routing.py:84`, `RoutingStatus` is a StrEnum) — assert the plain string.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_ingestion_freshness.py` (Plan Validation plan; freshness module green unmodified).
- `uv run python tools/run_validation_gates.py`. No diff-cover run for this Plan (no `scripts/` target row, Plan Design validation quality baseline; batch baseline bca66ea45e6a recorded 2026-12-22).

## Completion criteria
- AC-1: the new test pins destination `registered/`, journal status `moved`, the skipped counters, and exit code 0, and passes; the freshness module passes unmodified.

## Out of Scope
- The docs sentence (row 2 document); the ragrev016 record close (row 3 document); production code (document-only route).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the stale-skip artifact test | Completed | 20261223-075348 | 20261223-075348 | Added test_ingest_all_stale_skip_routes_files_and_reports_skip to TestActiveGenerationResolution: commit stubbed as CommitResult(doc_id=1, aborted_stale=True), real route kept via _route_capture; pins registered/ destination, one MOVED result with failure_reason None, journal status moved with failure_reason None, skipped counters, exit_code 0; CommitResult added to the transaction_commit import line |
| 2 | Run the targeted pytest pair and the validation gates | Completed | 20261223-075348 | 20261223-075348 | targeted pytest test_ingester.py + test_ingestion_freshness.py 103 passed (freshness module green unmodified); ruff clean; gates Pass |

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
- **Requirement ID**: `REQ-001` (stale-skip artifact test)
- **Source issue**: `issues/done/20261221-043852_ingestrev003_stale-skip-test-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-180847_ingestrev003_stale-skip-test-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-204325
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
